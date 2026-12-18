"""Deterministic U2 Director unit tests: strict validation, candidate/prompt privacy, deletion, approval/retry contracts.

Traceability: US1.3, US1.4, US1.5, US1.6, US4.1, US4.4, US4.7;
AC1.3.1-AC1.3.3, AC1.4.1-AC1.4.4, AC1.5.1-AC1.5.4, AC1.6.4; FR3-FR6, FR10,
FR16, FR17, FR19, FR20, FR22; BR1.1-BR1.4, BR2.1-BR2.5, BR3.1-BR3.3;
NFR1.8-NFR1.12, NFR2.6-NFR2.10, NFR4.8-NFR4.14, NFR7.5-NFR7.8.
"""

from __future__ import annotations

import json
import math
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any

import pytest

from app.adapters.provider_gateway import ProviderCallError, ProviderResponse
from app.adapters.u2_skeleton import (
    PlanOutputError,
    U2Planner,
    build_planning_messages,
    parse_json_object,
    validate_persisted_plan,
    validate_plan_output,
)
from app.domain.entities import (
    DeletionResult,
    PlanTask,
    ResearchPlan,
    ResearchRun,
)
from tests.support.doubles import FakeClock
from tests.support.harness import (
    Harness,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


def _task(title: str, description: str, capability: str) -> dict[str, Any]:
    return {"title": title, "description": description, "capability": capability}


def _tasks(count: int) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for index in range(1, count + 1):
        capability = (
            "market_intelligence" if index % 2 == 1 else "competitor_intelligence"
        )
        result.append(
            _task(
                f"Task {index}",
                f"Context-specific investigation {index}",
                capability,
            )
        )
    return result


def _two_valid() -> list[dict[str, Any]]:
    return _tasks(2)


def _plan_json(tasks: list[dict[str, Any]], **extra: Any) -> str:
    payload: dict[str, Any] = {"tasks": tasks}
    payload.update(extra)
    return json.dumps(payload)


class _Provider:
    """Deterministic external ProviderGateway double."""

    def __init__(self, responses: list[str | Exception]) -> None:
        self._responses = list(responses)
        self.calls = 0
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
        index = min(self.calls, len(self._responses) - 1)
        self.calls += 1
        response = self._responses[index]
        if isinstance(response, Exception):
            raise response
        return ProviderResponse(text=response, attempts=1)


class _ExplodingDb:
    def transaction(self) -> Any:
        raise AssertionError(
            "generate_plan_candidate must not open a database transaction"
        )

    @asynccontextmanager
    async def transaction_context(self) -> AsyncIterator[Any]:
        raise AssertionError("unused")
        yield  # pragma: no cover


class _NoWriteDb:
    def __init__(self) -> None:
        self.transactions = 0

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[Any]:
        self.transactions += 1
        yield object()

    @asynccontextmanager
    async def use_connection(self, conn: Any = None) -> AsyncIterator[Any]:
        if conn is not None:
            yield conn
            return
        self.transactions += 1
        yield object()


class _DeletingPlanRepo:
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def delete_by_run(self, run_id: str, conn: Any = None) -> DeletionResult:
        self.calls.append(run_id)
        if len(self.calls) == 1:
            raise RuntimeError("SENTINEL_REPO_FAILURE_DO_NOT_LEAK")
        if len(self.calls) == 2:
            return DeletionResult(
                unit="U2-ResearchPlanner",
                deleted_categories=[],
                remaining_categories=["plan"],
                complete=False,
                error="Plan deletion failed.",
            )
        return DeletionResult(
            unit="U2-ResearchPlanner",
            deleted_categories=["plan"],
            remaining_categories=[],
            complete=True,
        )


def test_strict_validation_accepts_twelve_tasks_and_rejects_thirteen() -> None:
    """AC1.3.1/AC1.3.2/BR1.2: strict plan output allows 1-12 tasks, rejecting 0 and 13."""

    validated = validate_plan_output({"tasks": _tasks(12)})
    assert len(validated) == 12
    assert [task.capability for task in validated] == [
        "market_intelligence",
        "competitor_intelligence",
    ] * 6
    with pytest.raises(PlanOutputError):
        validate_plan_output({"tasks": _tasks(13)})
    with pytest.raises(PlanOutputError):
        validate_plan_output({"tasks": []})


def test_strict_validation_rejects_missing_mandatory_p1_and_unknown_capability() -> (
    None
):
    """AC1.3.1/BR1.1/BR1.2: both mandatory capabilities are required; P1/unknown capabilities fail."""

    with pytest.raises(PlanOutputError):
        validate_plan_output(
            {
                "tasks": [
                    _task(
                        "Only market",
                        "Missing competitor capability",
                        "market_intelligence",
                    )
                ]
            }
        )
    with pytest.raises(PlanOutputError):
        validate_plan_output(
            {
                "tasks": _two_valid()
                + [_task("Optional p1", "P1 must be rejected", "p1_funding")]
            }
        )
    with pytest.raises(PlanOutputError):
        validate_plan_output(
            {
                "tasks": [
                    _task("Unknown", "Unknown capability", "unknown_capability"),
                    _two_valid()[1],
                ]
            }
        )


def test_strict_validation_enforces_trimmed_text_bounds_and_exact_limits() -> None:
    """AC1.3.2/BR1.2: title <=200 and description <=2,000 after trimming; empty/whitespace rejected."""

    exact = [
        _task(
            "  " + ("T" * 200) + "  ", "  " + ("D" * 2000) + "  ", "market_intelligence"
        ),
        _task("Competitor", "Map alternatives", "competitor_intelligence"),
    ]
    validated = validate_plan_output({"tasks": exact})
    assert len(validated[0].title) == 200
    assert validated[0].title == "T" * 200
    assert len(validated[0].description) == 2000
    assert validated[0].description == "D" * 2000

    base = _two_valid()
    invalid_variants = [
        [base[0] | {"title": ""}, base[1]],
        [base[0] | {"title": "   "}, base[1]],
        [base[0] | {"title": "T" * 201}, base[1]],
        [base[0] | {"description": ""}, base[1]],
        [base[0] | {"description": " \t\n "}, base[1]],
        [base[0] | {"description": "D" * 2001}, base[1]],
    ]
    for tasks in invalid_variants:
        with pytest.raises(PlanOutputError):
            validate_plan_output({"tasks": tasks})


def test_strict_validation_rejects_extra_fields_provider_sequence_and_non_json() -> (
    None
):
    """AC1.3.1/AC1.3.2/BR1.2: unknown task/top-level fields, provider sequence, and non-JSON are invalid."""

    base = _two_valid()
    with pytest.raises(PlanOutputError):
        validate_plan_output({"tasks": [base[0] | {"unexpected": "field"}, base[1]]})
    with pytest.raises(PlanOutputError):
        validate_plan_output(
            {"tasks": [base[0] | {"sequence": 1}, base[1] | {"sequence": 2}]}
        )
    with pytest.raises(PlanOutputError):
        validate_plan_output({"tasks": base, "unexpected": "top"})
    with pytest.raises(PlanOutputError):
        validate_plan_output({"tasks": [base[0] | {"title": 123}, base[1]]})

    with pytest.raises(PlanOutputError):
        parse_json_object("not json at all")
    with pytest.raises(PlanOutputError):
        parse_json_object("[1, 2, 3]")
    fenced = "```json\n" + _plan_json(base) + "\n```"
    assert parse_json_object(fenced) == {"tasks": base}


async def test_generate_plan_candidate_trims_assigns_contiguous_sequence_and_ids_without_db_writes() -> (
    None
):
    """AC1.3.1/BR1.2/BR1.3: candidate trims text, assigns 1..N sequence, opaque IDs, no DB writes."""

    padded = [
        _task("  Market task  ", "  Market description  ", "market_intelligence"),
        _task(
            " Competitor task ", " Competitor description ", "competitor_intelligence"
        ),
        _task(" Another market ", " Another description ", "market_intelligence"),
        _task(
            " Another competitor ",
            " Another competitor description ",
            "competitor_intelligence",
        ),
    ]
    provider = _Provider([_plan_json(padded)])
    db = _NoWriteDb()
    planner = U2Planner(db, clock=FakeClock(), plan_repository=object())  # type: ignore[arg-type]
    plan, tasks = await planner.generate_plan_candidate(
        "run_candidate",
        {"idea": "idea", "objectives": "obj", "constraints": "c", "place": "place"},
        provider,
    )
    assert db.transactions == 0
    assert plan.plan_id.startswith("plan_")
    assert plan.run_id == "run_candidate"
    assert plan.plan_version == 1
    assert plan.status == "awaiting_approval"
    assert len(tasks) == 4
    assert [task.sequence for task in tasks] == [1, 2, 3, 4]
    assert [task.title for task in tasks] == [
        "Market task",
        "Competitor task",
        "Another market",
        "Another competitor",
    ]
    assert [task.description for task in tasks] == [
        "Market description",
        "Competitor description",
        "Another description",
        "Another competitor description",
    ]
    assert all(task.plan_id == plan.plan_id for task in tasks)
    assert all(task.plan_task_id.startswith("pt_") for task in tasks)
    assert len({task.plan_task_id for task in tasks}) == 4
    assert all(task.status == "pending" for task in tasks)


async def test_planning_prompt_contains_only_four_inputs_and_never_sentinel_secrets() -> (
    None
):
    """AC1.3.3/BR3.3/NFR1.8/NFR7.5: prompt contains only the four inputs and no capability/cursor/secret sentinels."""

    capability_sentinel = "CAP_SENTINEL_u2_0001"
    cursor_sentinel = "CURSOR_SENTINEL_u2_0002"
    api_key_sentinel = "API_KEY_SENTINEL_u2_0003"
    credentials_sentinel = "CREDENTIALS_SENTINEL_u2_0004"
    inputs = {
        "idea": "Neighbourhood bakery subscription",
        "objectives": "Estimate demand and competitors",
        "constraints": "Small budget",
        "place": "Braga, Portugal",
        "run_id": capability_sentinel,
        "capability": capability_sentinel,
        "cursor": cursor_sentinel,
        "api_key": api_key_sentinel,
        "credentials": credentials_sentinel,
    }
    messages = build_planning_messages(inputs)
    assert [message["role"] for message in messages] == ["system", "user"]
    user_payload = json.loads(messages[1]["content"])
    assert set(user_payload) == {"task", "idea", "objectives", "constraints", "place"}
    assert user_payload == {
        "task": "plan",
        "idea": inputs["idea"],
        "objectives": inputs["objectives"],
        "constraints": inputs["constraints"],
        "place": inputs["place"],
    }
    blob = json.dumps(messages)
    for sentinel in (
        capability_sentinel,
        cursor_sentinel,
        api_key_sentinel,
        credentials_sentinel,
    ):
        assert sentinel not in blob

    provider = _Provider([_plan_json(_two_valid())])
    planner = U2Planner(_ExplodingDb(), clock=FakeClock(), plan_repository=object())  # type: ignore[arg-type]
    # Avoid touching the exploding DB while still using the real candidate/prompt builder.
    await planner.generate_plan_candidate("run_prompt", inputs, provider)
    assert provider.calls == 1
    assert provider.messages[0] == messages


async def test_delete_by_run_reports_safe_partial_failure_and_success_on_retry() -> (
    None
):
    """BR3.1/FR20/NFR7: U2 deleteByRun returns safe complete=false then complete=true on retry."""

    repo = _DeletingPlanRepo()
    db = _NoWriteDb()
    planner = U2Planner(db, clock=FakeClock(), plan_repository=repo)  # type: ignore[arg-type]

    failed = await planner.delete_by_run("run_delete")
    assert failed.unit == "U2"
    assert failed.complete is False
    assert failed.deleted_categories == []
    assert failed.remaining_categories == ["plan"]
    assert failed.error == "Plan deletion failed."
    assert "SENTINEL" not in (failed.error or "")

    partial = await planner.delete_by_run("run_delete")
    assert partial.unit == "U2"
    assert partial.complete is False
    assert partial.remaining_categories == ["plan"]
    assert partial.error == "Plan deletion failed."

    succeeded = await planner.delete_by_run("run_delete")
    assert succeeded.unit == "U2"
    assert succeeded.complete is True
    assert succeeded.deleted_categories == ["plan"]
    assert succeeded.remaining_categories == []
    assert succeeded.error is None
    explicit = await planner.delete_by_run("run_delete", conn=object())
    assert explicit.complete is True
    assert repo.calls == ["run_delete", "run_delete", "run_delete", "run_delete"]
    assert db.transactions == 3


async def test_approval_reject_retry_contract_checks_stale_version_deletion_pending_and_active_run(
    harness_factory: Any,
) -> None:
    """AC1.4.1/AC1.4.4/AC1.5.2/BR2.1/BR2.4: stale plan_version precedence, deletion-pending invalid_state, active-run conflict resume."""

    provider = _Provider(
        [
            ProviderCallError(
                "provider_unavailable",
                retryable=True,
                recovery_action="retry",
            ),
            _plan_json(_two_valid()),
        ]
    )
    harness: Harness = await harness_factory(provider=provider)
    failed_token = await create_run_token(harness.client)
    await harness.runtime.advance(failed_token)
    failed_run = await harness.runtime.repos.runs.get_run(failed_token)
    assert failed_run is not None and failed_run.lifecycle_state == "failed"

    await harness.runtime.repos.runs.update_run_fields(
        failed_token, {"deletion_state": "in_progress"}
    )
    blocked_delete = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(failed_token, new_idempotency_key()),
        content="",
    )
    assert blocked_delete.status_code == 409
    assert blocked_delete.json()["error"]["code"] == "invalid_state"
    await harness.runtime.repos.runs.update_run_fields(
        failed_token, {"deletion_state": "none"}
    )

    active_token = await create_run_token(harness.client)
    await harness.runtime.advance(active_token)
    active_state = await harness.client.get(
        "/api/v2/runs/state", headers={"Authorization": f"Bearer {active_token}"}
    )
    assert active_state.json()["lifecycle_state"] == "awaiting_approval"

    active_conflict = await harness.client.post(
        "/api/v2/runs/retry",
        headers=json_headers(failed_token, new_idempotency_key()),
        content="",
    )
    assert active_conflict.status_code == 409
    conflict_error = active_conflict.json()["error"]
    assert conflict_error["code"] == "conflict"
    assert conflict_error["retryable"] is False
    assert conflict_error["recovery_action"] == "resume"

    approved = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(active_token, new_idempotency_key()),
        content=json.dumps({"plan_version": 1}),
    )
    assert approved.status_code == 200
    first_decision = await harness.runtime.repos.runs.get_approval_decision(
        active_token
    )
    assert first_decision is not None and first_decision.decision == "approved"

    stale = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(active_token, new_idempotency_key()),
        content=json.dumps({"plan_version": 2}),
    )
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "plan_version_conflict"
    assert stale.json()["error"]["retryable"] is False

    stored_approval = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(active_token, new_idempotency_key()),
        content=json.dumps({"plan_version": 1}),
    )
    assert stored_approval.status_code == 200
    assert stored_approval.json()["approval"]["decision"] == "approved"
    assert (
        await harness.runtime.repos.runs.get_approval_decision(active_token)
    ).approval_id == first_decision.approval_id


