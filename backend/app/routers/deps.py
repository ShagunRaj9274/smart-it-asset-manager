"""Shared request dependencies."""

import csv
import io
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime

from fastapi import Query
from fastapi.responses import StreamingResponse


@dataclass
class Pagination:
    page: int
    page_size: int


def pagination(
    page: int = Query(1, ge=1, description="1-based page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
) -> Pagination:
    return Pagination(page=page, page_size=page_size)


def csv_response(filename_prefix: str, headers: Sequence[str], rows: Iterable[Sequence[object]]) -> StreamingResponse:
    buffer = io.StringIO()
    buffer.write("﻿")  # BOM so Excel opens ₹ and UTF-8 names correctly
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(["" if v is None else v for v in row])
    buffer.seek(0)
    stamp = datetime.now().strftime("%Y%m%d")
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename_prefix}_{stamp}.csv"'},
    )
