"""BDD scenarios for WF-2 minimal planning, approval gate, rejection, retry (US1.3, US1.4, US1.5, US1.6).

Traceability: AC1.3.1-AC1.3.3, AC1.4.2, AC1.4.3, AC1.5.1-AC1.5.4, AC1.6.1, AC1.6.2, AC1.6.4;
AC2.3.1, AC4.2.1; FR3-FR6, FR16, FR17, FR22; NFR2.1-NFR2.3; BR2.1-BR2.4, BR3.1-BR3.4,
BR3.8, BR5.1, BR5.3.
"""

from __future__ import annotations

import json

from app.observability.errors import ALLOWED_RECOVERY_ACTIONS
from tests.support.doubles import ScriptedProvider
from tests.support.harness import (
    Harness,
    bearer_headers,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


async def _advance(harness: Harness, token: str) -> None:
    await harness.runtime.advance(token)


async def test_given_new_run_when_planned_then_dynamic_mandatory_plan_awaits_approval_and_blocks_work(
    harness: Harness,
) -> None:
    """Given a new run, When planning runs, Then dynamic mandatory plan awaits approval and no work starts."""
    payload = {
        "idea": "A Portuguese pastel de nata delivery kitchen for offices.",
        "objectives": "Test lunch demand and local competitors.",
        "constraints": "Two-person team and a small kiosk budget.",
        "place": "Lisbon, Portugal",
    }
    token = await create_run_token(harness.client, payload=payload)
    await _advance(harness, token)

    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.status_code == 200
    body = state.json()
    assert body["lifecycle_state"] == "awaiting_approval"
    assert body["history_status"] == "Awaiting approval"
    assert body["active"] is True
    plan = body["plan"]
    assert plan["plan_version"] == 1
    assert plan["status"] == "awaiting_approval"
    tasks = plan["tasks"]
    assert [task["capability"] for task in tasks] == [
        "market_intelligence",
        "competitor_intelligence",
    ]
    assert [task["sequence"] for task in tasks] == [1, 2]
    # Dynamic context-specific plan, not a fixed sector template.
    plan_text = json.dumps(tasks)
    assert "Lisbon" in plan_text
    assert "pastel de nata" in plan_text
    assert "P1" not in plan_text
    assert "approval" not in body

    # No worker execution, evidence, or report before explicit approval.
    assert harness.provider.plan_calls == 1
    assert harness.provider.synthesis_calls == 0
    assert harness.web.fetch_calls == []
    assert await harness.runtime.u3.read_worker_summary(token) is not None
    executions = await harness.runtime.repos.market_executions.list_executions_by_run(
        token
    )
    assert executions == []
    evidence = await harness.runtime.repos.evidence.get_evidence_by_run(token)
    assert evidence == []
    assert await harness.runtime.u5.get_report(token) is None

    events = await harness.runtime.repos.runs.list_run_events_after(token, 0)
    assert [event.event_type for event in events] == [
        "run_created",
        "planning_started",
        "plan_ready",
    ]
    assert [event.sequence for event in events] == [1, 2, 3]
    plan_ready_payload = json.loads(events[-1].payload_summary)
    assert plan_ready_payload["lifecycle_state"] == "awaiting_approval"
    assert plan_ready_payload["history_status"] == "Awaiting approval"
    assert len(plan_ready_payload["tasks"]) == 2

    checkpoints = await harness.runtime.repos.runs.list_checkpoints(token)
    assert [c.step for c in checkpoints] == [
        "run_created",
        "plan_ready_awaiting_approval",
    ]
    assert len({c.thread_id for c in checkpoints}) == 1
    assert checkpoints[1].completed_steps == ["run_created", "plan_ready:1"]

    # Re-invoking orchestration while awaiting approval is a no-op (no duplicate planning).
    await _advance(harness, token)
    assert harness.provider.plan_calls == 1
    assert harness.provider.synthesis_calls == 0
    assert await harness.runtime.repos.runs.get_event_count(token) == 3


async def test_given_awaiting_plan_when_approved_then_decision_persisted_once_and_worker_start_not_duplicated(
    harness: Harness,
) -> None:
    """Given awaiting plan, When approved, Then one ApprovalDecision persists, plan/run transition, duplicate is idempotent."""
    token = await create_run_token(harness.client)
    await _advance(harness, token)
    key = new_idempotency_key()
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, key),
        content=json.dumps({"plan_version": 1}),
    )
    assert approve.status_code == 200, approve.text
    body = approve.json()
    assert body["lifecycle_state"] == "executing"
    assert body["history_status"] == "In progress"
    assert body["approval"]["decision"] == "approved"
    assert body["approval"]["plan_version"] == 1
    assert approve.headers["cache-control"] == "no-store"

    decision = await harness.runtime.repos.runs.get_approval_decision(token)
    assert decision is not None
    assert decision.decision == "approved" and decision.plan_version == 1
    plan_data = await harness.runtime.u2.read_plan(token)
    assert plan_data is not None and plan_data[0].status == "approved"
    run = await harness.runtime.repos.runs.get_run(token)
    assert run is not None
    assert run.lifecycle_state == "executing"
    assert run.history_status == "In progress"
    assert run.approved_plan_version == 1
    checkpoints = await harness.runtime.repos.runs.list_checkpoints(token)
    assert [c.step for c in checkpoints][-1] == "approval_recorded"
    assert checkpoints[-1].completed_steps[-1] == "approval_recorded:1"

    events = await harness.runtime.repos.runs.list_run_events_after(token, 0)
    assert [e.event_type for e in events] == [
        "run_created",
        "planning_started",
        "plan_ready",
        "plan_approved",
    ]
    approved_payload = json.loads(events[-1].payload_summary)
    assert approved_payload["decision"] == "approved"
    assert approved_payload["lifecycle_state"] == "executing"
    assert approved_payload["history_status"] == "In progress"

    # No worker execution happens before the orchestration step is driven.
    assert harness.provider.synthesis_calls == 0
    assert harness.web.fetch_calls == []

    # Same-key replay returns the original success; different-key duplicate is idempotent.
    replay = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, key),
        content=json.dumps({"plan_version": 1}),
    )
    assert replay.status_code == 200
    assert replay.json() == body

    duplicate = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"plan_version": 1}),
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["approval"]["decision"] == "approved"
    assert duplicate.json()["approval"]["plan_version"] == 1
    assert await harness.runtime.repos.runs.get_event_count(token) == 4
    decision_after = await harness.runtime.repos.runs.get_approval_decision(token)
    assert decision_after is not None
    assert decision_after.approval_id == decision.approval_id
    assert harness.provider.plan_calls == 1
    assert harness.provider.synthesis_calls == 0

    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.json()["approval"]["decision"] == "approved"
    assert state.json()["lifecycle_state"] == "executing"


