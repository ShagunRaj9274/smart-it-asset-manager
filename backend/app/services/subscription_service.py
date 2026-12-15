"""Subscription business logic: CRUD, renewal, filtering, computed metrics."""

from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import Numeric, Select, case, cast, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.enums import BillingCycle, SortOrder, SubscriptionCategory, SubscriptionStatus
from app.core.errors import BusinessRuleError, ConflictError, field_error
from app.core.timeutils import add_billing_cycle, now_local, today_local
from app.models import Subscription, SubscriptionRenewal
from app.schemas.subscription import (
    RenewalOut,
    SubscriptionCreate,
    SubscriptionDetailOut,
    SubscriptionOut,
    SubscriptionUpdate,
)
from app.services import finance
from app.services.lookups import get_subscription_or_404

# SQL mirror of finance.monthly_equivalent, so lists can be sorted by it in the DB.
MONTHLY_EQUIVALENT_SQL = case(
    (Subscription.billing_cycle == BillingCycle.QUARTERLY.value, Subscription.subscription_cost / 3),
    (Subscription.billing_cycle == BillingCycle.HALF_YEARLY.value, Subscription.subscription_cost / 6),
    (Subscription.billing_cycle == BillingCycle.YEARLY.value, Subscription.subscription_cost / 12),
    else_=Subscription.subscription_cost,
)
UTILIZATION_SQL = cast(Subscription.used_licenses, Numeric) / Subscription.total_licenses

SORTABLE_FIELDS = {
    "subscription_name": Subscription.subscription_name,
    "subscription_cost": Subscription.subscription_cost,
    "next_renewal_date": Subscription.next_renewal_date,
    "monthly_equivalent_cost": MONTHLY_EQUIVALENT_SQL,
    "license_utilization": UTILIZATION_SQL,
    "created_at": Subscription.created_at,
}


@dataclass
class SubscriptionFilters:
    status: SubscriptionStatus | None = None
    billing_cycle: BillingCycle | None = None
    category: SubscriptionCategory | None = None
    provider: str | None = None
    search: str | None = None
    auto_renewal: bool | None = None
    renewing_within_days: int | None = None
    low_utilization: bool | None = None
    sort_by: str = "next_renewal_date"
    sort_order: SortOrder = SortOrder.ASC


# --------------------------------------------------------------------------- #
# Presentation
# --------------------------------------------------------------------------- #
def to_subscription_out(sub: Subscription, today: date | None = None) -> SubscriptionOut:
    today = today or today_local()
    window = get_settings().alert_window_days
    cycle = BillingCycle(sub.billing_cycle)
    status = SubscriptionStatus(sub.subscription_status)
    is_active = status == SubscriptionStatus.ACTIVE
    days = (sub.next_renewal_date - today).days

    return SubscriptionOut(
        id=sub.id,
        subscription_name=sub.subscription_name,
        service_provider=sub.service_provider,
        subscription_category=SubscriptionCategory(sub.subscription_category),
        subscription_cost=sub.subscription_cost,
        billing_cycle=cycle,
        subscription_start_date=sub.subscription_start_date,
        next_renewal_date=sub.next_renewal_date,
        total_licenses=sub.total_licenses,
        used_licenses=sub.used_licenses,
        subscription_status=status,
        auto_renewal=sub.auto_renewal,
        notes=sub.notes,
        created_at=sub.created_at,
        updated_at=sub.updated_at,
        monthly_equivalent_cost=finance.money(finance.monthly_equivalent(sub.subscription_cost, cycle)),
        annual_equivalent_cost=finance.money(finance.annual_equivalent(sub.subscription_cost, cycle)),
        unused_licenses=finance.unused_licenses(sub.total_licenses, sub.used_licenses),
        license_utilization=float(finance.money(finance.license_utilization(sub.total_licenses, sub.used_licenses))),
        low_utilization=finance.is_low_utilization(sub.total_licenses, sub.used_licenses),
        estimated_unused_license_cost=finance.money(
            finance.unused_license_monthly_cost(sub.subscription_cost, cycle, sub.total_licenses, sub.used_licenses)
        ),
        included_in_expenses=finance.counts_toward_expenses(status),
        days_until_renewal=days,
        renewal_due_soon=is_active and 0 <= days <= window,
        renewal_overdue=is_active and days < 0,
        projected_next_renewal_date=add_billing_cycle(sub.next_renewal_date, cycle),
    )


def to_subscription_detail(sub: Subscription) -> SubscriptionDetailOut:
    base = to_subscription_out(sub)
    return SubscriptionDetailOut(
        **base.model_dump(), renewal_history=[RenewalOut.model_validate(r) for r in sub.renewals]
    )


