"""Unit tests for coordinated deletion helpers, recovery sweeps, locking, and pending guards (BR6.1, NFR2.4)."""

from __future__ import annotations

from datetime import timedelta

import psycopg
import pytest

from app.domain.entities import (
    DeletionResult,
    IdempotencyRecord,
    RunDeletionRecord,
)
from app.domain.idempotency import OPERATION_CREATE_RUN
from app.domain.cursor import generate_capability
from app.observability.errors import AppError
from app.orchestrator.deletion import ALL_CATEGORIES, ordered_categories
from tests.support.harness import (
    Harness,
    bearer_headers,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


def test_ordered_categories_filters_and_preserves_canonical_delete_result_order() -> (
    None
):
    """C-01 DeleteResult: deleted_categories use canonical enum order and ignore unknown values."""
    assert ordered_categories(reversed(ALL_CATEGORIES)) == list(ALL_CATEGORIES)
    assert ordered_categories(["evidence", "plan", "unknown", "run"]) == [
        "run",
        "plan",
        "evidence",
    ]
    assert ordered_categories([]) == []
    assert set(ALL_CATEGORIES) == {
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
    }


async def test_sweep_expired_purges_old_tombstones_and_idempotency_records(
    harness: Harness,
) -> None:
    """BR6.1/BR5.1: expired completed tombstones and expired idempotency records are purged."""
    repos = harness.runtime.repos
    now = harness.clock.now_utc()
    old = now - timedelta(hours=25)
    tombstone = RunDeletionRecord(
        deletion_id="del_old",
        capability_digest="digest_old",
        run_id=None,
        state="completed",
        deleted_categories=list(ALL_CATEGORIES),
        remaining_categories=[],
        delete_idempotency_key="hash",
        started_at=old,
        updated_at=old,
        completed_at=old,
        purge_after=old + timedelta(hours=24),
    )
    fresh = RunDeletionRecord(
        deletion_id="del_fresh",
        capability_digest="digest_fresh",
        run_id=None,
        state="completed",
        deleted_categories=list(ALL_CATEGORIES),
        remaining_categories=[],
        delete_idempotency_key="hash2",
        started_at=now,
        updated_at=now,
        completed_at=now,
        purge_after=now + timedelta(hours=24),
    )
    await repos.deletions.create(tombstone)
    await repos.deletions.create(fresh)
    await repos.idempotency.save(
        IdempotencyRecord(
            "idem_old",
            OPERATION_CREATE_RUN,
            None,
            "old-key",
            "fp",
            201,
            "{}",
            old,
            old + timedelta(hours=24),
        )
    )
    result = await harness.runtime.deletion.sweep_expired(now)
    assert result == {"tombstones": 1, "idempotency_records": 1}
    assert await repos.deletions.get_by_digest("digest_old") is None
    assert await repos.deletions.get_by_digest("digest_fresh") is not None
    assert await repos.idempotency.get(OPERATION_CREATE_RUN, None, "old-key") is None


async def test_resume_pending_deletions_completes_interrupted_cleanup_and_tombstone(
    harness: Harness,
) -> None:
    """NFR2.4: startup recovery resumes in_progress deletion record by digest through all providers."""
    token = await create_run_token(harness.client)
    now = harness.clock.now_utc()
    from app.domain.cursor import capability_digest

    digest = capability_digest(harness.settings.cursor_secret, token)
    from app.orchestrator.deletion import ALL_CATEGORIES as CATS

    await harness.runtime.repos.runs.update_run_fields(
        token, {"deletion_state": "in_progress", "updated_at": now}
    )
    await harness.runtime.repos.deletions.create(
        RunDeletionRecord(
            deletion_id="del_pending",
            capability_digest=digest,
            run_id=token,
            state="in_progress",
            deleted_categories=[],
            remaining_categories=list(CATS),
            delete_idempotency_key=None,
            started_at=now,
            updated_at=now,
        )
    )
    outcomes = await harness.runtime.deletion.resume_pending_deletions()
    assert outcomes == ["del_pending:completed"]
    assert await harness.runtime.repos.runs.get_run(token) is None
    record = await harness.runtime.repos.deletions.get_by_digest(digest)
    assert record is not None and record.state == "completed" and record.run_id is None
    assert record.deleted_categories == list(CATS)
    # Deleted capability no longer authorizes reads.
    response = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert response.status_code == 401


async def test_deletion_pending_state_blocks_authorization_even_without_run_flag(
    harness: Harness,
) -> None:
    """BR6.1/BR7.7: while a deletion record is pending, non-delete auth returns 409 invalid_state."""
    token = await create_run_token(harness.client)
    now = harness.clock.now_utc()
    from app.domain.cursor import capability_digest

    digest = capability_digest(harness.settings.cursor_secret, token)
    await harness.runtime.repos.deletions.create(
        RunDeletionRecord(
            deletion_id="del_mid",
            capability_digest=digest,
            run_id=token,
            state="incomplete",
            deleted_categories=[],
            remaining_categories=["evidence"],
            delete_idempotency_key=None,
            started_at=now,
            updated_at=now,
        )
    )
    # Run row's deletion_state is still none, but pending deletion record still blocks work.
    response = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "invalid_state"
    with pytest.raises(AppError) as excinfo:
        await harness.runtime.gateway.authorize_bearer(f"Bearer {token}")
    assert excinfo.value.code == "invalid_state"


async def test_deletion_lock_timeout_maps_to_retryable_409_conflict(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    """NFR2.4: concurrent cleanup lock timeout returns 409 conflict retryable true retry and no mutation."""
    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)

    async def _locked(*args, **kwargs):
        raise psycopg.errors.LockNotAvailable("lock timeout")

    monkeypatch.setattr(harness.runtime.deletion, "_cleanup_by_digest", _locked)
    response = await harness.client.post(
        "/api/v2/runs/delete",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": new_idempotency_key(),
        },
    )
    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "conflict"
    assert error["retryable"] is True
    assert error["recovery_action"] == "retry"
    run = await harness.runtime.repos.runs.get_run(token)
    assert run is not None and run.deletion_state == "in_progress"