async def test_given_awaiting_plan_when_approve_with_stale_or_invalid_plan_version_then_conflict_or_422(
    harness: Harness,
) -> None:
    """Given awaiting plan v1, When approve sends plan_version 2 or 0, Then 409 plan_version_conflict or 422."""
    token = await create_run_token(harness.client)
    await _advance(harness, token)
    stale = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"plan_version": 2}),
    )
    assert stale.status_code == 409
    error = stale.json()["error"]
    assert error["code"] == "plan_version_conflict"
    assert error["retryable"] is False
    assert await harness.runtime.repos.runs.get_approval_decision(token) is None
    run = await harness.runtime.repos.runs.get_run(token)
    assert run is not None and run.lifecycle_state == "awaiting_approval"

    invalid = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"plan_version": 0}),
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "validation_error"
    assert {f["field"] for f in invalid.json()["error"]["fields"]} == {"plan_version"}

    unknown = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"plan_version": 1, "extra": True}),
    )
    assert unknown.status_code == 422
    assert unknown.json()["error"]["code"] == "validation_error"

    # Approve without a body is accepted and records v1.
    approved = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="",
    )
    assert approved.status_code == 200
    assert approved.json()["approval"]["plan_version"] == 1


async def test_given_awaiting_plan_when_rejected_then_run_rejected_no_research_no_replan(
    harness: Harness,
) -> None:
    """Given awaiting plan, When rejected, Then rejected terminal with no research/evidence/report/replan."""
    token = await create_run_token(harness.client)
    await _advance(harness, token)
    key = new_idempotency_key()
    rejected = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token, key),
        content="",
    )
    assert rejected.status_code == 200, rejected.text
    body = rejected.json()
    assert body["lifecycle_state"] == "rejected"
    assert body["history_status"] == "Rejected"
    assert body["approval"]["decision"] == "rejected"
    assert body["approval"]["plan_version"] == 1

    decision = await harness.runtime.repos.runs.get_approval_decision(token)
    assert decision is not None and decision.decision == "rejected"
    plan_data = await harness.runtime.u2.read_plan(token)
    assert plan_data is not None and plan_data[0].status == "rejected"
    run = await harness.runtime.repos.runs.get_run(token)
    assert run is not None
    assert run.lifecycle_state == "rejected"
    assert run.history_status == "Rejected"
    assert run.completed_at is not None
    assert run.completion_duration_ms is not None and run.completion_duration_ms >= 0
    checkpoints = await harness.runtime.repos.runs.list_checkpoints(token)
    assert checkpoints[-1].step == "terminal"
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0)
    assert events[-1].event_type == "run_rejected"
    assert json.loads(events[-1].payload_summary)["decision"] == "rejected"

    # Rejection never performs research/evidence/report; advancing does nothing.
    await _advance(harness, token)
    assert harness.provider.synthesis_calls == 0
    assert harness.web.fetch_calls == []
    assert await harness.runtime.repos.evidence.get_evidence_by_run(token) == []
    assert await harness.runtime.u5.get_report(token) is None
    assert await harness.runtime.u3.read_worker_summary(token) is not None

    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.json()["lifecycle_state"] == "rejected"
    assert state.json()["active"] is False
    assert state.json()["report_available"] is False
    assert state.json()["pdf_export_eligible"] is False
    report_response = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report_response.status_code == 409
    state_response = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state_response.status_code == 200

    # Same-key replay returns original success; replanning/rejecting again with a new key is invalid.
    replay = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token, key),
        content="",
    )
    assert replay.status_code == 200 and replay.json() == body
    approve_rejected = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve_rejected.status_code == 409
    assert approve_rejected.json()["error"]["code"] == "invalid_state"
    reject_again = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token, new_idempotency_key()),
        content="",
    )
    assert reject_again.status_code == 409
    assert reject_again.json()["error"]["code"] == "invalid_state"
    assert len(await harness.runtime.repos.runs.list_runs()) == 1


