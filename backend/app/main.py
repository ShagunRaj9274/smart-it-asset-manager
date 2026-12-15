"""FastAPI application entry point.

Run locally:   uvicorn app.main:app --reload   (from the backend/ folder)
API docs:      http://localhost:8000/docs  (Swagger)  |  /redoc
"""

import logging

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import __version__
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import register_exception_handlers
from app.core.responses import ok
from app.core.timeutils import now_local
from app.routers import assets, dashboard, employees, subscriptions

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

settings = get_settings()

TAGS = [
    {"name": "Employees", "description": "Create, list, filter and update employees."},
    {"name": "IT Assets", "description": "Asset inventory, assignment workflow and history."},
    {"name": "Subscriptions", "description": "Recurring software / cloud subscriptions and renewals."},
    {"name": "Dashboard", "description": "Live KPIs, expense breakdowns, alerts and recommendations."},
    {"name": "Settings", "description": "Monthly technology budget."},
    {"name": "System", "description": "Health check."},
]

app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description=(
        "Internal platform to manage employees, IT assets and software subscriptions, with INR expense "
        "analytics. All responses use the envelope `{success, message, data, meta?}`; errors use "
        "`{success: false, error: {code, message, details[]}}`. All date logic uses IST."
    ),
    openapi_tags=TAGS,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

register_exception_handlers(app)

app.include_router(employees.router)
app.include_router(assets.router)
app.include_router(subscriptions.router)
app.include_router(dashboard.router)
app.include_router(dashboard.settings_router)


@app.get("/", tags=["System"], include_in_schema=False)
def root():
    return ok({"name": settings.app_name, "version": __version__, "docs": "/docs"})


@app.get("/health", tags=["System"])
def health(db: Session = Depends(get_db)):
    """Liveness + database connectivity check."""
    db.execute(text("SELECT 1"))
    return ok({"status": "ok", "database": "connected", "server_time_ist": now_local().isoformat()})
