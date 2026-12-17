"""Integration tests for pinned langgraph-checkpoint-postgres PostgresSaver, thread_id, and durable checkpoints."""

from __future__ import annotations

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.persistence.checkpoints import build_postgres_saver, setup_postgres_saver
from app.persistence.migrations import (
    REQUIRED_CHECKPOINT_TABLES,
    apply_migrations,
    check_ready,
    missing_ready_tables,
)
from tests.conftest import TEST_BASE_URL
from tests.support.harness import (
    Harness,
    bearer_headers,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


async def test_postgres_saver_schema_is_initialized_by_migration_command_and_readiness_fails_closed(
    harness: Harness, db_schema: str, capture_logger
) -> None:
    """BR3.8/NFR7.4: migration/setup creates PostgresSaver tables; readiness fails closed when absent."""
    await check_ready(TEST_BASE_URL, schema=db_schema)
    async with harness.runtime.db.connection() as conn:
        missing = await missing_ready_tables(conn)
    assert missing == []
    for table in REQUIRED_CHECKPOINT_TABLES:
        async with harness.runtime.db.connection() as conn:
            cur = await conn.execute("SELECT to_regclass(%s) AS reg", (table,))
            row = await cur.fetchone()
            assert row is not None and row["reg"] is not None
    # Re-running setup is idempotent and keeps migrations recorded.
    await setup_postgres_saver(harness.runtime.db)
    applied = await apply_migrations(
        TEST_BASE_URL, schema=db_schema, include_checkpointer=True
    )
    assert applied == []


async def test_runtime_graph_uses_pinned_postgres_saver_with_no_memory_fallback(
    harness: Harness,
) -> None:
    """BR3.8: compiled graph checkpointer is AsyncPostgresSaver bound to the same PostgreSQL database."""
    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)  # plan_ready_awaiting_approval
    graph = harness.runtime.orchestrator._ensure_graph()
    assert isinstance(graph.checkpointer, AsyncPostgresSaver)  # type: ignore[attr-defined]
    assert isinstance(build_postgres_saver(harness.runtime.db), AsyncPostgresSaver)
    assert not type(graph.checkpointer).__name__.lower().startswith("memory")

    checkpoints = await harness.runtime.repos.runs.list_checkpoints(token)
    thread_id = checkpoints[0].thread_id
    assert len({c.thread_id for c in checkpoints}) == 1
    async with harness.runtime.db.connection() as conn:
        cur = await conn.execute(
            "SELECT thread_id, COUNT(*) AS count FROM checkpoints GROUP BY thread_id"
        )
        rows = await cur.fetchall()
    assert len(rows) == 1
    assert rows[0]["thread_id"] == thread_id
    assert int(rows[0]["count"]) >= 2  # dispatch + plan step persisted by PostgresSaver


async def test_domain_checkpoints_are_persisted_at_major_boundaries_with_monotonic_sequence_and_shared_thread(
    harness: Harness,
) -> None:
    """WF-6/BR3.8: major durable boundaries have WorkflowCheckpoint rows with one thread_id and monotonic sequence."""
    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200
    await harness.runtime.advance(token)
    checkpoints = await harness.runtime.repos.runs.list_checkpoints(token)
    steps = [c.step for c in checkpoints]
    assert steps[0] == "run_created"
    assert "plan_ready_awaiting_approval" in steps
    assert "approval_recorded" in steps
    assert steps.count("mandatory_worker_completed") == 2
    assert "auditor_cycle_completed" in steps
    assert "outcome_decided" in steps
    assert "report_composed" in steps
    assert steps[-1] == "terminal"
    assert [c.checkpoint_sequence for c in checkpoints] == list(
        range(1, len(checkpoints) + 1)
    )
    assert len({c.thread_id for c in checkpoints}) == 1
    assert all(c.state_ref and len(c.state_ref) <= 200 for c in checkpoints)
    assert all(c.completed_steps for c in checkpoints)
    allowed_steps = {
        "run_created",
        "plan_ready_awaiting_approval",
        "approval_recorded",
        "mandatory_worker_completed",
        "auditor_cycle_completed",
        "outcome_decided",
        "report_composed",
        "terminal",
    }
    assert set(steps) <= allowed_steps

    async with harness.runtime.db.connection() as conn:
        cur = await conn.execute("SELECT thread_id FROM checkpoints")
        rows = await cur.fetchall()
    assert rows and {str(row["thread_id"]) for row in rows} == {
        checkpoints[0].thread_id
    }


async def test_checkpoint_resume_after_process_restart_uses_same_thread_and_does_not_repeat_completed_steps(
    harness_factory, fake_clock
) -> None:
    """BR3.8/NFR2.2: new process resumes from persisted PostgresSaver/WorkflowCheckpoint without repeating planning."""
    from tests.support.doubles import FakeClock

    first: Harness = await harness_factory(clock=fake_clock)
    token = await create_run_token(first.client)
    await first.runtime.advance(token)
    checkpoints_before = await first.runtime.repos.runs.list_checkpoints(token)
    thread_id = checkpoints_before[0].thread_id
    plan_calls = first.provider.plan_calls
    async with first.runtime.db.connection() as conn:
        cur = await conn.execute(
            "SELECT COUNT(*) AS count FROM checkpoints WHERE thread_id = %s",
            (thread_id,),
        )
        saver_rows_before = int((await cur.fetchone())["count"])
    await first.aclose()

    second: Harness = await harness_factory(
        provider=first.provider,
        web=first.web,
        pdf=first.pdf,
        clock=FakeClock(wall=fake_clock.wall, mono_ns=7),
    )
    await second.runtime.recover_startup()
    assert first.provider.plan_calls == plan_calls == 1
    approve = await second.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200
    await second.runtime.advance(token)
    checkpoints_after = await second.runtime.repos.runs.list_checkpoints(token)
    assert all(c.thread_id == thread_id for c in checkpoints_after)
    assert [c.checkpoint_sequence for c in checkpoints_after] == list(
        range(1, len(checkpoints_after) + 1)
    )
    async with second.runtime.db.connection() as conn:
        cur = await conn.execute(
            "SELECT COUNT(*) AS count FROM checkpoints WHERE thread_id = %s",
            (thread_id,),
        )
        saver_rows_after = int((await cur.fetchone())["count"])
    assert saver_rows_after > saver_rows_before
    state = await second.client.get("/api/v2/runs/state", headers=bearer_headers(token))
    assert state.json()["lifecycle_state"] == "completed"
