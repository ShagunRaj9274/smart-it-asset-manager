"""Domain exceptions + global handlers that render one consistent error envelope:

    {
      "success": false,
      "error": {
        "code": "VALIDATION_ERROR",
        "message": "Human readable summary",
        "details": [{"field": "purchase_price", "message": "..."}]
      }
    }
"""

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    status_code: int = status.HTTP_400_BAD_REQUEST
    code: str = "BAD_REQUEST"

    def __init__(self, message: str, details: list[dict[str, Any]] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or []


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "NOT_FOUND"


class ConflictError(AppError):
    """Uniqueness clashes and state conflicts (e.g. asset already assigned)."""

    status_code = status.HTTP_409_CONFLICT
    code = "CONFLICT"


class BusinessRuleError(AppError):
    """Well-formed request that breaks a business rule (e.g. cross-field validation)."""

    status_code = 422
    code = "BUSINESS_RULE_VIOLATION"


def field_error(field: str, message: str) -> list[dict[str, str]]:
    return [{"field": field, "message": message}]


# Friendly messages for DB constraints, used if a request slips past API checks
# (e.g. two concurrent requests creating the same asset code).
_CONSTRAINT_MESSAGES: dict[str, tuple[str, str]] = {
    "uq_employees_employee_id": ("employee_id", "An employee with this Employee ID already exists."),
    "uq_employees_email": ("email", "An employee with this email already exists."),
    "uq_assets_asset_code": ("asset_code", "An asset with this Asset ID already exists."),
    "uq_assets_serial_number": ("serial_number", "An asset with this serial number already exists."),
    "uq_asset_assignments_open": ("asset_id", "This asset already has an active assignment."),
    "ck_assets_assignment_consistent": ("asset_status", "Asset status and assignee are inconsistent."),
}


def _envelope(code: str, message: str, details: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"success": False, "error": {"code": code, "message": message, "details": details or []}}


def _clean_pydantic_msg(msg: str) -> str:
    return msg.removeprefix("Value error, ").removeprefix("Assertion failed, ")


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=_envelope(exc.code, exc.message, exc.details))

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        details = []
        for err in exc.errors():
            loc = [str(p) for p in err.get("loc", []) if p not in ("body", "query", "path")]
            details.append({"field": ".".join(loc) or "request", "message": _clean_pydantic_msg(err.get("msg", "Invalid value"))})
        summary = details[0]["message"] if len(details) == 1 else f"{len(details)} fields failed validation."
        return JSONResponse(
            status_code=422,
            content=_envelope("VALIDATION_ERROR", summary, details),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}.get(exc.status_code, "HTTP_ERROR")
        message = "Resource not found." if exc.status_code == 404 else str(exc.detail)
        return JSONResponse(status_code=exc.status_code, content=_envelope(code, message))

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(_: Request, exc: IntegrityError) -> JSONResponse:
        raw = str(exc.orig)
        for constraint, (field, message) in _CONSTRAINT_MESSAGES.items():
            if constraint in raw:
                return JSONResponse(status_code=409, content=_envelope("CONFLICT", message, field_error(field, message)))
        logger.warning("Unmapped integrity error: %s", raw)
        return JSONResponse(
            status_code=409,
            content=_envelope("CONFLICT", "The request conflicts with existing data or violates a data rule."),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error", exc_info=exc)
        return JSONResponse(status_code=500, content=_envelope("INTERNAL_ERROR", "Something went wrong on our side."))
