"""Integration tests over real PostgreSQL constraints, transactions, isolation, and keyset paging (C-13..C-17)."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from app.domain.cursor import generate_capability
from app.domain.entities import (
    ApprovalDecision,
    Claim,
    ClaimEvidenceLink,
    EvidenceRecord,
    PlanTask,
    Report,
    ReportSection,
    ResearchPlan,
    ResearchRun,
    WorkflowCheckpoint,
)
from app.observability.errors import AppError
from app.persistence.db import is_unique_violation
from app.persistence.migrations import (
    REQUIRED_APP_TABLES,
    REQUIRED_CHECKPOINT_TABLES,
    apply_migrations,
    check_ready,
    missing_ready_tables,
)
from tests.support.harness import Harness
from tests.conftest import TEST_BASE_URL


def _run(
    run_id: str, state: str, now: datetime, *, deletion_state: str = "none"
) -> ResearchRun:
    history = {
        "submitted": "Planning",
        "planning": "Planning",
        "rejected": "Rejected",
        "completed": "Completed",
    }[state]
    return ResearchRun(
        run_id=run_id,
        idea_text="idea",
        objectives="",
        constraints="",
        place="Bristol",
        lifecycle_state=state,
        history_status=history,
        deletion_state=deletion_state,
        created_at=now,
        updated_at=now,
    )


async def test_migrations_are_idempotent_and_readiness_checks_required_app_and_checkpointer_tables(
    harness: Harness, db_schema: str
) -> None:
    """NFR2.1/NFR7.4: forward-only migrations are idempotent; readiness sees app and PostgresSaver tables."""
    applied = await apply_migrations(
        TEST_BASE_URL, schema=db_schema, include_checkpointer=True
    )
    assert applied == []
    await check_ready(TEST_BASE_URL, schema=db_schema)
    async with harness.runtime.db.connection() as conn:
        assert await missing_ready_tables(conn) == []
    for table in REQUIRED_APP_TABLES + REQUIRED_CHECKPOINT_TABLES:
        async with harness.runtime.db.connection() as conn:
            cur = await conn.execute("SELECT to_regclass(%s) AS reg", (table,))
            row = await cur.fetchone()
            assert row is not None and row["reg"] is not None, table
    with pytest.raises(Exception):
        await check_ready(TEST_BASE_URL, schema="nonexistent_schema_for_readiness")


async def test_single_active_run_partial_unique_index_and_terminal_non_blocking(
    harness: Harness,
) -> None:
    """BR1.5: PostgreSQL partial unique index permits one active lifecycle run; terminal runs do not block."""
    repos = harness.runtime.repos
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    first = generate_capability()
    await repos.runs.create_run(_run(first, "submitted", now))
    second = generate_capability()
    with pytest.raises(Exception) as excinfo:
        await repos.runs.create_run(_run(second, "planning", now))
    assert is_unique_violation(excinfo.value)
    active = await repos.runs.get_active_run()
    assert active is not None and active.run_id == first

    # Terminal run plus active run can coexist.
    terminal = generate_capability()
    await repos.runs.create_run(_run(terminal, "completed", now + timedelta(seconds=1)))
    assert await repos.runs.has_active_run() is True
    assert len(await repos.runs.list_runs()) == 2
    # Terminal states can be any of the terminal set without violating the unique index.
    rejected = generate_capability()
    await repos.runs.create_run(_run(rejected, "rejected", now + timedelta(seconds=2)))
    # Deletion-pending flag is not part of the active lifecycle partial index.
    await repos.runs.update_run_fields(
        terminal,
        {"deletion_state": "in_progress", "updated_at": now + timedelta(seconds=3)},
    )
    assert await repos.runs.has_active_run() is True


async def test_repository_queries_are_run_scoped_and_delete_isolation_holds(
    harness: Harness,
) -> None:
    """BR1.4/NFR4.7: every repository query is scoped by run_id and cross-run data is never returned."""
    repos = harness.runtime.repos
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    run_a = generate_capability()
    run_b = generate_capability()
    await repos.runs.create_run(_run(run_a, "rejected", now))
    await repos.runs.create_run(_run(run_b, "submitted", now))
    await repos.runs.append_run_event(run_a, "run_created", '{"a":1}', timestamp=now)
    await repos.runs.append_run_event(run_b, "run_created", '{"b":1}', timestamp=now)
    await repos.runs.append_checkpoint(
        run_id=run_a,
        thread_id="thread-a",
        step="run_created",
        state_ref="run_created",
        completed_steps=["run_created"],
        created_at=now,
    )
    await repos.runs.append_checkpoint(
        run_id=run_b,
        thread_id="thread-b",
        step="run_created",
        state_ref="run_created",
        completed_steps=["run_created"],
        created_at=now,
    )
    await repos.runs.append_approval_decision(
        ApprovalDecision("ap_a", run_a, "rejected", now, 1)
    )
    await repos.evidence.register_evidence(
        EvidenceRecord(
            evidence_id="ev_a",
            run_id=run_a,
            source_url="https://a.example.org/1",
            source_title="A",
            retrieved_at=now,
            excerpt="A",
            dedup_key="d",
            independence_key="i",
        )
    )
    await repos.evidence.upsert_claim(Claim("cl_a", run_a, "Claim A"))
    await repos.evidence.link_claim_evidence(
        ClaimEvidenceLink("lnk_a", run_a, "cl_a", "ev_a", "supports", "independent")
    )
    assert [e.run_id for e in await repos.runs.list_run_events_after(run_a, 0)] == [
        run_a
    ]
    assert [e.run_id for e in await repos.runs.list_run_events_after(run_b, 0)] == [
        run_b
    ]
    assert await repos.runs.load_latest_checkpoint(run_a) is not None
    assert (await repos.runs.load_latest_checkpoint(run_a)).thread_id == "thread-a"  # type: ignore[union-attr]
    assert await repos.runs.get_approval_decision(run_b) is None
    assert [
        e.evidence_id for e in await repos.evidence.get_evidence_by_run(run_b)
    ] == []
    assert await repos.runs.get_run(generate_capability()) is None

    # Provider-owned rows must be removed before U1's own run row (FK ownership); verify isolation.
    await repos.evidence.delete_by_run(run_a)
    result = await repos.runs.delete_by_run(run_a)
    assert result.complete is True and "run" in result.deleted_categories
    assert await repos.runs.get_run(run_a) is None
    assert await repos.evidence.get_evidence_by_run(run_a) == []
    assert await repos.runs.get_run(run_b) is not None
    assert len(await repos.runs.list_run_events_after(run_b, 0)) == 1


async def test_concurrent_event_and_checkpoint_appends_get_monotonic_unique_sequences(
    harness: Harness,
) -> None:
    """BR3.5/BR3.8: event/checkpoint sequence assignment is atomic under run row lock."""
    repos = harness.runtime.repos
    token = generate_capability()
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    await repos.runs.create_run(_run(token, "submitted", now))

    async def append_event(index: int) -> int:
        event = await repos.runs.append_run_event(
            token, "research_activity", f'{{"i":{index}}}', timestamp=now
        )
        return event.sequence

    sequences = await asyncio.gather(*(append_event(i) for i in range(6)))
    assert sorted(sequences) == [1, 2, 3, 4, 5, 6]
    events = await repos.runs.list_run_events_after(token, 0, limit=100)
    assert [e.sequence for e in events] == [1, 2, 3, 4, 5, 6]
    assert await repos.runs.get_latest_run_event(token) is not None
    assert await repos.runs.get_event_count(token) == 6

    async def append_checkpoint(index: int) -> int:
        checkpoint = await repos.runs.append_checkpoint(
            run_id=token,
            thread_id="thread-1",
            step="mandatory_worker_completed",
            state_ref=f"step_{index}",
            completed_steps=[f"step_{index}"],
            created_at=now,
        )
        return checkpoint.checkpoint_sequence

    checkpoint_sequences = await asyncio.gather(
        *(append_checkpoint(i) for i in range(4))
    )
    assert sorted(checkpoint_sequences) == [1, 2, 3, 4]
    latest = await repos.runs.load_latest_checkpoint(token)
    assert latest is not None and latest.checkpoint_sequence == 4
    assert len({c.thread_id for c in await repos.runs.list_checkpoints(token)}) == 1


async def test_keyset_event_paging_is_bounded_and_gap_free(harness: Harness) -> None:
    """NFR4.4/NFR4.6: list_run_events_after pages by keyset with bounded page size and no whole-history load."""
    repos = harness.runtime.repos
    token = generate_capability()
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    await repos.runs.create_run(_run(token, "submitted", now))
    for index in range(105):
        await repos.runs.append_run_event(
            token, "research_activity", f'{{"i":{index}}}', timestamp=now
        )
    page1 = await repos.runs.list_run_events_after(token, 0, limit=100)
    assert len(page1) == 100
    assert [e.sequence for e in page1] == list(range(1, 101))
    page2 = await repos.runs.list_run_events_after(token, 100, limit=100)
    assert len(page2) == 5
    assert [e.sequence for e in page2] == list(range(101, 106))
    page3 = await repos.runs.list_run_events_after(token, 105, limit=100)
    assert page3 == []
    clamped = await repos.runs.list_run_events_after(token, 0, limit=9999)
    assert len(clamped) == 105


async def test_transaction_rollback_is_atomic_and_idempotency_unique_scope_enforced(
    harness: Harness,
) -> None:
    """BR5.2: aborted step leaves no partial run/event/checkpoint/idempotency writes; unique scoped key enforced."""
    repos = harness.runtime.repos
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    token = generate_capability()
    with pytest.raises(RuntimeError):
        async with harness.runtime.db.transaction():
            await repos.runs.create_run(_run(token, "submitted", now))
            await repos.runs.append_run_event(token, "run_created", "{}", timestamp=now)
            await repos.runs.append_checkpoint(
                run_id=token,
                thread_id="t",
                step="run_created",
                state_ref="run_created",
                completed_steps=["run_created"],
                created_at=now,
            )
            raise RuntimeError("abort")
    assert await repos.runs.get_run(token) is None
    assert await repos.runs.list_run_events_after(token, 0) == []
    assert await repos.runs.list_checkpoints(token) == []

    # Commit path persists atomically and unique constraints are enforced.
    await repos.runs.create_run(_run(token, "submitted", now))
    await repos.runs.append_run_event(token, "run_created", "{}", timestamp=now)
    with pytest.raises(Exception) as excinfo:
        await repos.runs.save_checkpoint(
            WorkflowCheckpoint(
                "cp1", token, "t", 1, "run_created", "ref", now, ["run_created"]
            )
        )
        await repos.runs.save_checkpoint(
            WorkflowCheckpoint(
                "cp2", token, "t", 1, "run_created", "ref2", now, ["run_created"]
            )
        )
    assert is_unique_violation(excinfo.value)


async def test_entity_constraints_approval_plan_task_report_sections_and_input_validation(
    harness: Harness,
) -> None:
    """C-13..C-17/entities: approval one-per-run, plan sequence unique, exactly four report sections."""
    repos = harness.runtime.repos
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    token = generate_capability()
    await repos.runs.create_run(_run(token, "submitted", now))
    await repos.runs.append_approval_decision(
        ApprovalDecision("ap1", token, "approved", now, 1)
    )
    with pytest.raises(Exception) as excinfo:
        await repos.runs.append_approval_decision(
            ApprovalDecision("ap2", token, "rejected", now, 1)
        )
    assert is_unique_violation(excinfo.value)

    plan = ResearchPlan("plan_1", token, 1, "awaiting_approval", now)
    tasks = [
        PlanTask("pt1", "plan_1", "Title", "Desc", "market_intelligence", 1),
        PlanTask("pt2", "plan_1", "Title2", "Desc2", "competitor_intelligence", 2),
    ]
    await repos.plans.create_plan(plan, tasks)
    assert [t.plan_task_id for t in await repos.plans.list_tasks("plan_1")] == [
        "pt1",
        "pt2",
    ]
    duplicate_plan = ResearchPlan("plan_2", token, 1, "awaiting_approval", now)
    with pytest.raises(Exception) as excinfo_plan:
        await repos.plans.create_plan(duplicate_plan, [])
    assert is_unique_violation(excinfo_plan.value)

    report = Report("rep_1", token, "COMPLETED", now)
    sections = [
        ReportSection(f"sec_{i}", "rep_1", section_type, "content", [])
        for i, section_type in enumerate(
            ("verified_findings", "estimates", "assumptions")
        )
    ]
    with pytest.raises(AppError) as excinfo_report:
        await repos.reports.create_report(report, sections)
    assert excinfo_report.value.code == "invalid_state"
    assert await repos.reports.get_report_by_run(token) is None
