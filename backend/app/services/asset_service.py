"""IT asset business logic: CRUD, assignment rules, filtering, history."""

from dataclasses import dataclass
from datetime import date

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.enums import AssetCategory, AssetStatus, EmploymentStatus, SortOrder
from app.core.errors import BusinessRuleError, ConflictError, field_error
from app.core.timeutils import now_local, today_local
from app.models import Asset, AssetAssignment, Employee
from app.schemas.asset import AssetCreate, AssetDetailOut, AssetOut, AssetUpdate, AssignmentOut
from app.schemas.employee import EmployeeBrief
from app.services.lookups import get_asset_or_404, get_employee_or_404

SORTABLE_FIELDS = {
    "purchase_price": Asset.purchase_price,
    "purchase_date": Asset.purchase_date,
    "warranty_expiry_date": Asset.warranty_expiry_date,
    "asset_name": Asset.asset_name,
    "asset_code": Asset.asset_code,
    "created_at": Asset.created_at,
}


@dataclass
class AssetFilters:
    category: AssetCategory | None = None
    status: AssetStatus | None = None
    assigned_employee_id: int | None = None
    unassigned_only: bool = False
    search: str | None = None
    warranty_expiring_within_days: int | None = None
    sort_by: str = "created_at"
    sort_order: SortOrder = SortOrder.DESC


# --------------------------------------------------------------------------- #
# Presentation helpers
# --------------------------------------------------------------------------- #
def warranty_info(expiry: date, today: date) -> tuple[int, str]:
    days = (expiry - today).days
    if days < 0:
        return days, "expired"
    if days <= get_settings().alert_window_days:
        return days, "expiring_soon"
    return days, "active"


def to_asset_out(asset: Asset, today: date | None = None) -> AssetOut:
    today = today or today_local()
    days, status = warranty_info(asset.warranty_expiry_date, today)
    return AssetOut(
        id=asset.id,
        asset_code=asset.asset_code,
        asset_name=asset.asset_name,
        asset_category=AssetCategory(asset.asset_category),
        brand=asset.brand,
        model=asset.model,
        serial_number=asset.serial_number,
        purchase_date=asset.purchase_date,
        purchase_price=asset.purchase_price,
        warranty_expiry_date=asset.warranty_expiry_date,
        asset_status=AssetStatus(asset.asset_status),
        assigned_employee_id=asset.assigned_employee_id,
        assigned_employee=EmployeeBrief.model_validate(asset.assigned_employee) if asset.assigned_employee else None,
        notes=asset.notes,
        created_at=asset.created_at,
        updated_at=asset.updated_at,
        days_to_warranty_expiry=days,
        warranty_status=status,  # type: ignore[arg-type]
    )


def to_asset_detail(asset: Asset) -> AssetDetailOut:
    base = to_asset_out(asset)
    history = [AssignmentOut.model_validate(a) for a in asset.assignments]
    return AssetDetailOut(**base.model_dump(), assignment_history=history)


# --------------------------------------------------------------------------- #
# Queries
# --------------------------------------------------------------------------- #
def _apply_filters(stmt: Select, f: AssetFilters) -> Select:
    if f.category:
        stmt = stmt.where(Asset.asset_category == f.category.value)
    if f.status:
        stmt = stmt.where(Asset.asset_status == f.status.value)
    if f.assigned_employee_id is not None:
        stmt = stmt.where(Asset.assigned_employee_id == f.assigned_employee_id)
    if f.unassigned_only:
        stmt = stmt.where(Asset.assigned_employee_id.is_(None))
    if f.search:
        term = f"%{f.search.strip().lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Asset.asset_name).like(term),
                func.lower(Asset.asset_code).like(term),
                func.lower(Asset.serial_number).like(term),
            )
        )
    if f.warranty_expiring_within_days is not None:
        today = today_local()
        stmt = stmt.where(
            Asset.warranty_expiry_date >= today,
            Asset.warranty_expiry_date <= date.fromordinal(today.toordinal() + f.warranty_expiring_within_days),
            Asset.asset_status != AssetStatus.RETIRED.value,
        )
    return stmt