def _p95(values: list[float]) -> float:
    assert values
    ordered = sorted(values)
    index = max(0, math.ceil(0.95 * len(ordered)) - 1)
    return float(ordered[index])


async def _timed_get(client: Any, url: str, **kwargs: Any) -> tuple[Any, float]:
    started = time.perf_counter()
    response = await client.get(url, **kwargs)
    return response, (time.perf_counter() - started) * 1000.0


async def _timed_post(client: Any, url: str, **kwargs: Any) -> tuple[Any, float]:
    started = time.perf_counter()
    response = await client.post(url, **kwargs)
    return response, (time.perf_counter() - started) * 1000.0


def test_validate_persisted_plan_checks_shape_invariants() -> None:
    """NFR2.7/NFR1.8/BR1.2: committed resume plans must satisfy shape invariants before transition."""

    plan = ResearchPlan(
        plan_id="plan_valid",
        run_id="run_valid",
        plan_version=1,
        status="awaiting_approval",
        created_at=datetime.now(timezone.utc),
    )
    tasks = [
        PlanTask(
            plan_task_id=f"pt_valid_{index}",
            plan_id=plan.plan_id,
            title=f"Task {index}",
            description=f"Description {index}",
            capability=(
                "market_intelligence" if index % 2 else "competitor_intelligence"
            ),
            sequence=index,
            status="pending",
        )
        for index in range(1, 3)
    ]
    validate_persisted_plan(plan, tasks)
    with pytest.raises(PlanOutputError):
        validate_persisted_plan(plan, tasks[:1])
    bad = [
        tasks[0],
        PlanTask(
            plan_task_id="pt_valid_bad",
            plan_id=plan.plan_id,
            title="Task 3",
            description="Description 3",
            capability="competitor_intelligence",
            sequence=3,
            status="pending",
        ),
    ]
    with pytest.raises(PlanOutputError):
        validate_persisted_plan(plan, bad)