# --------------------------------------------------------------------------- #
# Queries
# --------------------------------------------------------------------------- #
def _apply_filters(stmt: Select, f: SubscriptionFilters) -> Select:
    if f.status:
        stmt = stmt.where(Subscription.subscription_status == f.status.value)
    if f.billing_cycle:
        stmt = stmt.where(Subscription.billing_cycle == f.billing_cycle.value)
    if f.category:
        stmt = stmt.where(Subscription.subscription_category == f.category.value)
    if f.provider:
        stmt = stmt.where(func.lower(Subscription.service_provider) == f.provider.strip().lower())
    if f.auto_renewal is not None:
        stmt = stmt.where(Subscription.auto_renewal.is_(f.auto_renewal))
    if f.search:
        term = f"%{f.search.strip().lower()}%"
        stmt = stmt.where(
            or_(func.lower(Subscription.subscription_name).like(term), func.lower(Subscription.service_provider).like(term))
        )
    if f.renewing_within_days is not None:
        today = today_local()
        stmt = stmt.where(
            Subscription.subscription_status == SubscriptionStatus.ACTIVE.value,
            Subscription.next_renewal_date >= today,
            Subscription.next_renewal_date <= today + timedelta(days=f.renewing_within_days),
        )
    if f.low_utilization is True:
        stmt = stmt.where(Subscription.used_licenses * 2 < Subscription.total_licenses)  # < 50%, integer-safe
    elif f.low_utilization is False:
        stmt = stmt.where(Subscription.used_licenses * 2 >= Subscription.total_licenses)
    return stmt


def _ordered(stmt: Select, f: SubscriptionFilters) -> Select:
    column = SORTABLE_FIELDS.get(f.sort_by, Subscription.next_renewal_date)
    primary = column.asc() if f.sort_order == SortOrder.ASC else column.desc()
    return stmt.order_by(primary, Subscription.id.asc())


def list_subscriptions(db: Session, f: SubscriptionFilters, page: int, page_size: int) -> tuple[list[SubscriptionOut], int]:
    base = _apply_filters(select(Subscription), f)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(_ordered(base, f).offset((page - 1) * page_size).limit(page_size)).all()
    today = today_local()
    return [to_subscription_out(s, today) for s in rows], total


def list_all_subscriptions(db: Session, f: SubscriptionFilters) -> list[SubscriptionOut]:
    rows = db.scalars(_ordered(_apply_filters(select(Subscription), f), f)).all()
    today = today_local()
    return [to_subscription_out(s, today) for s in rows]


def list_providers(db: Session) -> list[str]:
    return list(db.scalars(select(Subscription.service_provider).distinct().order_by(Subscription.service_provider)))


def get_subscription_detail(db: Session, subscription_pk: int) -> SubscriptionDetailOut:
    sub = db.scalars(
        select(Subscription).where(Subscription.id == subscription_pk).options(selectinload(Subscription.renewals))
    ).first()
    if sub is None:
        get_subscription_or_404(db, subscription_pk)
    return to_subscription_detail(sub)  # type: ignore[arg-type]


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #
def create_subscription(db: Session, payload: SubscriptionCreate) -> SubscriptionDetailOut:
    sub = Subscription(**payload.model_dump())
    db.add(sub)
    db.commit()
    return get_subscription_detail(db, sub.id)


def update_subscription(db: Session, subscription_pk: int, payload: SubscriptionUpdate) -> SubscriptionDetailOut:
    sub = get_subscription_or_404(db, subscription_pk, for_update=True)
    changes = payload.model_dump(exclude_unset=True)

    # Cross-field rules are checked on the merged record (a PATCH may change one side only).
    total = changes.get("total_licenses", sub.total_licenses)
    used = changes.get("used_licenses", sub.used_licenses)
    if used > total:
        field = "used_licenses" if "used_licenses" in changes else "total_licenses"
        raise BusinessRuleError(
            f"Used licenses ({used}) cannot exceed purchased licenses ({total}).",
            field_error(field, "Used licenses cannot exceed purchased licenses."),
        )
    start = changes.get("subscription_start_date", sub.subscription_start_date)
    renewal = changes.get("next_renewal_date", sub.next_renewal_date)
    if renewal < start:
        raise BusinessRuleError(
            "Next renewal date cannot be earlier than the subscription start date.",
            field_error("next_renewal_date", "Must be on or after the start date."),
        )

    for key, value in changes.items():
        setattr(sub, key, value)
    db.commit()
    db.expire(sub)
    return get_subscription_detail(db, sub.id)


def renew_subscription(db: Session, subscription_pk: int) -> SubscriptionDetailOut:
    sub = get_subscription_or_404(db, subscription_pk, for_update=True)
    if sub.subscription_status != SubscriptionStatus.ACTIVE.value:
        raise ConflictError(
            f"Only Active subscriptions can be renewed. '{sub.subscription_name}' is {sub.subscription_status}.",
            field_error("subscription_status", f"Subscription is {sub.subscription_status}."),
        )
    previous = sub.next_renewal_date
    new_date = add_billing_cycle(previous, sub.billing_cycle)
    db.add(
        SubscriptionRenewal(
            subscription_id=sub.id,
            previous_renewal_date=previous,
            new_renewal_date=new_date,
            billing_cycle=sub.billing_cycle,
            amount=sub.subscription_cost,
            renewed_at=now_local(),
        )
    )
    sub.next_renewal_date = new_date
    db.commit()
    db.expire(sub)
    return get_subscription_detail(db, sub.id)
