"""Dashboard aggregations. Every number is computed from live database rows."""

from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.enums import AssetCategory, AssetStatus, SubscriptionStatus
from app.core.timeutils import today_local
from app.models import Asset, Employee, Subscription
from app.schemas.dashboard import (
    AssetDistribution,
    AssetMetrics,
    BudgetMetrics,
    DashboardSummary,
    DistributionSlice,
    ExpenseBreakdown,
    ExpenseGroup,
    ExpenseItem,
    ExpenseTotals,
    LicenseMetrics,
    LicenseUtilizationRow,
    SubscriptionMetrics,
    UpcomingRenewal,
    WarrantyExpiring,
)
from app.services import finance
from app.services.settings_service import get_monthly_budget


def _active_subscriptions(db: Session) -> list[Subscription]:
    return list(
        db.scalars(
            select(Subscription).where(Subscription.subscription_status == SubscriptionStatus.ACTIVE.value)
        ).all()
    )


# --------------------------------------------------------------------------- #
# Summary cards
# --------------------------------------------------------------------------- #
def summary(db: Session) -> DashboardSummary:
    settings = get_settings()
    today = today_local()
    window_end = today + timedelta(days=settings.alert_window_days)

    # ---- assets (aggregated in SQL) ----
    status_counts = dict(db.execute(select(Asset.asset_status, func.count(Asset.id)).group_by(Asset.asset_status)).all())
    purchase_value = db.scalar(select(func.coalesce(func.sum(Asset.purchase_price), 0))) or Decimal(0)
    warranty_soon = db.scalar(
        select(func.count(Asset.id)).where(
            Asset.asset_status != AssetStatus.RETIRED.value,
            Asset.warranty_expiry_date >= today,
            Asset.warranty_expiry_date <= window_end,
        )
    ) or 0

    assets = AssetMetrics(
        total=sum(status_counts.values()),
        assigned=status_counts.get(AssetStatus.ASSIGNED.value, 0),
        available=status_counts.get(AssetStatus.AVAILABLE.value, 0),
        under_maintenance=status_counts.get(AssetStatus.UNDER_MAINTENANCE.value, 0),
        retired=status_counts.get(AssetStatus.RETIRED.value, 0),
        total_purchase_value=finance.money(purchase_value),
        warranty_expiring_soon=warranty_soon,
    )

    # ---- subscriptions (formulas live in one place: services/finance.py) ----
    total_subs = db.scalar(select(func.count(Subscription.id))) or 0
    active = _active_subscriptions(db)
    monthly = finance.total(finance.monthly_equivalent(s.subscription_cost, s.billing_cycle) for s in active)
    annual = finance.total(finance.annual_equivalent(s.subscription_cost, s.billing_cycle) for s in active)

    subscriptions = SubscriptionMetrics(
        total=total_subs,
        active=len(active),
        monthly_expense=finance.money(monthly),
        annual_expense=finance.money(annual),
        renewing_soon=sum(1 for s in active if today <= s.next_renewal_date <= window_end),
        overdue_renewals=sum(1 for s in active if s.next_renewal_date < today),
    )

    # ---- licenses (active subscriptions only, consistent with expenses) ----
    purchased = sum(s.total_licenses for s in active)
    used = sum(s.used_licenses for s in active)
    unused_cost = finance.total(
        finance.unused_license_monthly_cost(s.subscription_cost, s.billing_cycle, s.total_licenses, s.used_licenses)
        for s in active
    )
    licenses = LicenseMetrics(
        total_purchased=purchased,
        total_used=used,
        total_unused=sum(finance.unused_licenses(s.total_licenses, s.used_licenses) for s in active),
        unused_monthly_cost=finance.money(unused_cost),
        overall_utilization=finance.percentage(Decimal(used), Decimal(purchased)),
        low_utilization_subscriptions=sum(1 for s in active if finance.is_low_utilization(s.total_licenses, s.used_licenses)),
    )

    # ---- budget (bonus) ----
    budget_amount = get_monthly_budget(db)
    monthly_rounded = finance.money(monthly)
    budget = BudgetMetrics(
        monthly_budget=finance.money(budget_amount) if budget_amount is not None else None,
        monthly_expense=monthly_rounded,
        remaining=finance.money(budget_amount - monthly_rounded) if budget_amount is not None else None,
        utilization_pct=finance.percentage(monthly_rounded, budget_amount) if budget_amount else None,
        over_budget=bool(budget_amount is not None and monthly_rounded > budget_amount),
    )

    return DashboardSummary(
        as_of=today,
        timezone=settings.app_timezone,
        alert_window_days=settings.alert_window_days,
        assets=assets,
        subscriptions=subscriptions,
        licenses=licenses,
        budget=budget,
    )


# --------------------------------------------------------------------------- #
# Expense breakdown
# --------------------------------------------------------------------------- #
def _group(active: list[Subscription], key: str, grand_monthly: Decimal) -> list[ExpenseGroup]:
    monthly: dict[str, Decimal] = defaultdict(Decimal)
    annual: dict[str, Decimal] = defaultdict(Decimal)
    counts: dict[str, int] = defaultdict(int)
    for s in active:
        name = getattr(s, key)
        monthly[name] += finance.monthly_equivalent(s.subscription_cost, s.billing_cycle)
        annual[name] += finance.annual_equivalent(s.subscription_cost, s.billing_cycle)
        counts[name] += 1
    groups = [
        ExpenseGroup(
            name=name,
            subscription_count=counts[name],
            monthly_equivalent=finance.money(monthly[name]),
            annual_equivalent=finance.money(annual[name]),
            share_pct=finance.percentage(monthly[name], grand_monthly),
        )
        for name in monthly
    ]
    return sorted(groups, key=lambda g: g.monthly_equivalent, reverse=True)


