"""Integration tests for the V2 FastAPI app boundary: lifespan readiness, HTTP auth/validation/headers, PDF bytes."""

from __future__ import annotations

import json

import httpx
import pytest

from app.config import ConfigError
from app.domain.cursor import is_valid_capability_shape
from app.main import create_app
from tests.support.harness import (
    DEFAULT_CREATE_PAYLOAD,
    Harness,
    bearer_headers,
    build_runtime,
    create_run,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


async def test_asgi_app_lifespan_runs_readiness_and_serves_http_with_no_store_headers(
    base_settings, capture_logger, metrics_registry, fake_clock
) -> None:
    """NFR7.4/C-01: real ASGI lifespan startup checks secrets/DB/schema and serves /api/v2 with no-store headers."""
    runtime, _provider, _web, _pdf = await build_runtime(
        base_settings,
        clock=fake_clock,
        logger=capture_logger,
        metrics=metrics_registry,
        start=False,
    )
    app = create_app(runtime=runtime, recover_on_startup=True)
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver"
        ) as client:
            response = await create_run(client, key=new_idempotency_key())
            assert response.status_code == 201, response.text
            token = response.json()["run_id"]
            assert is_valid_capability_shape(token)
            assert response.headers["cache-control"] == "no-store"
            assert response.headers["x-content-type-options"] == "nosniff"
            state = await client.get(
                "/api/v2/runs/state", headers=bearer_headers(token)
            )
            assert state.status_code == 200
            assert state.json()["lifecycle_state"] == "submitted"
            assert state.headers["cache-control"] == "no-store"
            # No public health/metrics endpoints exist and unknown routes use V2 envelope.
            for path in (
                "/health",
                "/metrics",
                "/api/v2/health",
                "/api/v2/runs/accept",
            ):
                missing = await client.get(path)
                assert missing.status_code == 404
                assert missing.json()["error"]["code"] == "not_found"
    records = capture_logger.captured_records()
    assert any(r.get("event") == "startup_ready" for r in records)
    assert token not in json.dumps(records, default=str)


async def test_app_lifespan_fails_closed_when_schema_unmigrated_without_leaking_secrets(
    base_settings, capture_logger, metrics_registry, fake_clock
) -> None:
    """NFR7.4: startup readiness failure raises safe ConfigError naming DB setting with no secret values."""
    from dataclasses import replace

    bad_settings = replace(base_settings, database_schema="unmigrated_schema_xyz")
    runtime, _provider, _web, _pdf = await build_runtime(
        bad_settings,
        clock=fake_clock,
        logger=capture_logger,
        metrics=metrics_registry,
        start=False,
    )
    with pytest.raises(ConfigError) as excinfo:
        await runtime.startup(verify_readiness=True)
    message = str(excinfo.value)
    assert "SBDC_DATABASE_URL" in message
    assert "migrated" in message
    assert bad_settings.cursor_secret not in message
    assert "sbdc_test" not in message
    records = capture_logger.captured_records()
    assert any(r.get("event") == "startup_config_error" for r in records)
    blob = json.dumps(records, default=str)
    assert bad_settings.cursor_secret not in blob
    await runtime.shutdown()


async def test_http_request_boundaries_auth_validation_unknown_fields_and_64k_limit(
    harness: Harness,
) -> None:
    """BR1.4/BR1.6/C-01: uniform 401, 422/400 validation envelopes, 64 KiB bound, no-store/nosniff on errors."""
    token = await create_run_token(harness.client)
    # Missing auth on run-scoped routes.
    for method, path in [
        ("GET", "/api/v2/runs/state"),
        ("GET", "/api/v2/runs/events"),
        ("GET", "/api/v2/runs/evidence"),
        ("GET", "/api/v2/runs/report"),
    ]:
        resp = await harness.client.request(method, path)
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "unauthorized_run"
        assert resp.headers["cache-control"] == "no-store"
        assert resp.headers["x-content-type-options"] == "nosniff"
    # Missing required place and unknown field produce field-level errors with no raw echo.
    missing_place = await create_run(harness.client, payload={"idea": "Only an idea"})
    assert missing_place.status_code == 422
    fields = {(f["field"], f["code"]) for f in missing_place.json()["error"]["fields"]}
    assert ("place", "place_required") in fields
    unknown = await create_run(
        harness.client,
        payload={**DEFAULT_CREATE_PAYLOAD, "mystery": "SENTINEL-VALUE"},
    )
    assert unknown.status_code == 422
    assert "SENTINEL-VALUE" not in unknown.text
    assert unknown.json()["error"]["code"] == "validation_error"
    # Oversized body rejected safely.
    oversized = await harness.client.post(
        "/api/v2/runs",
        headers={
            "Content-Type": "application/json",
            "Idempotency-Key": new_idempotency_key(),
        },
        content=json.dumps({**DEFAULT_CREATE_PAYLOAD, "objectives": "x" * 70000}),
    )
    assert oversized.status_code == 400
    assert oversized.json()["error"]["code"] == "validation_error"
    # Second active create conflicts with exact envelope.
    conflict = await create_run(harness.client, key=new_idempotency_key())
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "conflict"
    assert conflict.json()["error"]["retryable"] is False
    assert conflict.json()["error"]["recovery_action"] == "resume"
    assert await harness.runtime.repos.runs.get_run(token) is not None


