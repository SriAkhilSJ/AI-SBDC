"""BDD scenarios for WF-6/WF-7 restart resume, crash reconciliation, idempotency scoping/expiry, active-run reuse.

Traceability: AC1.5.3, AC1.5.4, AC1.6.4, AC2.2.3, AC2.3.4, AC4.1.1-AC4.1.4, AC4.2.1-AC4.2.4,
AC4.7.2, AC4.7.3; FR13, FR16, FR17; NFR2.1-NFR2.3; BR1.5, BR3.8, BR5.1-BR5.3, BR7.7.
"""

from __future__ import annotations

import asyncio
import json
from datetime import timedelta

from app.adapters.research_tooling import RawFetchResponse
from tests.support.doubles import (
    FakeClock,
    ScriptedProvider,
    ScriptedWebTransport,
)
from tests.support.harness import (
    DEFAULT_CREATE_PAYLOAD,
    Harness,
    bearer_headers,
    create_run,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


async def _to_awaiting(harness: Harness, token: str) -> None:
    await harness.runtime.advance(token)
    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.status_code == 200
    assert state.json()["lifecycle_state"] == "awaiting_approval"


async def _approve(harness: Harness, token: str) -> None:
    response = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert response.status_code == 200, response.text


async def _reject(harness: Harness, token: str) -> None:
    response = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token, new_idempotency_key()),
        content="",
    )
    assert response.status_code == 200, response.text


async def test_given_restart_while_awaiting_approval_when_recovered_then_same_plan_resumes_approval_and_measures_duration(
    harness_factory, base_settings, fake_clock: FakeClock
) -> None:
    """Given restart before approval, When recovered, Then same plan/thread persists, approval works, duration includes pre-restart time."""
    first: Harness = await harness_factory(clock=fake_clock)
    token = await create_run_token(first.client)
    await _to_awaiting(first, token)
    plan_before = await first.runtime.u2.read_plan(token)
    assert plan_before is not None
    events_before = await first.runtime.repos.runs.get_event_count(token)
    checkpoints_before = await first.runtime.repos.runs.list_checkpoints(token)
    thread_id = checkpoints_before[0].thread_id
    assert first.provider.plan_calls == 1
    await first.aclose()

    recovered_clock = FakeClock(
        wall=fake_clock.wall + timedelta(seconds=90),
        mono_ns=500,  # new process monotonic epoch resets lower than before
    )
    second: Harness = await harness_factory(
        provider=first.provider,
        web=first.web,
        pdf=first.pdf,
        clock=recovered_clock,
    )
    recovery = await second.runtime.recover_startup()
    assert recovery["resumed_runs"] == [token]
    # Recovered awaiting run is not re-planned; plan/events/checkpoints unchanged.
    assert second.provider.plan_calls == 1
    state = await second.client.get("/api/v2/runs/state", headers=bearer_headers(token))
    assert state.status_code == 200
    assert state.json()["lifecycle_state"] == "awaiting_approval"
    plan_after = await second.runtime.u2.read_plan(token)
    assert plan_after is not None
    assert plan_after[0].plan_id == plan_before[0].plan_id
    assert [t.plan_task_id for t in plan_after[1]] == [
        t.plan_task_id for t in plan_before[1]
    ]
    assert await second.runtime.repos.runs.get_event_count(token) == events_before
    checkpoints_after_recovery = await second.runtime.repos.runs.list_checkpoints(token)
    assert [
        (c.checkpoint_sequence, c.step, c.thread_id) for c in checkpoints_after_recovery
    ] == [(c.checkpoint_sequence, c.step, c.thread_id) for c in checkpoints_before]
    assert all(c.thread_id == thread_id for c in checkpoints_after_recovery)

    # Advance the recovery clock segment then approve and complete.
    recovered_clock.advance(5)
    await _approve(second, token)
    await second.runtime.advance(token)
    final_state = await second.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    body = final_state.json()
    assert body["lifecycle_state"] == "completed"
    assert body["outcome"] == "COMPLETED"
    assert body["completion_duration_ms"] >= 95_000
    assert body["completion_duration_ms"] < 100_000
    all_checkpoints = await second.runtime.repos.runs.list_checkpoints(token)
    assert all(c.thread_id == thread_id for c in all_checkpoints)
    assert [c.checkpoint_sequence for c in all_checkpoints] == list(
        range(1, len(all_checkpoints) + 1)
    )
    events = await second.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    assert [e.sequence for e in events] == list(range(1, len(events) + 1))
    assert [e.event_type for e in events].count("plan_ready") == 1
    assert second.provider.plan_calls == 1
    await second.aclose()

    # Duration and terminal state persist unchanged across another restart and read.
    third_clock = FakeClock(
        wall=recovered_clock.wall + timedelta(seconds=60), mono_ns=100
    )
    third: Harness = await harness_factory(
        provider=first.provider,
        web=first.web,
        pdf=first.pdf,
        clock=third_clock,
    )
    recovery3 = await third.runtime.recover_startup()
    assert recovery3["resumed_runs"] == []
    persisted = await third.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert persisted.json()["completion_duration_ms"] == body["completion_duration_ms"]
    assert persisted.json()["outcome"] == "COMPLETED"
    assert await third.runtime.repos.runs.get_event_count(token) == len(events)
    assert len(await third.runtime.repos.runs.list_checkpoints(token)) == len(
        all_checkpoints
    )