def _ordered(stmt: Select, f: AssetFilters) -> Select:
    column = SORTABLE_FIELDS.get(f.sort_by, Asset.created_at)
    primary = column.asc() if f.sort_order == SortOrder.ASC else column.desc()
    return stmt.order_by(primary, Asset.id.asc())  # id = deterministic tiebreaker


def list_assets(db: Session, f: AssetFilters, page: int, page_size: int) -> tuple[list[AssetOut], int]:
    base = _apply_filters(select(Asset), f)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(_ordered(base, f).offset((page - 1) * page_size).limit(page_size)).unique().all()
    today = today_local()
    return [to_asset_out(a, today) for a in rows], total


def list_all_assets(db: Session, f: AssetFilters) -> list[AssetOut]:
    rows = db.scalars(_ordered(_apply_filters(select(Asset), f), f)).unique().all()
    today = today_local()
    return [to_asset_out(a, today) for a in rows]


def get_asset_detail(db: Session, asset_pk: int) -> AssetDetailOut:
    stmt = select(Asset).where(Asset.id == asset_pk).options(selectinload(Asset.assignments))
    asset = db.scalars(stmt).unique().first()
    if asset is None:
        get_asset_or_404(db, asset_pk)  # raises a consistent 404
    return to_asset_detail(asset)  # type: ignore[arg-type]


# --------------------------------------------------------------------------- #
# Validation helpers
# --------------------------------------------------------------------------- #
def _ensure_unique(db: Session, *, asset_code: str | None, serial_number: str | None, exclude_id: int | None = None) -> None:
    errors: list[dict[str, str]] = []
    if asset_code is not None:
        stmt = select(Asset.id).where(func.lower(Asset.asset_code) == asset_code.lower())
        if exclude_id:
            stmt = stmt.where(Asset.id != exclude_id)
        if db.scalar(stmt):
            errors += field_error("asset_code", f"Asset ID '{asset_code}' is already in use.")
    if serial_number is not None:
        stmt = select(Asset.id).where(func.lower(Asset.serial_number) == serial_number.lower())
        if exclude_id:
            stmt = stmt.where(Asset.id != exclude_id)
        if db.scalar(stmt):
            errors += field_error("serial_number", f"Serial number '{serial_number}' is already registered.")
    if errors:
        raise ConflictError(errors[0]["message"], errors)


def _ensure_not_future(purchase_date: date) -> None:
    if purchase_date > today_local():
        raise BusinessRuleError(
            "Purchase date cannot be in the future.", field_error("purchase_date", "Purchase date cannot be in the future.")
        )


def _ensure_assignable(asset: Asset, employee: Employee) -> None:
    if asset.asset_status == AssetStatus.ASSIGNED.value:
        holder = asset.assigned_employee.employee_name if asset.assigned_employee else "another employee"
        raise ConflictError(
            f"Asset {asset.asset_code} is already assigned to {holder}. Unassign it first.",
            field_error("asset_status", "Asset is already assigned."),
        )
    if asset.asset_status != AssetStatus.AVAILABLE.value:
        raise ConflictError(
            f"Asset {asset.asset_code} is '{asset.asset_status}' and cannot be assigned. "
            "Only Available assets can be assigned.",
            field_error("asset_status", f"Asset is {asset.asset_status}."),
        )
    if employee.employment_status != EmploymentStatus.ACTIVE.value:
        raise BusinessRuleError(
            f"{employee.employee_name} is Inactive. Only active employees can receive new IT asset assignments.",
            field_error("employee_id", "Employee is not active."),
        )


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #
def create_asset(db: Session, payload: AssetCreate) -> AssetDetailOut:
    _ensure_not_future(payload.purchase_date)
    _ensure_unique(db, asset_code=payload.asset_code, serial_number=payload.serial_number)

    employee = get_employee_or_404(db, payload.assigned_employee_id) if payload.assigned_employee_id else None

    data = payload.model_dump(exclude={"assigned_employee_id"})
    data["asset_code"] = data["asset_code"].upper()
    asset = Asset(**data)  # status defaults to 'Available' (schema default)
    db.add(asset)

    if employee is not None:
        _ensure_assignable(asset, employee)
        _do_assign(db, asset, employee, notes="Assigned at registration")

    db.commit()
    return get_asset_detail(db, asset.id)


