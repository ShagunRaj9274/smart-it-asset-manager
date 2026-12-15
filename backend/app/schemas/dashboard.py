from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import Money, StrictModel


class AssetMetrics(BaseModel):
    total: int
    assigned: int
    available: int
    under_maintenance: int
    retired: int
    total_purchase_value: Money
    warranty_expiring_soon: int


class SubscriptionMetrics(BaseModel):
    total: int
    active: int
    monthly_expense: Money
    annual_expense: Money
    renewing_soon: int
    overdue_renewals: int


class LicenseMetrics(BaseModel):
    total_purchased: int
    total_used: int
    total_unused: int
    unused_monthly_cost: Money
    overall_utilization: float
    low_utilization_subscriptions: int


class BudgetMetrics(BaseModel):
    monthly_budget: Money | None
    monthly_expense: Money
    remaining: Money | None
    utilization_pct: float | None
    over_budget: bool


class DashboardSummary(BaseModel):
    as_of: date = Field(description="Today's date in IST used for all calculations")
    timezone: str
    alert_window_days: int
    assets: AssetMetrics
    subscriptions: SubscriptionMetrics
    licenses: LicenseMetrics
    budget: BudgetMetrics


class ExpenseGroup(BaseModel):
    name: str
    subscription_count: int
    monthly_equivalent: Money
    annual_equivalent: Money
    share_pct: float


class ExpenseItem(BaseModel):
    id: int
    subscription_name: str
    service_provider: str
    subscription_category: str
    billing_cycle: str
    subscription_cost: Money
    monthly_equivalent: Money
    annual_equivalent: Money


class ExpenseTotals(BaseModel):
    active_subscriptions: int
    monthly_equivalent: Money
    annual_equivalent: Money


class ExpenseBreakdown(BaseModel):
    totals: ExpenseTotals
    by_category: list[ExpenseGroup]
    by_provider: list[ExpenseGroup]
    by_billing_cycle: list[ExpenseGroup]
    items: list[ExpenseItem]


class UpcomingRenewal(BaseModel):
    id: int
    subscription_name: str
    service_provider: str
    subscription_category: str
    billing_cycle: str
    subscription_cost: Money
    next_renewal_date: date
    days_until_renewal: int
    auto_renewal: bool


class WarrantyExpiring(BaseModel):
    id: int
    asset_code: str
    asset_name: str
    asset_category: str
    asset_status: str
    assigned_employee_name: str | None
    warranty_expiry_date: date
    days_remaining: int


class DistributionSlice(BaseModel):
    name: str
    count: int
    value: Money


class AssetDistribution(BaseModel):
    by_category: list[DistributionSlice]
    by_status: list[DistributionSlice]


class LicenseUtilizationRow(BaseModel):
    id: int
    subscription_name: str
    total_licenses: int
    used_licenses: int
    unused_licenses: int
    utilization_pct: float
    low_utilization: bool
    estimated_unused_cost: Money


class Recommendation(BaseModel):
    type: str
    severity: Literal["high", "medium", "low"]
    title: str
    description: str
    entity_type: Literal["subscription", "asset", "employee"]
    entity_id: int
    estimated_monthly_saving: Money | None = None


class BudgetOut(BaseModel):
    monthly_budget: Money | None


class BudgetUpdate(StrictModel):
    monthly_budget: Decimal | None = Field(
        default=None, gt=0, max_digits=12, decimal_places=2, description="INR per month; null clears the budget"
    )
