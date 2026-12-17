"""BDD scenarios for WF-8/WF-9 coordinated deletion, tombstones, retention, privacy and reopen reads.

Traceability: AC1.2.2, AC1.2.4, AC1.6.1, AC3.4.3, AC3.4.4, AC3.6.2, AC4.1.2, AC4.3.1, AC4.3.3,
AC4.3.4, AC4.4.2-AC4.4.5, AC4.7.1, AC4.7.3, AC4.7.5; FR2, FR10, FR15, FR19-FR22;
NFR1.1-NFR1.7, NFR2.4, NFR7.1, NFR7.2; BR1.4, BR4.4, BR5.1, BR6.1, BR6.2, BR7.2, BR7.7.
"""

from __future__ import annotations

import json
from dataclasses import replace

from app.domain.cursor import capability_digest, make_cursor
from app.observability.errors import safe_message_for
from app.observability.logging import ALLOWED_LOG_FIELDS
from app.orchestrator.deletion import ALL_CATEGORIES
from tests.support.doubles import DeterministicPdfRenderer, ScriptedProvider
from tests.support.harness import (
    DEFAULT_CREATE_PAYLOAD,
    Harness,
    bearer_headers,
    create_run,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


def _delete_headers(token: str | None, key: str | None) -> dict[str, str]:
    headers: dict[str, str] = {}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    if key is not None:
        headers["Idempotency-Key"] = key
    return headers


async def _complete(harness: Harness, token: str, *, export_pdf: bool = False) -> dict:
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200, approve.text
    await harness.runtime.advance(token)
    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.status_code == 200, state.text
    body = dict(state.json())
    if export_pdf:
        report = await harness.client.get(
            "/api/v2/runs/report", headers=bearer_headers(token)
        )
        assert report.status_code == 200
        export = await harness.client.post(
            "/api/v2/runs/pdf-export",
            headers=json_headers(token, new_idempotency_key()),
            content=json.dumps({"report_id": report.json()["report_id"]}),
        )
        assert export.status_code == 200
    return body


async def test_given_authorized_run_when_deleted_then_all_categories_removed_tombstone_replay_401_non_delete_and_purge(
    harness: Harness, fake_clock
) -> None:
    """Given authorized deletion, When completed, Then all categories are removed, tombstone replays same key and purges after 24h."""
    create_key = new_idempotency_key()
    first = await create_run(harness.client, key=create_key)
    assert first.status_code == 201
    token = first.json()["run_id"]
    state = await _complete(harness, token, export_pdf=True)
    assert state["lifecycle_state"] == "completed"
    assert len(await harness.runtime.repos.runs.list_checkpoints(token)) > 5
    assert (
        len(await harness.runtime.repos.runs.list_run_events_after(token, 0, 100)) > 10
    )

    delete_key = new_idempotency_key()
    deleted = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, delete_key)
    )
    assert deleted.status_code == 200, deleted.text
    body = deleted.json()
    assert body["status"] == "deleted"
    assert body["deleted_categories"] == list(ALL_CATEGORIES)
    assert body["deleted_at"]
    assert deleted.headers["cache-control"] == "no-store"

    # Every run-scoped entity row is gone.
    assert await harness.runtime.repos.runs.get_run(token) is None
    assert await harness.runtime.repos.runs.get_approval_decision(token) is None
    assert await harness.runtime.repos.runs.list_checkpoints(token) == []
    assert await harness.runtime.repos.runs.list_run_events_after(token, 0) == []
    assert await harness.runtime.repos.plans.get_plan_by_run(token) is None
    assert (
        await harness.runtime.repos.market_executions.list_executions_by_run(token)
        == []
    )
    assert (
        await harness.runtime.repos.competitor_executions.list_executions_by_run(token)
        == []
    )
    assert await harness.runtime.repos.tools.list_invocations_by_run(token) == []
    assert await harness.runtime.repos.evidence.get_evidence_by_run(token) == []
    assert await harness.runtime.repos.evidence.get_claims_by_run(token) == []
    assert await harness.runtime.repos.audit.list_findings_by_run(token) == []
    assert await harness.runtime.repos.audit.list_rework_cycles(token) == []
    assert await harness.runtime.repos.reports.get_report_by_run(token) is None
    assert await harness.runtime.repos.reports.list_pdf_exports_by_run(token) == []

    # Run-scoped idempotency records removed; createRun record retained.
    idems = await harness.runtime.repos.idempotency.list_all()
    assert [r.operation for r in idems] == ["createRun"]
    assert idems[0].idempotency_key == create_key

    digest = __import__(
        "app.domain.cursor", fromlist=["capability_digest"]
    ).capability_digest(harness.settings.cursor_secret, token)
    tombstone = await harness.runtime.repos.deletions.get_by_digest(digest)
    assert tombstone is not None
    assert tombstone.state == "completed"
    assert tombstone.run_id is None
    assert tombstone.remaining_categories == []
    assert tombstone.deleted_categories == list(ALL_CATEGORIES)
    assert tombstone.completed_at is not None and tombstone.purge_after is not None
    assert (tombstone.purge_after - tombstone.completed_at).total_seconds() == 24 * 3600
    assert tombstone.delete_idempotency_key is not None
    assert tombstone.delete_idempotency_key != delete_key
    assert tombstone.capability_digest != token
    assert token not in repr(tombstone)
    # In-process per-run state and lock entries are released after deletion completes.
    assert token not in harness.runtime.wakeups._events
    assert token not in harness.runtime.orchestrator._anchors
    assert token not in harness.runtime.orchestrator._advance_locks
    assert not harness.runtime.deletion._command_locks
    assert not harness.runtime.gateway._command_locks

    # Same-key replay within 24h returns the stored 200 success.
    replay = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, delete_key)
    )
    assert replay.status_code == 200
    assert replay.json() == body

    # Any other key on the completed tombstone is 401; all non-delete operations are 401.
    other_key = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, new_idempotency_key())
    )
    assert other_key.status_code == 401
    assert other_key.json()["error"]["code"] == "unauthorized_run"
    for method, path in (
        ("GET", "/api/v2/runs/state"),
        ("GET", "/api/v2/runs/events"),
        ("GET", "/api/v2/runs/evidence"),
        ("GET", "/api/v2/runs/report"),
    ):
        resp = await harness.client.request(
            method, path, headers=_delete_headers(token, None)
        )
        assert resp.status_code == 401, path
        assert resp.json()["error"]["code"] == "unauthorized_run"
        assert token not in resp.text
    for path in (
        "/api/v2/runs/plan/approve",
        "/api/v2/runs/plan/reject",
        "/api/v2/runs/retry",
        "/api/v2/runs/pdf-export",
    ):
        resp = await harness.client.post(
            path, headers=_delete_headers(token, new_idempotency_key()), content="{}"
        )
        assert resp.status_code == 401, path
        assert resp.json()["error"]["code"] == "unauthorized_run"

    # createRun record is retained and replaying it returns the original 201 without resurrecting access.
    create_replay = await create_run(harness.client, key=create_key)
    assert create_replay.status_code == 201
    assert create_replay.json()["run_id"] == token
    assert create_replay.json() == first.json()
    assert await harness.runtime.repos.runs.get_run(token) is None
    assert await harness.runtime.repos.runs.list_runs() == []
    resurrect_check = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert resurrect_check.status_code == 401

    # After 24h the tombstone is purged; same-key delete is now 401 and createRun expires.
    fake_clock.advance(24 * 3600 + 1)
    after_purge = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, delete_key)
    )
    assert after_purge.status_code == 401
    assert after_purge.json()["error"]["code"] == "unauthorized_run"
    assert await harness.runtime.repos.deletions.get_by_digest(digest) is None

    new_create = await create_run(
        harness.client,
        payload={**DEFAULT_CREATE_PAYLOAD, "idea": "A new run after 24h expiry."},
        key=create_key,
    )
    assert new_create.status_code == 201
    assert new_create.json()["run_id"] != token
    assert len(await harness.runtime.repos.runs.list_runs()) == 1