def update_asset(db: Session, asset_pk: int, payload: AssetUpdate) -> AssetDetailOut:
    asset = get_asset_or_404(db, asset_pk, for_update=True)
    changes = payload.model_dump(exclude_unset=True)

    if "asset_code" in changes:
        changes["asset_code"] = changes["asset_code"].upper()
    _ensure_unique(
        db,
        asset_code=changes.get("asset_code"),
        serial_number=changes.get("serial_number"),
        exclude_id=asset.id,
    )

    # Validate cross-field rules against the *merged* record, not just the patch.
    purchase_date = changes.get("purchase_date", asset.purchase_date)
    warranty = changes.get("warranty_expiry_date", asset.warranty_expiry_date)
    if "purchase_date" in changes:
        _ensure_not_future(purchase_date)
    if warranty < purchase_date:
        raise BusinessRuleError(
            "Warranty expiry date cannot be earlier than the purchase date.",
            field_error("warranty_expiry_date", "Must be on or after the purchase date."),
        )

    new_status = changes.get("asset_status")
    if new_status and new_status != asset.asset_status and asset.asset_status == AssetStatus.ASSIGNED.value:
        raise ConflictError(
            f"Asset is currently assigned to {asset.assigned_employee.employee_name if asset.assigned_employee else 'an employee'}. "
            "Unassign it before changing its status.",
            field_error("asset_status", "Unassign the asset first."),
        )

    for key, value in changes.items():
        setattr(asset, key, value)
    db.commit()
    return get_asset_detail(db, asset.id)


def _do_assign(db: Session, asset: Asset, employee: Employee, notes: str | None) -> None:
    asset.assigned_employee = employee
    asset.assigned_employee_id = employee.id
    asset.asset_status = AssetStatus.ASSIGNED.value
    db.add(AssetAssignment(asset=asset, employee_id=employee.id, assigned_at=now_local(), notes=notes))


def assign_asset(db: Session, asset_pk: int, employee_pk: int, notes: str | None) -> AssetDetailOut:
    asset = get_asset_or_404(db, asset_pk, for_update=True)
    employee = get_employee_or_404(db, employee_pk)
    _ensure_assignable(asset, employee)
    _do_assign(db, asset, employee, notes)
    db.commit()
    return get_asset_detail(db, asset.id)


def unassign_asset(db: Session, asset_pk: int, notes: str | None) -> tuple[AssetDetailOut, str]:
    asset = get_asset_or_404(db, asset_pk, for_update=True)
    if asset.asset_status != AssetStatus.ASSIGNED.value or asset.assigned_employee_id is None:
        raise ConflictError(
            f"Asset {asset.asset_code} is not currently assigned.",
            field_error("asset_status", f"Asset is {asset.asset_status}."),
        )
    previous_holder = asset.assigned_employee.employee_name if asset.assigned_employee else "employee"

    open_assignment = db.scalar(
        select(AssetAssignment).where(AssetAssignment.asset_id == asset.id, AssetAssignment.unassigned_at.is_(None))
    )
    if open_assignment is not None:
        open_assignment.unassigned_at = now_local()
        if notes:
            open_assignment.notes = f"{open_assignment.notes} | Returned: {notes}" if open_assignment.notes else f"Returned: {notes}"

    asset.assigned_employee = None
    asset.assigned_employee_id = None
    asset.asset_status = AssetStatus.AVAILABLE.value
    db.commit()
    return get_asset_detail(db, asset.id), previous_holder
