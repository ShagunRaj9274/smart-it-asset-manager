from typing import ClassVar
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.enums import BillingCycle, SubscriptionCategory, SubscriptionStatus
from app.schemas.common import Money, Name120, Name150, PatchModel, PositiveMoney, StrictModel


class SubscriptionCreate(StrictModel):
    subscription_name: Name150
    service_provider: Name120
    subscription_category: SubscriptionCategory
    subscription_cost: PositiveMoney
    billing_cycle: BillingCycle
    subscription_start_date: date
    next_renewal_date: date
    total_licenses: int = Field(gt=0, le=1_000_000)
    used_licenses: int = Field(default=0, ge=0, le=1_000_000)
    subscription_status: SubscriptionStatus = SubscriptionStatus.ACTIVE
    auto_renewal: bool = False
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _cross_field(self) -> "SubscriptionCreate":
        if self.used_licenses > self.total_licenses:
            raise ValueError("Used licenses cannot exceed purchased licenses")
        if self.next_renewal_date < self.subscription_start_date:
            raise ValueError("Next renewal date cannot be earlier than the subscription start date")
        return self


class SubscriptionUpdate(PatchModel):
    NULLABLE_FIELDS: ClassVar[frozenset[str]] = frozenset({"notes"})

    subscription_name: Name150 | None = None
    service_provider: Name120 | None = None
    subscription_category: SubscriptionCategory | None = None
    subscription_cost: PositiveMoney | None = None
    billing_cycle: BillingCycle | None = None
    subscription_start_date: date | None = None
    next_renewal_date: date | None = None
    total_licenses: int | None = Field(default=None, gt=0, le=1_000_000)
    used_licenses: int | None = Field(default=None, ge=0, le=1_000_000)
    subscription_status: SubscriptionStatus | None = None
    auto_renewal: bool | None = None
    notes: str | None = Field(default=None, max_length=2000)


class RenewalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    previous_renewal_date: date
    new_renewal_date: date
    billing_cycle: BillingCycle
    amount: Money
    renewed_at: datetime


class SubscriptionOut(BaseModel):
    id: int
    subscription_name: str
    service_provider: str
    subscription_category: SubscriptionCategory
    subscription_cost: Money
    billing_cycle: BillingCycle
    subscription_start_date: date
    next_renewal_date: date
    total_licenses: int
    used_licenses: int
    subscription_status: SubscriptionStatus
    auto_renewal: bool
    notes: str | None
    created_at: datetime
    updated_at: datetime
    # ---- computed business metrics ----
    monthly_equivalent_cost: Money
    annual_equivalent_cost: Money
    unused_licenses: int
    license_utilization: float = Field(description="Percentage, 0-100, 2 dp")
    low_utilization: bool = Field(description="True when utilization is below 50%")
    estimated_unused_license_cost: Money = Field(description="Monthly INR allocated to unused seats")
    included_in_expenses: bool = Field(description="False for Cancelled / Expired subscriptions")
    days_until_renewal: int
    renewal_due_soon: bool
    renewal_overdue: bool
    projected_next_renewal_date: date = Field(description="What the date would become if renewed now")


class SubscriptionDetailOut(SubscriptionOut):
    renewal_history: list[RenewalOut]
