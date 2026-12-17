"""FastAPI app factory for the U1 research runtime (C-01, NFR7.2, NFR7.4).

Rationale: the factory wires one Runtime into an ASGI app with safe V2 error
handlers, explicit-origin CORS, no-store/nosniff response headers, loopback
binding by configuration, and a fail-closed startup lifespan. No public health
or metrics route is exposed.
"""

from __future__ import annotations

import asyncio
import sys
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import router
from app.config import Settings, load_settings
from app.observability.errors import AppError
from app.observability.logging import SafeLogger, configure_stdlib_logging
from app.runtime import Runtime


def _route_template(request: Request) -> str:
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    return str(path) if isinstance(path, str) else "unmatched"


def create_app(
    runtime: Runtime | None = None,
    settings: Settings | None = None,
    *,
    auto_drive: bool | None = None,
    recover_on_startup: bool = True,
    **runtime_kwargs: Any,
) -> FastAPI:
    """Build the FastAPI application; secrets/config fail closed at load/startup."""

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    if runtime is None:
        resolved_settings = settings or load_settings()
        runtime = Runtime(
            resolved_settings,
            auto_drive=True if auto_drive is None else auto_drive,
            **runtime_kwargs,
        )
    elif settings is not None:
        # Settings are owned by the injected runtime; ignore duplicate settings.
        pass
    configure_stdlib_logging()
    safe_logger: SafeLogger = runtime.logger

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> Any:
        await runtime.startup(verify_readiness=True)
        if recover_on_startup:
            await runtime.recover_startup()
        try:
            yield
        finally:
            await runtime.shutdown()

    app = FastAPI(
        title="AI-SBDC V2 Research Runtime",
        version="2.0.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.runtime = runtime

    if runtime.settings.allowed_origin:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[runtime.settings.allowed_origin],
            allow_credentials=False,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=[
                "Authorization",
                "Content-Type",
                "Idempotency-Key",
                "Last-Event-ID",
            ],
            expose_headers=["Content-Disposition"],
        )

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        runtime.metrics.record_error(exc.code)
        safe_logger.log(
            "error_raised",
            level="warning" if exc.status_code < 500 else "error",
            error_code=exc.code,
            method=request.method,
            route_template=_route_template(request),
            status=exc.status_code,
            run_ref=getattr(request.state, "run_ref", None),
        )
        return JSONResponse(status_code=exc.status_code, content=exc.to_envelope())

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        from app.observability.errors import safe_message_for

        if exc.status_code == 404:
            code = "not_found"
            status = 404
        else:
            code = "validation_error"
            status = exc.status_code
        runtime.metrics.record_error(code)
        safe_logger.log(
            "error_raised",
            level="warning",
            error_code=code,
            method=request.method,
            route_template=_route_template(request),
            status=status,
            run_ref=getattr(request.state, "run_ref", None),
        )
        envelope = {
            "error": {
                "code": code,
                "message": safe_message_for(code),
                "retryable": False,
            }
        }
        return JSONResponse(status_code=status, content=envelope)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        from app.observability.errors import safe_message_for

        runtime.metrics.record_error("internal_error")
        safe_logger.log(
            "error_raised",
            level="error",
            error_code="internal_error",
            method=request.method,
            route_template=_route_template(request),
            status=500,
            run_ref=getattr(request.state, "run_ref", None),
        )
        envelope = {
            "error": {
                "code": "internal_error",
                "message": safe_message_for("internal_error"),
                "retryable": True,
                "recovery_action": "retry",
            }
        }
        # This handler is installed on Starlette's outer ServerErrorMiddleware,
        # outside the HTTP middleware that normally adds these security headers.
        return JSONResponse(
            status_code=500,
            content=envelope,
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )

    @app.middleware("http")
    async def headers_and_request_log(request: Request, call_next: Any) -> Any:
        started = time.perf_counter_ns()
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = max(0, (time.perf_counter_ns() - started) // 1_000_000)
            route_template = _route_template(request)
            runtime.metrics.observe_duration_ms(
                "http_request_duration_ms",
                duration_ms,
                route_template=route_template,
            )
            safe_logger.log(
                "request_completed",
                method=request.method,
                route_template=route_template,
                status=500,
                duration_ms=duration_ms,
                run_ref=getattr(request.state, "run_ref", None),
            )
            raise
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        duration_ms = max(0, (time.perf_counter_ns() - started) // 1_000_000)
        route_template = _route_template(request)
        runtime.metrics.observe_duration_ms(
            "http_request_duration_ms",
            duration_ms,
            route_template=route_template,
        )
        safe_logger.log(
            "request_completed",
            method=request.method,
            route_template=route_template,
            status=response.status_code,
            duration_ms=duration_ms,
            run_ref=getattr(request.state, "run_ref", None),
        )
        return response

    app.include_router(router)
    return app


if __name__ == "__main__":  # pragma: no cover - local operator convenience
    import uvicorn

    uvicorn.run(
        create_app(recover_on_startup=True),
        host="127.0.0.1",
        port=8000,
        access_log=False,
    )
