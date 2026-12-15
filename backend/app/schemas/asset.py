from typing import ClassVar
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.enums import AssetCategory, AssetStatus
from app.schemas.common import Money, Name30, Name80, Name100, Name120, Name150, PatchModel, PositiveMoney, StrictModel
from app.schemas.employee import EmployeeBrief

# Statuses a user may set directly. 'Assigned' is only reachable via POST /assets/{id}/assign
# so that status and assignee can never drift apart.
SettableAssetStatus = Literal["Available", "Under Maintenance", "Retired"]

WarrantyStatus = Literal["active", "expiring_soon", "expired"]


class AssetCreate(StrictModel):
    asset_code: Name30 = Field(description="Business identifier shown as 'Asset ID', e.g. AST-0042")
    asset_name: Name150
    asset_category: AssetCategory
    brand: Name80
    model: Name120
    serial_number: Name100
    purchase_date: date
    purchase_price: PositiveMoney
    warranty_expiry_date: date
    asset_status: SettableAssetStatus = "Available"
    assigned_employee_id: int | None = Field(default=None, description="Optionally assign at creation (employee PK)")
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _cross_field(self) -> "AssetCreate":
        if self.warranty_expiry_date < self.purchase_date:
            raise ValueError("Warranty expiry date cannot be earlier than the purchase date")
        if self.assigned_employee_id is not None and self.asset_status != "Available":
            raise ValueError("Only an Available asset can be assigned to an employee")
        return self


class AssetUpdate(PatchModel):
    NULLABLE_FIELDS: ClassVar[frozenset[str]] = frozenset({"notes"})

    asset_code: Name30 | None = None
    asset_name: Name150 | None = None
    asset_category: AssetCategory | None = None
    brand: Name80 | None = None
    model: Name120 | None = None
    serial_number: Name100 | None = None
    purchase_date: date | None = None
    purchase_price: PositiveMoney | None = None
    warranty_expiry_date: date | None = None
    asset_status: SettableAssetStatus | None = None
    notes: str | None = Field(default=None, max_length=2000)


class AssetAssignRequest(StrictModel):
    employee_id: int = Field(gt=0, description="Primary key (employees.id) of an ACTIVE employee")
    notes: str | None = Field(default=None, max_length=500)


class AssetUnassignRequest(StrictModel):
    notes: str | None = Field(default=None, max_length=500)


class AssignmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee: EmployeeBrief
    assigned_at: datetime
    unassigned_at: datetime | None
    notes: str | None


class AssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    asset_code: str
    asset_name: str
    asset_category: AssetCategory
    brand: str
    model: str
    serial_number: str
    purchase_date: date
    purchase_price: Money
    warranty_expiry_date: date
    asset_status: AssetStatus
    assigned_employee_id: int | None
    assigned_employee: EmployeeBrief | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    # computed (IST)
    days_to_warranty_expiry: int
    warranty_status: WarrantyStatus


class AssetDetailOut(AssetOut):
    assignment_history: list[AssignmentOut]