async def test_cross_run_plan_reads_and_deletion_are_isolated(
    harness_factory: Any,
) -> None:
    """NFR1.9/NFR4.14/BR1.3/BR3.1: run-scoped plan reads/deletion cannot cross runs."""

    provider_a = _Provider(
        [
            _plan_json(
                [
                    _task("A_MARKET_UNIQUE", "Run A market", "market_intelligence"),
                    _task(
                        "A_COMPETITOR_UNIQUE",
                        "Run A competitor",
                        "competitor_intelligence",
                    ),
                ]
            )
        ]
    )
    provider_b = _Provider(
        [
            _plan_json(
                [
                    _task("B_MARKET_UNIQUE", "Run B market", "market_intelligence"),
                    _task(
                        "B_COMPETITOR_UNIQUE",
                        "Run B competitor",
                        "competitor_intelligence",
                    ),
                ]
            )
        ]
    )
    harness: Harness = await harness_factory(provider=provider_a)
    now = harness.clock.now_utc()
    inputs = {
        "idea": "Isolation idea",
        "objectives": "Isolation objectives",
        "constraints": "Isolation constraints",
        "place": "Lisbon",
    }
    run_ids = [f"run_iso_a_{uuid.uuid4().hex[:8]}", f"run_iso_b_{uuid.uuid4().hex[:8]}"]
    for run_id in run_ids:
        await harness.runtime.repos.runs.create_run(
            ResearchRun(
                run_id=run_id,
                idea_text=inputs["idea"],
                objectives=inputs["objectives"],
                constraints=inputs["constraints"],
                place=inputs["place"],
                lifecycle_state="rejected",
                history_status="Rejected",
                created_at=now,
                updated_at=now,
            )
        )
    for run_id, provider in zip(run_ids, [provider_a, provider_b], strict=True):
        plan, tasks = await harness.runtime.u2.generate_plan_candidate(
            run_id, inputs, provider
        )
        async with harness.runtime.db.transaction() as conn:
            await harness.runtime.u2.persist_plan(plan, tasks, conn=conn)

    plan_a = await harness.runtime.u2.read_plan(run_ids[0])
    plan_b = await harness.runtime.u2.read_plan(run_ids[1])
    assert plan_a is not None and plan_b is not None
    assert all(task.title.startswith("A_") for task in plan_a[1])
    assert all(task.title.startswith("B_") for task in plan_b[1])
    assert plan_a[0].run_id == run_ids[0]
    assert plan_b[0].run_id == run_ids[1]

    deleted = await harness.runtime.u2.delete_by_run(run_ids[0])
    assert deleted.complete is True
    assert await harness.runtime.u2.read_plan(run_ids[0]) is None
    remaining = await harness.runtime.u2.read_plan(run_ids[1])
    assert remaining is not None
    assert all(task.title.startswith("B_") for task in remaining[1])