def expenses(db: Session) -> ExpenseBreakdown:
    active = _active_subscriptions(db)
    grand_monthly = finance.total(finance.monthly_equivalent(s.subscription_cost, s.billing_cycle) for s in active)
    grand_annual = finance.total(finance.annual_equivalent(s.subscription_cost, s.billing_cycle) for s in active)

    items = sorted(
        (
            ExpenseItem(
                id=s.id,
                subscription_name=s.subscription_name,
                service_provider=s.service_provider,
                subscription_category=s.subscription_category,
                billing_cycle=s.billing_cycle,
                subscription_cost=s.subscription_cost,
                monthly_equivalent=finance.money(finance.monthly_equivalent(s.subscription_cost, s.billing_cycle)),
                annual_equivalent=finance.money(finance.annual_equivalent(s.subscription_cost, s.billing_cycle)),
            )
            for s in active
        ),
        key=lambda i: i.monthly_equivalent,
        reverse=True,
    )
    return ExpenseBreakdown(
        totals=ExpenseTotals(
            active_subscriptions=len(active),
            monthly_equivalent=finance.money(grand_monthly),
            annual_equivalent=finance.money(grand_annual),
        ),
        by_category=_group(active, "subscription_category", grand_monthly),
        by_provider=_group(active, "service_provider", grand_monthly),
        by_billing_cycle=_group(active, "billing_cycle", grand_monthly),
        items=items,
    )


# --------------------------------------------------------------------------- #
# Lists
# --------------------------------------------------------------------------- #
def upcoming_renewals(db: Session, days: int) -> list[UpcomingRenewal]:
    today = today_local()
    rows = db.scalars(
        select(Subscription)
        .where(
            Subscription.subscription_status == SubscriptionStatus.ACTIVE.value,
            Subscription.next_renewal_date >= today,
            Subscription.next_renewal_date <= today + timedelta(days=days),
        )
        .order_by(Subscription.next_renewal_date, Subscription.id)
    ).all()
    return [
        UpcomingRenewal(
            id=s.id,
            subscription_name=s.subscription_name,
            service_provider=s.service_provider,
            subscription_category=s.subscription_category,
            billing_cycle=s.billing_cycle,
            subscription_cost=s.subscription_cost,
            next_renewal_date=s.next_renewal_date,
            days_until_renewal=(s.next_renewal_date - today).days,
            auto_renewal=s.auto_renewal,
        )
        for s in rows
    ]


def warranty_expiring(db: Session, days: int) -> list[WarrantyExpiring]:
    today = today_local()
    rows = db.execute(
        select(Asset, Employee.employee_name)
        .outerjoin(Employee, Employee.id == Asset.assigned_employee_id)
        .where(
            Asset.asset_status != AssetStatus.RETIRED.value,
            Asset.warranty_expiry_date >= today,
            Asset.warranty_expiry_date <= today + timedelta(days=days),
        )
        .order_by(Asset.warranty_expiry_date, Asset.id)
    ).unique().all()
    return [
        WarrantyExpiring(
            id=a.id,
            asset_code=a.asset_code,
            asset_name=a.asset_name,
            asset_category=a.asset_category,
            asset_status=a.asset_status,
            assigned_employee_name=emp_name,
            warranty_expiry_date=a.warranty_expiry_date,
            days_remaining=(a.warranty_expiry_date - today).days,
        )
        for a, emp_name in rows
    ]


def asset_distribution(db: Session) -> AssetDistribution:
    def slices(column, ordering: list[str]) -> list[DistributionSlice]:
        rows = db.execute(
            select(column, func.count(Asset.id), func.coalesce(func.sum(Asset.purchase_price), 0)).group_by(column)
        ).all()
        found = {name: (count, value) for name, count, value in rows}
        return [
            DistributionSlice(name=name, count=found[name][0], value=finance.money(found[name][1]))
            for name in ordering
            if name in found
        ]

    return AssetDistribution(
        by_category=slices(Asset.asset_category, [c.value for c in AssetCategory]),
        by_status=slices(Asset.asset_status, [s.value for s in AssetStatus]),
    )


def license_utilization(db: Session) -> list[LicenseUtilizationRow]:
    rows = [
        LicenseUtilizationRow(
            id=s.id,
            subscription_name=s.subscription_name,
            total_licenses=s.total_licenses,
            used_licenses=s.used_licenses,
            unused_licenses=finance.unused_licenses(s.total_licenses, s.used_licenses),
            utilization_pct=float(finance.money(finance.license_utilization(s.total_licenses, s.used_licenses))),
            low_utilization=finance.is_low_utilization(s.total_licenses, s.used_licenses),
            estimated_unused_cost=finance.money(
                finance.unused_license_monthly_cost(s.subscription_cost, s.billing_cycle, s.total_licenses, s.used_licenses)
            ),
        )
        for s in _active_subscriptions(db)
    ]
    return sorted(rows, key=lambda r: r.utilization_pct)