async def test_http_plan_approve_reject_retry_and_pdf_export_routes_end_to_end(
    harness: Harness,
) -> None:
    """C-01: command routes persist decisions, retry links new capability, and PDF route returns application/pdf bytes."""
    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"plan_version": 1}),
    )
    assert approve.status_code == 200
    assert approve.headers["cache-control"] == "no-store"
    await harness.runtime.advance(token)
    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.json()["lifecycle_state"] == "completed"
    report = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report.status_code == 200
    report_id = report.json()["report_id"]
    export_key = new_idempotency_key()
    pdf = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, export_key),
        content=json.dumps({"report_id": report_id, "depth": "deep"}),
    )
    assert pdf.status_code == 200
    assert pdf.headers["content-type"].startswith("application/pdf")
    assert (
        'attachment; filename="sbdc-research-report.pdf"'
        in pdf.headers["content-disposition"]
    )
    assert pdf.headers["cache-control"] == "no-store"
    assert pdf.content.startswith(b"%PDF-1.4")
    replay = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, export_key),
        content=json.dumps({"report_id": report_id, "depth": "deep"}),
    )
    assert replay.status_code == 200
    assert replay.content == pdf.content
    assert len(harness.pdf.payloads) == 1

    # Reject route on a fresh run and retry route after planning failure.
    token2 = await create_run_token(
        harness.client,
        payload={"idea": "Rejected idea.", "place": "York"},
    )
    await harness.runtime.advance(token2)
    reject = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token2, new_idempotency_key()),
        content="",
    )
    assert reject.status_code == 200
    assert reject.json()["lifecycle_state"] == "rejected"
    retry_not_allowed = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(token2, new_idempotency_key()),
        content="",
    )
    assert retry_not_allowed.status_code == 409
    assert retry_not_allowed.json()["error"]["code"] == "invalid_state"

    harness.provider.plan_mode = "provider_error"
    token3 = await create_run_token(
        harness.client,
        payload={"idea": "Planning failure idea.", "place": "Leeds"},
    )
    await harness.runtime.advance(token3)
    failed = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token3)
    )
    assert failed.json()["lifecycle_state"] == "failed"
    assert failed.json()["retry_allowed"] is True
    retry = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(token3, new_idempotency_key()),
        content="",
    )
    assert retry.status_code == 201
    assert retry.json()["retry_of_failed_attempt"] is True
    child = retry.json()["run_id"]
    assert child != token3
    # Per-run in-process maps are released for terminal runs; only the active
    # retry child keeps its anchor.
    assert not harness.runtime.gateway._command_locks
    assert token not in harness.runtime.orchestrator._anchors
    assert token2 not in harness.runtime.orchestrator._anchors
    assert token3 not in harness.runtime.orchestrator._anchors
    assert child in harness.runtime.orchestrator._anchors
    assert not harness.runtime.orchestrator._advance_locks
    assert not harness.runtime.wakeups._events


async def test_unexpected_route_exception_returns_safe_500_envelope_with_security_headers(
    harness: Harness,
) -> None:
    """R-06/NFR7.2: unexpected 500 carries safe envelope, no-store/nosniff headers, and no internals."""

    @harness.app.get("/api/v2/test-unexpected-error")
    async def _unexpected_error() -> dict[str, str]:
        raise RuntimeError("SENTINEL-UNEXPECTED-INTERNAL-DETAIL")

    transport = httpx.ASGITransport(app=harness.app, raise_app_exceptions=False)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://testserver"
    ) as client:
        response = await client.get("/api/v2/test-unexpected-error")
    assert response.status_code == 500
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["error"]["code"] == "internal_error"
    assert body["error"]["retryable"] is True
    assert body["error"]["recovery_action"] == "retry"
    assert "SENTINEL" not in response.text
    assert "Traceback" not in response.text
    records = harness.logger.captured_records()
    assert any(
        record.get("event") == "request_completed" and record.get("status") == 500
        for record in records
    )
    assert "SENTINEL-UNEXPECTED-INTERNAL-DETAIL" not in json.dumps(records, default=str)
