from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.enums import BillingCycle, SubscriptionCategory, SubscriptionStatus, sql_in
from app.models.mixins import TimestampMixin


class Subscription(TimestampMixin, Base):
    __tablename__ = "subscriptions"
    __table_args__ = (
        CheckConstraint(f"subscription_category IN ({sql_in(SubscriptionCategory)})", name="ck_subscriptions_category"),
        CheckConstraint(f"billing_cycle IN ({sql_in(BillingCycle)})", name="ck_subscriptions_billing_cycle"),
        CheckConstraint(f"subscription_status IN ({sql_in(SubscriptionStatus)})", name="ck_subscriptions_status"),
        CheckConstraint("subscription_cost > 0", name="ck_subscriptions_cost_positive"),
        CheckConstraint("total_licenses > 0", name="ck_subscriptions_licenses_positive"),
        CheckConstraint("used_licenses >= 0 AND used_licenses <= total_licenses", name="ck_subscriptions_used_range"),
        CheckConstraint("next_renewal_date >= subscription_start_date", name="ck_subscriptions_renewal_after_start"),
        Index("ix_subscriptions_status", "subscription_status"),
        Index("ix_subscriptions_billing_cycle", "billing_cycle"),
        Index("ix_subscriptions_category", "subscription_category"),
        Index("ix_subscriptions_provider", "service_provider"),
        Index("ix_subscriptions_status_renewal", "subscription_status", "next_renewal_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subscription_name: Mapped[str] = mapped_column(String(150), nullable=False)
    service_provider: Mapped[str] = mapped_column(String(120), nullable=False)
    subscription_category: Mapped[str] = mapped_column(String(40), nullable=False)
    subscription_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    billing_cycle: Mapped[str] = mapped_column(String(15), nullable=False)
    subscription_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    next_renewal_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_licenses: Mapped[int] = mapped_column(Integer, nullable=False)
    used_licenses: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    subscription_status: Mapped[str] = mapped_column(
        String(10), nullable=False, default=SubscriptionStatus.ACTIVE.value
    )
    auto_renewal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    renewals: Mapped[list["SubscriptionRenewal"]] = relationship(
        back_populates="subscription",
        cascade="all, delete-orphan",
        order_by="desc(SubscriptionRenewal.renewed_at)",
    )


class SubscriptionRenewal(Base):
    """One row per renewal action (bonus: renewal history)."""

    __tablename__ = "subscription_renewals"
    __table_args__ = (
        CheckConstraint("new_renewal_date > previous_renewal_date", name="ck_renewals_dates"),
        CheckConstraint("amount > 0", name="ck_renewals_amount"),
        Index("ix_subscription_renewals_subscription", "subscription_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subscription_id: Mapped[int] = mapped_column(ForeignKey("subscriptions.id", ondelete="CASCADE"), nullable=False)
    previous_renewal_date: Mapped[date] = mapped_column(Date, nullable=False)
    new_renewal_date: Mapped[date] = mapped_column(Date, nullable=False)
    billing_cycle: Mapped[str] = mapped_column(String(15), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    renewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    subscription: Mapped[Subscription] = relationship(back_populates="renewals")