async def test_given_restart_after_execution_boundary_when_recovered_then_audit_reports_without_repeating_workers(
    harness_factory, fake_clock: FakeClock
) -> None:
    """Given restart after worker completion checkpoint, When recovered, Then audit/report completes without repeating workers."""
    first: Harness = await harness_factory(clock=fake_clock)
    token = await create_run_token(first.client)
    await _to_awaiting(first, token)
    await _approve(first, token)
    await first.runtime.orchestrator.perform_execution(token)
    run_mid = await first.runtime.repos.runs.get_run(token)
    assert run_mid is not None and run_mid.lifecycle_state == "auditing"
    assert len(first.web.search_calls) == 2
    assert len(first.web.fetch_calls) == 12
    assert first.provider.synthesis_calls == 2
    invocations_before = await first.runtime.repos.tools.list_invocations_by_run(token)
    assert len(invocations_before) == 14
    evidence_before = await first.runtime.repos.evidence.get_evidence_by_run(token)
    assert len(evidence_before) == 12
    checkpoints_mid = await first.runtime.repos.runs.list_checkpoints(token)
    assert [c.step for c in checkpoints_mid].count("mandatory_worker_completed") == 2
    thread_id = checkpoints_mid[0].thread_id
    events_mid = await first.runtime.repos.runs.get_event_count(token)
    await first.aclose()

    second_clock = FakeClock(wall=fake_clock.wall + timedelta(seconds=30), mono_ns=100)
    second: Harness = await harness_factory(
        provider=first.provider,
        web=first.web,
        pdf=first.pdf,
        clock=second_clock,
    )
    recovery = await second.runtime.recover_startup()
    assert token in recovery["resumed_runs"]
    state = await second.client.get("/api/v2/runs/state", headers=bearer_headers(token))
    assert state.json()["lifecycle_state"] == "completed"
    assert state.json()["completion_duration_ms"] >= 30_000
    assert len(second.web.search_calls) == 2
    assert len(second.web.fetch_calls) == 12
    assert second.provider.synthesis_calls == 2
    invocations_after = await second.runtime.repos.tools.list_invocations_by_run(token)
    assert [i.invocation_id for i in invocations_after] == [
        i.invocation_id for i in invocations_before
    ]
    evidence_after = await second.runtime.repos.evidence.get_evidence_by_run(token)
    assert [e.evidence_id for e in evidence_after] == [
        e.evidence_id for e in evidence_before
    ]
    events_after = await second.runtime.repos.runs.list_run_events_after(
        token, 0, limit=500
    )
    assert [e.sequence for e in events_after] == list(range(1, len(events_after) + 1))
    assert len(events_after) > events_mid
    checkpoints_after = await second.runtime.repos.runs.list_checkpoints(token)
    assert all(c.thread_id == thread_id for c in checkpoints_after)
    steps_after = [c.step for c in checkpoints_after]
    assert steps_after.count("mandatory_worker_completed") == 2
    assert "report_composed" in steps_after and steps_after[-1] == "terminal"


