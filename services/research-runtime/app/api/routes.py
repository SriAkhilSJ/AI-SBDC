"""V2 runtime HTTP/SSE routes (C-01/S-01, C-01/S-02).

Rationale: exact `/api/v2` paths; run-scoped routes resolve the opaque bearer
capability solely through the shared authorization dependency; every mutating
POST validates its Idempotency-Key in the gateway; all responses carry
Cache-Control: no-store (middleware) and safe error envelopes.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

from app.api.dependencies import AuthorizedRun, get_runtime, require_run
from app.api.schemas import read_request_payload
from app.api.sse import event_stream
from app.domain.validation import (
    normalize_create_run_payload,
    parse_approve_plan_payload,
    parse_pdf_export_payload,
    parse_reject_plan_payload,
)
from app.orchestrator.gateway import extract_bearer_token

router = APIRouter(prefix="/api/v2")


@router.post("/runs")
async def create_run(request: Request) -> JSONResponse:
    runtime = get_runtime(request)
    payload = await read_request_payload(request, allow_empty=False)
    normalized = normalize_create_run_payload(payload)
    status, body = await runtime.gateway.create_run(
        normalized, request.headers.get("idempotency-key")
    )
    return JSONResponse(status_code=status, content=body)


@router.get("/runs/state")
async def get_run_state(
    request: Request, authorized: AuthorizedRun = Depends(require_run)
) -> JSONResponse:
    runtime = get_runtime(request)
    body = await runtime.gateway.get_run_state(authorized.run)
    return JSONResponse(status_code=200, content=body)


@router.get("/runs/events")
async def stream_run_events(
    request: Request, authorized: AuthorizedRun = Depends(require_run)
) -> StreamingResponse:
    runtime = get_runtime(request)
    query_cursor = request.query_params.get("cursor")
    last_event_id = request.headers.get("last-event-id")
    start_after = await runtime.gateway.resolve_stream_start(
        authorized.run.run_id, query_cursor, last_event_id
    )
    return StreamingResponse(
        event_stream(runtime, authorized.run.run_id, start_after),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-store",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/runs/evidence")
async def get_run_evidence(
    request: Request, authorized: AuthorizedRun = Depends(require_run)
) -> JSONResponse:
    runtime = get_runtime(request)
    body = await runtime.gateway.get_run_evidence(authorized.run)
    return JSONResponse(status_code=200, content=body)


@router.get("/runs/report")
async def get_run_report(
    request: Request, authorized: AuthorizedRun = Depends(require_run)
) -> JSONResponse:
    runtime = get_runtime(request)
    body = await runtime.gateway.get_run_report(authorized.run)
    return JSONResponse(status_code=200, content=body)


@router.post("/runs/plan/approve")
async def approve_plan(
    request: Request, authorized: AuthorizedRun = Depends(require_run)
) -> JSONResponse:
    runtime = get_runtime(request)
    payload = await read_request_payload(request, allow_empty=True)
    parsed = parse_approve_plan_payload(payload)
    status, body = await runtime.gateway.approve_plan(
        authorized.run.run_id, parsed, request.headers.get("idempotency-key")
    )
    return JSONResponse(status_code=status, content=body)


@router.post("/runs/plan/reject")
async def reject_plan(
    request: Request, authorized: AuthorizedRun = Depends(require_run)
) -> JSONResponse:
    runtime = get_runtime(request)
    payload = await read_request_payload(request, allow_empty=True)
    parsed = parse_reject_plan_payload(payload)
    status, body = await runtime.gateway.reject_plan(
        authorized.run.run_id, parsed, request.headers.get("idempotency-key")
    )
    return JSONResponse(status_code=status, content=body)


@router.post("/runs/retry")
async def retry_failed_planning(
    request: Request, authorized: AuthorizedRun = Depends(require_run)
) -> JSONResponse:
    runtime = get_runtime(request)
    payload = await read_request_payload(request, allow_empty=True)
    parsed = parse_reject_plan_payload(payload)
    status, body = await runtime.gateway.retry_failed_planning(
        authorized.run.run_id, parsed, request.headers.get("idempotency-key")
    )
    return JSONResponse(status_code=status, content=body)


@router.post("/runs/pdf-export")
async def export_report_pdf(
    request: Request, authorized: AuthorizedRun = Depends(require_run)
) -> Response:
    runtime = get_runtime(request)
    payload = await read_request_payload(request, allow_empty=True)
    if payload is None:
        payload = {}
    parsed = parse_pdf_export_payload(payload)
    attempt = await runtime.gateway.export_pdf(
        authorized.run.run_id, parsed, request.headers.get("idempotency-key")
    )
    filename = attempt.filename.replace('"', "")
    return Response(
        content=attempt.pdf_bytes,
        media_type=attempt.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.post("/runs/delete")
async def delete_run(request: Request) -> JSONResponse:
    runtime = get_runtime(request)
    capability = extract_bearer_token(request.headers.get("authorization"))
    body = await runtime.gateway.delete_run(
        capability, request.headers.get("idempotency-key")
    )
    return JSONResponse(status_code=200, content=body)