async def test_given_partial_deletion_failure_when_retried_same_key_then_503_not_cached_resume_succeeds(
    harness: Harness,
) -> None:
    """Given a partial category failure, When deleted, Then 503 deletion_incomplete is uncached and same-key retry resumes."""
    token = await create_run_token(harness.client)
    await _complete(harness, token)
    evidence_repo = harness.runtime.u3._evidence_repo
    original_delete_evidence = evidence_repo.delete_evidence

    async def _fail_evidence(*args, **kwargs):
        raise RuntimeError("simulated category failure SENTINEL-DELETE-FAILURE")

    evidence_repo.delete_evidence = _fail_evidence  # type: ignore[method-assign]
    key = new_idempotency_key()
    partial = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, key)
    )
    assert partial.status_code == 503, partial.text
    error = partial.json()["error"]
    assert error["code"] == "deletion_incomplete"
    assert error["retryable"] is True
    assert error["recovery_action"] == "retry_delete"
    assert "evidence" in error["remaining_categories"]
    assert error["remaining_categories"]
    assert partial.headers["cache-control"] == "no-store"

    run_mid = await harness.runtime.repos.runs.get_run(token)
    assert run_mid is not None and run_mid.deletion_state == "incomplete"
    digest = __import__(
        "app.domain.cursor", fromlist=["capability_digest"]
    ).capability_digest(harness.settings.cursor_secret, token)
    record_mid = await harness.runtime.repos.deletions.get_by_digest(digest)
    assert record_mid is not None and record_mid.state == "incomplete"
    assert "evidence" in record_mid.remaining_categories
    assert "worker_executions" in record_mid.deleted_categories

    # While deletion is incomplete, non-delete run operations are 409 invalid_state and do no work.
    events_mid = await harness.runtime.repos.runs.get_event_count(token)
    for path in ("/api/v2/runs/state", "/api/v2/runs/evidence", "/api/v2/runs/report"):
        blocked = await harness.client.get(path, headers=bearer_headers(token))
        assert blocked.status_code == 409, path
        assert blocked.json()["error"]["code"] == "invalid_state"
    for path in (
        "/api/v2/runs/plan/approve",
        "/api/v2/runs/plan/reject",
        "/api/v2/runs/retry",
    ):
        blocked = await harness.client.post(
            path, headers=json_headers(token, new_idempotency_key()), content="{}"
        )
        assert blocked.status_code == 409, path
        assert blocked.json()["error"]["code"] == "invalid_state"
    assert await harness.runtime.repos.runs.get_event_count(token) == events_mid
    assert "SENTINEL-DELETE-FAILURE" not in json.dumps(
        harness.logger.captured_records(), default=str
    )

    # 503 was not cached: same key retries and resumes remaining cleanup to terminal success.
    evidence_repo.delete_evidence = original_delete_evidence  # type: ignore[method-assign]
    retried = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, key)
    )
    assert retried.status_code == 200, retried.text
    assert retried.json()["status"] == "deleted"
    assert retried.json()["deleted_categories"] == list(ALL_CATEGORIES)
    assert await harness.runtime.repos.runs.get_run(token) is None
    assert await harness.runtime.repos.evidence.get_evidence_by_run(token) == []
    tombstone = await harness.runtime.repos.deletions.get_by_digest(digest)
    assert tombstone is not None and tombstone.state == "completed"
    assert tombstone.delete_idempotency_key is not None


