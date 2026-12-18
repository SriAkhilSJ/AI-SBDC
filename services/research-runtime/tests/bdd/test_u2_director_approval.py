"""BDD scenarios for U2 Director planning, validation, atomicity, resume, approval, rejection, retry, and payload redaction.

Traceability: US1.3, US1.4, US1.5, US1.6, US2.1, US4.1, US4.4, US4.6, US4.7;
AC1.3.1-AC1.3.3, AC1.4.1-AC1.4.4, AC1.5.1-AC1.5.4, AC1.6.1-AC1.6.4; FR3-FR6,
FR10, FR16, FR17, FR19, FR20, FR22; BR1.1-BR1.4, BR2.1-BR2.5, BR3.1-BR3.3;
NFR1.8-NFR1.12, NFR2.6-NFR2.10, NFR3.6-NFR3.7, NFR4.8-NFR4.14, NFR5.5-NFR5.7,
NFR7.5-NFR7.8.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any

from app.adapters.provider_gateway import ProviderCallError, ProviderResponse
from app.domain.cursor import capability_digest
from app.domain.entities import PlanTask, ResearchPlan, RunDeletionRecord
from app.domain.payloads import status_payload
from tests.support.harness import (
    Harness,
    bearer_headers,
    create_run_token,
    json_headers,
    new_idempotency_key,
)

RAW_PROVIDER_SENTINEL = "RAW_PROVIDER_OUTPUT_SENTINEL_u2_7f41"
PROVIDER_ERROR_SENTINEL = "PROVIDER_ERROR_SENTINEL_u2_7f41"


class PlanProviderDouble:
    """Deterministic provider double at the external ProviderGateway boundary."""

    def __init__(self, responses: list[str | Exception]) -> None:
        self._responses = list(responses)
        self.plan_calls = 0
        self.messages: list[list[dict[str, str]]] = []

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        model_profile: str = "default",
        response_format: dict[str, Any] | None = None,
        timeout_ms: int | None = None,
        max_attempts: int | None = None,
    ) -> ProviderResponse:
        self.messages.append(messages)
        index = min(self.plan_calls, len(self._responses) - 1)
        self.plan_calls += 1
        response = self._responses[index]
        if isinstance(response, Exception):
            raise response
        return ProviderResponse(text=response, attempts=1)


def _task(title: str, description: str, capability: str) -> dict[str, str]:
    return {
        "title": title,
        "description": description,
        "capability": capability,
    }


def _valid_tasks(
    count: int = 12, *, padded_bounds: bool = False
) -> list[dict[str, str]]:
    tasks: list[dict[str, str]] = []
    for index in range(1, count + 1):
        capability = (
            "market_intelligence" if index % 2 == 1 else "competitor_intelligence"
        )
        title = f"Investigate {capability} area {index}"
        description = (
            f"Derive context-specific evidence for area {index} from the idea, "
            "objectives, constraints, and place."
        )
        if padded_bounds and index == 1:
            title = "  " + ("T" * 200) + "  "
            description = "  " + ("D" * 2000) + "  "
        tasks.append(_task(title, description, capability))
    return tasks


def _plan_json(tasks: list[dict[str, Any]], **extra: Any) -> str:
    payload: dict[str, Any] = {"tasks": tasks}
    payload.update(extra)
    return json.dumps(payload)


async def _advance(harness: Harness, token: str) -> None:
    await harness.runtime.advance(token)


async def _plan_row_counts(harness: Harness, run_id: str) -> tuple[int, int]:
    async with harness.runtime.db.transaction() as conn:
        cur = await conn.execute(
            "SELECT COUNT(*) AS count FROM research_plan WHERE run_id = %s",
            (run_id,),
        )
        row = await cur.fetchone()
        plans = int(row["count"]) if row is not None else 0
        cur = await conn.execute(
            "SELECT COUNT(*) AS count FROM plan_task WHERE plan_id IN "
            "(SELECT plan_id FROM research_plan WHERE run_id = %s)",
            (run_id,),
        )
        row = await cur.fetchone()
        tasks = int(row["count"]) if row is not None else 0
    return plans, tasks


async def _decision_count(harness: Harness, run_id: str) -> int:
    async with harness.runtime.db.transaction() as conn:
        cur = await conn.execute(
            "SELECT COUNT(*) AS count FROM approval_decision WHERE run_id = %s",
            (run_id,),
        )
        row = await cur.fetchone()
        return int(row["count"]) if row is not None else 0


async def _events_by_type(harness: Harness, token: str) -> dict[str, list[Any]]:
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    grouped: dict[str, list[Any]] = {}
    for event in events:
        grouped.setdefault(event.event_type, []).append(event)
    return grouped


async def test_given_new_run_when_planned_with_twelve_tasks_then_valid_trimmed_plan_awaits_approval_without_work(
    harness_factory: Any,
) -> None:
    """Given a new run, When the provider returns 12 dynamic tasks, Then the trimmed 1..12 plan awaits approval and no pre-approval work starts.

    AC1.3.1, AC1.3.2, AC1.3.3, FR3, FR4, BR1.1, BR1.2, BR1.3, BR1.4, NFR1.8, NFR1.10, NFR4.9, NFR4.10, NFR4.13.
    """
    provider_tasks = _valid_tasks(12, padded_bounds=True)
    provider_tasks[1][
        "description"
    ] += " Context: pastel de nata delivery kitchen in Lisbon, Portugal."
    provider_tasks[2][
        "description"
    ] += " Context: pastel de nata delivery kitchen in Lisbon, Portugal."
    provider = PlanProviderDouble([_plan_json(provider_tasks)])
    harness: Harness = await harness_factory(provider=provider)
    payload = {
        "idea": "A Portuguese pastel de nata delivery kitchen for offices.",
        "objectives": "Test lunch demand and local competitors.",
        "constraints": "Two-person team and a small kiosk budget.",
        "place": "Lisbon, Portugal",
    }
    token = await create_run_token(harness.client, payload=payload)
    await _advance(harness, token)

    state_response = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state_response.status_code == 200
    body = state_response.json()
    assert body["lifecycle_state"] == "awaiting_approval"
    assert body["history_status"] == "Awaiting approval"
    assert body["active"] is True
    plan_view = body["plan"]
    assert plan_view["plan_version"] == 1
    assert plan_view["status"] == "awaiting_approval"
    tasks = plan_view["tasks"]
    assert len(tasks) == 12
    assert [task["sequence"] for task in tasks] == list(range(1, 13))
    assert {task["capability"] for task in tasks} == {
        "market_intelligence",
        "competitor_intelligence",
    }
    assert all(task["plan_task_id"].startswith("pt_") for task in tasks)
    assert len({task["plan_task_id"] for task in tasks}) == 12
    assert tasks[0]["title"] == "T" * 200
    assert tasks[0]["description"] == "D" * 2000
    assert all(task["title"] == task["title"].strip() for task in tasks)
    assert all(task["description"] == task["description"].strip() for task in tasks)
    assert all(len(task["title"]) <= 200 for task in tasks)
    assert all(len(task["description"]) <= 2000 for task in tasks)
    plan_json = json.dumps(tasks)
    assert "Lisbon" in plan_json
    assert "pastel de nata" in plan_json
    assert "P1" not in plan_json
    assert "approval" not in body

    assert provider.plan_calls == 1
    assert harness.web.fetch_calls == []
    executions = await harness.runtime.repos.market_executions.list_executions_by_run(
        token
    )
    assert executions == []
    assert await harness.runtime.repos.evidence.get_evidence_by_run(token) == []
    assert await harness.runtime.repos.runs.get_approval_decision(token) is None
    assert await harness.runtime.u5.get_report(token) is None
    assert await _plan_row_counts(harness, token) == (1, 12)

    plan_data = await harness.runtime.u2.read_plan(token)
    assert plan_data is not None
    plan, persisted_tasks = plan_data
    assert plan.plan_version == 1
    assert plan.status == "awaiting_approval"
    assert [task.sequence for task in persisted_tasks] == list(range(1, 13))
    assert all(task.status == "pending" for task in persisted_tasks)

    events = await harness.runtime.repos.runs.list_run_events_after(token, 0)
    assert [event.event_type for event in events] == [
        "run_created",
        "planning_started",
        "plan_ready",
    ]
    plan_ready = json.loads(events[-1].payload_summary)
    assert plan_ready["lifecycle_state"] == "awaiting_approval"
    assert plan_ready["history_status"] == "Awaiting approval"
    assert plan_ready["plan_version"] == 1
    assert len(plan_ready["tasks"]) == 12
    checkpoints = await harness.runtime.repos.runs.list_checkpoints(token)
    assert [checkpoint.step for checkpoint in checkpoints] == [
        "run_created",
        "plan_ready_awaiting_approval",
    ]
    assert checkpoints[-1].completed_steps == ["run_created", "plan_ready:1"]

    # Re-advancing while awaiting approval does not re-plan or duplicate events.
    await _advance(harness, token)
    assert provider.plan_calls == 1
    assert await harness.runtime.repos.runs.get_event_count(token) == 3


async def test_given_provider_invalid_plan_outputs_when_driven_then_terminal_plan_failed_no_rows_or_work(
    harness_factory: Any,
) -> None:
    """Given invalid provider plan outputs, When planning runs, Then each run fails safely with plan_failed and zero plan/task rows.

    AC1.3.1, AC1.3.2, AC1.4.1, AC1.4.2, AC1.4.3, FR3, FR10, FR22,
    BR1.1, BR1.2, BR2.3, BR3.3, NFR1.8, NFR4.9, NFR4.13.
    """
    sentinel = RAW_PROVIDER_SENTINEL
    two_valid = _valid_tasks(2)
    cases: list[tuple[str, str]] = [
        (
            "missing_mandatory_capability",
            _plan_json(
                [
                    _task(
                        "Only market",
                        f"{sentinel} missing competitor capability",
                        "market_intelligence",
                    )
                ]
            ),
        ),
        (
            "p1_capability",
            _plan_json(
                [
                    _task("Market task", f"{sentinel} market", "market_intelligence"),
                    _task("P1 task", f"{sentinel} optional p1", "p1_funding"),
                ]
            ),
        ),
        ("zero_tasks", _plan_json([])),
        (
            "thirteen_tasks",
            _plan_json(
                two_valid
                + [
                    _task(
                        f"Extra task {index}",
                        f"{sentinel} overflow task {index}",
                        (
                            "market_intelligence"
                            if index % 2
                            else "competitor_intelligence"
                        ),
                    )
                    for index in range(3, 14)
                ]
            ),
        ),
        (
            "title_over_200",
            _plan_json(
                [
                    _task(
                        f"{sentinel} " + ("X" * 193),
                        "Description within bounds",
                        "market_intelligence",
                    ),
                    two_valid[1],
                ]
            ),
        ),
        (
            "description_over_2000",
            _plan_json(
                [
                    two_valid[0],
                    _task(
                        "Valid title",
                        f"{sentinel} " + ("Y" * 1995),
                        "competitor_intelligence",
                    ),
                ]
            ),
        ),
        (
            "whitespace_title",
            _plan_json(
                [
                    _task("   ", f"{sentinel} blank title", "market_intelligence"),
                    two_valid[1],
                ]
            ),
        ),
        (
            "whitespace_description",
            _plan_json(
                [
                    _task("Valid title", " \t ", "market_intelligence"),
                    two_valid[1],
                ]
            ),
        ),
        (
            "task_extra_unknown_field",
            _plan_json(
                [
                    _task("Market", f"{sentinel} market", "market_intelligence")
                    | {"sequence": 1, "unexpected": sentinel},
                    two_valid[1] | {"sequence": 2, "unexpected": sentinel},
                ]
            ),
        ),
        (
            "top_level_extra_unknown_field",
            _plan_json(two_valid, unexpected=sentinel),
        ),
        ("non_json", f"not a json object {sentinel}"),
    ]

    for name, raw in cases:
        provider = PlanProviderDouble([raw])
        harness: Harness = await harness_factory(provider=provider)
        token = await create_run_token(harness.client)
        await _advance(harness, token)

        state_response = await harness.client.get(
            "/api/v2/runs/state", headers=bearer_headers(token)
        )
        assert state_response.status_code == 200, name
        body = state_response.json()
        assert body["lifecycle_state"] == "failed", name
        assert body["history_status"] == "Failed", name
        assert body["outcome"] == "FAILED", name
        assert body["failure_code"] == "plan_failed", name
        assert body["failure_stage"] == "planning", name
        assert body["failure_reason"], name
        assert body["retry_allowed"] is True, name
        assert body["active"] is False, name
        assert body["report_available"] is False, name
        assert body["pdf_export_eligible"] is False, name
        assert "plan" not in body, name

        assert await _plan_row_counts(harness, token) == (0, 0), name
        assert await harness.runtime.u2.read_plan(token) is None, name
        assert await harness.runtime.repos.runs.get_approval_decision(token) is None
        assert (
            await harness.runtime.repos.market_executions.list_executions_by_run(token)
            == []
        ), name
        assert await harness.runtime.repos.evidence.get_evidence_by_run(token) == []
        assert await harness.runtime.u5.get_report(token) is None, name
        assert harness.web.fetch_calls == [], name

        events = await harness.runtime.repos.runs.list_run_events_after(token, 0)
        assert [event.event_type for event in events] == [
            "run_created",
            "planning_started",
            "plan_failed",
        ], name
        failed_payload = json.loads(events[-1].payload_summary)
        assert set(failed_payload) == {
            "lifecycle_state",
            "history_status",
            "failure_code",
            "message",
            "retryable",
            "retry_allowed",
        }, name
        assert failed_payload["lifecycle_state"] == "failed", name
        assert failed_payload["history_status"] == "Failed", name
        assert failed_payload["failure_code"] == "plan_failed", name
        assert isinstance(failed_payload["message"], str), name
        assert failed_payload["message"], name
        assert failed_payload["retryable"] is False, name
        assert failed_payload["retry_allowed"] is True, name
        assert sentinel not in json.dumps(failed_payload), name
        assert sentinel not in state_response.text, name
        assert sentinel not in json.dumps(harness.logger.captured_records()), name
        checkpoints = await harness.runtime.repos.runs.list_checkpoints(token)
        assert checkpoints[-1].step == "terminal", name


async def test_given_plan_ready_event_append_fails_after_persistence_when_planned_then_transaction_rolls_back_atomically(
    harness_factory: Any,
    monkeypatch: Any,
) -> None:
    """Given plan_ready append fails after plan/task persistence, When planning runs, Then the shared transaction rolls back with no rows or plan_ready event.

    AC1.3.1, AC1.3.3, AC1.4.3, FR3, FR16, FR22, BR1.3, BR2.3, BR3.2,
    NFR2.6, NFR2.7, NFR2.9, NFR2.10, NFR4.8, NFR4.10, NFR4.11.
    """
    provider = PlanProviderDouble([_plan_json(_valid_tasks(3))])
    harness: Harness = await harness_factory(provider=provider)
    original_append = harness.runtime.event_sink.append

    async def failing_append(
        run_id: str,
        event_type: str,
        payload: dict[str, Any],
        tool_invocation_id: str | None = None,
        conn: Any = None,
    ) -> Any:
        if event_type == "plan_ready":
            raise RuntimeError(f"injected plan_ready failure {PROVIDER_ERROR_SENTINEL}")
        return await original_append(
            run_id,
            event_type,
            payload,
            tool_invocation_id=tool_invocation_id,
            conn=conn,
        )

    monkeypatch.setattr(harness.runtime.event_sink, "append", failing_append)
    token = await create_run_token(harness.client)
    await _advance(harness, token)

    state_response = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state_response.status_code == 200
    body = state_response.json()
    assert body["lifecycle_state"] == "failed"
    assert body["history_status"] == "Failed"
    assert body["failure_code"] == "plan_failed"
    assert body["failure_stage"] == "planning"
    assert body["retry_allowed"] is True
    assert "plan" not in body
    assert PROVIDER_ERROR_SENTINEL not in state_response.text
    assert PROVIDER_ERROR_SENTINEL not in json.dumps(harness.logger.captured_records())
    rollback_events = await harness.runtime.repos.runs.list_run_events_after(token, 0)
    assert PROVIDER_ERROR_SENTINEL not in json.dumps(
        [event.payload_summary for event in rollback_events]
    )

    assert await _plan_row_counts(harness, token) == (0, 0)
    assert await harness.runtime.u2.read_plan(token) is None
    assert await harness.runtime.repos.runs.get_approval_decision(token) is None
    assert (
        await harness.runtime.repos.market_executions.list_executions_by_run(token)
        == []
    )
    assert harness.web.fetch_calls == []
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0)
    assert [event.event_type for event in events] == [
        "run_created",
        "planning_started",
        "plan_failed",
    ]
    grouped_events = await _events_by_type(harness, token)
    assert grouped_events.get("plan_ready", []) == []
    checkpoints = await harness.runtime.repos.runs.list_checkpoints(token)
    assert [checkpoint.step for checkpoint in checkpoints] == [
        "run_created",
        "terminal",
    ]


async def test_given_committed_plan_with_run_still_planning_when_resumed_then_completes_once_without_provider_call_or_duplicates(
    harness: Harness,
) -> None:
    """Given a committed awaiting plan on a planning run, When resumed twice, Then one transition/checkpoint/plan_ready exists and no provider call or plan_failed occurs.

    AC1.4.4, AC1.5.1, AC1.5.4, FR4, FR16, BR1.3, BR2.1, BR3.2,
    NFR1.9, NFR1.11, NFR2.6, NFR2.7, NFR2.9, NFR4.8, NFR4.14, NFR7.6, NFR7.8.
    """
    token = await create_run_token(harness.client)
    now = harness.clock.now_utc()
    plan = ResearchPlan(
        plan_id="plan_resume_u2",
        run_id=token,
        plan_version=1,
        status="awaiting_approval",
        created_at=now,
    )
    tasks = [
        PlanTask(
            plan_task_id="pt_resume_u2_1",
            plan_id=plan.plan_id,
            title="Market intelligence for local demand",
            description="Assess demand for the submitted idea in the given place.",
            capability="market_intelligence",
            sequence=1,
            status="pending",
        ),
        PlanTask(
            plan_task_id="pt_resume_u2_2",
            plan_id=plan.plan_id,
            title="Competitor intelligence for local alternatives",
            description="Map local competitors and alternatives for the submitted idea.",
            capability="competitor_intelligence",
            sequence=2,
            status="pending",
        ),
    ]
    async with harness.runtime.db.transaction():
        await harness.runtime.repos.runs.transition_run(
            token,
            "planning",
            expected_state="submitted",
            fields={"updated_at": now},
        )
        await harness.runtime.u2.repository.create_plan(plan, tasks)
        await harness.runtime.event_sink.append(
            token,
            "planning_started",
            status_payload("planning", "Planning", "Planning started."),
        )

    await _advance(harness, token)

    state_response = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state_response.status_code == 200
    body = state_response.json()
    assert body["lifecycle_state"] == "awaiting_approval"
    assert body["history_status"] == "Awaiting approval"
    assert body["plan"]["plan_version"] == 1
    assert body["plan"]["status"] == "awaiting_approval"
    assert body["plan"]["tasks"] == [
        {
            "plan_task_id": "pt_resume_u2_1",
            "title": "Market intelligence for local demand",
            "description": "Assess demand for the submitted idea in the given place.",
            "capability": "market_intelligence",
            "sequence": 1,
        },
        {
            "plan_task_id": "pt_resume_u2_2",
            "title": "Competitor intelligence for local alternatives",
            "description": "Map local competitors and alternatives for the submitted idea.",
            "capability": "competitor_intelligence",
            "sequence": 2,
        },
    ]
    assert harness.provider.plan_calls == 0
    assert harness.provider.synthesis_calls == 0
    assert harness.web.fetch_calls == []
    assert await _plan_row_counts(harness, token) == (1, 2)

    grouped = await _events_by_type(harness, token)
    assert "plan_failed" not in grouped
    assert len(grouped.get("plan_ready", [])) == 1
    payload = json.loads(grouped["plan_ready"][0].payload_summary)
    assert payload["lifecycle_state"] == "awaiting_approval"
    assert payload["history_status"] == "Awaiting approval"
    assert payload["plan_version"] == 1
    assert len(payload["tasks"]) == 2

    checkpoints = await harness.runtime.repos.runs.list_checkpoints(token)
    plan_ready_checkpoints = [
        checkpoint
        for checkpoint in checkpoints
        if checkpoint.step == "plan_ready_awaiting_approval"
    ]
    assert len(plan_ready_checkpoints) == 1
    assert "plan_ready:1" in plan_ready_checkpoints[0].completed_steps

    events_before = await harness.runtime.repos.runs.get_event_count(token)
    checkpoints_before = len(checkpoints)
    await _advance(harness, token)
    assert await harness.runtime.repos.runs.get_event_count(token) == events_before
    assert (
        len(await harness.runtime.repos.runs.list_checkpoints(token))
        == checkpoints_before
    )
    assert await _plan_row_counts(harness, token) == (1, 2)
    assert harness.provider.plan_calls == 0


async def test_given_awaiting_plan_when_approve_and_reject_race_then_single_decision_and_duplicate_approve_replays(
    harness: Harness,
) -> None:
    """Given an awaiting plan, When approve races reject, Then exactly one decision persists and duplicate approvals replay without a second decision.

    AC1.5.1, AC1.5.2, AC1.5.3, AC1.5.4, AC1.6.1, AC1.6.4, FR4, FR5, FR16, FR17,
    BR2.1, BR2.2, BR2.5, NFR1.9, NFR2.6, NFR2.8, NFR3.6, NFR3.7, NFR4.14, NFR7.6, NFR7.8.
    """
    token = await create_run_token(harness.client)
    await _advance(harness, token)
    approve_key = new_idempotency_key()
    reject_key = new_idempotency_key()
    approve_response, reject_response = await asyncio.gather(
        harness.client.post(
            "/api/v2/runs/plan/approve",
            headers=json_headers(token, approve_key),
            content=json.dumps({"plan_version": 1}),
        ),
        harness.client.post(
            "/api/v2/runs/plan/reject",
            headers=json_headers(token, reject_key),
            content="",
        ),
    )
    assert sorted([approve_response.status_code, reject_response.status_code]) == [
        200,
        409,
    ]
    loser = reject_response if approve_response.status_code == 200 else approve_response
    assert loser.status_code == 409
    assert loser.json()["error"]["code"] == "invalid_state"
    assert loser.json()["error"]["retryable"] is False

    decision = await harness.runtime.repos.runs.get_approval_decision(token)
    assert decision is not None
    assert decision.plan_version == 1
    assert await _decision_count(harness, token) == 1
    plan_data = await harness.runtime.u2.read_plan(token)
    assert plan_data is not None
    run = await harness.runtime.repos.runs.get_run(token)
    assert run is not None
    checkpoints = await harness.runtime.repos.runs.list_checkpoints(token)
    approval_checkpoints = [
        checkpoint
        for checkpoint in checkpoints
        if checkpoint.step == "approval_recorded"
    ]
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0)
    approved_events = [event for event in events if event.event_type == "plan_approved"]
    rejected_events = [event for event in events if event.event_type == "run_rejected"]
    if decision.decision == "approved":
        assert approve_response.status_code == 200
        assert body_status(approve_response) == ("executing", "In progress")
        assert plan_data[0].status == "approved"
        assert run.lifecycle_state == "executing"
        assert run.history_status == "In progress"
        assert len(approval_checkpoints) == 1
        assert len(approved_events) == 1
        assert rejected_events == []
        await _assert_duplicate_approve_replays(
            harness, token, approve_key, approve_response.json()
        )
        assert await _decision_count(harness, token) == 1
        assert (
            len(
                [
                    event
                    for event in await harness.runtime.repos.runs.list_run_events_after(
                        token, 0
                    )
                    if event.event_type == "plan_approved"
                ]
            )
            == 1
        )
    else:
        assert reject_response.status_code == 200
        assert body_status(reject_response) == ("rejected", "Rejected")
        assert plan_data[0].status == "rejected"
        assert run.lifecycle_state == "rejected"
        assert run.history_status == "Rejected"
        assert approval_checkpoints == []
        assert approved_events == []
        assert len(rejected_events) == 1

        token2 = await create_run_token(harness.client)
        await _advance(harness, token2)
        key2 = new_idempotency_key()
        first = await harness.client.post(
            "/api/v2/runs/plan/approve",
            headers=json_headers(token2, key2),
            content=json.dumps({"plan_version": 1}),
        )
        assert first.status_code == 200
        await _assert_duplicate_approve_replays(harness, token2, key2, first.json())
        assert await _decision_count(harness, token2) == 1
        events2 = await harness.runtime.repos.runs.list_run_events_after(token2, 0)
        assert (
            len([event for event in events2 if event.event_type == "plan_approved"])
            == 1
        )

    # Neither race performer starts worker execution in-process before driving.
    executions = await harness.runtime.repos.market_executions.list_executions_by_run(
        token
    )
    assert executions == []


def body_status(response: Any) -> tuple[str, str]:
    body = response.json()
    return str(body["lifecycle_state"]), str(body["history_status"])


async def _assert_duplicate_approve_replays(
    harness: Harness,
    token: str,
    key: str,
    first_body: dict[str, Any],
) -> None:
    replay = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, key),
        content=json.dumps({"plan_version": 1}),
    )
    assert replay.status_code == 200
    assert replay.json() == first_body
    duplicate = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"plan_version": 1}),
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["approval"]["decision"] == "approved"
    assert duplicate.json()["approval"]["plan_version"] == 1


async def test_given_failed_planning_run_when_retried_then_deletion_pending_active_run_and_replay_semantics_hold(
    harness_factory: Any,
) -> None:
    """Given a failed planning run, When retry is requested under deletion, active-run, non-failed, and replay conditions, Then 409 invalid_state/conflict or the same new run results.

    AC1.4.1, AC1.4.2, AC1.4.3, AC1.4.4, FR3, FR16, FR17, FR22,
    BR2.3, BR2.4, NFR2.6, NFR2.8, NFR4.12, NFR4.14, NFR5.5, NFR7.5.
    """
    provider = PlanProviderDouble(
        [
            ProviderCallError(
                "provider_unavailable",
                retryable=True,
                recovery_action="retry",
            ),
            _plan_json(_valid_tasks(2)),
        ]
    )
    harness: Harness = await harness_factory(provider=provider)
    token = await create_run_token(harness.client)
    await _advance(harness, token)
    failed_run = await harness.runtime.repos.runs.get_run(token)
    assert failed_run is not None
    assert failed_run.lifecycle_state == "failed"
    assert failed_run.failure_stage == "planning"

    # Target-run deletion in_progress blocks retry with 409 invalid_state.
    await harness.runtime.repos.runs.update_run_fields(
        token, {"deletion_state": "in_progress"}
    )
    in_progress_retry = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(token, new_idempotency_key()),
        content="",
    )
    assert in_progress_retry.status_code == 409
    assert in_progress_retry.json()["error"]["code"] == "invalid_state"
    await harness.runtime.repos.runs.update_run_fields(
        token, {"deletion_state": "none"}
    )

    # Target-run deletion record incomplete also blocks retry with 409 invalid_state.
    now = harness.clock.now_utc()
    deletion_record = await harness.runtime.repos.deletions.create(
        RunDeletionRecord(
            deletion_id=f"del_u2_{uuid.uuid4().hex}",
            capability_digest=capability_digest(harness.settings.cursor_secret, token),
            run_id=token,
            state="incomplete",
            deleted_categories=[],
            remaining_categories=["plan"],
            delete_idempotency_key=None,
            started_at=now,
            updated_at=now,
        )
    )
    incomplete_retry = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(token, new_idempotency_key()),
        content="",
    )
    assert incomplete_retry.status_code == 409
    assert incomplete_retry.json()["error"]["code"] == "invalid_state"
    await harness.runtime.repos.deletions.delete_by_id(deletion_record.deletion_id)

    # Another active run blocks retry with 409 conflict recovery_action resume.
    active_token = await create_run_token(harness.client)
    conflict_retry = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(token, new_idempotency_key()),
        content="",
    )
    assert conflict_retry.status_code == 409
    error = conflict_retry.json()["error"]
    assert error["code"] == "conflict"
    assert error["retryable"] is False
    assert error["recovery_action"] == "resume"

    # Non-planning-failed (active awaiting approval) run cannot be retried.
    await _advance(harness, active_token)
    active_state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(active_token)
    )
    assert active_state.json()["lifecycle_state"] == "awaiting_approval"
    not_failed_retry = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(active_token, new_idempotency_key()),
        content="",
    )
    assert not_failed_retry.status_code == 409
    assert not_failed_retry.json()["error"]["code"] == "invalid_state"

    # Make the active run terminal (rejected), then retry succeeds and same-key replays.
    reject = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(active_token, new_idempotency_key()),
        content="",
    )
    assert reject.status_code == 200
    retry_key = new_idempotency_key()
    retry = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(token, retry_key),
        content="",
    )
    assert retry.status_code == 201, retry.text
    retry_body = retry.json()
    assert retry_body["lifecycle_state"] == "submitted"
    assert retry_body["history_status"] == "Planning"
    assert retry_body["retry_of_failed_attempt"] is True
    new_token = retry_body["run_id"]
    assert new_token != token
    assert new_token != active_token
    new_run = await harness.runtime.repos.runs.get_run(new_token)
    assert new_run is not None
    assert new_run.retry_of_run_id == token
    assert new_run.idea_text == failed_run.idea_text
    assert new_run.objectives == failed_run.objectives
    assert new_run.constraints == failed_run.constraints
    assert new_run.place == failed_run.place
    failed_after = await harness.runtime.repos.runs.get_run(token)
    assert failed_after is not None
    assert failed_after.lifecycle_state == "failed"
    assert failed_after.failure_code == "plan_failed"
    assert failed_after.retry_of_run_id is None

    replay = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(token, retry_key),
        content="",
    )
    assert replay.status_code == 201
    assert replay.json() == retry_body
    assert len(await harness.runtime.repos.runs.list_runs()) == 3
    assert provider.plan_calls == 2


async def test_given_u2_planning_and_approval_events_when_inspected_then_c01_s02_payloads_exact_and_logs_redacted(
    harness_factory: Any,
) -> None:
    """Given U2 planning/approval/rejection/failure events, When inspected, Then C-01/S-02 payload fields are exact and secrets/raw output never leak.

    AC1.3.2, AC1.3.3, AC1.4.3, AC1.5.2, AC1.6.2, FR4, FR5, FR6, FR19, BR2.1,
    BR2.2, BR2.3, BR3.3, NFR1.8, NFR1.10, NFR1.12, NFR2.7, NFR4.8, NFR4.10,
    NFR4.13, NFR7.5, NFR7.6, NFR7.7, NFR7.8.
    """
    payload = {
        "idea": "A neighbourhood bicycle repair subscription for commuters.",
        "objectives": "Estimate demand and map local repair competitors.",
        "constraints": "One mechanic and a small workshop budget.",
        "place": "Porto, Portugal",
    }
    harness_failure: Harness = await harness_factory(
        provider=PlanProviderDouble([f"not-json {RAW_PROVIDER_SENTINEL}"])
    )
    token_failure = await create_run_token(harness_failure.client, payload=payload)
    await _advance(harness_failure, token_failure)

    failure_state = await harness_failure.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token_failure)
    )
    assert failure_state.status_code == 200
    assert failure_state.json()["lifecycle_state"] == "failed"
    failure_events = await harness_failure.runtime.repos.runs.list_run_events_after(
        token_failure, 0
    )
    assert failure_events[-1].event_type == "plan_failed"
    failed_payload = json.loads(failure_events[-1].payload_summary)
    assert set(failed_payload) == {
        "lifecycle_state",
        "history_status",
        "failure_code",
        "message",
        "retryable",
        "retry_allowed",
    }
    assert failed_payload["lifecycle_state"] == "failed"
    assert failed_payload["history_status"] == "Failed"
    assert failed_payload["failure_code"] == "plan_failed"
    assert failed_payload["retryable"] is False
    assert failed_payload["retry_allowed"] is True
    assert RAW_PROVIDER_SENTINEL not in json.dumps(failed_payload)
    assert RAW_PROVIDER_SENTINEL not in failure_state.text

    provider_reject = PlanProviderDouble([_plan_json(_valid_tasks(3))])
    harness_reject: Harness = await harness_factory(provider=provider_reject)
    token_reject = await create_run_token(harness_reject.client, payload=payload)
    await _advance(harness_reject, token_reject)
    reject_events = await harness_reject.runtime.repos.runs.list_run_events_after(
        token_reject, 0
    )
    assert [event.event_type for event in reject_events] == [
        "run_created",
        "planning_started",
        "plan_ready",
    ]
    plan_ready_payload = json.loads(reject_events[-1].payload_summary)
    assert set(plan_ready_payload) == {
        "lifecycle_state",
        "history_status",
        "plan_version",
        "tasks",
    }
    assert plan_ready_payload["lifecycle_state"] == "awaiting_approval"
    assert plan_ready_payload["history_status"] == "Awaiting approval"
    assert plan_ready_payload["plan_version"] == 1
    plan_data = await harness_reject.runtime.u2.read_plan(token_reject)
    assert plan_data is not None
    persisted_plan, persisted_tasks = plan_data
    assert len(plan_ready_payload["tasks"]) == 3
    for index, task_payload in enumerate(plan_ready_payload["tasks"]):
        assert set(task_payload) == {
            "plan_task_id",
            "title",
            "description",
            "capability",
            "sequence",
        }
        assert task_payload == {
            "plan_task_id": persisted_tasks[index].plan_task_id,
            "title": persisted_tasks[index].title,
            "description": persisted_tasks[index].description,
            "capability": persisted_tasks[index].capability,
            "sequence": persisted_tasks[index].sequence,
        }

    assert len(provider_reject.messages) == 1
    messages = provider_reject.messages[0]
    assert [message["role"] for message in messages] == ["system", "user"]
    user_content = json.loads(messages[1]["content"])
    assert set(user_content) == {"task", "idea", "objectives", "constraints", "place"}
    assert user_content == {
        "task": "plan",
        "idea": payload["idea"],
        "objectives": payload["objectives"],
        "constraints": payload["constraints"],
        "place": payload["place"],
    }
    prompt_blob = json.dumps(messages)
    assert token_reject not in prompt_blob
    assert harness_reject.settings.cursor_secret not in prompt_blob
    assert harness_reject.settings.pdf_adapter_secret not in prompt_blob

    reject_response = await harness_reject.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token_reject, new_idempotency_key()),
        content="",
    )
    assert reject_response.status_code == 200
    rejected_events = await harness_reject.runtime.repos.runs.list_run_events_after(
        token_reject, 0
    )
    assert rejected_events[-1].event_type == "run_rejected"
    rejected_payload = json.loads(rejected_events[-1].payload_summary)
    assert set(rejected_payload) == {
        "decision",
        "decided_at",
        "plan_version",
        "lifecycle_state",
        "history_status",
    }
    assert rejected_payload["decision"] == "rejected"
    assert rejected_payload["plan_version"] == persisted_plan.plan_version
    assert rejected_payload["lifecycle_state"] == "rejected"
    assert rejected_payload["history_status"] == "Rejected"
    assert rejected_payload["decided_at"]

    post_rejection_approve = await harness_reject.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token_reject, new_idempotency_key()),
        content=json.dumps({"plan_version": 1}),
    )
    assert post_rejection_approve.status_code == 409
    assert post_rejection_approve.json()["error"]["code"] == "invalid_state"
    assert token_reject not in post_rejection_approve.text
    assert RAW_PROVIDER_SENTINEL not in post_rejection_approve.text

    provider_approve = PlanProviderDouble([_plan_json(_valid_tasks(2))])
    harness_approve: Harness = await harness_factory(provider=provider_approve)
    token_approve = await create_run_token(harness_approve.client, payload=payload)
    await _advance(harness_approve, token_approve)
    approve_response = await harness_approve.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token_approve, new_idempotency_key()),
        content=json.dumps({"plan_version": 1}),
    )
    assert approve_response.status_code == 200
    approved_events = await harness_approve.runtime.repos.runs.list_run_events_after(
        token_approve, 0
    )
    assert approved_events[-1].event_type == "plan_approved"
    approved_payload = json.loads(approved_events[-1].payload_summary)
    assert set(approved_payload) == {
        "decision",
        "decided_at",
        "plan_version",
        "lifecycle_state",
        "history_status",
    }
    assert approved_payload["decision"] == "approved"
    assert approved_payload["plan_version"] == 1
    assert approved_payload["lifecycle_state"] == "executing"
    assert approved_payload["history_status"] == "In progress"
    assert approved_payload["decided_at"]
    assert (
        approve_response.json()["approval"]["decided_at"]
        == approved_payload["decided_at"]
    )

    all_logs = (
        harness_failure.logger.captured_records()
        + harness_reject.logger.captured_records()
        + harness_approve.logger.captured_records()
    )
    logs_blob = json.dumps(all_logs)
    all_event_blob = json.dumps(
        [
            event.payload_summary
            for harness_obj, token in (
                (harness_failure, token_failure),
                (harness_reject, token_reject),
                (harness_approve, token_approve),
            )
            for event in await harness_obj.runtime.repos.runs.list_run_events_after(
                token, 0
            )
        ]
    )
    forbidden_values = [
        token_failure,
        token_reject,
        token_approve,
        harness_failure.settings.cursor_secret,
        harness_reject.settings.cursor_secret,
        harness_approve.settings.cursor_secret,
        harness_failure.settings.pdf_adapter_secret,
        harness_reject.settings.pdf_adapter_secret,
        harness_approve.settings.pdf_adapter_secret,
        RAW_PROVIDER_SENTINEL,
        PROVIDER_ERROR_SENTINEL,
    ]
    for value in forbidden_values:
        assert value not in logs_blob
        assert value not in all_event_blob
