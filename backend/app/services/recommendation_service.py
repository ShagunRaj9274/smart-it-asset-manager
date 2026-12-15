"""Rule-based cost-optimisation & hygiene recommendations (bonus feature).

Each rule is a small, explainable check over live data. Savings figures use the
same "estimated unused license cost" allocation as the dashboard and are
labelled as estimates.
"""

from collections import defaultdict
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import AssetStatus, EmploymentStatus, SubscriptionStatus
from app.core.timeutils import today_local
from app.models import Asset, Employee, Subscription
from app.schemas.dashboard import Recommendation
from app.services import finance

_SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _inr(value) -> str:
    """Indian digit grouping, e.g. 120000 -> ₹1,20,000."""
    amount = int(finance.money(value).to_integral_value())
    s = str(abs(amount))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ",".join(groups) + "," + tail
    return f"{'-' if amount < 0 else ''}₹{s}"


def recommendations(db: Session) -> list[Recommendation]:
    today = today_local()
    recs: list[Recommendation] = []

    active = db.scalars(
        select(Subscription).where(Subscription.subscription_status == SubscriptionStatus.ACTIVE.value)
    ).all()

    for s in active:
        unused = finance.unused_licenses(s.total_licenses, s.used_licenses)
        days = (s.next_renewal_date - today).days

        # 1. Right-size under-used subscriptions
        if finance.is_low_utilization(s.total_licenses, s.used_licenses) and unused > 0:
            saving = finance.unused_license_monthly_cost(s.subscription_cost, s.billing_cycle, s.total_licenses, s.used_licenses)
            util = finance.money(finance.license_utilization(s.total_licenses, s.used_licenses))
            recs.append(
                Recommendation(
                    type="reduce_licenses",
                    severity="high" if util < 35 else "medium",
                    title=f"Right-size {s.subscription_name}",
                    description=(
                        f"Only {s.used_licenses} of {s.total_licenses} licenses are in use ({float(util):g}%). "
                        f"Reducing by {unused} seat(s) before the next renewal could free about "
                        f"{_inr(saving)}/month (estimate)."
                    ),
                    entity_type="subscription",
                    entity_id=s.id,
                    estimated_monthly_saving=finance.money(saving),
                )
            )

        # 2. Manual renewals that are about to lapse
        if not s.auto_renewal and 0 <= days <= 7:
            recs.append(
                Recommendation(
                    type="manual_renewal_due",
                    severity="high",
                    title=f"{s.subscription_name} renews in {days} day(s) - auto-renew is OFF",
                    description="Renew it manually or confirm it should lapse, to avoid a service interruption.",
                    entity_type="subscription",
                    entity_id=s.id,
                )
            )

        # 3. Active but the renewal date has already passed
        if days < 0:
            recs.append(
                Recommendation(
                    type="renewal_overdue",
                    severity="medium",
                    title=f"{s.subscription_name} renewal date has passed",
                    description=(
                        f"The renewal date was {abs(days)} day(s) ago. Record the renewal or mark it Expired/Cancelled "
                        "so expense figures stay accurate."
                    ),
                    entity_type="subscription",
                    entity_id=s.id,
                )
            )

    # 4. Possible tool overlap: several active subscriptions in one category
    by_category: dict[str, list[Subscription]] = defaultdict(list)
    for s in active:
        if s.subscription_category not in ("Other", "Cloud Infrastructure"):
            by_category[s.subscription_category].append(s)
    for category, subs in by_category.items():
        if len(subs) >= 2:
            names = ", ".join(x.subscription_name for x in subs)
            recs.append(
                Recommendation(
                    type="possible_overlap",
                    severity="low",
                    title=f"{len(subs)} active tools in {category}",
                    description=f"Review whether these overlap: {names}.",
                    entity_type="subscription",
                    entity_id=subs[0].id,
                )
            )

    # 5. Assets still held by inactive employees
    stale = db.execute(
        select(Asset, Employee)
        .join(Employee, Employee.id == Asset.assigned_employee_id)
        .where(
            Asset.asset_status == AssetStatus.ASSIGNED.value,
            Employee.employment_status == EmploymentStatus.INACTIVE.value,
        )
    ).unique().all()
    for asset, employee in stale:
        recs.append(
            Recommendation(
                type="reclaim_asset",
                severity="high",
                title=f"Reclaim {asset.asset_code} from {employee.employee_name}",
                description=(
                    f"{asset.asset_name} is still assigned to an inactive employee. Recover the device and unassign it "
                    "so it can be reissued."
                ),
                entity_type="asset",
                entity_id=asset.id,
            )
        )

    # 6. Warranty about to expire on assets in use
    soon = db.scalars(
        select(Asset).where(
            Asset.asset_status.in_([AssetStatus.ASSIGNED.value, AssetStatus.AVAILABLE.value]),
            Asset.warranty_expiry_date >= today,
            Asset.warranty_expiry_date <= today + timedelta(days=30),
        )
    ).unique().all()
    for asset in soon:
        days = (asset.warranty_expiry_date - today).days
        recs.append(
            Recommendation(
                type="warranty_expiring",
                severity="medium" if days <= 14 else "low",
                title=f"Warranty for {asset.asset_code} ends in {days} day(s)",
                description=f"Decide on extended warranty or schedule a health check for {asset.asset_name}.",
                entity_type="asset",
                entity_id=asset.id,
            )
        )

    return sorted(recs, key=lambda r: (_SEVERITY_ORDER[r.severity], -(r.estimated_monthly_saving or 0)))