async def test_u2_plan_validation_and_persistence_p95_within_demo_target_and_u2_metrics_recorded(
    harness_factory: Any,
) -> None:
    """NFR4.9/NFR4.11/NFR7.7: 20 valid 12-task + 20 invalid provider responses stay within local p95<=200ms with histogram samples."""

    harness: Harness = await harness_factory(
        provider=_Provider([_plan_json(_tasks(12))])
    )
    now = harness.clock.now_utc()
    inputs = {
        "idea": "Benchmark idea",
        "objectives": "Benchmark objectives",
        "constraints": "Benchmark constraints",
        "place": "Lisbon",
    }
    for index in range(20):
        run_id = f"run_u2_bench_{index}_{uuid.uuid4().hex[:8]}"
        await harness.runtime.repos.runs.create_run(
            ResearchRun(
                run_id=run_id,
                idea_text=inputs["idea"],
                objectives=inputs["objectives"],
                constraints=inputs["constraints"],
                place=inputs["place"],
                lifecycle_state="rejected",
                history_status="Rejected",
                created_at=now,
                updated_at=now,
            )
        )
        provider = _Provider([_plan_json(_tasks(12))])
        plan, tasks = await harness.runtime.u2.generate_plan_candidate(
            run_id, inputs, provider
        )
        async with harness.runtime.db.transaction() as conn:
            await harness.runtime.u2.persist_plan(plan, tasks, conn=conn)

    validation_samples = harness.runtime.metrics.histogram_samples(
        "u2_plan_validation_ms", stage="planning"
    )
    persist_samples = harness.runtime.metrics.histogram_samples(
        "u2_plan_persist_ms", stage="planning"
    )
    assert len(validation_samples) >= 20
    assert len(persist_samples) >= 20
    combined = [
        float(validation_samples[i]) + float(persist_samples[i]) for i in range(20)
    ]
    assert _p95(combined) <= 200.0

    invalid_samples: list[float] = []
    for index in range(20):
        provider = _Provider([f"not-json provider response {index}"])
        started = time.perf_counter()
        with pytest.raises(PlanOutputError):
            await harness.runtime.u2.generate_plan_candidate(
                f"run_bad_{index}", inputs, provider
            )
        invalid_samples.append((time.perf_counter() - started) * 1000.0)
    assert _p95(invalid_samples) <= 200.0
    assert (
        len(
            harness.runtime.metrics.histogram_samples(
                "u2_plan_validation_ms", stage="planning"
            )
        )
        >= 40
    )


