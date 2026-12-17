"""Request body parsing helpers for the V2 HTTP edge (BR1.6, 64 KiB bound)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import Request

from app.domain.validation import ensure_body_within_limit
from app.observability.errors import validation_error


async def read_request_payload(request: Request, *, allow_empty: bool) -> Any:
    raw = await request.body()
    ensure_body_within_limit(raw)
    if not raw or not raw.strip():
        if allow_empty:
            return None
        raise validation_error("The request body is required.", status_code=400)
    content_type = (
        (request.headers.get("content-type") or "").split(";")[0].strip().lower()
    )
    if content_type != "application/json":
        raise validation_error(
            "Content-Type must be application/json.", status_code=400
        )
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        raise validation_error(
            "The request body must be valid JSON.", status_code=400
        ) from None