async def test_given_incomplete_deletion_when_resumed_with_different_key_then_completed_key_replays_and_old_key_is_401(
    harness: Harness,
) -> None:
    """Given incomplete deletion, When resumed with a different key, Then completing key replays 200 and old key is 401."""
    token = await create_run_token(harness.client)
    await _complete(harness, token, export_pdf=True)
    report_repo = harness.runtime.u5._repo
    original_delete_pdf = report_repo.delete_pdf_exports

    async def _fail_pdf(*args, **kwargs):
        raise RuntimeError("simulated u5 failure")

    report_repo.delete_pdf_exports = _fail_pdf  # type: ignore[method-assign]
    first_key = new_idempotency_key()
    partial = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, first_key)
    )
    assert partial.status_code == 503
    assert partial.json()["error"]["code"] == "deletion_incomplete"
    assert "pdf_exports" in partial.json()["error"]["remaining_categories"]

    report_repo.delete_pdf_exports = original_delete_pdf  # type: ignore[method-assign]
    second_key = new_idempotency_key()
    resumed = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, second_key)
    )
    assert resumed.status_code == 200, resumed.text
    body = resumed.json()
    assert body["deleted_categories"] == list(ALL_CATEGORIES)
    assert len(harness.pdf.payloads) == 1

    replay_second = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, second_key)
    )
    assert replay_second.status_code == 200
    assert replay_second.json() == body
    replay_first = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, first_key)
    )
    assert replay_first.status_code == 401
    assert replay_first.json()["error"]["code"] == "unauthorized_run"


