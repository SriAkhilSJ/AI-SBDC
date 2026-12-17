"""Integration tests for coordinated deletion ports, savepoints, concurrent cleanup lock, and admission blocking."""

from __future__ import annotations

import asyncio
import json

from tests.support.harness import (
    DEFAULT_CREATE_PAYLOAD,
    Harness,
    create_run,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


async def _complete(harness: Harness, token: str) -> None:
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200
    await harness.runtime.advance(token)


async def test_cross_unit_deletion_removes_all_owned_rows_with_savepoint_partial_progress(
    harness: Harness,
) -> None:
    """C-18..C-21/NFR2.4: per-category savepoints preserve successful deletions while failing category stays remaining."""
    token = await create_run_token(harness.client)
    await _complete(harness, token)
    # Add a finding/cycle to exercise U4 deletion.
    from app.domain.entities import AuditFinding, ReworkCycle

    now = harness.clock.now_utc()
    existing_claims = await harness.runtime.u3.list_claims(token)
    assert existing_claims
    await harness.runtime.repos.audit.create_finding(
        AuditFinding(
            "af_del",
            token,
            existing_claims[0].claim_id,
            0,
            "unsupported",
            "evidence",
            now,
        )
    )
    await harness.runtime.repos.audit.create_rework_cycle(
        ReworkCycle("rw_del", token, 1, now)
    )
    evidence_repo = harness.runtime.u3._evidence_repo
    original = evidence_repo.delete_evidence

    async def _fail_evidence(*args, **kwargs):
        raise RuntimeError("evidence delete failed")

    evidence_repo.delete_evidence = _fail_evidence  # type: ignore[method-assign]
    key = new_idempotency_key()
    partial = await harness.client.post(
        "/api/v2/runs/delete",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": key},
    )
    assert partial.status_code == 503
    remaining = partial.json()["error"]["remaining_categories"]
    assert set(remaining) == {"evidence", "run", "approvals", "checkpoints", "events"}
    # Earlier categories were preserved as deleted in the same cleanup transaction.
    assert await harness.runtime.repos.plans.get_plan_by_run(token) is None
    assert (
        await harness.runtime.repos.market_executions.list_executions_by_run(token)
        == []
    )
    assert await harness.runtime.repos.tools.list_invocations_by_run(token) == []
    assert await harness.runtime.repos.audit.list_findings_by_run(token) == []
    assert await harness.runtime.repos.audit.list_rework_cycles(token) == []
    assert await harness.runtime.repos.reports.get_report_by_run(token) is None
    assert len(await harness.runtime.repos.evidence.get_evidence_by_run(token)) == 12
    # Run U1 rows remain until every provider completes.
    assert await harness.runtime.repos.runs.get_run(token) is not None

    evidence_repo.delete_evidence = original  # type: ignore[method-assign]
    retried = await harness.client.post(
        "/api/v2/runs/delete",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": key},
    )
    assert retried.status_code == 200
    assert retried.json()["deleted_categories"] == [
        "run",
        "plan",
        "approvals",
        "checkpoints",
        "events",
        "evidence",
        "claims",
        "tool_invocations",
        "worker_executions",
        "audit_findings",
        "rework_cycles",
        "report",
        "report_sections",
        "pdf_exports",
    ]
    assert await harness.runtime.repos.runs.get_run(token) is None


async def test_new_run_admission_blocked_while_deletion_pending_then_allowed_after_completion(
    harness: Harness,
) -> None:
    """BR1.5/BR6.1: deletion-pending records block create admission until cleanup completes; terminal runs don't block."""
    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)
    plan_repo = harness.runtime.u2._plans
    original = plan_repo.delete_by_run

    async def _fail_plan(*args, **kwargs):
        raise RuntimeError("plan delete failed")

    plan_repo.delete_by_run = _fail_plan  # type: ignore[method-assign]
    key = new_idempotency_key()
    partial = await harness.client.post(
        "/api/v2/runs/delete",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": key},
    )
    assert partial.status_code == 503
    assert "plan" in partial.json()["error"]["remaining_categories"]

    blocked = await create_run(
        harness.client,
        payload={**DEFAULT_CREATE_PAYLOAD, "place": "Leeds"},
        key=new_idempotency_key(),
    )
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "conflict"
    assert blocked.json()["error"]["recovery_action"] == "resume"
    assert len(await harness.runtime.repos.runs.list_runs()) == 1

    plan_repo.delete_by_run = original  # type: ignore[method-assign]
    resumed = await harness.client.post(
        "/api/v2/runs/delete",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": key},
    )
    assert resumed.status_code == 200
    created = await create_run(
        harness.client,
        payload={**DEFAULT_CREATE_PAYLOAD, "place": "Leeds"},
        key=new_idempotency_key(),
    )
    assert created.status_code == 201
    assert len(await harness.runtime.repos.runs.list_runs()) == 1