async def test_deletion_unexpected_cleanup_error_marks_incomplete_and_retry_resumes_to_success(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    """NFR2.4: an aborted cleanup transaction leaves durable revocation and returns uncached 503; retry succeeds."""
    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)
    original = harness.runtime.deletion._cleanup_by_digest

    async def _crash(*args, **kwargs):
        raise RuntimeError("connection aborted SENTINEL")

    monkeypatch.setattr(harness.runtime.deletion, "_cleanup_by_digest", _crash)
    key = new_idempotency_key()
    response = await harness.client.post(
        "/api/v2/runs/delete",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": key},
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "deletion_incomplete"
    assert response.json()["error"]["remaining_categories"]
    run = await harness.runtime.repos.runs.get_run(token)
    assert run is not None and run.deletion_state == "incomplete"

    monkeypatch.setattr(harness.runtime.deletion, "_cleanup_by_digest", original)
    retried = await harness.client.post(
        "/api/v2/runs/delete",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": key},
    )
    assert retried.status_code == 200
    assert retried.json()["status"] == "deleted"
    assert await harness.runtime.repos.runs.get_run(token) is None


class _ToggleDeletePort:
    def __init__(self, *, fail: bool = True) -> None:
        self.fail = fail
        self.target = None

    async def delete_by_run(self, run_id: str) -> DeletionResult:
        if self.fail:
            raise RuntimeError("provider failure")
        assert self.target is not None
        return await self.target.delete_by_run(run_id)


async def test_provider_exception_marks_owned_categories_remaining_and_resume_succeeds(
    base_settings, harness_factory
) -> None:
    """C-18..C-21: provider exception leaves its owned categories remaining; retry with proxy delegate completes."""
    port = _ToggleDeletePort()
    harness: Harness = await harness_factory(delete_port_overrides={"U5": port})
    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200
    await harness.runtime.advance(token)
    key = new_idempotency_key()
    failed = await harness.client.post(
        "/api/v2/runs/delete",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": key},
    )
    assert failed.status_code == 503
    remaining = set(failed.json()["error"]["remaining_categories"])
    assert {"pdf_exports", "report_sections", "report"} <= remaining
    assert "SENTINEL" not in failed.text

    port.fail = False
    port.target = harness.runtime.u5
    retried = await harness.client.post(
        "/api/v2/runs/delete",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": key},
    )
    assert retried.status_code == 200, retried.text
    assert retried.json()["deleted_categories"] == list(ALL_CATEGORIES)
    assert await harness.runtime.repos.runs.get_run(token) is None


async def test_delete_authorization_and_key_validation_in_coordinator(
    harness: Harness,
) -> None:
    """BR6.1: coordinator rejects invalid capability 401, foreign 401, and missing/invalid key 400 without revoking."""
    token = await create_run_token(harness.client)
    coordinator = harness.runtime.deletion
    for capability in (None, "", "short", "A" * 43, generate_capability()):
        with pytest.raises(AppError) as excinfo:
            await coordinator.delete_run(capability, new_idempotency_key())
        assert excinfo.value.code == "unauthorized_run"
        assert excinfo.value.status_code == 401
    with pytest.raises(AppError) as missing_key:
        await coordinator.delete_run(token, None)
    assert (
        missing_key.value.code == "validation_error"
        and missing_key.value.status_code == 400
    )
    with pytest.raises(AppError) as bad_key:
        await coordinator.delete_run(token, "not-a-uuid")
    assert bad_key.value.code == "validation_error"
    run = await harness.runtime.repos.runs.get_run(token)
    assert run is not None and run.deletion_state == "none"
    assert run.lifecycle_state == "submitted"