async def test_given_deletion_pending_on_awaiting_run_when_operations_or_drive_attempted_then_blocked_and_no_execution(
    harness: Harness,
) -> None:
    """Given deletion pending revocation, When non-delete operations/drive are attempted, Then 409/no work and no research starts."""
    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)  # awaiting_approval
    plan_repo = harness.runtime.u2._plans
    original_plan_delete = plan_repo.delete_by_run

    async def _fail_plan(*args, **kwargs):
        raise RuntimeError("simulated plan deletion failure")

    plan_repo.delete_by_run = _fail_plan  # type: ignore[method-assign]
    key = new_idempotency_key()
    partial = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, key)
    )
    assert partial.status_code == 503
    assert "plan" in partial.json()["error"]["remaining_categories"]

    events_before = await harness.runtime.repos.runs.get_event_count(token)
    checkpoints_before = len(await harness.runtime.repos.runs.list_checkpoints(token))
    state_blocked = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state_blocked.status_code == 409
    assert state_blocked.json()["error"]["code"] == "invalid_state"
    approve_blocked = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve_blocked.status_code == 409
    assert approve_blocked.json()["error"]["code"] == "invalid_state"
    await harness.runtime.advance(token)
    assert harness.provider.synthesis_calls == 0
    assert harness.web.search_calls == []
    assert await harness.runtime.repos.runs.get_event_count(token) == events_before
    assert (
        len(await harness.runtime.repos.runs.list_checkpoints(token))
        == checkpoints_before
    )
    run_mid = await harness.runtime.repos.runs.get_run(token)
    assert run_mid is not None
    assert run_mid.lifecycle_state == "awaiting_approval"
    assert run_mid.deletion_state == "incomplete"

    # Restore and resume with the same key: revocation cleanup completes and removes the run.
    plan_repo.delete_by_run = original_plan_delete  # type: ignore[method-assign]
    resumed = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, key)
    )
    assert resumed.status_code == 200
    assert await harness.runtime.repos.runs.get_run(token) is None


