"""Bearer run capability authorization dependency (C-01, BR1.4, NFR1.3)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import Request

from app.domain.entities import ResearchRun
from app.observability.errors import AppError


@dataclass
class AuthorizedRun:
    run: ResearchRun
    token: str


def get_runtime(request: Request) -> Any:
    runtime = getattr(request.app.state, "runtime", None)
    if runtime is None:
        raise AppError("internal_error", 500)
    return runtime


async def require_run(request: Request) -> AuthorizedRun:
    runtime = get_runtime(request)
    authorization = request.headers.get("authorization")
    run = await runtime.gateway.authorize_bearer(authorization)
    request.state.run_ref = runtime.logger.make_run_ref(run.run_id)
    return AuthorizedRun(run=run, token=run.run_id)