async def test_given_restart_during_rework_cycle_when_recovered_then_bounded_cycles_continue_to_completed_with_limitations(
    harness_factory, fake_clock: FakeClock
) -> None:
    """Given restart during a persisted rework cycle, When recovered, Then rework/audit continue without repeating workers."""
    provider = ScriptedProvider(
        synthesis_mode="classifiable_unsupported", rework_mode="keep"
    )
    first: Harness = await harness_factory(provider=provider, clock=fake_clock)
    token = await create_run_token(first.client)
    await _to_awaiting(first, token)
    await _approve(first, token)
    await first.runtime.orchestrator.perform_execution(token)
    await first.runtime.orchestrator.perform_audit(token)
    run_mid = await first.runtime.repos.runs.get_run(token)
    assert run_mid is not None and run_mid.lifecycle_state == "reworking"
    cycles_mid = await first.runtime.u4.list_rework_cycles(token)
    assert [c.cycle_number for c in cycles_mid] == [1]
    thread_id = (await first.runtime.repos.runs.list_checkpoints(token))[0].thread_id
    await first.aclose()

    second: Harness = await harness_factory(
        provider=provider,
        web=first.web,
        pdf=first.pdf,
        clock=FakeClock(wall=fake_clock.wall + timedelta(seconds=10), mono_ns=50),
    )
    recovery = await second.runtime.recover_startup()
    assert token in recovery["resumed_runs"]
    state = await second.client.get("/api/v2/runs/state", headers=bearer_headers(token))
    body = state.json()
    assert body["lifecycle_state"] == "completed_with_limitations"
    assert body["outcome"] == "COMPLETED_WITH_LIMITATIONS"
    assert body["report_available"] is True
    assert len(first.web.search_calls) == 2  # workers not repeated after restart
    assert provider.synthesis_calls == 2
    assert provider.rework_calls == 4  # 2 claims x 2 bounded cycles across restart
    cycles = await second.runtime.u4.list_rework_cycles(token)
    assert [c.cycle_number for c in cycles] == [1, 2]
    assert all(c.completed_at is not None for c in cycles)
    checkpoints = await second.runtime.repos.runs.list_checkpoints(token)
    assert all(c.thread_id == thread_id for c in checkpoints)
    assert [c.checkpoint_sequence for c in checkpoints] == list(
        range(1, len(checkpoints) + 1)
    )


async def test_given_restart_after_terminal_when_reopened_then_same_outcome_report_evidence_no_new_work(
    harness_factory, fake_clock: FakeClock
) -> None:
    """Given terminal run restart, When reopened, Then same outcome/report/evidence returns and no new execution starts."""
    first: Harness = await harness_factory(clock=fake_clock)
    token = await create_run_token(first.client)
    await _to_awaiting(first, token)
    await _approve(first, token)
    await first.runtime.advance(token)
    state_before = (
        await first.client.get("/api/v2/runs/state", headers=bearer_headers(token))
    ).json()
    report_before = (
        await first.client.get("/api/v2/runs/report", headers=bearer_headers(token))
    ).json()
    evidence_before = (
        await first.client.get("/api/v2/runs/evidence", headers=bearer_headers(token))
    ).json()
    events_before = await first.runtime.repos.runs.get_event_count(token)
    checkpoints_before = len(await first.runtime.repos.runs.list_checkpoints(token))
    search_calls = len(first.web.search_calls)
    fetch_calls = len(first.web.fetch_calls)
    plan_calls = first.provider.plan_calls
    synthesis_calls = first.provider.synthesis_calls
    await first.aclose()

    second: Harness = await harness_factory(
        provider=first.provider,
        web=first.web,
        pdf=first.pdf,
        clock=FakeClock(wall=fake_clock.wall + timedelta(seconds=5), mono_ns=10),
    )
    recovery = await second.runtime.recover_startup()
    assert recovery["resumed_runs"] == []
    assert await second.runtime.advance(token) is not None
    state_after = (
        await second.client.get("/api/v2/runs/state", headers=bearer_headers(token))
    ).json()
    assert state_after == state_before
    report_after = (
        await second.client.get("/api/v2/runs/report", headers=bearer_headers(token))
    ).json()
    assert report_after == report_before
    evidence_after = (
        await second.client.get("/api/v2/runs/evidence", headers=bearer_headers(token))
    ).json()
    assert evidence_after == evidence_before
    assert await second.runtime.repos.runs.get_event_count(token) == events_before
    assert (
        len(await second.runtime.repos.runs.list_checkpoints(token))
        == checkpoints_before
    )
    assert len(second.web.search_calls) == search_calls
    assert len(second.web.fetch_calls) == fetch_calls
    assert second.provider.plan_calls == plan_calls
    assert second.provider.synthesis_calls == synthesis_calls