async def test_given_failed_planning_run_with_linked_retry_child_when_deleted_then_200_and_child_retry_link_cleared(
    harness: Harness,
) -> None:
    """R-02/BR6.1: deleting a failed planning parent with a linked retry child succeeds and clears the child link."""
    harness.provider.plan_mode = "provider_error"
    parent = await create_run_token(harness.client)
    await harness.runtime.advance(parent)
    failed = await harness.runtime.repos.runs.get_run(parent)
    assert failed is not None
    assert failed.lifecycle_state == "failed"
    assert failed.failure_stage == "planning"
    assert failed.retry_allowed is True

    retry = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(parent, new_idempotency_key()),
        content="",
    )
    assert retry.status_code == 201, retry.text
    child = retry.json()["run_id"]
    child_before = await harness.runtime.repos.runs.get_run(child)
    assert child_before is not None
    assert child_before.retry_of_run_id == parent

    deleted = await harness.client.post(
        "/api/v2/runs/delete",
        headers=_delete_headers(parent, new_idempotency_key()),
    )
    assert deleted.status_code == 200, deleted.text
    body = deleted.json()
    assert body["status"] == "deleted"
    assert body["deleted_categories"] == list(ALL_CATEGORIES)
    assert "remaining_categories" not in deleted.text
    assert await harness.runtime.repos.runs.get_run(parent) is None
    child_after = await harness.runtime.repos.runs.get_run(child)
    assert child_after is not None
    assert child_after.retry_of_run_id is None
    assert child_after.lifecycle_state == "submitted"
    assert await harness.runtime.repos.deletions.get_by_run_id(child) is None


async def test_given_two_runs_when_deleted_with_same_idempotency_key_then_both_succeed_with_scoped_tombstones(
    harness: Harness,
) -> None:
    """R-03/BR5.1/BR6.1: the same delete Idempotency-Key value is scoped per run and can delete two different runs."""
    shared_key = new_idempotency_key()
    token1 = await create_run_token(harness.client)
    await harness.runtime.advance(token1)
    reject1 = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token1, new_idempotency_key()),
        content="",
    )
    assert reject1.status_code == 200
    deleted1 = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token1, shared_key)
    )
    assert deleted1.status_code == 200, deleted1.text
    assert deleted1.json()["status"] == "deleted"
    assert deleted1.json()["deleted_categories"] == list(ALL_CATEGORIES)

    token2 = await create_run_token(
        harness.client,
        payload={
            **DEFAULT_CREATE_PAYLOAD,
            "idea": "A second idea deleted with the same client key.",
            "place": "York",
        },
    )
    assert token2 != token1
    await harness.runtime.advance(token2)
    reject2 = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token2, new_idempotency_key()),
        content="",
    )
    assert reject2.status_code == 200
    deleted2 = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token2, shared_key)
    )
    assert deleted2.status_code == 200, deleted2.text
    body2 = deleted2.json()
    assert body2["status"] == "deleted"
    assert body2["deleted_categories"] == list(ALL_CATEGORIES)
    assert await harness.runtime.repos.runs.get_run(token1) is None
    assert await harness.runtime.repos.runs.get_run(token2) is None
    tombstone1 = await harness.runtime.repos.deletions.get_by_digest(
        capability_digest(harness.settings.cursor_secret, token1)
    )
    tombstone2 = await harness.runtime.repos.deletions.get_by_digest(
        capability_digest(harness.settings.cursor_secret, token2)
    )
    assert tombstone1 is not None and tombstone1.state == "completed"
    assert tombstone2 is not None and tombstone2.state == "completed"
    assert tombstone1.delete_idempotency_key == tombstone2.delete_idempotency_key

    # Same-key replay still returns each run's own stored 200 success.
    replay2 = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token2, shared_key)
    )
    assert replay2.status_code == 200
    assert replay2.json() == body2
    replay1 = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token1, shared_key)
    )
    assert replay1.status_code == 200
    assert replay1.json()["status"] == "deleted"