async def test_concurrent_cleanup_waits_on_record_row_lock_and_returns_409_after_lock_timeout(
    harness: Harness,
) -> None:
    """NFR2.4: serialized cleanup uses bounded 5s lock_timeout; waiting delete returns 409 conflict retryable true."""
    token = await create_run_token(harness.client)
    await _complete(harness, token)
    report_repo = harness.runtime.u5._repo
    original = report_repo.delete_pdf_exports

    async def _fail_pdf(*args, **kwargs):
        raise RuntimeError("pdf delete failed")

    report_repo.delete_pdf_exports = _fail_pdf  # type: ignore[method-assign]
    partial = await harness.client.post(
        "/api/v2/runs/delete",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": new_idempotency_key(),
        },
    )
    assert partial.status_code == 503
    report_repo.delete_pdf_exports = original  # type: ignore[method-assign]

    from app.domain.cursor import capability_digest

    digest = capability_digest(harness.settings.cursor_secret, token)
    async with harness.runtime.db.pool.connection() as conn:
        async with conn.transaction():
            await conn.execute(
                "SELECT capability_digest FROM run_deletion_record "
                "WHERE capability_digest = %s FOR UPDATE",
                (digest,),
            )
            started = asyncio.get_event_loop().time()
            response = await harness.client.post(
                "/api/v2/runs/delete",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Idempotency-Key": new_idempotency_key(),
                },
            )
            elapsed = asyncio.get_event_loop().time() - started
    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "conflict"
    assert error["retryable"] is True
    assert error["recovery_action"] == "retry"
    assert elapsed >= 4.5
    # After lock release the same capability can resume cleanup successfully.
    resumed = await harness.client.post(
        "/api/v2/runs/delete",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": new_idempotency_key(),
        },
    )
    assert resumed.status_code == 200
    assert await harness.runtime.repos.runs.get_run(token) is None


async def test_deletion_partial_records_no_secrets_in_logs_and_errors(
    harness: Harness,
) -> None:
    """NFR7.1/NFR7.2/BR4.4: partial deletion envelope/logs are safe and contain no secret/raw input."""
    token = await create_run_token(harness.client)
    await _complete(harness, token)
    evidence_repo = harness.runtime.u3._evidence_repo
    original = evidence_repo.delete_evidence

    async def _fail(*args, **kwargs):
        raise RuntimeError("SENTINEL-DB-INTERNAL-DETAIL")

    evidence_repo.delete_evidence = _fail  # type: ignore[method-assign]
    response = await harness.client.post(
        "/api/v2/runs/delete",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": new_idempotency_key(),
        },
    )
    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "deletion_incomplete"
    assert error["message"]
    assert "SENTINEL" not in response.text
    assert token not in response.text
    blob = json.dumps(harness.logger.captured_records(), default=str)
    assert "SENTINEL-DB-INTERNAL-DETAIL" not in blob
    assert token not in blob
    assert harness.settings.cursor_secret not in blob
    evidence_repo.delete_evidence = original  # type: ignore[method-assign]