class _BlockingWebTransport(ScriptedWebTransport):
    def __init__(self) -> None:
        super().__init__()
        self.blocked = asyncio.Event()
        self.release = asyncio.Event()
        self.block_next_fetch = True

    async def fetch(self, url: str, *, timeout_ms: int) -> RawFetchResponse:
        if self.block_next_fetch:
            self.block_next_fetch = False
            self.blocked.set()
            await self.release.wait()
        return await super().fetch(url, timeout_ms=timeout_ms)


async def test_given_crash_between_external_fetch_and_persistence_when_recovered_then_same_invocation_reconciled_without_duplicate_card(
    harness_factory, fake_clock: FakeClock
) -> None:
    """Given a crash mid-fetch, When recovered, Then stable execution/tool identity reconciles without duplicate invocations."""
    blocking_web = _BlockingWebTransport()
    first: Harness = await harness_factory(web=blocking_web, clock=fake_clock)
    token = await create_run_token(first.client)
    await _to_awaiting(first, token)
    await _approve(first, token)
    task = asyncio.create_task(first.runtime.advance(token))
    await asyncio.wait_for(blocking_web.blocked.wait(), timeout=5)
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    run_mid = await first.runtime.repos.runs.get_run(token)
    assert run_mid is not None and run_mid.lifecycle_state == "executing"
    invocations_mid = await first.runtime.repos.tools.list_invocations_by_run(token)
    running = [inv for inv in invocations_mid if inv.status == "running"]
    assert len(running) == 1
    assert any(inv.status == "completed" for inv in invocations_mid)
    assert await first.runtime.repos.evidence.get_evidence_by_run(token) == []
    await first.aclose()

    normal_web = ScriptedWebTransport()
    second: Harness = await harness_factory(
        provider=first.provider,
        web=normal_web,
        pdf=first.pdf,
        clock=FakeClock(wall=fake_clock.wall + timedelta(seconds=4), mono_ns=20),
    )
    recovery = await second.runtime.recover_startup()
    assert token in recovery["resumed_runs"]
    state = await second.client.get("/api/v2/runs/state", headers=bearer_headers(token))
    assert state.json()["lifecycle_state"] == "completed"
    invocations_after = await second.runtime.repos.tools.list_invocations_by_run(token)
    assert len(invocations_after) == 14
    assert len({inv.invocation_id for inv in invocations_after}) == 14
    assert all(inv.status == "completed" for inv in invocations_after)
    assert len(normal_web.fetch_calls) == 12
    # The completed market search invocation was reused; only the competitor search ran.
    assert len(normal_web.search_calls) == 1
    assert normal_web.search_calls[0][0].startswith("Competitor intelligence")
    evidence = await second.runtime.repos.evidence.get_evidence_by_run(token)
    assert len(evidence) == 12
    executions = await second.runtime.repos.market_executions.list_executions_by_run(
        token
    )
    assert len(executions) == 1
    assert executions[0].attempt == 2  # same execution identity retried after crash
    assert executions[0].status == "completed"
    events = await second.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    assert [e.sequence for e in events] == list(range(1, len(events) + 1))
    reconciled_id = running[0].invocation_id
    queued_events = [
        e
        for e in events
        if e.event_type == "tool_queued"
        and json.loads(e.payload_summary)["invocation_id"] == reconciled_id
    ]
    completed_events = [
        e
        for e in events
        if e.event_type == "tool_completed"
        and json.loads(e.payload_summary)["invocation_id"] == reconciled_id
    ]
    assert len(queued_events) == 1
    assert len(completed_events) == 1


