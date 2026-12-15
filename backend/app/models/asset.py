from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.enums import AssetCategory, AssetStatus, sql_in
from app.models.employee import Employee
from app.models.mixins import TimestampMixin


class Asset(TimestampMixin, Base):
    __tablename__ = "assets"
    __table_args__ = (
        UniqueConstraint("asset_code", name="uq_assets_asset_code"),
        UniqueConstraint("serial_number", name="uq_assets_serial_number"),
        CheckConstraint(f"asset_category IN ({sql_in(AssetCategory)})", name="ck_assets_category"),
        CheckConstraint(f"asset_status IN ({sql_in(AssetStatus)})", name="ck_assets_status"),
        CheckConstraint("purchase_price > 0", name="ck_assets_price_positive"),
        CheckConstraint("warranty_expiry_date >= purchase_date", name="ck_assets_warranty_after_purchase"),
        CheckConstraint(
            "(asset_status = 'Assigned') = (assigned_employee_id IS NOT NULL)",
            name="ck_assets_assignment_consistent",
        ),
        Index("ix_assets_category", "asset_category"),
        Index("ix_assets_status", "asset_status"),
        Index("ix_assets_assigned_employee", "assigned_employee_id"),
        Index("ix_assets_warranty_expiry", "warranty_expiry_date"),
        Index("ix_assets_purchase_date", "purchase_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asset_code: Mapped[str] = mapped_column(String(30), nullable=False)
    asset_name: Mapped[str] = mapped_column(String(150), nullable=False)
    asset_category: Mapped[str] = mapped_column(String(30), nullable=False)
    brand: Mapped[str] = mapped_column(String(80), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    serial_number: Mapped[str] = mapped_column(String(100), nullable=False)
    purchase_date: Mapped[date] = mapped_column(Date, nullable=False)
    purchase_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    warranty_expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    asset_status: Mapped[str] = mapped_column(String(20), nullable=False, default=AssetStatus.AVAILABLE.value)
    assigned_employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id", onupdate="CASCADE", ondelete="RESTRICT"), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    assigned_employee: Mapped[Employee | None] = relationship(back_populates="assets", lazy="joined")
    assignments: Mapped[list["AssetAssignment"]] = relationship(
        back_populates="asset", cascade="all, delete-orphan", order_by="desc(AssetAssignment.assigned_at)"
    )


class AssetAssignment(Base):
    """Audit trail of who held an asset and when (bonus: assignment history)."""

    __tablename__ = "asset_assignments"
    __table_args__ = (
        CheckConstraint("unassigned_at IS NULL OR unassigned_at >= assigned_at", name="ck_assignment_dates"),
        Index(
            "uq_asset_assignments_open",
            "asset_id",
            unique=True,
            postgresql_where=text("unassigned_at IS NULL"),
            sqlite_where=text("unassigned_at IS NULL"),
        ),
        Index("ix_asset_assignments_employee", "employee_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="RESTRICT"), nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    unassigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    asset: Mapped[Asset] = relationship(back_populates="assignments")
    employee: Mapped[Employee] = relationship(lazy="joined")
