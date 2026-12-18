"""U1 ResearchOrchestrator lifecycle, graph handlers, checkpoints, and recovery.

Rationale: every transition, checkpoint, event, and completion duration is
persisted durably in PostgreSQL before acknowledgement; the run graph runs
under one opaque thread_id with a PostgreSQL LangGraph checkpointer; completed
durable steps are skipped on restart instead of repeated.
"""

from __future__ import annotations

import asyncio
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, cast

from app.adapters.provider_gateway import ProviderCallError
from app.adapters.u2_skeleton import PlanOutputError, validate_persisted_plan
from app.adapters.u3_skeleton import WorkerAborted
from app.config import Settings
from app.domain.clock import Clock
from app.domain.entities import PlanTask, ResearchPlan, ResearchRun
from app.domain.outcomes import OutcomeDecision, decide_outcome
from app.domain.payloads import (
    approval_payload,
    outcome_payload,
    plan_payload,
    planning_failed_payload,
    status_payload,
)
from app.domain.state_machine import (
    ALLOWED_FAILURE_CODES,
    ACTIVE_STATES,
    history_status_for,
    is_terminal,
)
from app.observability.errors import AppError
from app.observability.logging import SafeLogger
from app.observability.metrics import MetricsRegistry
from app.orchestrator.events import EventSink, WakeupRegistry
from app.orchestrator.graph import build_run_graph
from app.persistence.db import Database

_MAX_ANCHORS = 1024
_MAX_ADVANCE_LOCKS = 256


