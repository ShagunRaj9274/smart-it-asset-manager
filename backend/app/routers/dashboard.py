from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.responses import ApiResponse, ok
from app.schemas.dashboard import (
    AssetDistribution,
    BudgetOut,
    BudgetUpdate,
    DashboardSummary,
    ExpenseBreakdown,
    LicenseUtilizationRow,
    Recommendation,
    UpcomingRenewal,
    WarrantyExpiring,
)
from app.services import dashboard_service, recommendation_service, settings_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])
settings_router = APIRouter(prefix="/settings", tags=["Settings"])


def _window(days: int | None = Query(None, ge=1, le=365, description="Defaults to ALERT_WINDOW_DAYS (30)")) -> int:
    return days or get_settings().alert_window_days


@router.get("/summary", response_model=ApiResponse[DashboardSummary])
def get_summary(db: Session = Depends(get_db)):
    """All dashboard KPI cards, computed live (dates in IST)."""
    return ok(dashboard_service.summary(db))


@router.get("/expenses", response_model=ApiResponse[ExpenseBreakdown])
def get_expenses(db: Session = Depends(get_db)):
    """Monthly / annual equivalent spend of ACTIVE subscriptions, grouped by category, provider and cycle."""
    return ok(dashboard_service.expenses(db))


@router.get("/upcoming-renewals", response_model=ApiResponse[list[UpcomingRenewal]])
def get_upcoming_renewals(days: int = Depends(_window), db: Session = Depends(get_db)):
    """Active subscriptions renewing between today and today + `days` (inclusive)."""
    return ok(dashboard_service.upcoming_renewals(db, days))


@router.get("/warranty-expiring", response_model=ApiResponse[list[WarrantyExpiring]])
def get_warranty_expiring(days: int = Depends(_window), db: Session = Depends(get_db)):
    """Non-retired assets whose warranty ends between today and today + `days`."""
    return ok(dashboard_service.warranty_expiring(db, days))


@router.get("/asset-distribution", response_model=ApiResponse[AssetDistribution])
def get_asset_distribution(db: Session = Depends(get_db)):
    return ok(dashboard_service.asset_distribution(db))


@router.get("/license-utilization", response_model=ApiResponse[list[LicenseUtilizationRow]])
def get_license_utilization(db: Session = Depends(get_db)):
    return ok(dashboard_service.license_utilization(db))


@router.get("/recommendations", response_model=ApiResponse[list[Recommendation]])
def get_recommendations(db: Session = Depends(get_db)):
    """Rule-based cost-optimisation and hygiene suggestions (bonus)."""
    return ok(recommendation_service.recommendations(db))


@settings_router.get("/budget", response_model=ApiResponse[BudgetOut])
def get_budget(db: Session = Depends(get_db)):
    return ok({"monthly_budget": settings_service.get_monthly_budget(db)})


@settings_router.put("/budget", response_model=ApiResponse[BudgetOut])
def set_budget(payload: BudgetUpdate, db: Session = Depends(get_db)):
    amount = settings_service.set_monthly_budget(db, payload.monthly_budget)
    return ok({"monthly_budget": amount}, "Monthly budget updated." if amount else "Monthly budget cleared.")