async def test_given_authorized_delete_when_unauthorized_or_invalid_key_then_uniform_401_or_400_no_mutation(
    harness: Harness,
) -> None:
    """Given delete capability/key errors, When delete requested, Then uniform 401/400 and no deletion state changes."""
    token = await create_run_token(harness.client)
    create_key_digest = __import__(
        "app.domain.cursor", fromlist=["capability_digest"]
    ).capability_digest(harness.settings.cursor_secret, token)

    for token_value, key in [
        (None, None),
        (None, new_idempotency_key()),
        ("not a bearer token", new_idempotency_key()),
        ("short", new_idempotency_key()),
        ("A" * 43, new_idempotency_key()),
    ]:
        response = await harness.client.post(
            "/api/v2/runs/delete", headers=_delete_headers(token_value, key)
        )
        assert response.status_code == 401, (token_value, response.text)
        assert response.json()["error"]["code"] == "unauthorized_run"
        assert token not in response.text

    # Valid capability but missing/malformed Idempotency-Key -> 400 validation_error, no revocation.
    missing_key = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, None)
    )
    assert missing_key.status_code == 400
    assert missing_key.json()["error"]["code"] == "validation_error"
    bad_key = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, "not-a-uuid")
    )
    assert bad_key.status_code == 400
    assert bad_key.json()["error"]["code"] == "validation_error"
    run = await harness.runtime.repos.runs.get_run(token)
    assert run is not None
    assert run.lifecycle_state == "submitted"
    assert run.deletion_state == "none"
    assert (
        await harness.runtime.repos.deletions.get_by_digest(create_key_digest) is None
    )
    assert await harness.runtime.repos.runs.get_event_count(token) == 1


async def test_given_incomplete_deletion_across_restart_when_recovered_then_cleanup_completes_and_tombstone_replays(
    harness: Harness, harness_factory, fake_clock
) -> None:
    """Given crash during partial deletion, When startup recovery runs, Then cleanup completes and original key still replays 200."""
    token = await create_run_token(harness.client)
    await _complete(harness, token)
    report_repo = harness.runtime.u5._repo
    original_delete_pdf = report_repo.delete_pdf_exports

    async def _fail_pdf(*args, **kwargs):
        raise RuntimeError("simulated crash failure")

    report_repo.delete_pdf_exports = _fail_pdf  # type: ignore[method-assign]
    key = new_idempotency_key()
    partial = await harness.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, key)
    )
    assert partial.status_code == 503
    report_repo.delete_pdf_exports = original_delete_pdf  # type: ignore[method-assign]
    await harness.aclose()

    recovered: Harness = await harness_factory(
        provider=harness.provider,
        web=harness.web,
        pdf=harness.pdf,
        clock=fake_clock,
    )
    result = await recovered.runtime.recover_startup()
    assert any(item.endswith(":completed") for item in result["deletions"])
    assert await recovered.runtime.repos.runs.get_run(token) is None
    replay = await recovered.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, key)
    )
    assert replay.status_code == 200
    assert replay.json()["deleted_categories"] == list(ALL_CATEGORIES)


