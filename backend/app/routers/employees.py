from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.enums import EmploymentStatus, SortOrder
from app.core.responses import ApiResponse, PaginatedResponse, ok, paginated
from app.routers.deps import Pagination, pagination
from app.schemas.asset import AssetOut
from app.schemas.employee import EmployeeCreate, EmployeeOut, EmployeeUpdate
from app.services import employee_service
from app.services.employee_service import EmployeeFilters

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ApiResponse[EmployeeOut])
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db)):
    """Create an employee. `employee_id` and `email` must be unique (409 otherwise)."""
    employee = employee_service.create_employee(db, payload)
    return ok(employee, f"Employee {employee.employee_name} created.")


@router.get("", response_model=PaginatedResponse[EmployeeOut])
def list_employees(
    department: str | None = Query(None, description="Exact department name (case-insensitive)"),
    status_: EmploymentStatus | None = Query(None, alias="status"),
    search: str | None = Query(None, max_length=100, description="Name, Employee ID or email"),
    sort_by: Literal["employee_name", "employee_id", "department", "created_at"] = "employee_name",
    sort_order: SortOrder = SortOrder.ASC,
    pg: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
):
    filters = EmployeeFilters(department=department, status=status_, search=search, sort_by=sort_by, sort_order=sort_order)
    items, total = employee_service.list_employees(db, filters, pg.page, pg.page_size)
    return paginated(items, total, pg.page, pg.page_size)


@router.get("/departments", response_model=ApiResponse[list[str]])
def list_departments(db: Session = Depends(get_db)):
    """Distinct departments, for filter dropdowns."""
    return ok(employee_service.list_departments(db))


@router.get("/{id}", response_model=ApiResponse[EmployeeOut])
def get_employee(id: int, db: Session = Depends(get_db)):
    return ok(employee_service.get_employee(db, id))


@router.patch("/{id}", response_model=ApiResponse[EmployeeOut])
def update_employee(id: int, payload: EmployeeUpdate, db: Session = Depends(get_db)):
    employee, warning = employee_service.update_employee(db, id, payload)
    return ok(employee, warning or f"Employee {employee.employee_name} updated.")


@router.get("/{id}/assets", response_model=ApiResponse[list[AssetOut]])
def get_employee_assets(id: int, db: Session = Depends(get_db)):
    """Assets currently assigned to this employee."""
    return ok(employee_service.get_employee_assets(db, id))


@router.get("/{id}/assignment-history", response_model=ApiResponse[list[dict]])
def get_employee_assignment_history(id: int, db: Session = Depends(get_db)):
    """Every asset this employee has held, including returned ones."""
    return ok(employee_service.get_employee_assignment_history(db, id))
