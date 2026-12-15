from typing import Literal

from fastapi import APIRouter, Body, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.enums import AssetCategory, AssetStatus, SortOrder
from app.core.responses import ApiResponse, PaginatedResponse, ok, paginated
from app.routers.deps import Pagination, csv_response, pagination
from app.schemas.asset import AssetAssignRequest, AssetCreate, AssetDetailOut, AssetOut, AssetUnassignRequest, AssetUpdate
from app.services import asset_service
from app.services.asset_service import AssetFilters

router = APIRouter(prefix="/assets", tags=["IT Assets"])

AssetSort = Literal["purchase_price", "purchase_date", "warranty_expiry_date", "asset_name", "asset_code", "created_at"]


def asset_filters(
    category: AssetCategory | None = Query(None),
    status_: AssetStatus | None = Query(None, alias="status"),
    assigned_employee_id: int | None = Query(None, ge=1, description="Employee primary key"),
    unassigned: bool = Query(False, description="Only assets with no assignee"),
    search: str | None = Query(None, max_length=100, description="Asset name, Asset ID or serial number"),
    warranty_expiring_within_days: int | None = Query(None, ge=0, le=3650),
    sort_by: AssetSort = "created_at",
    sort_order: SortOrder = SortOrder.DESC,
) -> AssetFilters:
    return AssetFilters(
        category=category,
        status=status_,
        assigned_employee_id=assigned_employee_id,
        unassigned_only=unassigned,
        search=search,
        warranty_expiring_within_days=warranty_expiring_within_days,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ApiResponse[AssetDetailOut])
def create_asset(payload: AssetCreate, db: Session = Depends(get_db)):
    """Register an asset. Status defaults to **Available** (or **Assigned** if `assigned_employee_id` is given)."""
    asset = asset_service.create_asset(db, payload)
    return ok(asset, f"Asset {asset.asset_code} registered.")


@router.get("", response_model=PaginatedResponse[AssetOut])
def list_assets(
    filters: AssetFilters = Depends(asset_filters),
    pg: Pagination = Depends(pagination),
    db: Session = Depends(get_db),
):
    """List assets. Example: `GET /assets?status=Available&category=Laptop&sort_by=purchase_price&sort_order=desc`"""
    items, total = asset_service.list_assets(db, filters, pg.page, pg.page_size)
    return paginated(items, total, pg.page, pg.page_size)


@router.get("/export", responses={200: {"content": {"text/csv": {}}}})
def export_assets(filters: AssetFilters = Depends(asset_filters), db: Session = Depends(get_db)):
    """CSV export honouring the same filters as the list endpoint (bonus)."""
    assets = asset_service.list_all_assets(db, filters)
    headers = [
        "Asset ID", "Asset Name", "Category", "Brand", "Model", "Serial Number", "Purchase Date",
        "Purchase Price (INR)", "Warranty Expiry", "Status", "Assigned Employee", "Employee ID", "Notes",
    ]
    rows = (
        [
            a.asset_code, a.asset_name, a.asset_category.value, a.brand, a.model, a.serial_number,
            a.purchase_date.isoformat(), f"{a.purchase_price:.2f}", a.warranty_expiry_date.isoformat(),
            a.asset_status.value,
            a.assigned_employee.employee_name if a.assigned_employee else None,
            a.assigned_employee.employee_id if a.assigned_employee else None,
            a.notes,
        ]
        for a in assets
    )
    return csv_response("assets", headers, rows)


@router.get("/{id}", response_model=ApiResponse[AssetDetailOut])
def get_asset(id: int, db: Session = Depends(get_db)):
    """Full asset record including assignment history."""
    return ok(asset_service.get_asset_detail(db, id))


@router.patch("/{id}", response_model=ApiResponse[AssetDetailOut])
def update_asset(id: int, payload: AssetUpdate, db: Session = Depends(get_db)):
    """Partial update. Use the assign/unassign endpoints to change the assignee."""
    asset = asset_service.update_asset(db, id, payload)
    return ok(asset, f"Asset {asset.asset_code} updated.")


@router.post("/{id}/assign", response_model=ApiResponse[AssetDetailOut])
def assign_asset(id: int, payload: AssetAssignRequest, db: Session = Depends(get_db)):
    """Assign an **Available** asset to an **Active** employee. Status becomes **Assigned**."""
    asset = asset_service.assign_asset(db, id, payload.employee_id, payload.notes)
    name = asset.assigned_employee.employee_name if asset.assigned_employee else "employee"
    return ok(asset, f"{asset.asset_code} assigned to {name}.")


@router.post("/{id}/unassign", response_model=ApiResponse[AssetDetailOut])
def unassign_asset(
    id: int,
    payload: AssetUnassignRequest | None = Body(default=None),
    db: Session = Depends(get_db),
):
    """Return an asset to the pool. Status becomes **Available**. Body is optional."""
    asset, previous = asset_service.unassign_asset(db, id, payload.notes if payload else None)
    return ok(asset, f"{asset.asset_code} unassigned from {previous} and is now Available.")