class ResearchOrchestrator:
    """Drives one active run through plan → approval wait → execution → audit → terminal."""

    def __init__(
        self,
        *,
        settings: Settings,
        db: Database,
        repos: Any,
        clock: Clock,
        event_sink: EventSink,
        provider: Any,
        u2: Any,
        u3: Any,
        u4: Any,
        u5: Any,
        metrics: MetricsRegistry | None = None,
        logger: SafeLogger | None = None,
        wakeups: WakeupRegistry | None = None,
        auto_drive: bool = False,
    ) -> None:
        self.settings = settings
        self.db = db
        self.repos = repos
        self.clock = clock
        self.event_sink = event_sink
        self.provider = provider
        self.u2 = u2
        self.u3 = u3
        self.u4 = u4
        self.u5 = u5
        self.metrics = metrics or MetricsRegistry()
        self.logger = logger
        self.wakeups = wakeups
        self.auto_drive = auto_drive
        self._anchors: dict[str, dict[str, int]] = {}
        self._advance_locks: dict[str, asyncio.Lock] = {}
        self._active_tasks: dict[str, asyncio.Task[Any]] = {}
        self._graph: Any = None
        if hasattr(self.u3, "set_continue_guard"):
            self.u3.set_continue_guard(self._run_continues)

    def _ensure_graph(self) -> Any:
        if self._graph is None:
            self._graph = build_run_graph(self.db, self)
        return self._graph

    # ---- Locking / scheduling ------------------------------------------------
    def _advance_lock(self, run_id: str) -> asyncio.Lock:
        lock = self._advance_locks.get(run_id)
        if lock is None:
            if len(self._advance_locks) >= _MAX_ADVANCE_LOCKS:
                for key, candidate in list(self._advance_locks.items()):
                    if len(self._advance_locks) < _MAX_ADVANCE_LOCKS:
                        break
                    if not candidate.locked() and not getattr(
                        candidate, "_waiters", None
                    ):
                        self._advance_locks.pop(key, None)
            lock = asyncio.Lock()
            self._advance_locks[run_id] = lock
        return lock

    def _release_advance_lock(self, run_id: str) -> None:
        lock = self._advance_locks.get(run_id)
        if (
            lock is not None
            and not lock.locked()
            and not getattr(lock, "_waiters", None)
        ):
            self._advance_locks.pop(run_id, None)

    @asynccontextmanager
    async def _advance_scope(self, run_id: str) -> AsyncIterator[None]:
        lock = self._advance_lock(run_id)
        try:
            async with lock:
                yield
        finally:
            self._release_advance_lock(run_id)

    def _prune_anchors(self) -> None:
        while len(self._anchors) >= _MAX_ANCHORS:
            oldest = next(iter(self._anchors))
            self._anchors.pop(oldest, None)

    def start_anchor(self, run_id: str) -> None:
        if run_id not in self._anchors and len(self._anchors) >= _MAX_ANCHORS:
            self._prune_anchors()
        self._anchors[run_id] = {
            "base_ms": 0,
            "mono_ns": self.clock.monotonic_ns(),
        }

    def _ensure_anchor(self, run: ResearchRun) -> None:
        if run.run_id in self._anchors:
            return
        if len(self._anchors) >= _MAX_ANCHORS:
            self._prune_anchors()
        created = run.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        now = self.clock.now_utc()
        elapsed = (now - created).total_seconds()
        if elapsed < 0:
            self.metrics.increment("clock_skew_total")
            base_ms = 0
        else:
            base_ms = int(elapsed * 1000)
        self._anchors[run.run_id] = {
            "base_ms": max(0, base_ms),
            "mono_ns": self.clock.monotonic_ns(),
        }

    def _duration_ms(self, run_id: str) -> int:
        anchor = self._anchors.get(run_id)
        if anchor is None:
            return 0
        segment = (self.clock.monotonic_ns() - anchor["mono_ns"]) // 1_000_000
        return max(0, int(anchor["base_ms"]) + max(0, int(segment)))

    def _finish_anchor(self, run_id: str) -> None:
        self._anchors.pop(run_id, None)

    def release_run_state(self, run_id: str) -> None:
        """Release in-process per-run state after terminal completion or deletion."""

        self._finish_anchor(run_id)
        if self.wakeups is not None:
            self.wakeups.discard(run_id)

    def schedule(self, run_id: str) -> None:
        if not self.auto_drive:
            return
        existing = self._active_tasks.get(run_id)
        if existing is not None and not existing.done():
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        task = loop.create_task(self._drive_background(run_id))
        self._active_tasks[run_id] = task

        def _done(t: asyncio.Task[Any]) -> None:
            if self._active_tasks.get(run_id) is t:
                self._active_tasks.pop(run_id, None)

        task.add_done_callback(_done)

    async def _drive_background(self, run_id: str) -> None:
        try:
            await self.advance_until_idle(run_id)
        except Exception:
            if self.logger is not None:
                self.logger.log(
                    "error_raised",
                    level="error",
                    stage="orchestration",
                    error_code="internal_error",
                    status="background_error",
                )

    async def shutdown(self) -> None:
        tasks = list(self._active_tasks.values())
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._active_tasks.clear()

    # ---- Durability helpers --------------------------------------------------
    async def _run_continues(self, run_id: str) -> bool:
        run = await self.repos.runs.get_run(run_id)
        if run is None:
            return False
        if run.deletion_state in ("in_progress", "incomplete"):
            return False
        record = await self.repos.deletions.get_by_run_id(run_id)
        if record is not None and record.state in ("in_progress", "incomplete"):
            return False
        return True

    async def _ensure_thread_id(self, run_id: str) -> str | None:
        async with self.db.transaction():
            run = await self.repos.runs.get_run_for_update(run_id)
            if run is None:
                return None
            latest = await self.repos.runs.load_latest_checkpoint(run_id)
            if latest is not None:
                return cast(str, latest.thread_id)
            thread_id = secrets.token_urlsafe(32)
            await self.repos.runs.append_checkpoint(
                run_id=run_id,
                thread_id=thread_id,
                step="run_created",
                state_ref="run_created",
                completed_steps=["run_created"],
                created_at=self.clock.now_utc(),
            )
            return thread_id

    async def _append_checkpoint(
        self,
        run_id: str,
        thread_id: str,
        step: str,
        state_ref: str,
        markers: list[str],
    ) -> Any:
        latest = await self.repos.runs.load_latest_checkpoint(run_id)
        existing = list(latest.completed_steps) if latest is not None else []
        merged = list(dict.fromkeys(existing + markers))
        return await self.repos.runs.append_checkpoint(
            run_id=run_id,
            thread_id=thread_id,
            step=step,
            state_ref=state_ref[:200],
            completed_steps=merged,
            created_at=self.clock.now_utc(),
        )

    async def _deletion_pending(self, run_id: str) -> bool:
        run = await self.repos.runs.get_run(run_id)
        if run is None:
            return True
        if run.deletion_state in ("in_progress", "incomplete"):
            return True
        record = await self.repos.deletions.get_by_run_id(run_id)
        return record is not None and record.state in ("in_progress", "incomplete")

    async def _thread_id_for_checkpoint(self, run_id: str) -> str:
        latest = await self.repos.runs.load_latest_checkpoint(run_id)
        if latest is not None:
            return cast(str, latest.thread_id)
        return secrets.token_urlsafe(32)

    # ---- Graph interface -----------------------------------------------------
    async def graph_route(self, run_id: str) -> str:
        run = await self.repos.runs.get_run(run_id)
        if run is None:
            return "done"
        if run.deletion_state in ("in_progress", "incomplete"):
            return "done"
        record = await self.repos.deletions.get_by_run_id(run_id)
        if record is not None and record.state in ("in_progress", "incomplete"):
            return "done"
        state = run.lifecycle_state
        if is_terminal(state):
            return "done"
        if state == "awaiting_approval":
            return "wait"
        if state in ("submitted", "planning"):
            return "plan"
        if state == "executing":
            return "execute"
        if state == "reworking":
            return "rework"
        if state == "auditing":
            return "audit"
        return "done"

    async def graph_execute_phase(self, phase: str, run_id: str) -> None:
        if phase == "plan":
            await self.perform_planning(run_id)
        elif phase == "execute":
            await self.perform_execution(run_id)
        elif phase == "rework":
            await self.perform_rework(run_id)
        elif phase == "audit":
            await self.perform_audit(run_id)

    async def advance_until_idle(
        self, run_id: str, *, max_steps: int = 16
    ) -> dict[str, Any]:
        async with self._advance_scope(run_id):
            run = await self.repos.runs.get_run(run_id)
            if run is None:
                return {"run_id": run_id, "phase": "done"}
            if await self._deletion_pending(run_id):
                return {"run_id": run_id, "phase": "done"}
            if not is_terminal(run.lifecycle_state):
                self._ensure_anchor(run)
            thread_id = await self._ensure_thread_id(run_id)
            if thread_id is None:
                return {"run_id": run_id, "phase": "done"}
            phase = "done"
            graph = self._ensure_graph()
            for _ in range(max_steps):
                result = await graph.ainvoke(
                    {"run_id": run_id, "thread_id": thread_id},
                    config={"configurable": {"thread_id": thread_id}},
                )
                phase = str(result.get("phase", "done"))
                if phase in ("wait", "done"):
                    break
                current = await self.repos.runs.get_run(run_id)
                if current is None:
                    break
                if await self._deletion_pending(run_id):
                    break
                if (
                    is_terminal(current.lifecycle_state)
                    or current.lifecycle_state == "awaiting_approval"
                ):
                    break
            return {"run_id": run_id, "phase": phase}

    async def recover_pending_runs(self) -> list[str]:
        runs = await self.repos.runs.list_runs()
        resumed: list[str] = []
        for run in runs:
            if run.lifecycle_state in ACTIVE_STATES and run.deletion_state == "none":
                if not await self._deletion_pending(run.run_id):
                    resumed.append(run.run_id)
                    if self.auto_drive:
                        self.schedule(run.run_id)
                    else:
                        await self.advance_until_idle(run.run_id)
        return resumed

    # ---- Planning ------------------------------------------------------------
    async def _record_planning_failure(
        self, run_id: str, *, message: str, retryable: bool
    ) -> None:
        now = self.clock.now_utc()
        async with self.db.transaction():
            run = await self.repos.runs.get_run_for_update(run_id)
            if run is None:
                return
            if run.deletion_state in ("in_progress", "incomplete"):
                return
            if run.lifecycle_state not in ("submitted", "planning"):
                return
            if run.lifecycle_state == "submitted":
                await self.repos.runs.transition_run(
                    run_id,
                    "planning",
                    expected_state="submitted",
                    fields={"updated_at": now},
                )
                run = await self.repos.runs.get_run_for_update(run_id)
                if run is None:
                    return
            thread_id = await self._thread_id_for_checkpoint(run_id)
            duration = self._duration_ms(run_id)
            await self.repos.runs.transition_run(
                run_id,
                "failed",
                expected_state="planning",
                fields={
                    "outcome": "FAILED",
                    "failure_code": "plan_failed",
                    "failure_stage": "planning",
                    "failure_reason": "The research plan could not be generated before execution.",
                    "retry_allowed": True,
                    "limitations_notice": None,
                    "completed_at": now,
                    "completion_duration_ms": duration,
                    "updated_at": now,
                },
            )
            await self._append_checkpoint(
                run_id,
                thread_id,
                "terminal",
                "terminal:planning_failed",
                ["terminal"],
            )
            await self.event_sink.append(
                run_id,
                "plan_failed",
                planning_failed_payload(
                    message, retryable=retryable, retry_allowed=True
                ),
            )
        self.metrics.record_transition("planning", "failed")
        self.metrics.record_outcome("FAILED")
        self.metrics.record_error("plan_failed")
        self.metrics.increment("u2_plan_failed", stage="planning", status="plan_failed")
        self.metrics.increment("u2_error", stage="planning", error_code="plan_failed")
        self._finish_anchor(run_id)
        if self.logger is not None:
            self.logger.log(
                "state_transition",
                run_id=run_id,
                stage="planning",
                transition_from="planning",
                transition_to="failed",
                error_code="plan_failed",
                status="failed",
            )

    async def _commit_plan_ready(
        self,
        run_id: str,
        plan: ResearchPlan,
        tasks: list[PlanTask],
        *,
        persist: bool,
    ) -> bool:
        """Atomically persist plan/tasks (when new), transition run, checkpoint, and plan_ready event."""

        now = self.clock.now_utc()
        async with self.db.transaction() as conn:
            locked = await self.repos.runs.get_run_for_update(run_id)
            if locked is None or locked.deletion_state != "none":
                return False
            if locked.lifecycle_state != "planning":
                return False
            if persist:
                await self.u2.persist_plan(plan, tasks, conn=conn)
            else:
                validate_persisted_plan(plan, tasks)
            await self.repos.runs.transition_run(
                run_id,
                "awaiting_approval",
                expected_state="planning",
                fields={"updated_at": now},
            )
            thread_id = await self._thread_id_for_checkpoint(run_id)
            checkpoints = await self.repos.runs.list_checkpoints(run_id, conn=conn)
            has_plan_ready_checkpoint = any(
                checkpoint.step == "plan_ready_awaiting_approval"
                and f"plan_ready:{plan.plan_version}" in checkpoint.completed_steps
                for checkpoint in checkpoints
            )
            if not has_plan_ready_checkpoint:
                await self._append_checkpoint(
                    run_id,
                    thread_id,
                    "plan_ready_awaiting_approval",
                    f"plan_version={plan.plan_version}",
                    [f"plan_ready:{plan.plan_version}"],
                )
            existing_events = await self.repos.runs.list_run_events_after(
                run_id, 0, limit=500, conn=conn
            )
            has_plan_ready_event = any(
                event.event_type == "plan_ready" for event in existing_events
            )
            if not has_plan_ready_event:
                await self.event_sink.append(
                    run_id,
                    "plan_ready",
                    plan_payload(plan, tasks),
                    conn=conn,
                )
        return True

    async def perform_planning(self, run_id: str) -> None:
        run = await self.repos.runs.get_run(run_id)
        if run is None or await self._deletion_pending(run_id):
            return
        if run.lifecycle_state not in ("submitted", "planning"):
            return
        if run.lifecycle_state == "submitted":
            now = self.clock.now_utc()
            try:
                async with self.db.transaction():
                    locked = await self.repos.runs.get_run_for_update(run_id)
                    if locked is None or locked.deletion_state != "none":
                        return
                    if locked.lifecycle_state != "submitted":
                        run = locked
                    else:
                        await self.repos.runs.transition_run(
                            run_id,
                            "planning",
                            expected_state="submitted",
                            fields={"updated_at": now},
                        )
                        await self.event_sink.append(
                            run_id,
                            "planning_started",
                            status_payload("planning", "Planning", "Planning started."),
                        )
                self.metrics.record_transition("submitted", "planning")
                self.metrics.increment(
                    "u2_planning_started", stage="planning", status="planning"
                )
            except AppError:
                raise
        run = await self.repos.runs.get_run(run_id)
        if run is None or await self._deletion_pending(run_id):
            return
        if run.lifecycle_state != "planning":
            return
        try:
            existing = await self.u2.read_plan(run_id)
            if existing is not None:
                plan, tasks = existing
                transitioned = await self._commit_plan_ready(
                    run_id, plan, tasks, persist=False
                )
            else:
                inputs = {
                    "idea": run.idea_text,
                    "objectives": run.objectives,
                    "constraints": run.constraints,
                    "place": run.place,
                }
                plan, tasks = await self.u2.generate_plan_candidate(
                    run_id, inputs, self.provider
                )
                transitioned = await self._commit_plan_ready(
                    run_id, plan, tasks, persist=True
                )
        except ProviderCallError as error:
            await self._record_planning_failure(
                run_id, message=error.safe_message, retryable=error.retryable
            )
            return
        except PlanOutputError as error:
            self.metrics.increment(
                "u2_plan_validation_failed", stage="planning", status="invalid"
            )
            await self._record_planning_failure(
                run_id, message=error.safe_message, retryable=False
            )
            return
        except Exception:
            await self._record_planning_failure(
                run_id,
                message="The research plan could not be generated before execution.",
                retryable=False,
            )
            return
        if not transitioned:
            return
        self.metrics.record_transition("planning", "awaiting_approval")
        self.metrics.increment(
            "u2_plan_ready", stage="planning", status="awaiting_approval"
        )
        if self.logger is not None:
            self.logger.log(
                "state_transition",
                run_id=run_id,
                stage="planning",
                transition_from="planning",
                transition_to="awaiting_approval",
                status="awaiting_approval",
            )

    # ---- Execution -----------------------------------------------------------
    async def perform_execution(self, run_id: str) -> None:
        run = await self.repos.runs.get_run(run_id)
        if run is None or await self._deletion_pending(run_id):
            return
        if run.lifecycle_state != "executing":
            return
        plan_data = await self.u2.read_plan(run_id)
        if plan_data is None:
            await self._fail_run(
                run_id,
                stage="execution",
                code="internal_error",
                reason="The approved research plan was not available for execution.",
            )
            return
        plan, tasks = plan_data
        if plan.status != "approved" or run.approved_plan_version != plan.plan_version:
            await self._fail_run(
                run_id,
                stage="execution",
                code="internal_error",
                reason="The approved research plan did not match the run.",
            )
            return
        mandatory_tasks = [
            task
            for task in tasks
            if task.capability in ("market_intelligence", "competitor_intelligence")
        ]
        try:
            summary_before = await self.u3.read_worker_summary(run_id)
            if (
                summary_before.market.status == "queued"
                and summary_before.competitor.status == "queued"
            ):
                await self.event_sink.append(
                    run_id,
                    "research_started",
                    status_payload(
                        "executing", "In progress", "Mandatory research started."
                    ),
                )
            await self.u3.dispatch_approved_tasks(
                run_id, mandatory_tasks, event_sink=self.event_sink
            )
        except WorkerAborted:
            return
        except AppError:
            raise
        except Exception:
            await self._fail_run(
                run_id,
                stage="execution",
                code="internal_error",
                reason="A technical runtime failure interrupted research execution.",
            )
            return
        now = self.clock.now_utc()
        async with self.db.transaction():
            locked = await self.repos.runs.get_run_for_update(run_id)
            if locked is None or locked.deletion_state != "none":
                return
            if locked.lifecycle_state != "executing":
                return
            await self.repos.runs.transition_run(
                run_id,
                "auditing",
                expected_state="executing",
                fields={"updated_at": now},
            )
            thread_id = await self._thread_id_for_checkpoint(run_id)
            await self._append_checkpoint(
                run_id,
                thread_id,
                "mandatory_worker_completed",
                "worker:market_intelligence:completed",
                ["mandatory_worker_completed:market_intelligence"],
            )
            await self._append_checkpoint(
                run_id,
                thread_id,
                "mandatory_worker_completed",
                "worker:competitor_intelligence:completed",
                ["mandatory_worker_completed:competitor_intelligence"],
            )
        self.metrics.record_transition("executing", "auditing")
        if self.logger is not None:
            self.logger.log(
                "state_transition",
                run_id=run_id,
                stage="execution",
                transition_from="executing",
                transition_to="auditing",
                status="auditing",
            )

    # ---- Rework --------------------------------------------------------------
    async def perform_rework(self, run_id: str) -> None:
        run = await self.repos.runs.get_run(run_id)
        if run is None or await self._deletion_pending(run_id):
            return
        if run.lifecycle_state != "reworking":
            return
        cycles = await self.u4.list_rework_cycles(run_id)
        current_cycle = max((cycle.cycle_number for cycle in cycles), default=0)
        findings = await self.u4.list_findings(run_id)
        latest_finding_cycle = max((finding.cycle for finding in findings), default=-1)
        open_findings = [
            finding
            for finding in findings
            if finding.status != "resolved" and finding.cycle == latest_finding_cycle
        ]
        try:
            await self.u3.rework_findings(
                run_id, open_findings, current_cycle, event_sink=self.event_sink
            )
        except WorkerAborted:
            return
        except ProviderCallError as error:
            code = (
                error.code if error.code in ALLOWED_FAILURE_CODES else "internal_error"
            )
            await self._fail_run(
                run_id,
                stage="auditing",
                code=code,
                reason="A technical failure interrupted bounded evidence rework.",
            )
            return
        except Exception:
            await self._fail_run(
                run_id,
                stage="auditing",
                code="internal_error",
                reason="A technical failure interrupted bounded evidence rework.",
            )
            return
        now = self.clock.now_utc()
        async with self.db.transaction():
            locked = await self.repos.runs.get_run_for_update(run_id)
            if locked is None or locked.deletion_state != "none":
                return
            if locked.lifecycle_state != "reworking":
                return
            await self.repos.runs.transition_run(
                run_id,
                "auditing",
                expected_state="reworking",
                fields={"updated_at": now},
            )
            thread_id = await self._thread_id_for_checkpoint(run_id)
            await self._append_checkpoint(
                run_id,
                thread_id,
                "auditor_cycle_completed",
                f"rework_cycle={current_cycle}:completed",
                [f"rework_cycle_completed:{current_cycle}"],
            )
        self.metrics.record_transition("reworking", "auditing")

    # ---- Audit / report / terminal -------------------------------------------
    async def _fail_run(
        self, run_id: str, *, stage: str, code: str, reason: str
    ) -> None:
        if code not in ALLOWED_FAILURE_CODES:
            code = "internal_error"
        now = self.clock.now_utc()
        try:
            async with self.db.transaction():
                locked = await self.repos.runs.get_run_for_update(run_id)
                if locked is None or locked.deletion_state != "none":
                    return
                if is_terminal(locked.lifecycle_state):
                    return
                if locked.lifecycle_state not in (
                    "planning",
                    "executing",
                    "auditing",
                    "reworking",
                ):
                    return
                thread_id = await self._thread_id_for_checkpoint(run_id)
                duration = self._duration_ms(run_id)
                await self.repos.runs.transition_run(
                    run_id,
                    "failed",
                    fields={
                        "outcome": "FAILED",
                        "failure_code": code,
                        "failure_stage": stage,
                        "failure_reason": reason,
                        "retry_allowed": stage == "planning",
                        "limitations_notice": None,
                        "completed_at": now,
                        "completion_duration_ms": duration,
                        "updated_at": now,
                    },
                )
                await self._append_checkpoint(
                    run_id,
                    thread_id,
                    "outcome_decided",
                    "outcome_decided:FAILED",
                    ["outcome_decided:FAILED"],
                )
                await self._append_checkpoint(
                    run_id,
                    thread_id,
                    "terminal",
                    "terminal:failed",
                    ["terminal"],
                )
                await self.event_sink.append(
                    run_id,
                    "run_failed",
                    outcome_payload(
                        outcome="FAILED",
                        lifecycle_state="failed",
                        history_status="Failed",
                        reason_code=code,
                        message=reason,
                        completion_duration_ms=duration,
                    ),
                )
        except Exception:
            return
        self.metrics.record_outcome("FAILED")
        self.metrics.record_error(code)
        self._finish_anchor(run_id)
        if self.logger is not None:
            self.logger.log(
                "state_transition",
                run_id=run_id,
                stage=stage,
                transition_from="auditing",
                transition_to="failed",
                error_code=code,
                status="failed",
            )

    async def perform_audit(self, run_id: str) -> None:
        run = await self.repos.runs.get_run(run_id)
        if run is None or await self._deletion_pending(run_id):
            return
        if run.lifecycle_state != "auditing":
            return
        try:
            audit_result = await self.u4.audit(run_id, self.event_sink)
        except Exception:
            await self._fail_run(
                run_id,
                stage="auditing",
                code="internal_error",
                reason="The evidence audit could not complete due to a technical failure.",
            )
            return
        if audit_result.needs_rework:
            now = self.clock.now_utc()
            async with self.db.transaction():
                locked = await self.repos.runs.get_run_for_update(run_id)
                if locked is None or locked.deletion_state != "none":
                    return
                if locked.lifecycle_state != "auditing":
                    return
                await self.repos.runs.transition_run(
                    run_id,
                    "reworking",
                    expected_state="auditing",
                    fields={"updated_at": now},
                )
                thread_id = await self._thread_id_for_checkpoint(run_id)
                await self._append_checkpoint(
                    run_id,
                    thread_id,
                    "auditor_cycle_completed",
                    f"auditor_cycle={audit_result.cycle_count}:rework_requested",
                    [f"auditor_cycle_completed:{audit_result.cycle_count}"],
                )
            self.metrics.record_transition("auditing", "reworking")
            return
        decision = audit_result.decision
        if decision is None:
            decision = decide_outcome(
                technical_failure=False,
                missing_mandatory_capabilities=[],
                distinct_source_count=0,
                unresolved_material_gaps=False,
                report_criteria_pass=False,
            )
        if decision.lifecycle_state in ("completed", "completed_with_limitations"):
            await self._finalize_with_report(run_id, audit_result, decision)
        else:
            await self._finalize_without_report(
                run_id, decision, cycle_count=audit_result.cycle_count
            )

    async def _finalize_with_report(
        self, run_id: str, audit_result: Any, decision: OutcomeDecision
    ) -> None:
        now = self.clock.now_utc()
        try:
            async with self.db.transaction():
                locked = await self.repos.runs.get_run_for_update(run_id)
                if locked is None or locked.deletion_state != "none":
                    return
                if locked.lifecycle_state != "auditing":
                    return
                duration = self._duration_ms(run_id)
                report = await self.u5.compose_report(
                    run_id, audit_result, self.event_sink
                )
                await self.repos.runs.transition_run(
                    run_id,
                    decision.lifecycle_state,
                    expected_state="auditing",
                    fields={
                        "outcome": decision.outcome,
                        "report_id": report.report_id,
                        "limitations_notice": decision.limitations_notice,
                        "failure_code": None,
                        "failure_stage": None,
                        "failure_reason": None,
                        "retry_allowed": False,
                        "completed_at": now,
                        "completion_duration_ms": duration,
                        "updated_at": now,
                    },
                )
                thread_id = await self._thread_id_for_checkpoint(run_id)
                await self._append_checkpoint(
                    run_id,
                    thread_id,
                    "auditor_cycle_completed",
                    f"auditor_cycle={audit_result.cycle_count}:completed",
                    [f"auditor_cycle_completed:{audit_result.cycle_count}"],
                )
                await self._append_checkpoint(
                    run_id,
                    thread_id,
                    "outcome_decided",
                    f"outcome_decided:{decision.outcome}",
                    [f"outcome_decided:{decision.outcome}"],
                )
                await self._append_checkpoint(
                    run_id,
                    thread_id,
                    "report_composed",
                    f"report:{report.report_id}",
                    [f"report_composed:{report.report_id}"],
                )
                await self._append_checkpoint(
                    run_id,
                    thread_id,
                    "terminal",
                    f"terminal:{decision.lifecycle_state}",
                    ["terminal"],
                )
                await self.event_sink.append(
                    run_id,
                    "run_completed",
                    outcome_payload(
                        outcome=decision.outcome,
                        lifecycle_state=decision.lifecycle_state,
                        history_status=history_status_for(decision.lifecycle_state),
                        report_id=report.report_id,
                        limitations_notice=decision.limitations_notice,
                        completion_duration_ms=duration,
                    ),
                )
        except Exception:
            await self._fail_run(
                run_id,
                stage="reporting",
                code="internal_error",
                reason="The final report could not be composed due to a technical failure.",
            )
            return
        self.metrics.record_transition("auditing", decision.lifecycle_state)
        self.metrics.record_outcome(decision.outcome)
        self._finish_anchor(run_id)
        if self.logger is not None:
            self.logger.log(
                "outcome_recorded",
                run_id=run_id,
                stage="reporting",
                transition_from="auditing",
                transition_to=decision.lifecycle_state,
                outcome=decision.outcome,
                status=decision.lifecycle_state,
            )

    async def _finalize_without_report(
        self, run_id: str, decision: OutcomeDecision, *, cycle_count: int = 0
    ) -> None:
        now = self.clock.now_utc()
        try:
            async with self.db.transaction():
                locked = await self.repos.runs.get_run_for_update(run_id)
                if locked is None or locked.deletion_state != "none":
                    return
                if locked.lifecycle_state != "auditing":
                    return
                duration = self._duration_ms(run_id)
                await self.repos.runs.transition_run(
                    run_id,
                    decision.lifecycle_state,
                    expected_state="auditing",
                    fields={
                        "outcome": decision.outcome,
                        "failure_code": decision.failure_code or "internal_error",
                        "failure_stage": decision.failure_stage or "auditing",
                        "failure_reason": decision.failure_reason,
                        "retry_allowed": decision.retry_allowed,
                        "limitations_notice": decision.limitations_notice,
                        "completed_at": now,
                        "completion_duration_ms": duration,
                        "updated_at": now,
                    },
                )
                thread_id = await self._thread_id_for_checkpoint(run_id)
                await self._append_checkpoint(
                    run_id,
                    thread_id,
                    "auditor_cycle_completed",
                    f"auditor_cycle={cycle_count}:completed",
                    [f"auditor_cycle_completed:{cycle_count}"],
                )
                await self._append_checkpoint(
                    run_id,
                    thread_id,
                    "outcome_decided",
                    f"outcome_decided:{decision.outcome}",
                    [f"outcome_decided:{decision.outcome}"],
                )
                await self._append_checkpoint(
                    run_id,
                    thread_id,
                    "terminal",
                    f"terminal:{decision.lifecycle_state}",
                    ["terminal"],
                )
                event_type = (
                    "run_stopped"
                    if decision.lifecycle_state == "stopped_with_limitations"
                    else "run_failed"
                )
                await self.event_sink.append(
                    run_id,
                    event_type,
                    outcome_payload(
                        outcome=decision.outcome,
                        lifecycle_state=decision.lifecycle_state,
                        history_status=history_status_for(decision.lifecycle_state),
                        reason_code=decision.failure_code,
                        message=decision.failure_reason,
                        limitations_notice=decision.limitations_notice,
                        completion_duration_ms=duration,
                    ),
                )
        except Exception:
            return
        self.metrics.record_transition("auditing", decision.lifecycle_state)
        self.metrics.record_outcome(decision.outcome)
        if decision.failure_code:
            self.metrics.record_error(decision.failure_code)
        self._finish_anchor(run_id)
        if self.logger is not None:
            self.logger.log(
                "outcome_recorded",
                run_id=run_id,
                stage="auditing",
                transition_from="auditing",
                transition_to=decision.lifecycle_state,
                error_code=decision.failure_code,
                outcome=decision.outcome,
                status=decision.lifecycle_state,
            )

    # ---- Approval/rejection event helpers used by gateway --------------------
    async def emit_plan_approved(
        self,
        run_id: str,
        *,
        plan_version: int,
        decided_at: datetime,
    ) -> None:
        await self.event_sink.append(
            run_id,
            "plan_approved",
            approval_payload(
                decision="approved",
                decided_at=decided_at,
                plan_version=plan_version,
                lifecycle_state="executing",
                history_status="In progress",
            ),
        )

    async def emit_run_rejected(
        self,
        run_id: str,
        *,
        plan_version: int,
        decided_at: datetime,
    ) -> None:
        await self.event_sink.append(
            run_id,
            "run_rejected",
            approval_payload(
                decision="rejected",
                decided_at=decided_at,
                plan_version=plan_version,
                lifecycle_state="rejected",
                history_status="Rejected",
            ),
        )
