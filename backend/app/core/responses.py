"""Consistent success envelope: {"success": true, "data": ..., "message": ..., "meta": ...}."""

import math
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int


class ApiResponse(BaseModel, Generic[T]):
    success: bool = True
    message: str | None = None
    data: T


class PaginatedResponse(BaseModel, Generic[T]):
    success: bool = True
    message: str | None = None
    data: list[T]
    meta: PageMeta


def ok(data: Any, message: str | None = None) -> dict[str, Any]:
    return {"success": True, "message": message, "data": data}


def paginated(items: list[Any], total: int, page: int, page_size: int) -> dict[str, Any]:
    return {
        "success": True,
        "message": None,
        "data": items,
        "meta": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": max(1, math.ceil(total / page_size)) if page_size else 1,
        },
    }