async def test_given_provider_planning_failure_when_driven_then_failed_plan_failed_retry_allowed_and_retry_creates_linked_run(
    harness_factory,
) -> None:
    """Given planning provider failure, When driven, Then failed/plan_failed/retry_allowed and retry links a new run."""
    provider = ScriptedProvider(plan_mode="provider_error")
    harness: Harness = await harness_factory(provider=provider)
    token = await create_run_token(harness.client)
    await _advance(harness, token)
    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.status_code == 200
    body = state.json()
    assert body["lifecycle_state"] == "failed"
    assert body["history_status"] == "Failed"
    assert body["outcome"] == "FAILED"
    assert body["failure_code"] == "plan_failed"
    assert body["failure_stage"] == "planning"
    assert body["failure_reason"]
    assert body["retry_allowed"] is True
    assert body["active"] is False
    assert body["report_available"] is False
    assert body["pdf_export_eligible"] is False

    assert await harness.runtime.repos.runs.get_approval_decision(token) is None
    assert await harness.runtime.u2.read_plan(token) is None
    assert (
        await harness.runtime.repos.market_executions.list_executions_by_run(token)
        == []
    )
    assert await harness.runtime.u5.get_report(token) is None
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0)
    assert [e.event_type for e in events] == [
        "run_created",
        "planning_started",
        "plan_failed",
    ]
    failed_payload = json.loads(events[-1].payload_summary)
    assert failed_payload["failure_code"] == "plan_failed"
    assert failed_payload["retry_allowed"] is True
    checkpoints = await harness.runtime.repos.runs.list_checkpoints(token)
    assert checkpoints[-1].step == "terminal"

    # Failed planning run is terminal and does not block a new linked retry attempt.
    retry_key = new_idempotency_key()
    retry = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(token, retry_key),
        content="",
    )
    assert retry.status_code == 201, retry.text
    retry_body = retry.json()
    assert set(retry_body) == {
        "run_id",
        "lifecycle_state",
        "history_status",
        "created_at",
        "retry_of_failed_attempt",
    }
    assert retry_body["retry_of_failed_attempt"] is True
    assert retry_body["lifecycle_state"] == "submitted"
    assert retry_body["history_status"] == "Planning"
    new_token = retry_body["run_id"]
    assert new_token != token
    new_run = await harness.runtime.repos.runs.get_run(new_token)
    assert new_run is not None
    assert new_run.retry_of_run_id == token
    assert new_run.idea_text == body["inputs"]["idea"]
    assert new_run.place == body["inputs"]["place"]
    old_run = await harness.runtime.repos.runs.get_run(token)
    assert old_run is not None and old_run.lifecycle_state == "failed"
    assert old_run.retry_of_run_id is None

    # Duplicate retry with the same key replays the same new capability and creates no third run.
    replay = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(token, retry_key),
        content="",
    )
    assert replay.status_code == 201
    assert replay.json() == retry_body
    assert len(await harness.runtime.repos.runs.list_runs()) == 2

    # Another retry with a different key is blocked by the active new run (admission guard).
    blocked = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(token, new_idempotency_key()),
        content="",
    )
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "conflict"
    assert blocked.json()["error"]["recovery_action"] == "resume"
    assert len(await harness.runtime.repos.runs.list_runs()) == 2

    # After the provider recovers, the linked new run can plan normally.
    provider.plan_mode = "ok"
    await _advance(harness, new_token)
    new_state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(new_token)
    )
    assert new_state.json()["lifecycle_state"] == "awaiting_approval"
    assert provider.plan_calls == 2