async def test_given_rejected_and_stopped_runs_when_reopened_then_authoritative_state_read_only_evidence_no_report_or_pdf(
    harness: Harness, harness_factory
) -> None:
    """Given rejected/stopped runs, When reopened/read, Then authoritative state/reason/evidence returned, no report/PDF, no new work."""
    token_rejected = await create_run_token(harness.client)
    await harness.runtime.advance(token_rejected)
    rejected = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token_rejected, new_idempotency_key()),
        content="",
    )
    assert rejected.status_code == 200
    events_after_reject = await harness.runtime.repos.runs.get_event_count(
        token_rejected
    )
    for _ in range(2):
        state = await harness.client.get(
            "/api/v2/runs/state", headers=bearer_headers(token_rejected)
        )
        assert state.status_code == 200
        body = state.json()
        assert body["lifecycle_state"] == "rejected"
        assert body["history_status"] == "Rejected"
        assert body["active"] is False
        assert body["report_available"] is False
        assert body["pdf_export_eligible"] is False
        assert body["inputs"]["place"] == "Bristol, United Kingdom"
    report_resp = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token_rejected)
    )
    assert report_resp.status_code == 409
    pdf_resp = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token_rejected, new_idempotency_key()),
        content=json.dumps({"report_id": "rep_any"}),
    )
    assert pdf_resp.status_code == 409
    assert pdf_resp.json()["error"]["code"] == "invalid_state"
    evidence_resp = await harness.client.get(
        "/api/v2/runs/evidence", headers=bearer_headers(token_rejected)
    )
    assert evidence_resp.status_code == 200
    assert evidence_resp.json()["items"] == []
    assert (
        await harness.runtime.repos.runs.get_event_count(token_rejected)
        == events_after_reject
    )
    assert harness.provider.synthesis_calls == 0

    stopped_provider = ScriptedProvider(
        synthesis_mode="critical_unsupported", rework_mode="keep"
    )
    stopped_harness: Harness = await harness_factory(provider=stopped_provider)
    token_stopped = await create_run_token(stopped_harness.client)
    state_stopped = await _complete(stopped_harness, token_stopped)
    assert state_stopped["lifecycle_state"] == "stopped_with_limitations"
    events_stopped = await stopped_harness.runtime.repos.runs.get_event_count(
        token_stopped
    )
    web_fetches = len(stopped_harness.web.fetch_calls)
    for _ in range(2):
        reopened = await stopped_harness.client.get(
            "/api/v2/runs/state", headers=bearer_headers(token_stopped)
        )
        assert reopened.status_code == 200
        reopened_body = reopened.json()
        assert reopened_body["outcome"] == "STOPPED_WITH_LIMITATIONS"
        assert reopened_body["failure_code"] == "source_blocked"
        assert reopened_body["failure_stage"] == "auditing"
        assert reopened_body["failure_reason"]
        assert reopened_body["retry_allowed"] is False
        assert reopened_body["report_available"] is False
        assert reopened_body["pdf_export_eligible"] is False
    stopped_evidence = await stopped_harness.client.get(
        "/api/v2/runs/evidence", headers=bearer_headers(token_stopped)
    )
    assert stopped_evidence.status_code == 200
    assert len(stopped_evidence.json()["items"]) == 12
    assert stopped_evidence.json()["items"][0]["source_url"].startswith("https://")
    stopped_report = await stopped_harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token_stopped)
    )
    assert stopped_report.status_code == 409
    stopped_pdf = await stopped_harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token_stopped, new_idempotency_key()),
        content=json.dumps({"report_id": "rep_any"}),
    )
    assert stopped_pdf.status_code == 409
    assert (
        await stopped_harness.runtime.repos.runs.get_event_count(token_stopped)
        == events_stopped
    )
    assert len(stopped_harness.web.fetch_calls) == web_fetches
    assert stopped_harness.provider.synthesis_calls == 2


