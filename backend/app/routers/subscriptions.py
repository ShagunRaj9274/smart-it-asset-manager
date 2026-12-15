from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.enums import BillingCycle, SortOrder, SubscriptionCategory, SubscriptionStatus
from app.core.responses import ApiResponse, PaginatedResponse, ok, paginated
from app.routers.deps import Pagination, csv_response, pagination
from app.schemas.subscription import SubscriptionCreate, SubscriptionDetailOut, SubscriptionOut, SubscriptionUpdate
from app.services import subscription_service
from app.services.subscription_service import SubscriptionFilters

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])

SubscriptionSort = Literal[
    "subscription_name", "subscription_cost", "next_renewal_date", "monthly_equivalent_cost",
    "license_utilization", "created_at",
]


def subscription_filters(
    status_: SubscriptionStatus | None = Query(None, alias="status"),
    billing_cycle: BillingCycle | None = Query(None),
    category: SubscriptionCategory | None = Query(None),
    provider: str | None = Query(None, max_length=120),
    search: str | None = Query(None, max_length=100, description="Subscription name or provider"),
    auto_renewal: bool | None = Query(None),
    renewing_within_days: int | None = Query(None, ge=0, le=3650, description="Active subs renewing within N days"),
    low_utilization: bool | None = Query(None, description="true = utilization below 50%"),
    sort_by: SubscriptionSort = "next_renewal_date",
    sort_order: SortOrder = SortOrder.ASC,
) -> SubscriptionFilters:
    return SubscriptionFilters(
        status=status_,
        billing_cycle=billing_cycle,
        category=category,
        provider=provider,
        search=search,
        auto_renewal=auto_renewal,
        renewing_within_days=renewing_within_days,
        low_utilization=low_utilization,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ApiResponse[SubscriptionDetailOut])
def create_subscription(payload: SubscriptionCreate, db: Session = Depends(get_db)):
    sub = subscription_service.create_subscription(db, payload)
    return ok(sub, f"Subscription '{sub.subscription_name}' created.")


@router.get("", response_model=PaginatedResponse[SubscriptionOut])
def list_subscriptions(
    filters: SubscriptionFilters = Depends(subscription_filters),
    pg: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
):
    """Example: `GET /subscriptions?status=Active&billing_cycle=Monthly`"""
    items, total = subscription_service.list_subscriptions(db, filters, pg.page, pg.page_size)
    return paginated(items, total, pg.page, pg.page_size)


@router.get("/providers", response_model=ApiResponse[list[str]])
def list_providers(db: Session = Depends(get_db)):
    return ok(subscription_service.list_providers(db))


@router.get("/export", responses={200: {"content": {"text/csv": {}}}})
def export_subscriptions(filters: SubscriptionFilters = Depends(subscription_filters), db: Session = Depends(get_db)):
    """CSV export honouring the same filters as the list endpoint (bonus)."""
    subs = subscription_service.list_all_subscriptions(db, filters)
    headers = [
        "Subscription", "Provider", "Category", "Cost (INR)", "Billing Cycle", "Start Date", "Next Renewal",
        "Status", "Auto-Renewal", "Licenses", "Used", "Unused", "Utilization %",
        "Monthly Equivalent (INR)", "Annual Equivalent (INR)", "Est. Unused Cost / Month (INR)",
    ]
    rows = (
        [
            s.subscription_name, s.service_provider, s.subscription_category.value, f"{s.subscription_cost:.2f}",
            s.billing_cycle.value, s.subscription_start_date.isoformat(), s.next_renewal_date.isoformat(),
            s.subscription_status.value, "Yes" if s.auto_renewal else "No", s.total_licenses, s.used_licenses,
            s.unused_licenses, f"{s.license_utilization:.2f}", f"{s.monthly_equivalent_cost:.2f}",
            f"{s.annual_equivalent_cost:.2f}", f"{s.estimated_unused_license_cost:.2f}",
        ]
        for s in subs
    )
    return csv_response("subscriptions", headers, rows)


@router.get("/{id}", response_model=ApiResponse[SubscriptionDetailOut])
def get_subscription(id: int, db: Session = Depends(get_db)):
    return ok(subscription_service.get_subscription_detail(db, id))


@router.patch("/{id}", response_model=ApiResponse[SubscriptionDetailOut])
def update_subscription(id: int, payload: SubscriptionUpdate, db: Session = Depends(get_db)):
    """Update details, status, cost, license usage, renewal date or auto-renewal."""
    sub = subscription_service.update_subscription(db, id, payload)
    return ok(sub, f"Subscription '{sub.subscription_name}' updated.")


@router.post("/{id}/renew", response_model=ApiResponse[SubscriptionDetailOut])
def renew_subscription(id: int, db: Session = Depends(get_db)):
    """Advance `next_renewal_date` by one billing cycle (calendar months). Active subscriptions only."""
    sub = subscription_service.renew_subscription(db, id)
    return ok(sub, f"'{sub.subscription_name}' renewed. Next renewal: {sub.next_renewal_date:%d %b %Y}.")