async def test_given_planning_bad_output_or_timeout_when_driven_then_failed_plan_failed_without_work(
    harness_factory,
) -> None:
    """Given invalid planner output/timeout, When driven, Then failed plan_failed, retry_allowed true, no work."""
    for mode in ("bad_output", "timeout", "missing_capability"):
        provider = ScriptedProvider(plan_mode=mode)
        harness: Harness = await harness_factory(provider=provider)
        token = await create_run_token(harness.client)
        await _advance(harness, token)
        state = await harness.client.get(
            "/api/v2/runs/state", headers=bearer_headers(token)
        )
        body = state.json()
        assert body["lifecycle_state"] == "failed", mode
        assert body["failure_code"] == "plan_failed", mode
        assert body["failure_stage"] == "planning", mode
        assert body["retry_allowed"] is True, mode
        assert body["outcome"] == "FAILED", mode
        assert await harness.runtime.repos.runs.get_approval_decision(token) is None
        assert await harness.runtime.u2.read_plan(token) is None
        events = await harness.runtime.repos.runs.list_run_events_after(token, 0)
        assert events[-1].event_type == "plan_failed"
        payload = json.loads(events[-1].payload_summary)
        assert payload["retry_allowed"] is True
        assert payload["retryable"] is (mode == "timeout")
        assert ALLOWED_RECOVERY_ACTIONS  # schema allowlist imported for contract check


async def test_given_awaiting_approval_run_when_retry_requested_then_409_invalid_state(
    harness: Harness,
) -> None:
    """Given a non-failed run, When POST /runs/retry, Then 409 invalid_state and no new run."""
    token = await create_run_token(harness.client)
    await _advance(harness, token)
    retry = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(token, new_idempotency_key()),
        content="",
    )
    assert retry.status_code == 409
    assert retry.json()["error"]["code"] == "invalid_state"
    assert len(await harness.runtime.repos.runs.list_runs()) == 1