async def test_u2_local_requirement_handlers_p95_within_demo_target_and_u2_metrics_recorded(
    harness_factory: Any,
) -> None:
    """NFR4.8/NFR4.11/NFR7.7: 20+ local approve/stale/read/retry/reject requests p95<=500ms and U2 counters/histograms recorded."""

    harness: Harness = await harness_factory(
        provider=_Provider(
            [
                _plan_json(_two_valid()),
                _plan_json(_two_valid()),
                _plan_json(_two_valid()),
            ]
        )
    )
    token_reject = await create_run_token(harness.client)
    await harness.runtime.advance(token_reject)
    reject_key = new_idempotency_key()
    first_reject = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token_reject, reject_key),
        content="",
    )
    assert first_reject.status_code == 200
    reject_samples: list[float] = []
    for _ in range(20):
        replay, elapsed = await _timed_post(
            harness.client,
            "/api/v2/runs/plan/reject",
            headers=json_headers(token_reject, reject_key),
            content="",
        )
        assert replay.status_code == 200
        reject_samples.append(elapsed)
    assert _p95(reject_samples) <= 500.0
    assert (
        harness.runtime.metrics.counter_value(
            "u2_rejection_recorded", stage="rejection", status="rejected"
        )
        == 1
    )
    assert (
        len(
            harness.runtime.metrics.histogram_samples(
                "u2_reject_handler_ms", stage="rejection"
            )
        )
        >= 20
    )

    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)
    approve_key = new_idempotency_key()
    first = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, approve_key),
        content=json.dumps({"plan_version": 1}),
    )
    assert first.status_code == 200

    approve_samples: list[float] = []
    stale_samples: list[float] = []
    read_samples: list[float] = []
    retry_samples: list[float] = []
    for _ in range(20):
        replay, elapsed = await _timed_post(
            harness.client,
            "/api/v2/runs/plan/approve",
            headers=json_headers(token, approve_key),
            content=json.dumps({"plan_version": 1}),
        )
        assert replay.status_code == 200
        approve_samples.append(elapsed)

        stale, elapsed = await _timed_post(
            harness.client,
            "/api/v2/runs/plan/approve",
            headers=json_headers(token, new_idempotency_key()),
            content=json.dumps({"plan_version": 2}),
        )
        assert stale.status_code == 409
        assert stale.json()["error"]["code"] == "plan_version_conflict"
        stale_samples.append(elapsed)

        state, elapsed = await _timed_get(
            harness.client,
            "/api/v2/runs/state",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert state.status_code == 200
        read_samples.append(elapsed)

        retry, elapsed = await _timed_post(
            harness.client,
            "/api/v2/runs/retry",
            headers=json_headers(token, new_idempotency_key()),
            content="",
        )
        assert retry.status_code == 409
        assert retry.json()["error"]["code"] == "invalid_state"
        retry_samples.append(elapsed)

    for samples in (approve_samples, stale_samples, read_samples, retry_samples):
        assert _p95(samples) <= 500.0
    assert (
        harness.runtime.metrics.counter_value(
            "u2_approval_recorded", stage="approval", status="approved"
        )
        == 1
    )
    assert (
        harness.runtime.metrics.counter_value(
            "u2_retry_refused", stage="retry", status="invalid_state"
        )
        >= 20
    )
    assert (
        len(
            harness.runtime.metrics.histogram_samples(
                "u2_approve_handler_ms", stage="approval"
            )
        )
        >= 40
    )
    assert (
        len(
            harness.runtime.metrics.histogram_samples(
                "u2_read_plan_state_ms", stage="read"
            )
        )
        >= 20
    )
    assert (
        len(
            harness.runtime.metrics.histogram_samples(
                "u2_retry_handler_ms", stage="retry"
            )
        )
        >= 20
    )