async def test_given_concurrent_duplicate_and_conflicting_create_requests_then_idempotent_replay_and_single_active_run(
    harness: Harness,
) -> None:
    """Given concurrent create requests, When they race, Then same key replays one run; different key returns 409 conflict."""
    key = new_idempotency_key()

    async def send(k: str, payload: dict) -> object:
        return await create_run(harness.client, payload=payload, key=k)

    r1, r2 = await asyncio.gather(
        send(key, DEFAULT_CREATE_PAYLOAD), send(key, DEFAULT_CREATE_PAYLOAD)
    )
    statuses = sorted([r1.status_code, r2.status_code])
    assert statuses == [201, 201]
    assert r1.json()["run_id"] == r2.json()["run_id"]
    runs = await harness.runtime.repos.runs.list_runs()
    assert len(runs) == 1
    token = runs[0].run_id
    assert await harness.runtime.repos.runs.get_event_count(token) == 1

    # Finish the first run so a fresh admission race can occur for different keys.
    await _to_awaiting(harness, token)
    await _reject(harness, token)
    r3, r4 = await asyncio.gather(
        send(
            new_idempotency_key(),
            {**DEFAULT_CREATE_PAYLOAD, "idea": "Concurrent idea A."},
        ),
        send(
            new_idempotency_key(),
            {**DEFAULT_CREATE_PAYLOAD, "idea": "Concurrent idea B."},
        ),
    )
    assert sorted([r3.status_code, r4.status_code]) == [201, 409]  # type: ignore[union-attr]
    conflict_response = r3 if r3.status_code == 409 else r4  # type: ignore[union-attr]
    assert conflict_response.json()["error"]["code"] == "conflict"
    assert conflict_response.json()["error"]["recovery_action"] == "resume"
    assert len(await harness.runtime.repos.runs.list_runs()) == 2


async def test_given_create_idempotency_record_expired_after_24h_then_create_with_same_key_is_new_not_replay(
    harness: Harness, fake_clock: FakeClock
) -> None:
    """Given createRun idempotency record past 24h, When same key is used, Then it expires and a new run can be created."""
    key = new_idempotency_key()
    first = await create_run(harness.client, key=key)
    assert first.status_code == 201
    token1 = first.json()["run_id"]
    await _to_awaiting(harness, token1)
    await _reject(harness, token1)
    old_record = await harness.runtime.repos.idempotency.get("createRun", None, key)
    assert old_record is not None

    fake_clock.advance(24 * 3600 + 1)
    second = await create_run(
        harness.client,
        payload={**DEFAULT_CREATE_PAYLOAD, "idea": "A fresh idea after 24 hours."},
        key=key,
    )
    assert second.status_code == 201, second.text
    token2 = second.json()["run_id"]
    assert token2 != token1
    assert (
        await harness.runtime.repos.runs.get_run(token1) is not None
    )  # terminal history retained
    new_record = await harness.runtime.repos.idempotency.get("createRun", None, key)
    assert new_record is not None
    assert new_record.idempotency_id != old_record.idempotency_id
    assert (new_record.expires_at - new_record.created_at).total_seconds() == 24 * 3600
    runs = await harness.runtime.repos.runs.list_runs()
    assert [r.run_id for r in runs] == [token1, token2]