async def test_given_sensitive_sentinels_and_error_paths_when_responses_and_logs_inspected_then_redacted_no_store_safe_envelope_and_cors(
    base_settings, harness_factory, fake_clock
) -> None:
    """Given seeded secrets/raw input, When requests flow, Then logs/errors are redacted, headers no-store/nosniff, CORS explicit, no cookies."""
    settings = replace(
        base_settings,
        allowed_origin="https://desk.example.com",
        provider_api_key="SENTINEL-PROVIDER-KEY",
        provider_base_url="https://provider.example/v1",
        provider_model="model-sentinel",
        provider_configured=True,
    )
    pdf = DeterministicPdfRenderer(fail=True)
    harness: Harness = await harness_factory(
        settings=settings, pdf=pdf, clock=fake_clock
    )
    sentinel_payload = {
        "idea": "SENTINEL-IDEA-TEXT alpha beta",
        "objectives": "SENTINEL-OBJECTIVES",
        "constraints": "SENTINEL-CONSTRAINTS",
        "place": "SENTINEL-PLACE-TOWN",
    }
    create = await create_run(harness.client, payload=sentinel_payload)
    assert create.status_code == 201
    token = create.json()["run_id"]
    assert create.headers["cache-control"] == "no-store"
    assert create.headers["x-content-type-options"] == "nosniff"
    assert "set-cookie" not in create.headers
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200
    await harness.runtime.advance(token)
    report_resp = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report_resp.status_code == 200
    report_id = report_resp.json()["report_id"]
    failed_export = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"report_id": report_id}),
    )
    assert failed_export.status_code == 503
    assert failed_export.json()["error"]["code"] == "pdf_unavailable"
    assert "SENTINEL" not in failed_export.text
    assert "set-cookie" not in failed_export.headers

    # Validation failure does not echo raw unknown field sentinel.
    invalid = await harness.client.post(
        "/api/v2/runs",
        headers={
            "Content-Type": "application/json",
            "Idempotency-Key": new_idempotency_key(),
        },
        content=json.dumps(
            {**sentinel_payload, "unknown_field": "SENTINEL-UNKNOWN-VALUE"}
        ),
    )
    assert invalid.status_code == 422
    assert "SENTINEL" not in invalid.text
    assert invalid.headers["cache-control"] == "no-store"

    # Authorization failure is uniform and does not echo the invalid capability.
    bad_auth = await harness.client.get(
        "/api/v2/runs/state",
        headers={"Authorization": f"Bearer {'B' * 43}"},
    )
    assert bad_auth.status_code == 401
    assert "B" * 43 not in bad_auth.text
    assert bad_auth.headers["cache-control"] == "no-store"
    assert bad_auth.json()["error"]["message"] == safe_message_for("unauthorized_run")

    # Cursor validation error does not echo cursor/token.
    cursor = make_cursor(harness.settings.cursor_secret, token, 1)
    tampered = cursor[:-1] + ("A" if cursor[-1] != "A" else "B")
    bad_cursor = await harness.client.get(
        "/api/v2/runs/events",
        params={"cursor": tampered},
        headers=bearer_headers(token),
    )
    assert bad_cursor.status_code == 400
    assert tampered not in bad_cursor.text
    assert token not in bad_cursor.text
    assert bad_cursor.headers["cache-control"] == "no-store"

    # Explicit CORS origin only, no wildcard/credentials; disallowed origin gets no allow-origin.
    preflight = await harness.client.options(
        "/api/v2/runs",
        headers={
            "Origin": "https://desk.example.com",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type, Idempotency-Key",
        },
    )
    assert preflight.status_code == 200
    assert (
        preflight.headers.get("access-control-allow-origin")
        == "https://desk.example.com"
    )
    assert preflight.headers.get("access-control-allow-origin") != "*"
    assert preflight.headers.get("access-control-allow-credentials") in (None, "false")
    evil = await harness.client.get(
        "/api/v2/runs/state",
        headers={**bearer_headers(token), "Origin": "https://evil.example.com"},
    )
    assert evil.headers.get("access-control-allow-origin") in (
        None,
        "https://desk.example.com",
    )
    assert evil.headers.get("access-control-allow-origin") != "*"

    # No public health/metrics endpoints; unknown routes use safe V2 envelope.
    for path in (
        "/health",
        "/metrics",
        "/api/v2/health",
        "/api/v2/metrics",
        "/api/v2/runs/accept",
    ):
        missing = await harness.client.get(path)
        assert missing.status_code == 404, path
        assert missing.json()["error"]["code"] == "not_found"

    # Captured logs contain only allowlisted fields and never raw secrets/input/evidence.
    records = harness.logger.captured_records()
    assert records
    for record in records:
        assert set(record) <= ALLOWED_LOG_FIELDS
    blob = json.dumps(records, default=str)
    forbidden_values = [
        token,
        tampered,
        cursor,
        harness.settings.cursor_secret,
        harness.settings.pdf_adapter_secret or "",
        "SENTINEL-PROVIDER-KEY",
        "SENTINEL-IDEA-TEXT",
        "SENTINEL-OBJECTIVES",
        "SENTINEL-CONSTRAINTS",
        "SENTINEL-PLACE-TOWN",
        "SENTINEL-UNKNOWN-VALUE",
        "Traceable evidence excerpt",
        "Traceback",
        'File "',
        "Authorization",
        "Bearer ",
    ]
    for forbidden in forbidden_values:
        if forbidden:
            assert forbidden not in blob, forbidden
    assert any("run_ref" in record for record in records)
