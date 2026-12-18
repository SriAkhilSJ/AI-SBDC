"""PostgreSQL repository ports/adapters (C-13 to C-17, C-18 to C-21).

Rationale: every entity has one owning repository adapter; all reads/writes are
scoped by run_id, multi-row steps share the caller's transaction, event
sequence assignment and checkpoint sequencing lock the run row, and skeleton
projection adapters expose only the declared read/delete/upsert operations.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from datetime import datetime, timezone
from typing import Any, TypeVar

from psycopg import AsyncConnection, sql
from psycopg.types.json import Jsonb

from app.domain.entities import (
    ApprovalDecision,
    AuditFinding,
    Claim,
    ClaimEvidenceLink,
    DeletionResult,
    EvidenceRecord,
    IdempotencyRecord,
    PdfExport,
    PlanTask,
    Report,
    ReportSection,
    ResearchPlan,
    ResearchRun,
    ReworkCycle,
    RunDeletionRecord,
    RunEvent,
    ToolInvocation,
    WorkerExecution,
    WorkflowCheckpoint,
)
from app.domain.state_machine import (
    ACTIVE_STATES,
    assert_transition,
    history_status_for,
)
from app.observability.errors import AppError, invalid_state

T = TypeVar("T")

REQUIRED_SECTION_TYPES: tuple[str, ...] = (
    "verified_findings",
    "estimates",
    "assumptions",
    "unknowns_limitations",
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _entity(cls: type[T], row: dict[str, Any] | None) -> T:
    if row is None:
        raise AppError("internal_error", 500)
    return cls(**dict(row))


def _adapt(column: str, value: Any) -> Any:
    if column == "metadata" and isinstance(value, dict):
        return Jsonb(value)
    return value


async def _insert_entity(
    conn: AsyncConnection[Any],
    table: str,
    columns: list[str],
    entity: Any,
    *,
    conflict_clause: str = "",
) -> dict[str, Any]:
    query = sql.SQL("INSERT INTO {} ({}) VALUES ({}) {} RETURNING *").format(
        sql.Identifier(table),
        sql.SQL(", ").join(sql.Identifier(col) for col in columns),
        sql.SQL(", ").join(sql.Placeholder() for _ in columns),
        sql.SQL(conflict_clause),
    )
    values = [_adapt(col, getattr(entity, col)) for col in columns]
    cur = await conn.execute(query, values)
    row = await cur.fetchone()
    if row is None:
        raise AppError("internal_error", 500)
    return dict(row)


async def _update_fields(
    conn: AsyncConnection[Any],
    table: str,
    key_column: str,
    key_value: Any,
    fields: dict[str, Any],
) -> dict[str, Any] | None:
    if not fields:
        raise AppError("internal_error", 500)
    assignments = sql.SQL(", ").join(
        sql.SQL("{} = %s").format(sql.Identifier(col)) for col in fields
    )
    query = sql.SQL("UPDATE {} SET {} WHERE {} = %s RETURNING *").format(
        sql.Identifier(table),
        assignments,
        sql.Identifier(key_column),
    )
    values = [_adapt(col, value) for col, value in fields.items()] + [key_value]
    cur = await conn.execute(query, values)
    row = await cur.fetchone()
    return dict(row) if row is not None else None


def _fields_from_entity(entity: Any, columns: list[str]) -> list[str]:
    return columns


class RunRepository:
    """U1-owned ResearchRun, ApprovalDecision, WorkflowCheckpoint, RunEvent adapter."""

    def __init__(self, db: Any) -> None:
        self.db = db

    # ---- ResearchRun -------------------------------------------------
    async def create_run(
        self,
        run: ResearchRun,
        conn: AsyncConnection[Any] | None = None,
    ) -> ResearchRun:
        async with self.db.use_connection(conn) as c:
            columns = [
                "run_id",
                "idea_text",
                "objectives",
                "constraints",
                "place",
                "lifecycle_state",
                "history_status",
                "approved_plan_version",
                "report_id",
                "outcome",
                "failure_code",
                "failure_stage",
                "failure_reason",
                "retry_allowed",
                "limitations_notice",
                "deletion_state",
                "completion_duration_ms",
                "created_at",
                "updated_at",
                "completed_at",
                "retry_of_run_id",
            ]
            row = await _insert_entity(c, "research_run", columns, run)
            return _entity(ResearchRun, row)

    async def get_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> ResearchRun | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM research_run WHERE run_id = %s", (run_id,)
            )
            row = await cur.fetchone()
            return _entity(ResearchRun, dict(row)) if row is not None else None

    async def get_run_for_update(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> ResearchRun | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM research_run WHERE run_id = %s FOR UPDATE", (run_id,)
            )
            row = await cur.fetchone()
            return _entity(ResearchRun, dict(row)) if row is not None else None

    async def run_continues_for_share(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> bool:
        """Single-query continuation guard that locks the run row FOR SHARE.

        Rationale: U1's continuation guard runs on the U3 write transaction's
        ambient connection, so FOR SHARE serialises durable revocation against
        U3 commits while allowing concurrent workers to proceed. A pending
        deletion record or in-progress/incomplete run deletion returns false.
        """

        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                """
                SELECT r.deletion_state,
                       EXISTS (
                           SELECT 1 FROM run_deletion_record d
                           WHERE d.run_id = r.run_id
                             AND d.state IN ('in_progress', 'incomplete')
                       ) AS deletion_pending
                FROM research_run r
                WHERE r.run_id = %s
                FOR SHARE
                """,
                (run_id,),
            )
            row = await cur.fetchone()
            if row is None:
                return False
            if row["deletion_state"] in ("in_progress", "incomplete"):
                return False
            return not bool(row["deletion_pending"])

    async def list_runs(
        self, conn: AsyncConnection[Any] | None = None
    ) -> list[ResearchRun]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM research_run ORDER BY created_at, run_id"
            )
            rows = await cur.fetchall()
            return [_entity(ResearchRun, dict(r)) for r in rows]

    async def has_active_run(self, conn: AsyncConnection[Any] | None = None) -> bool:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT 1 FROM research_run WHERE lifecycle_state = ANY(%s) LIMIT 1",
                (sorted(ACTIVE_STATES),),
            )
            return (await cur.fetchone()) is not None

    async def get_active_run(
        self, conn: AsyncConnection[Any] | None = None
    ) -> ResearchRun | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM research_run WHERE lifecycle_state = ANY(%s) "
                "ORDER BY created_at LIMIT 1",
                (sorted(ACTIVE_STATES),),
            )
            row = await cur.fetchone()
            return _entity(ResearchRun, dict(row)) if row is not None else None

    async def update_run_fields(
        self,
        run_id: str,
        fields: dict[str, Any],
        conn: AsyncConnection[Any] | None = None,
    ) -> ResearchRun:
        allowed = {
            "lifecycle_state",
            "history_status",
            "approved_plan_version",
            "report_id",
            "outcome",
            "failure_code",
            "failure_stage",
            "failure_reason",
            "retry_allowed",
            "limitations_notice",
            "deletion_state",
            "completion_duration_ms",
            "updated_at",
            "completed_at",
        }
        filtered = {k: v for k, v in fields.items() if k in allowed}
        if "updated_at" not in filtered:
            filtered["updated_at"] = _now()
        async with self.db.use_connection(conn) as c:
            row = await _update_fields(c, "research_run", "run_id", run_id, filtered)
            if row is None:
                raise invalid_state("The research run is no longer available.")
            return _entity(ResearchRun, row)

    async def transition_run(
        self,
        run_id: str,
        next_state: str,
        *,
        expected_state: str | None = None,
        fields: dict[str, Any] | None = None,
        conn: AsyncConnection[Any] | None = None,
    ) -> ResearchRun:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM research_run WHERE run_id = %s FOR UPDATE", (run_id,)
            )
            row = await cur.fetchone()
            if row is None:
                raise invalid_state("The research run is no longer available.")
            current = _entity(ResearchRun, dict(row))
            if expected_state is not None and current.lifecycle_state != expected_state:
                raise invalid_state(
                    "This action is not valid for the run's current state."
                )
            assert_transition(current.lifecycle_state, next_state)
            update_fields = dict(fields or {})
            update_fields["lifecycle_state"] = next_state
            update_fields["history_status"] = history_status_for(next_state)
            update_fields.setdefault("updated_at", _now())
            updated = await _update_fields(
                c, "research_run", "run_id", run_id, update_fields
            )
            return _entity(ResearchRun, updated)

    # ---- ApprovalDecision --------------------------------------------
    async def append_approval_decision(
        self,
        decision: ApprovalDecision,
        conn: AsyncConnection[Any] | None = None,
    ) -> ApprovalDecision:
        async with self.db.use_connection(conn) as c:
            row = await _insert_entity(
                c,
                "approval_decision",
                ["approval_id", "run_id", "decision", "decided_at", "plan_version"],
                decision,
            )
            return _entity(ApprovalDecision, row)

    async def get_approval_decision(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> ApprovalDecision | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM approval_decision WHERE run_id = %s", (run_id,)
            )
            row = await cur.fetchone()
            return _entity(ApprovalDecision, dict(row)) if row is not None else None

    # ---- WorkflowCheckpoint ------------------------------------------
    async def save_checkpoint(
        self,
        checkpoint: WorkflowCheckpoint,
        conn: AsyncConnection[Any] | None = None,
    ) -> WorkflowCheckpoint:
        async with self.db.use_connection(conn) as c:
            sequence = checkpoint.checkpoint_sequence
            if sequence <= 0:
                cur = await c.execute(
                    "SELECT run_id FROM research_run WHERE run_id = %s FOR UPDATE",
                    (checkpoint.run_id,),
                )
                if await cur.fetchone() is None:
                    raise invalid_state("The research run is no longer available.")
                cur = await c.execute(
                    "SELECT COALESCE(MAX(checkpoint_sequence), 0) + 1 AS next_seq "
                    "FROM workflow_checkpoint WHERE run_id = %s",
                    (checkpoint.run_id,),
                )
                next_row = await cur.fetchone()
                sequence = int(next_row["next_seq"]) if next_row is not None else 1
                save_obj = WorkflowCheckpoint(
                    checkpoint_id=checkpoint.checkpoint_id,
                    run_id=checkpoint.run_id,
                    thread_id=checkpoint.thread_id,
                    checkpoint_sequence=sequence,
                    step=checkpoint.step,
                    state_ref=checkpoint.state_ref,
                    completed_steps=list(checkpoint.completed_steps),
                    created_at=checkpoint.created_at,
                )
            else:
                save_obj = checkpoint
            row = await _insert_entity(
                c,
                "workflow_checkpoint",
                [
                    "checkpoint_id",
                    "run_id",
                    "thread_id",
                    "checkpoint_sequence",
                    "step",
                    "state_ref",
                    "completed_steps",
                    "created_at",
                ],
                save_obj,
            )
            return _entity(WorkflowCheckpoint, row)

    async def append_checkpoint(
        self,
        *,
        run_id: str,
        thread_id: str,
        step: str,
        state_ref: str,
        completed_steps: list[str],
        created_at: datetime,
        conn: AsyncConnection[Any] | None = None,
    ) -> WorkflowCheckpoint:
        checkpoint = WorkflowCheckpoint(
            checkpoint_id=f"cp_{uuid.uuid4().hex}",
            run_id=run_id,
            thread_id=thread_id,
            checkpoint_sequence=0,
            step=step,
            state_ref=state_ref,
            completed_steps=list(dict.fromkeys(completed_steps)),
            created_at=created_at,
        )
        return await self.save_checkpoint(checkpoint, conn=conn)

    async def load_latest_checkpoint(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> WorkflowCheckpoint | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM workflow_checkpoint WHERE run_id = %s "
                "ORDER BY checkpoint_sequence DESC LIMIT 1",
                (run_id,),
            )
            row = await cur.fetchone()
            return _entity(WorkflowCheckpoint, dict(row)) if row is not None else None

    async def list_checkpoints(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> list[WorkflowCheckpoint]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM workflow_checkpoint WHERE run_id = %s "
                "ORDER BY checkpoint_sequence",
                (run_id,),
            )
            rows = await cur.fetchall()
            return [_entity(WorkflowCheckpoint, dict(r)) for r in rows]

    # ---- RunEvent ----------------------------------------------------
    async def append_run_event(
        self,
        run_id: str,
        event_type: str,
        payload_summary: str,
        timestamp: datetime | None = None,
        tool_invocation_id: str | None = None,
        conn: AsyncConnection[Any] | None = None,
    ) -> RunEvent:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT run_id FROM research_run WHERE run_id = %s FOR UPDATE",
                (run_id,),
            )
            if await cur.fetchone() is None:
                raise invalid_state("The research run is no longer available.")
            cur = await c.execute(
                "SELECT COALESCE(MAX(sequence), 0) + 1 AS next_seq "
                "FROM run_event WHERE run_id = %s",
                (run_id,),
            )
            next_row = await cur.fetchone()
            sequence = int(next_row["next_seq"]) if next_row is not None else 1
            event = RunEvent(
                event_id=f"evt_{uuid.uuid4().hex}",
                run_id=run_id,
                sequence=sequence,
                event_type=event_type,
                timestamp=timestamp or _now(),
                payload_summary=payload_summary,
                tool_invocation_id=tool_invocation_id,
            )
            row = await _insert_entity(
                c,
                "run_event",
                [
                    "event_id",
                    "run_id",
                    "sequence",
                    "event_type",
                    "timestamp",
                    "payload_summary",
                    "tool_invocation_id",
                ],
                event,
            )
            return _entity(RunEvent, row)

    async def list_run_events_after(
        self,
        run_id: str,
        sequence: int,
        limit: int = 100,
        conn: AsyncConnection[Any] | None = None,
    ) -> list[RunEvent]:
        bounded_limit = max(1, min(int(limit), 500))
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM run_event WHERE run_id = %s AND sequence > %s "
                "ORDER BY sequence LIMIT %s",
                (run_id, sequence, bounded_limit),
            )
            rows = await cur.fetchall()
            return [_entity(RunEvent, dict(r)) for r in rows]

    async def get_latest_run_event(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> RunEvent | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM run_event WHERE run_id = %s ORDER BY sequence DESC LIMIT 1",
                (run_id,),
            )
            row = await cur.fetchone()
            return _entity(RunEvent, dict(row)) if row is not None else None

    async def get_event_count(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> int:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT COUNT(*) AS count FROM run_event WHERE run_id = %s", (run_id,)
            )
            row = await cur.fetchone()
            return int(row["count"]) if row is not None else 0

    # ---- Deletion helpers --------------------------------------------
    async def delete_approvals(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute(
                "DELETE FROM approval_decision WHERE run_id = %s", (run_id,)
            )

    async def delete_checkpoints(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute(
                "DELETE FROM workflow_checkpoint WHERE run_id = %s", (run_id,)
            )

    async def delete_events(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute("DELETE FROM run_event WHERE run_id = %s", (run_id,))

    async def delete_run_row(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            # Keep retry children intact if they are not deleted; the schema's
            # ON DELETE SET NULL is the primary guard, and this explicit unlink
            # also protects databases upgraded concurrently.
            await c.execute(
                "UPDATE research_run SET retry_of_run_id = NULL "
                "WHERE retry_of_run_id = %s",
                (run_id,),
            )
            await c.execute("DELETE FROM research_run WHERE run_id = %s", (run_id,))

    async def delete_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> DeletionResult:
        await self.delete_approvals(run_id, conn=conn)
        await self.delete_checkpoints(run_id, conn=conn)
        await self.delete_events(run_id, conn=conn)
        await self.delete_run_row(run_id, conn=conn)
        return DeletionResult(
            unit="U1-ResearchOrchestrator",
            deleted_categories=["approvals", "checkpoints", "events", "run"],
            remaining_categories=[],
            complete=True,
        )


class IdempotencyRepository:
    """U1 technical IdempotencyRecord adapter."""

    def __init__(self, db: Any) -> None:
        self.db = db

    async def get(
        self,
        operation: str,
        run_id: str | None,
        idempotency_key: str,
        conn: AsyncConnection[Any] | None = None,
    ) -> IdempotencyRecord | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM idempotency_record WHERE operation = %s "
                "AND run_id IS NOT DISTINCT FROM %s AND idempotency_key = %s",
                (operation, run_id, idempotency_key),
            )
            row = await cur.fetchone()
            return _entity(IdempotencyRecord, dict(row)) if row is not None else None

    async def save(
        self,
        record: IdempotencyRecord,
        conn: AsyncConnection[Any] | None = None,
    ) -> IdempotencyRecord:
        async with self.db.use_connection(conn) as c:
            row = await _insert_entity(
                c,
                "idempotency_record",
                [
                    "idempotency_id",
                    "operation",
                    "run_id",
                    "idempotency_key",
                    "request_fingerprint",
                    "response_status",
                    "response_body_ref",
                    "created_at",
                    "expires_at",
                ],
                record,
            )
            return _entity(IdempotencyRecord, row)

    async def delete_by_id(
        self, idempotency_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute(
                "DELETE FROM idempotency_record WHERE idempotency_id = %s",
                (idempotency_id,),
            )

    async def delete_run_scoped(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> int:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "DELETE FROM idempotency_record WHERE run_id = %s AND operation <> 'createRun'",
                (run_id,),
            )
            return int(cur.rowcount or 0)

    async def delete_expired(
        self, now: datetime, conn: AsyncConnection[Any] | None = None
    ) -> int:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "DELETE FROM idempotency_record WHERE expires_at <= %s", (now,)
            )
            return int(cur.rowcount or 0)

    async def list_all(
        self, conn: AsyncConnection[Any] | None = None
    ) -> list[IdempotencyRecord]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM idempotency_record ORDER BY created_at"
            )
            rows = await cur.fetchall()
            return [_entity(IdempotencyRecord, dict(r)) for r in rows]


class DeletionRepository:
    """U1 technical RunDeletionRecord adapter."""

    def __init__(self, db: Any) -> None:
        self.db = db

    async def get_by_digest(
        self, capability_digest: str, conn: AsyncConnection[Any] | None = None
    ) -> RunDeletionRecord | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM run_deletion_record WHERE capability_digest = %s",
                (capability_digest,),
            )
            row = await cur.fetchone()
            return _entity(RunDeletionRecord, dict(row)) if row is not None else None

    async def get_by_run_id(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> RunDeletionRecord | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM run_deletion_record WHERE run_id = %s ORDER BY started_at DESC LIMIT 1",
                (run_id,),
            )
            row = await cur.fetchone()
            return _entity(RunDeletionRecord, dict(row)) if row is not None else None

    async def create(
        self,
        record: RunDeletionRecord,
        conn: AsyncConnection[Any] | None = None,
    ) -> RunDeletionRecord:
        async with self.db.use_connection(conn) as c:
            row = await _insert_entity(
                c,
                "run_deletion_record",
                [
                    "deletion_id",
                    "capability_digest",
                    "run_id",
                    "state",
                    "deleted_categories",
                    "remaining_categories",
                    "delete_idempotency_key",
                    "started_at",
                    "updated_at",
                    "completed_at",
                    "purge_after",
                ],
                record,
            )
            return _entity(RunDeletionRecord, row)

    async def lock_by_digest(
        self, capability_digest: str, conn: AsyncConnection[Any] | None = None
    ) -> RunDeletionRecord | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM run_deletion_record WHERE capability_digest = %s FOR UPDATE",
                (capability_digest,),
            )
            row = await cur.fetchone()
            return _entity(RunDeletionRecord, dict(row)) if row is not None else None

    async def update_fields(
        self,
        deletion_id: str,
        fields: dict[str, Any],
        conn: AsyncConnection[Any] | None = None,
    ) -> RunDeletionRecord:
        async with self.db.use_connection(conn) as c:
            row = await _update_fields(
                c, "run_deletion_record", "deletion_id", deletion_id, fields
            )
            if row is None:
                raise AppError("internal_error", 500)
            return _entity(RunDeletionRecord, row)

    async def list_pending(
        self, conn: AsyncConnection[Any] | None = None
    ) -> list[RunDeletionRecord]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM run_deletion_record WHERE state IN ('in_progress', 'incomplete') "
                "ORDER BY started_at"
            )
            rows = await cur.fetchall()
            return [_entity(RunDeletionRecord, dict(r)) for r in rows]

    async def has_pending(self, conn: AsyncConnection[Any] | None = None) -> bool:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT 1 FROM run_deletion_record "
                "WHERE state IN ('in_progress', 'incomplete') LIMIT 1"
            )
            return (await cur.fetchone()) is not None

    async def list_expired_completed(
        self, now: datetime, conn: AsyncConnection[Any] | None = None
    ) -> list[RunDeletionRecord]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM run_deletion_record WHERE state = 'completed' "
                "AND purge_after IS NOT NULL AND purge_after <= %s",
                (now,),
            )
            rows = await cur.fetchall()
            return [_entity(RunDeletionRecord, dict(r)) for r in rows]

    async def delete_by_id(
        self, deletion_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute(
                "DELETE FROM run_deletion_record WHERE deletion_id = %s", (deletion_id,)
            )


class PlanRepository:
    """U2-owned ResearchPlan/PlanTask projection repository."""

    def __init__(self, db: Any) -> None:
        self.db = db

    async def create_plan(
        self,
        plan: ResearchPlan,
        tasks: list[PlanTask],
        conn: AsyncConnection[Any] | None = None,
    ) -> ResearchPlan:
        async with self.db.use_connection(conn) as c:
            row = await _insert_entity(
                c,
                "research_plan",
                ["plan_id", "run_id", "plan_version", "status", "created_at"],
                plan,
            )
            for task in tasks:
                await _insert_entity(
                    c,
                    "plan_task",
                    [
                        "plan_task_id",
                        "plan_id",
                        "title",
                        "description",
                        "capability",
                        "sequence",
                        "status",
                    ],
                    task,
                )
            return _entity(ResearchPlan, row)

    async def get_plan_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> ResearchPlan | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM research_plan WHERE run_id = %s", (run_id,)
            )
            row = await cur.fetchone()
            return _entity(ResearchPlan, dict(row)) if row is not None else None

    async def get_current_plan_version(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> int | None:
        plan = await self.get_plan_by_run(run_id, conn=conn)
        return plan.plan_version if plan is not None else None

    async def update_plan_status(
        self,
        plan_id: str,
        status: str,
        conn: AsyncConnection[Any] | None = None,
    ) -> ResearchPlan:
        async with self.db.use_connection(conn) as c:
            row = await _update_fields(
                c, "research_plan", "plan_id", plan_id, {"status": status}
            )
            if row is None:
                raise invalid_state("The research plan is no longer available.")
            return _entity(ResearchPlan, row)

    async def list_tasks(
        self, plan_id: str, conn: AsyncConnection[Any] | None = None
    ) -> list[PlanTask]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM plan_task WHERE plan_id = %s ORDER BY sequence",
                (plan_id,),
            )
            rows = await cur.fetchall()
            return [_entity(PlanTask, dict(r)) for r in rows]

    async def update_task_status(
        self,
        plan_task_id: str,
        status: str,
        conn: AsyncConnection[Any] | None = None,
    ) -> PlanTask:
        async with self.db.use_connection(conn) as c:
            row = await _update_fields(
                c, "plan_task", "plan_task_id", plan_task_id, {"status": status}
            )
            if row is None:
                raise invalid_state("The plan task is no longer available.")
            return _entity(PlanTask, row)

    async def delete_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> DeletionResult:
        async with self.db.use_connection(conn) as c:
            await c.execute(
                "DELETE FROM plan_task WHERE plan_id IN "
                "(SELECT plan_id FROM research_plan WHERE run_id = %s)",
                (run_id,),
            )
            await c.execute("DELETE FROM research_plan WHERE run_id = %s", (run_id,))
        return DeletionResult(
            unit="U2-ResearchPlanner",
            deleted_categories=["plan"],
            remaining_categories=[],
            complete=True,
        )


class WorkerExecutionRepository:
    """U3-owned worker execution projection repository for one capability table."""

    ALLOWED_TABLES = (
        "market_intelligence_execution",
        "competitor_intelligence_execution",
    )

    def __init__(self, db: Any, table_name: str) -> None:
        if table_name not in self.ALLOWED_TABLES:
            raise ValueError("unsupported worker execution table")
        self.db = db
        self.table_name = table_name

    async def save_execution(
        self,
        execution: WorkerExecution,
        conn: AsyncConnection[Any] | None = None,
    ) -> WorkerExecution:
        async with self.db.use_connection(conn) as c:
            row = await _insert_entity(
                c,
                self.table_name,
                [
                    "execution_id",
                    "run_id",
                    "plan_task_id",
                    "status",
                    "attempt",
                    "error",
                    "evidence_record_ids",
                    "retry_state",
                    "started_at",
                    "finished_at",
                ],
                execution,
            )
            return _entity(WorkerExecution, row)

    async def list_executions_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> list[WorkerExecution]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                sql.SQL(
                    "SELECT * FROM {} WHERE run_id = %s ORDER BY started_at NULLS FIRST"
                ).format(sql.Identifier(self.table_name)),
                (run_id,),
            )
            rows = await cur.fetchall()
            return [_entity(WorkerExecution, dict(r)) for r in rows]

    async def get_execution(
        self, execution_id: str, conn: AsyncConnection[Any] | None = None
    ) -> WorkerExecution | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                sql.SQL("SELECT * FROM {} WHERE execution_id = %s").format(
                    sql.Identifier(self.table_name)
                ),
                (execution_id,),
            )
            row = await cur.fetchone()
            return _entity(WorkerExecution, dict(row)) if row is not None else None

    async def update_execution(
        self,
        execution_id: str,
        status: str,
        attempt: int,
        error: str | None,
        evidence_record_ids: list[str],
        retry_state: str,
        finished_at: datetime | None,
        conn: AsyncConnection[Any] | None = None,
    ) -> WorkerExecution:
        async with self.db.use_connection(conn) as c:
            row = await _update_fields(
                c,
                self.table_name,
                "execution_id",
                execution_id,
                {
                    "status": status,
                    "attempt": attempt,
                    "error": error,
                    "evidence_record_ids": list(evidence_record_ids),
                    "retry_state": retry_state,
                    "finished_at": finished_at,
                },
            )
            if row is None:
                raise invalid_state("The worker execution is no longer available.")
            return _entity(WorkerExecution, row)

    async def delete_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute(
                sql.SQL("DELETE FROM {} WHERE run_id = %s").format(
                    sql.Identifier(self.table_name)
                ),
                (run_id,),
            )


class ToolInvocationRepository:
    """U3-owned ToolInvocation projection repository."""

    def __init__(self, db: Any) -> None:
        self.db = db

    async def record_invocation(
        self,
        invocation: ToolInvocation,
        conn: AsyncConnection[Any] | None = None,
    ) -> ToolInvocation:
        async with self.db.use_connection(conn) as c:
            row = await _insert_entity(
                c,
                "tool_invocation",
                [
                    "invocation_id",
                    "run_id",
                    "tool_name",
                    "status",
                    "started_at",
                    "finished_at",
                    "summary",
                    "error",
                ],
                invocation,
            )
            return _entity(ToolInvocation, row)

    async def get_invocation(
        self, invocation_id: str, conn: AsyncConnection[Any] | None = None
    ) -> ToolInvocation | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM tool_invocation WHERE invocation_id = %s",
                (invocation_id,),
            )
            row = await cur.fetchone()
            return _entity(ToolInvocation, dict(row)) if row is not None else None

    async def update_invocation(
        self,
        invocation_id: str,
        status: str,
        summary: str | None,
        error: str | None,
        finished_at: datetime | None,
        conn: AsyncConnection[Any] | None = None,
        *,
        started_at: datetime | None = None,
    ) -> ToolInvocation:
        fields: dict[str, Any] = {
            "status": status,
            "summary": summary,
            "error": error,
            "finished_at": finished_at,
        }
        if started_at is not None:
            fields["started_at"] = started_at
        async with self.db.use_connection(conn) as c:
            row = await _update_fields(
                c, "tool_invocation", "invocation_id", invocation_id, fields
            )
            if row is None:
                raise invalid_state("The tool invocation is no longer available.")
            return _entity(ToolInvocation, row)

    async def list_invocations_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> list[ToolInvocation]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM tool_invocation WHERE run_id = %s "
                "ORDER BY started_at NULLS FIRST, invocation_id",
                (run_id,),
            )
            rows = await cur.fetchall()
            return [_entity(ToolInvocation, dict(r)) for r in rows]

    async def delete_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute("DELETE FROM tool_invocation WHERE run_id = %s", (run_id,))


class EvidenceRepository:
    """U3-owned EvidenceRecord/Claim/ClaimEvidenceLink projection repository."""

    def __init__(self, db: Any) -> None:
        self.db = db

    async def register_evidence_with_status(
        self,
        record: EvidenceRecord,
        conn: AsyncConnection[Any] | None = None,
    ) -> tuple[EvidenceRecord, bool]:
        """Upsert evidence and report whether this call created the row (dedup)."""

        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                """
                INSERT INTO evidence_record (
                    evidence_id, run_id, source_url, source_title, source_type,
                    retrieved_at, excerpt, raw_excerpt, metadata, dedup_key,
                    independence_key, conflict_status
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (evidence_id) DO NOTHING
                RETURNING *
                """,
                (
                    record.evidence_id,
                    record.run_id,
                    record.source_url,
                    record.source_title,
                    record.source_type,
                    record.retrieved_at,
                    record.excerpt,
                    record.raw_excerpt,
                    Jsonb(record.metadata) if record.metadata is not None else None,
                    record.dedup_key,
                    record.independence_key,
                    record.conflict_status,
                ),
            )
            row = await cur.fetchone()
            if row is not None:
                return _entity(EvidenceRecord, dict(row)), True
            cur = await c.execute(
                "SELECT * FROM evidence_record WHERE evidence_id = %s",
                (record.evidence_id,),
            )
            existing = await cur.fetchone()
            if existing is None:
                raise AppError("internal_error", 500)
            return _entity(EvidenceRecord, dict(existing)), False

    async def register_evidence(
        self,
        record: EvidenceRecord,
        conn: AsyncConnection[Any] | None = None,
    ) -> EvidenceRecord:
        saved, _created = await self.register_evidence_with_status(record, conn=conn)
        return saved

    async def get_evidence_by_id(
        self, evidence_id: str, conn: AsyncConnection[Any] | None = None
    ) -> EvidenceRecord | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM evidence_record WHERE evidence_id = %s", (evidence_id,)
            )
            row = await cur.fetchone()
            return _entity(EvidenceRecord, dict(row)) if row is not None else None

    async def get_evidence_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> list[EvidenceRecord]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM evidence_record WHERE run_id = %s ORDER BY retrieved_at, evidence_id",
                (run_id,),
            )
            rows = await cur.fetchall()
            return [_entity(EvidenceRecord, dict(r)) for r in rows]

    async def upsert_claim(
        self,
        claim: Claim,
        conn: AsyncConnection[Any] | None = None,
    ) -> Claim:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                """
                INSERT INTO claim (claim_id, run_id, text, classification, verification_status)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (claim_id) DO UPDATE SET
                    text = EXCLUDED.text,
                    classification = EXCLUDED.classification,
                    verification_status = EXCLUDED.verification_status
                RETURNING *
                """,
                (
                    claim.claim_id,
                    claim.run_id,
                    claim.text,
                    claim.classification,
                    claim.verification_status,
                ),
            )
            row = await cur.fetchone()
            if row is None:
                raise AppError("internal_error", 500)
            return _entity(Claim, dict(row))

    async def upsert_claim_with_new_links(
        self,
        claim: Claim,
        links: list[ClaimEvidenceLink],
        conn: AsyncConnection[Any] | None = None,
    ) -> tuple[Claim | None, bool]:
        """Upsert a claim and, only when newly created, insert its links in one round trip.

        Existing claims return created=False without touching links so the
        registry can preserve existing links and recompute idempotently.
        """

        claim_params = [
            claim.claim_id,
            claim.run_id,
            claim.text,
            claim.classification,
            claim.verification_status,
        ]
        query: Any
        params: list[Any]
        if links:
            link_rows = sql.SQL(", ").join(
                [sql.SQL("(%s, %s, %s, %s, %s, %s)")] * len(links)
            )
            query = (
                sql.SQL(
                    "WITH upserted AS ("
                    "INSERT INTO claim (claim_id, run_id, text, classification, verification_status) "
                    "VALUES (%s, %s, %s, %s, %s) "
                    "ON CONFLICT (claim_id) DO UPDATE SET "
                    "text = EXCLUDED.text, classification = EXCLUDED.classification, "
                    "verification_status = EXCLUDED.verification_status "
                    "WHERE claim.run_id = EXCLUDED.run_id "
                    "RETURNING *, (xmax = 0) AS created"
                    "), inserted_links AS ("
                    "INSERT INTO claim_evidence_link (link_id, run_id, claim_id, evidence_id, "
                    "relationship_type, independence_assessment) "
                    "SELECT l.link_id, l.run_id, l.claim_id, l.evidence_id, "
                    "l.relationship_type, l.independence_assessment "
                    "FROM upserted u CROSS JOIN (VALUES "
                )
                + link_rows
                + sql.SQL(
                    ") AS l(link_id, run_id, claim_id, evidence_id, relationship_type, independence_assessment) "
                    "WHERE u.created "
                    "ON CONFLICT (claim_id, evidence_id, relationship_type) DO UPDATE SET "
                    "independence_assessment = EXCLUDED.independence_assessment "
                    "RETURNING link_id"
                    ") SELECT u.* FROM upserted u"
                )
            )
            params = list(claim_params) + [
                value
                for link in links
                for value in (
                    link.link_id,
                    link.run_id,
                    link.claim_id,
                    link.evidence_id,
                    link.relationship_type,
                    link.independence_assessment,
                )
            ]
        else:
            query = sql.SQL(
                "WITH upserted AS ("
                "INSERT INTO claim (claim_id, run_id, text, classification, verification_status) "
                "VALUES (%s, %s, %s, %s, %s) "
                "ON CONFLICT (claim_id) DO UPDATE SET "
                "text = EXCLUDED.text, classification = EXCLUDED.classification, "
                "verification_status = EXCLUDED.verification_status "
                "WHERE claim.run_id = EXCLUDED.run_id "
                "RETURNING *, (xmax = 0) AS created"
                ") SELECT u.* FROM upserted u"
            )
            params = list(claim_params)
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(query, params)
            row = await cur.fetchone()
            if row is None:
                return None, False
            row_dict = dict(row)
            created = bool(row_dict.pop("created", False))
            return _entity(Claim, row_dict), created

    async def upsert_claims_bulk(
        self,
        claims: list[Claim],
        conn: AsyncConnection[Any] | None = None,
    ) -> list[str]:
        """Insert/update a bounded batch of same-run claims; returns persisted IDs."""

        if not claims:
            return []
        values_sql = sql.SQL(", ").join([sql.SQL("(%s, %s, %s, %s, %s)")] * len(claims))
        query = (
            sql.SQL(
                "INSERT INTO claim (claim_id, run_id, text, classification, verification_status) VALUES "
            )
            + values_sql
            + sql.SQL(
                " ON CONFLICT (claim_id) DO UPDATE SET "
                "text = EXCLUDED.text, classification = EXCLUDED.classification, "
                "verification_status = EXCLUDED.verification_status "
                "WHERE claim.run_id = EXCLUDED.run_id RETURNING claim_id"
            )
        )
        params = [
            value
            for claim in claims
            for value in (
                claim.claim_id,
                claim.run_id,
                claim.text,
                claim.classification,
                claim.verification_status,
            )
        ]
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(query, params)
            rows = await cur.fetchall()
            return [str(row["claim_id"]) for row in rows]

    async def get_claim_by_id(
        self, claim_id: str, conn: AsyncConnection[Any] | None = None
    ) -> Claim | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM claim WHERE claim_id = %s", (claim_id,)
            )
            row = await cur.fetchone()
            if row is None:
                return None
            return _entity(Claim, dict(row))

    async def get_claims_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> list[dict[str, Any]]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM claim WHERE run_id = %s ORDER BY claim_id", (run_id,)
            )
            claim_rows = await cur.fetchall()
            cur = await c.execute(
                "SELECT * FROM claim_evidence_link WHERE run_id = %s ORDER BY link_id",
                (run_id,),
            )
            link_rows = await cur.fetchall()
            links = [_entity(ClaimEvidenceLink, dict(r)) for r in link_rows]
            grouped: dict[str, list[ClaimEvidenceLink]] = {}
            for link in links:
                grouped.setdefault(link.claim_id, []).append(link)
            return [
                {
                    "claim": _entity(Claim, dict(r)),
                    "links": grouped.get(str(r["claim_id"]), []),
                }
                for r in claim_rows
            ]

    async def get_links_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> list[ClaimEvidenceLink]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM claim_evidence_link WHERE run_id = %s ORDER BY link_id",
                (run_id,),
            )
            rows = await cur.fetchall()
            return [_entity(ClaimEvidenceLink, dict(r)) for r in rows]

    async def link_claim_evidence(
        self,
        link: ClaimEvidenceLink,
        conn: AsyncConnection[Any] | None = None,
    ) -> ClaimEvidenceLink:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                """
                INSERT INTO claim_evidence_link (
                    link_id, run_id, claim_id, evidence_id, relationship_type, independence_assessment
                ) VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (claim_id, evidence_id, relationship_type) DO UPDATE SET
                    independence_assessment = EXCLUDED.independence_assessment
                RETURNING *
                """,
                (
                    link.link_id,
                    link.run_id,
                    link.claim_id,
                    link.evidence_id,
                    link.relationship_type,
                    link.independence_assessment,
                ),
            )
            row = await cur.fetchone()
            if row is None:
                raise AppError("internal_error", 500)
            return _entity(ClaimEvidenceLink, dict(row))

    async def link_claim_evidence_many(
        self,
        links: list[ClaimEvidenceLink],
        conn: AsyncConnection[Any] | None = None,
    ) -> None:
        """Upsert a bounded claim-link batch in one round trip (claim/link performance)."""

        if not links:
            return
        placeholders = sql.SQL(", ").join(
            [sql.SQL("(%s, %s, %s, %s, %s, %s)")] * len(links)
        )
        query = (
            sql.SQL(
                "INSERT INTO claim_evidence_link ("
                "link_id, run_id, claim_id, evidence_id, relationship_type, independence_assessment"
                ") VALUES "
            )
            + placeholders
            + sql.SQL(
                " ON CONFLICT (claim_id, evidence_id, relationship_type) DO UPDATE SET "
                "independence_assessment = EXCLUDED.independence_assessment"
            )
        )
        params = [
            value
            for link in links
            for value in (
                link.link_id,
                link.run_id,
                link.claim_id,
                link.evidence_id,
                link.relationship_type,
                link.independence_assessment,
            )
        ]
        async with self.db.use_connection(conn) as c:
            await c.execute(query, params)

    async def mark_evidence_conflicting(
        self,
        evidence_ids: list[str],
        conn: AsyncConnection[Any] | None = None,
    ) -> list[str]:
        """Mark evidence conflicting in one statement; return IDs newly changed."""

        unique_ids = list(dict.fromkeys(evidence_ids))
        if not unique_ids:
            return []
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "UPDATE evidence_record SET conflict_status = 'conflicting' "
                "WHERE evidence_id = ANY(%s) AND conflict_status <> 'conflicting' "
                "RETURNING evidence_id",
                (unique_ids,),
            )
            rows = await cur.fetchall()
            return [str(row["evidence_id"]) for row in rows]

    async def get_links_for_claim(
        self, claim_id: str, conn: AsyncConnection[Any] | None = None
    ) -> list[ClaimEvidenceLink]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM claim_evidence_link WHERE claim_id = %s ORDER BY link_id",
                (claim_id,),
            )
            rows = await cur.fetchall()
            return [_entity(ClaimEvidenceLink, dict(r)) for r in rows]

    async def update_claim_text_classification(
        self,
        claim_id: str,
        text: str,
        classification: str,
        verification_status: str,
        conn: AsyncConnection[Any] | None = None,
    ) -> Claim:
        async with self.db.use_connection(conn) as c:
            row = await _update_fields(
                c,
                "claim",
                "claim_id",
                claim_id,
                {
                    "text": text,
                    "classification": classification,
                    "verification_status": verification_status,
                },
            )
            if row is None:
                raise invalid_state("The claim is no longer available.")
            return _entity(Claim, row)

    async def update_evidence_conflict_status(
        self,
        evidence_id: str,
        conflict_status: str,
        conn: AsyncConnection[Any] | None = None,
    ) -> EvidenceRecord:
        async with self.db.use_connection(conn) as c:
            row = await _update_fields(
                c,
                "evidence_record",
                "evidence_id",
                evidence_id,
                {"conflict_status": conflict_status},
            )
            if row is None:
                raise invalid_state("The evidence record is no longer available.")
            return _entity(EvidenceRecord, row)

    async def count_distinct_sources(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> int:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT COUNT(DISTINCT dedup_key) AS count FROM evidence_record WHERE run_id = %s",
                (run_id,),
            )
            row = await cur.fetchone()
            return int(row["count"]) if row is not None else 0

    async def verify_claim_evidence_readback(
        self,
        run_id: str,
        claim_id: str,
        evidence_id: str,
        conn: AsyncConnection[Any] | None = None,
    ) -> bool:
        """Durable read-back of persisted claim, links, and evidence in one query."""

        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                """
                SELECT EXISTS(
                           SELECT 1 FROM claim
                           WHERE run_id = %s AND claim_id = %s
                       )
                       AND EXISTS(
                           SELECT 1 FROM claim_evidence_link
                           WHERE run_id = %s AND claim_id = %s
                       )
                       AND EXISTS(
                           SELECT 1 FROM evidence_record
                           WHERE run_id = %s AND evidence_id = %s
                       ) AS durable
                """,
                (run_id, claim_id, run_id, claim_id, run_id, evidence_id),
            )
            row = await cur.fetchone()
            return bool(row is not None and row["durable"])

    async def delete_links_and_claims(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute(
                "DELETE FROM claim_evidence_link WHERE run_id = %s", (run_id,)
            )
            await c.execute("DELETE FROM claim WHERE run_id = %s", (run_id,))

    async def delete_evidence(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute("DELETE FROM evidence_record WHERE run_id = %s", (run_id,))

    async def delete_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> DeletionResult:
        await self.delete_links_and_claims(run_id, conn=conn)
        await self.delete_evidence(run_id, conn=conn)
        return DeletionResult(
            unit="U3-EvidenceRegistry",
            deleted_categories=["claims", "evidence"],
            remaining_categories=[],
            complete=True,
        )


class AuditRepository:
    """U4-owned AuditFinding/ReworkCycle projection repository."""

    def __init__(self, db: Any) -> None:
        self.db = db

    async def create_finding(
        self,
        finding: AuditFinding,
        conn: AsyncConnection[Any] | None = None,
    ) -> AuditFinding:
        async with self.db.use_connection(conn) as c:
            row = await _insert_entity(
                c,
                "audit_finding",
                [
                    "finding_id",
                    "run_id",
                    "claim_id",
                    "cycle",
                    "issue_type",
                    "severity",
                    "required_evidence",
                    "status",
                    "created_at",
                ],
                finding,
            )
            return _entity(AuditFinding, row)

    async def list_findings_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> list[AuditFinding]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM audit_finding WHERE run_id = %s ORDER BY created_at, finding_id",
                (run_id,),
            )
            rows = await cur.fetchall()
            return [_entity(AuditFinding, dict(r)) for r in rows]

    async def update_finding_status(
        self,
        finding_id: str,
        status: str,
        conn: AsyncConnection[Any] | None = None,
    ) -> AuditFinding:
        async with self.db.use_connection(conn) as c:
            row = await _update_fields(
                c, "audit_finding", "finding_id", finding_id, {"status": status}
            )
            if row is None:
                raise invalid_state("The audit finding is no longer available.")
            return _entity(AuditFinding, row)

    async def create_rework_cycle(
        self,
        cycle: ReworkCycle,
        conn: AsyncConnection[Any] | None = None,
    ) -> ReworkCycle:
        if cycle.cycle_number < 1 or cycle.cycle_number > 2:
            raise invalid_state("Maximum two rework cycles are allowed.")
        async with self.db.use_connection(conn) as c:
            row = await _insert_entity(
                c,
                "rework_cycle",
                [
                    "rework_id",
                    "run_id",
                    "cycle_number",
                    "started_at",
                    "completed_at",
                    "outcome",
                ],
                cycle,
            )
            return _entity(ReworkCycle, row)

    async def complete_rework_cycle(
        self,
        rework_id: str,
        outcome: str,
        completed_at: datetime,
        conn: AsyncConnection[Any] | None = None,
    ) -> ReworkCycle:
        async with self.db.use_connection(conn) as c:
            row = await _update_fields(
                c,
                "rework_cycle",
                "rework_id",
                rework_id,
                {"outcome": outcome, "completed_at": completed_at},
            )
            if row is None:
                raise invalid_state("The rework cycle is no longer available.")
            return _entity(ReworkCycle, row)

    async def list_rework_cycles(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> list[ReworkCycle]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM rework_cycle WHERE run_id = %s ORDER BY cycle_number",
                (run_id,),
            )
            rows = await cur.fetchall()
            return [_entity(ReworkCycle, dict(r)) for r in rows]

    async def delete_findings(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute("DELETE FROM audit_finding WHERE run_id = %s", (run_id,))

    async def delete_rework_cycles(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute("DELETE FROM rework_cycle WHERE run_id = %s", (run_id,))

    async def delete_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> DeletionResult:
        await self.delete_findings(run_id, conn=conn)
        await self.delete_rework_cycles(run_id, conn=conn)
        return DeletionResult(
            unit="U4-EvidenceAuditor",
            deleted_categories=["audit_findings", "rework_cycles"],
            remaining_categories=[],
            complete=True,
        )


class ReportRepository:
    """U5-owned Report/ReportSection/PdfExport projection repository."""

    def __init__(self, db: Any) -> None:
        self.db = db

    async def create_report(
        self,
        report: Report,
        sections: list[ReportSection],
        conn: AsyncConnection[Any] | None = None,
    ) -> Report:
        types = [section.section_type for section in sections]
        if len(sections) != 4 or sorted(types) != sorted(REQUIRED_SECTION_TYPES):
            raise invalid_state("A report requires exactly four required sections.")
        async with self.db.use_connection(conn) as c:
            row = await _insert_entity(
                c,
                "report",
                [
                    "report_id",
                    "run_id",
                    "outcome",
                    "generated_at",
                    "limitations_notice",
                ],
                report,
            )
            for section in sections:
                await _insert_entity(
                    c,
                    "report_section",
                    [
                        "section_id",
                        "report_id",
                        "section_type",
                        "content",
                        "citation_evidence_ids",
                    ],
                    section,
                )
            return _entity(Report, row)

    async def get_report_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> dict[str, Any] | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute("SELECT * FROM report WHERE run_id = %s", (run_id,))
            report_row = await cur.fetchone()
            if report_row is None:
                return None
            report = _entity(Report, dict(report_row))
            cur = await c.execute(
                "SELECT * FROM report_section WHERE report_id = %s", (report.report_id,)
            )
            section_rows = await cur.fetchall()
            order = {name: idx for idx, name in enumerate(REQUIRED_SECTION_TYPES)}
            sections = sorted(
                (_entity(ReportSection, dict(r)) for r in section_rows),
                key=lambda s: order.get(s.section_type, 99),
            )
            return {"report": report, "sections": sections}

    async def get_report_by_id(
        self, report_id: str, conn: AsyncConnection[Any] | None = None
    ) -> dict[str, Any] | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM report WHERE report_id = %s", (report_id,)
            )
            report_row = await cur.fetchone()
            if report_row is None:
                return None
            report = _entity(Report, dict(report_row))
            cur = await c.execute(
                "SELECT * FROM report_section WHERE report_id = %s", (report_id,)
            )
            section_rows = await cur.fetchall()
            order = {name: idx for idx, name in enumerate(REQUIRED_SECTION_TYPES)}
            sections = sorted(
                (_entity(ReportSection, dict(r)) for r in section_rows),
                key=lambda s: order.get(s.section_type, 99),
            )
            return {"report": report, "sections": sections}

    async def create_pdf_export(
        self,
        export: PdfExport,
        conn: AsyncConnection[Any] | None = None,
    ) -> PdfExport:
        async with self.db.use_connection(conn) as c:
            row = await _insert_entity(
                c,
                "pdf_export",
                ["export_id", "report_id", "filename", "status", "generated_at"],
                export,
            )
            return _entity(PdfExport, row)

    async def update_pdf_export_status(
        self,
        export_id: str,
        status: str,
        generated_at: datetime,
        conn: AsyncConnection[Any] | None = None,
    ) -> PdfExport:
        async with self.db.use_connection(conn) as c:
            row = await _update_fields(
                c,
                "pdf_export",
                "export_id",
                export_id,
                {"status": status, "generated_at": generated_at},
            )
            if row is None:
                raise invalid_state("The PDF export is no longer available.")
            return _entity(PdfExport, row)

    async def get_pdf_export_by_report(
        self, report_id: str, conn: AsyncConnection[Any] | None = None
    ) -> PdfExport | None:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT * FROM pdf_export WHERE report_id = %s "
                "ORDER BY generated_at DESC, export_id DESC LIMIT 1",
                (report_id,),
            )
            row = await cur.fetchone()
            return _entity(PdfExport, dict(row)) if row is not None else None

    async def list_pdf_exports_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> list[PdfExport]:
        async with self.db.use_connection(conn) as c:
            cur = await c.execute(
                "SELECT p.* FROM pdf_export p JOIN report r ON r.report_id = p.report_id "
                "WHERE r.run_id = %s ORDER BY p.generated_at, p.export_id",
                (run_id,),
            )
            rows = await cur.fetchall()
            return [_entity(PdfExport, dict(r)) for r in rows]

    async def delete_pdf_exports(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute(
                "DELETE FROM pdf_export WHERE report_id IN "
                "(SELECT report_id FROM report WHERE run_id = %s)",
                (run_id,),
            )

    async def delete_report_sections(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute(
                "DELETE FROM report_section WHERE report_id IN "
                "(SELECT report_id FROM report WHERE run_id = %s)",
                (run_id,),
            )

    async def delete_reports(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> None:
        async with self.db.use_connection(conn) as c:
            await c.execute("DELETE FROM report WHERE run_id = %s", (run_id,))

    async def delete_by_run(
        self, run_id: str, conn: AsyncConnection[Any] | None = None
    ) -> DeletionResult:
        await self.delete_pdf_exports(run_id, conn=conn)
        await self.delete_report_sections(run_id, conn=conn)
        await self.delete_reports(run_id, conn=conn)
        return DeletionResult(
            unit="U5-ReportComposer",
            deleted_categories=["pdf_exports", "report_sections", "report"],
            remaining_categories=[],
            complete=True,
        )


class RepositoryBundle:
    """Convenience bundle of all repository adapters sharing one Database."""

    def __init__(self, db: Any) -> None:
        self.db = db
        self.runs = RunRepository(db)
        self.idempotency = IdempotencyRepository(db)
        self.deletions = DeletionRepository(db)
        self.plans = PlanRepository(db)
        self.market_executions = WorkerExecutionRepository(
            db, "market_intelligence_execution"
        )
        self.competitor_executions = WorkerExecutionRepository(
            db, "competitor_intelligence_execution"
        )
        self.tools = ToolInvocationRepository(db)
        self.evidence = EvidenceRepository(db)
        self.audit = AuditRepository(db)
        self.reports = ReportRepository(db)


def iter_columns(values: dict[str, Any]) -> Iterator[tuple[str, Any]]:
    for key, value in values.items():
        yield key, _adapt(key, value)
