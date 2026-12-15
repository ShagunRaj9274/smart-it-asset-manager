"""Employee business logic."""

from dataclasses import dataclass

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.core.enums import AssetStatus, EmploymentStatus, SortOrder
from app.core.errors import ConflictError, field_error
from app.models import Asset, AssetAssignment, Employee
from app.schemas.asset import AssetOut
from app.schemas.employee import EmployeeCreate, EmployeeOut, EmployeeUpdate
from app.services.asset_service import to_asset_out
from app.services.lookups import get_employee_or_404

SORTABLE_FIELDS = {
    "employee_name": Employee.employee_name,
    "employee_id": Employee.employee_id,
    "department": Employee.department,
    "created_at": Employee.created_at,
}


@dataclass
class EmployeeFilters:
    department: str | None = None
    status: EmploymentStatus | None = None
    search: str | None = None
    sort_by: str = "employee_name"
    sort_order: SortOrder = SortOrder.ASC


def _asset_counts(db: Session, employee_ids: list[int]) -> dict[int, int]:
    if not employee_ids:
        return {}
    rows = db.execute(
        select(Asset.assigned_employee_id, func.count(Asset.id))
        .where(Asset.assigned_employee_id.in_(employee_ids), Asset.asset_status == AssetStatus.ASSIGNED.value)
        .group_by(Asset.assigned_employee_id)
    ).all()
    return {emp_id: count for emp_id, count in rows}


def _to_out(employee: Employee, count: int) -> EmployeeOut:
    return EmployeeOut.model_validate(employee, from_attributes=True).model_copy(update={"assigned_asset_count": count})


def _apply_filters(stmt: Select, f: EmployeeFilters) -> Select:
    if f.department:
        stmt = stmt.where(func.lower(Employee.department) == f.department.strip().lower())
    if f.status:
        stmt = stmt.where(Employee.employment_status == f.status.value)
    if f.search:
        term = f"%{f.search.strip().lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Employee.employee_name).like(term),
                func.lower(Employee.employee_id).like(term),
                func.lower(Employee.email).like(term),
            )
        )
    return stmt


def list_employees(db: Session, f: EmployeeFilters, page: int, page_size: int) -> tuple[list[EmployeeOut], int]:
    base = _apply_filters(select(Employee), f)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    column = SORTABLE_FIELDS.get(f.sort_by, Employee.employee_name)
    order = column.asc() if f.sort_order == SortOrder.ASC else column.desc()
    rows = db.scalars(base.order_by(order, Employee.id).offset((page - 1) * page_size).limit(page_size)).all()
    counts = _asset_counts(db, [e.id for e in rows])
    return [_to_out(e, counts.get(e.id, 0)) for e in rows], total


def list_departments(db: Session) -> list[str]:
    return list(db.scalars(select(Employee.department).distinct().order_by(Employee.department)).all())


def get_employee(db: Session, employee_pk: int) -> EmployeeOut:
    employee = get_employee_or_404(db, employee_pk)
    return _to_out(employee, _asset_counts(db, [employee.id]).get(employee.id, 0))


def get_employee_assets(db: Session, employee_pk: int) -> list[AssetOut]:
    get_employee_or_404(db, employee_pk)
    rows = db.scalars(
        select(Asset).where(Asset.assigned_employee_id == employee_pk).order_by(Asset.asset_code)
    ).unique().all()
    return [to_asset_out(a) for a in rows]


def get_employee_assignment_history(db: Session, employee_pk: int) -> list[dict]:
    get_employee_or_404(db, employee_pk)
    rows = db.execute(
        select(AssetAssignment, Asset.asset_code, Asset.asset_name)
        .join(Asset, Asset.id == AssetAssignment.asset_id)
        .where(AssetAssignment.employee_id == employee_pk)
        .order_by(AssetAssignment.assigned_at.desc())
    ).all()
    return [
        {
            "id": a.id,
            "asset_id": a.asset_id,
            "asset_code": code,
            "asset_name": name,
            "assigned_at": a.assigned_at,
            "unassigned_at": a.unassigned_at,
            "notes": a.notes,
        }
        for a, code, name in rows
    ]


def _ensure_unique(db: Session, *, employee_id: str | None, email: str | None, exclude_pk: int | None = None) -> None:
    errors: list[dict[str, str]] = []
    if employee_id is not None:
        stmt = select(Employee.id).where(func.upper(Employee.employee_id) == employee_id.upper())
        if exclude_pk:
            stmt = stmt.where(Employee.id != exclude_pk)
        if db.scalar(stmt):
            errors += field_error("employee_id", f"Employee ID '{employee_id}' is already in use.")
    if email is not None:
        stmt = select(Employee.id).where(Employee.email == email.lower())
        if exclude_pk:
            stmt = stmt.where(Employee.id != exclude_pk)
        if db.scalar(stmt):
            errors += field_error("email", f"Email '{email}' is already registered to another employee.")
    if errors:
        raise ConflictError(" ".join(e["message"] for e in errors), errors)


def create_employee(db: Session, payload: EmployeeCreate) -> EmployeeOut:
    _ensure_unique(db, employee_id=payload.employee_id, email=payload.email)
    employee = Employee(**payload.model_dump())
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return _to_out(employee, 0)


def update_employee(db: Session, employee_pk: int, payload: EmployeeUpdate) -> tuple[EmployeeOut, str | None]:
    employee = get_employee_or_404(db, employee_pk)
    changes = payload.model_dump(exclude_unset=True)
    _ensure_unique(db, employee_id=changes.get("employee_id"), email=changes.get("email"), exclude_pk=employee.id)
    for key, value in changes.items():
        setattr(employee, key, value)
    db.commit()
    db.refresh(employee)

    out = get_employee(db, employee.id)
    warning = None
    if out.employment_status == EmploymentStatus.INACTIVE and out.assigned_asset_count:
        warning = (
            f"{out.employee_name} is now Inactive but still holds {out.assigned_asset_count} asset(s). "
            "Consider unassigning them."
        )
    return out, warning
