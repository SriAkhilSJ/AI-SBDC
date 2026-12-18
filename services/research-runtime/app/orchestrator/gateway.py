"""U1 RunGateway command/read application service (C-01, BR1–BR7 HTTP semantics).

Rationale: every mutating command is idempotency-scoped, authorized solely by
the bearer run capability, serialized with advisory/run locks, and returns
only after its durable transaction commits. Error responses are safe V2
envelopes with no internals.
"""

from __future__ import annotations

import asyncio
import functools
import secrets
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Any, cast

from app.adapters.u5_skeleton import PdfExportAttempt
from app.config import Settings
from app.domain.clock import Clock
from app.domain.cursor import (
    generate_capability,
    is_valid_capability_shape,
    resolve_cursor_sequence,
)
from app.domain.entities import ApprovalDecision, IdempotencyRecord, ResearchRun
from app.domain.idempotency import (
    OPERATION_APPROVE_PLAN,
    OPERATION_CREATE_RUN,
    OPERATION_EXPORT_REPORT_PDF,
    OPERATION_REJECT_PLAN,
    OPERATION_RETRY_FAILED_PLANNING,
    admission_lock_key,
    decode_pdf_response,
    decode_stored_response,
    encode_json_response,
    encode_pdf_response,
    evaluate_idempotency,
    request_fingerprint,
    scope_lock_key,
    validate_idempotency_key,
)
from app.domain.payloads import iso, status_payload
from app.domain.state_machine import is_active
from app.domain.validation import NormalizedRunInputs
from app.observability.errors import (
    AppError,
    conflict,
    invalid_state,
    plan_version_conflict,
    unauthorized_run,
)
from app.observability.logging import SafeLogger
from app.observability.metrics import MetricsRegistry
from app.orchestrator.deletion import DeletionCoordinator
from app.orchestrator.events import EventSink
from app.orchestrator.service import ResearchOrchestrator
from app.persistence.db import Database, is_unique_violation

_MAX_COMMAND_LOCKS = 256


def _u2_timed(
    name: str, **labels: Any
) -> Callable[[Callable[..., Awaitable[Any]]], Callable[..., Awaitable[Any]]]:
    """Record U2 local handler duration in the in-process metrics registry."""

    def decorate(
        fn: Callable[..., Awaitable[Any]],
    ) -> Callable[..., Awaitable[Any]]:
        @functools.wraps(fn)
        async def wrapped(self: Any, *args: Any, **kwargs: Any) -> Any:
            started = time.perf_counter()
            try:
                return await fn(self, *args, **kwargs)
            except AppError as error:
                self.metrics.increment(
                    "u2_error",
                    stage=labels.get("stage"),
                    error_code=error.code,
                )
                raise
            except Exception:
                self.metrics.increment(
                    "u2_error",
                    stage=labels.get("stage"),
                    error_code="internal_error",
                )
                raise
            finally:
                elapsed_ms = max(0, int((time.perf_counter() - started) * 1000))
                self.metrics.observe_duration_ms(name, elapsed_ms, **labels)

        return wrapped

    return decorate


def extract_bearer_token(header_value: str | None) -> str | None:
    if not isinstance(header_value, str):
        return None
    parts = header_value.strip().split(" ")
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token or None


class RunGateway:
    """HTTP-facing application service over the orchestrator, repositories, and ports."""

    def __init__(
        self,
        *,
        settings: Settings,
        db: Database,
        repos: Any,
        clock: Clock,
        event_sink: EventSink,
        orchestrator: ResearchOrchestrator,
        u2: Any,
        u3: Any,
        u4: Any,
        u5: Any,
        deletion_coordinator: DeletionCoordinator,
        metrics: MetricsRegistry | None = None,
        logger: SafeLogger | None = None,
    ) -> None:
        self.settings = settings
        self.db = db
        self.repos = repos
        self.clock = clock
        self.event_sink = event_sink
        self.orchestrator = orchestrator
        self.u2 = u2
        self.u3 = u3
        self.u4 = u4
        self.u5 = u5
        self.deletion = deletion_coordinator
        self.metrics = metrics or MetricsRegistry()
        self.logger = logger
        self._command_locks: dict[str, asyncio.Lock] = {}

    def _lock_for(self, key: str) -> asyncio.Lock:
        lock = self._command_locks.get(key)
        if lock is None:
            if len(self._command_locks) >= _MAX_COMMAND_LOCKS:
                self._prune_idle_locks()
            lock = asyncio.Lock()
            self._command_locks[key] = lock
        return lock

    def _prune_idle_locks(self) -> None:
        for key, lock in list(self._command_locks.items()):
            if len(self._command_locks) < _MAX_COMMAND_LOCKS:
                break
            if not lock.locked() and not getattr(lock, "_waiters", None):
                self._command_locks.pop(key, None)

    def _release_lock(self, key: str) -> None:
        lock = self._command_locks.get(key)
        if (
            lock is not None
            and not lock.locked()
            and not getattr(lock, "_waiters", None)
        ):
            self._command_locks.pop(key, None)

    @asynccontextmanager
    async def _scope_lock(self, key: str) -> AsyncIterator[None]:
        lock = self._lock_for(key)
        try:
            async with lock:
                yield
        finally:
            self._release_lock(key)

    # ---- Authentication -----------------------------------------------------
    async def authorize_bearer(self, authorization_header: str | None) -> ResearchRun:
        token = extract_bearer_token(authorization_header)
        if token is None or not is_valid_capability_shape(token):
            raise unauthorized_run()
        run = await self.repos.runs.get_run(token)
        if run is None:
            raise unauthorized_run()
        record = await self.repos.deletions.get_by_run_id(run.run_id)
        if run.deletion_state in ("in_progress", "incomplete") or (
            record is not None and record.state in ("in_progress", "incomplete")
        ):
            raise invalid_state(
                "This run is being deleted and cannot perform other operations."
            )
        return cast(ResearchRun, run)

    async def _fresh_run(self, run_id: str) -> ResearchRun:
        run = await self.repos.runs.get_run(run_id)
        if run is None:
            raise unauthorized_run()
        record = await self.repos.deletions.get_by_run_id(run_id)
        if run.deletion_state in ("in_progress", "incomplete") or (
            record is not None and record.state in ("in_progress", "incomplete")
        ):
            raise invalid_state(
                "This run is being deleted and cannot perform other operations."
            )
        return cast(ResearchRun, run)

    async def _check_idempotency(
        self,
        operation: str,
        run_id: str | None,
        key: str,
        fingerprint: str,
        now: Any,
    ) -> tuple[str, IdempotencyRecord | None]:
        record = await self.repos.idempotency.get(operation, run_id, key)
        action = evaluate_idempotency(record, fingerprint, now)
        if action == "conflict":
            raise conflict(
                "Idempotency-Key was reused with a different request payload.",
                retryable=False,
            )
        if action == "expired" and record is not None:
            await self.repos.idempotency.delete_by_id(record.idempotency_id)
            record = None
        return action, record

    async def _save_idempotency(
        self,
        *,
        operation: str,
        run_id: str | None,
        key: str,
        fingerprint: str,
        status: int,
        body_ref: str,
        now: Any,
    ) -> None:
        await self.repos.idempotency.save(
            IdempotencyRecord(
                idempotency_id=f"idem_{uuid.uuid4().hex}",
                operation=operation,
                run_id=run_id,
                idempotency_key=key,
                request_fingerprint=fingerprint,
                response_status=status,
                response_body_ref=body_ref,
                created_at=now,
                expires_at=now + timedelta(hours=24),
            )
        )

    # ---- Create run ---------------------------------------------------------
    async def create_run(
        self,
        normalized: NormalizedRunInputs,
        raw_idempotency_key: str | None,
    ) -> tuple[int, dict[str, Any]]:
        key = validate_idempotency_key(raw_idempotency_key)
        fingerprint = request_fingerprint(normalized.as_dict())
        scope_key = scope_lock_key(OPERATION_CREATE_RUN, None, key)
        created_run_id: str | None = None
        async with self._scope_lock(str(scope_key)):
            try:
                async with self.db.transaction() as conn:
                    await conn.execute("SELECT pg_advisory_xact_lock(%s)", (scope_key,))
                    now = self.clock.now_utc()
                    action, record = await self._check_idempotency(
                        OPERATION_CREATE_RUN, None, key, fingerprint, now
                    )
                    if action == "replay" and record is not None:
                        stored = decode_stored_response(record.response_body_ref)
                        return record.response_status, dict(stored["body"])
                    await conn.execute(
                        "SELECT pg_advisory_xact_lock(%s)", (admission_lock_key(),)
                    )
                    if (
                        await self.repos.runs.has_active_run()
                        or await self.repos.deletions.has_pending()
                    ):
                        raise conflict(
                            "Another research run is already active. Resume it or wait for it to finish.",
                            retryable=False,
                            recovery_action="resume",
                        )
                    capability = generate_capability()
                    if not is_valid_capability_shape(capability):
                        raise AppError("internal_error", 500)
                    thread_id = secrets.token_urlsafe(32)
                    run = ResearchRun(
                        run_id=capability,
                        idea_text=normalized.idea,
                        objectives=normalized.objectives,
                        constraints=normalized.constraints,
                        place=normalized.place,
                        created_at=now,
                        updated_at=now,
                        lifecycle_state="submitted",
                        history_status="Planning",
                        deletion_state="none",
                        retry_allowed=False,
                    )
                    await self.repos.runs.create_run(run)
                    await self.event_sink.append(
                        run.run_id,
                        "run_created",
                        status_payload(
                            "submitted", "Planning", "Research run created."
                        ),
                    )
                    await self.repos.runs.append_checkpoint(
                        run_id=run.run_id,
                        thread_id=thread_id,
                        step="run_created",
                        state_ref="run_created",
                        completed_steps=["run_created"],
                        created_at=now,
                    )
                    body: dict[str, Any] = {
                        "run_id": capability,
                        "lifecycle_state": "submitted",
                        "history_status": "Planning",
                        "created_at": iso(now),
                    }
                    await self._save_idempotency(
                        operation=OPERATION_CREATE_RUN,
                        run_id=None,
                        key=key,
                        fingerprint=fingerprint,
                        status=201,
                        body_ref=encode_json_response(body),
                        now=now,
                    )
                    created_run_id = capability
            except AppError:
                raise
            except Exception as exc:
                if is_unique_violation(exc):
                    raise conflict(
                        "Another research run is already active. Resume it or wait for it to finish.",
                        retryable=False,
                        recovery_action="resume",
                    ) from None
                raise
        if created_run_id is not None:
            self.orchestrator.start_anchor(created_run_id)
            self.orchestrator.schedule(created_run_id)
        return 201, dict(body)

    # ---- Reads --------------------------------------------------------------
    @_u2_timed("u2_read_plan_state_ms", stage="read")
    async def get_run_state(self, run: ResearchRun) -> dict[str, Any]:
        run = await self._fresh_run(run.run_id)
        plan_data = await self.u2.read_plan(run.run_id)
        approval = await self.repos.runs.get_approval_decision(run.run_id)
        findings = await self.u4.list_findings(run.run_id)
        cycles = await self.u4.list_rework_cycles(run.run_id)
        report_data = await self.u5.get_report(run.run_id)
        report_available = report_data is not None and run.lifecycle_state in (
            "completed",
            "completed_with_limitations",
        )
        state: dict[str, Any] = {
            "lifecycle_state": run.lifecycle_state,
            "history_status": run.history_status,
            "inputs": {
                "idea": run.idea_text,
                "objectives": run.objectives,
                "constraints": run.constraints,
                "place": run.place,
            },
            "active": is_active(run.lifecycle_state)
            or run.deletion_state in ("in_progress", "incomplete"),
            "retry_allowed": bool(run.retry_allowed),
            "report_available": report_available,
            "pdf_export_eligible": report_available,
            "created_at": iso(run.created_at),
            "updated_at": iso(run.updated_at),
        }
        if run.outcome is not None:
            state["outcome"] = run.outcome
        if run.failure_code is not None:
            state["failure_code"] = run.failure_code
        if run.failure_stage is not None:
            state["failure_stage"] = run.failure_stage
        if run.failure_reason is not None:
            state["failure_reason"] = run.failure_reason
        if run.limitations_notice is not None:
            state["limitations_notice"] = run.limitations_notice
        if run.completed_at is not None:
            state["completed_at"] = iso(run.completed_at)
        if run.completion_duration_ms is not None:
            state["completion_duration_ms"] = max(0, int(run.completion_duration_ms))
        if plan_data is not None:
            plan, tasks = plan_data
            state["plan"] = {
                "plan_version": plan.plan_version,
                "status": plan.status,
                "tasks": [
                    {
                        "plan_task_id": task.plan_task_id,
                        "title": task.title,
                        "description": task.description,
                        "capability": task.capability,
                        "sequence": task.sequence,
                    }
                    for task in tasks
                ],
            }
        if approval is not None:
            state["approval"] = {
                "decision": approval.decision,
                "decided_at": iso(approval.decided_at),
                "plan_version": approval.plan_version,
            }
        if (
            cycles
            or findings
            or run.lifecycle_state
            in (
                "auditing",
                "reworking",
                "completed",
                "completed_with_limitations",
                "stopped_with_limitations",
            )
        ):
            cycle_number = max((cycle.cycle_number for cycle in cycles), default=0)
            if run.lifecycle_state == "reworking":
                auditor_state = "rework"
                summary = "Bounded rework requested for material evidence findings."
            elif run.lifecycle_state in ("completed", "completed_with_limitations"):
                auditor_state = "resolved"
                summary = "Evidence audit completed."
            elif run.lifecycle_state in ("stopped_with_limitations", "failed"):
                auditor_state = "stopped"
                summary = "Evidence audit stopped with unresolved material gaps."
            else:
                auditor_state = "checking"
                summary = "Evidence audit in progress."
            state["auditor"] = {
                "cycle": min(2, max(0, cycle_number)),
                "max_cycles": 2,
                "state": auditor_state,
                "summary": summary,
            }
        return state

    async def get_run_report(self, run: ResearchRun) -> dict[str, Any]:
        run = await self._fresh_run(run.run_id)
        if run.lifecycle_state not in ("completed", "completed_with_limitations"):
            raise invalid_state("A report is only available for completed runs.")
        report_data = await self.u5.get_report(run.run_id)
        if report_data is None:
            raise invalid_state("A report is not available for this run.")
        report = report_data["report"]
        sections = report_data["sections"]
        view: dict[str, Any] = {
            "report_id": report.report_id,
            "outcome": report.outcome,
            "generated_at": iso(report.generated_at),
            "sections": [
                {
                    "section_id": section.section_id,
                    "section_type": section.section_type,
                    "content": section.content,
                    "citation_evidence_ids": list(section.citation_evidence_ids),
                }
                for section in sections
            ],
        }
        if report.limitations_notice is not None:
            view["limitations_notice"] = report.limitations_notice
        return view

    async def get_run_evidence(self, run: ResearchRun) -> dict[str, Any]:
        run = await self._fresh_run(run.run_id)
        items = await self.u3.get_evidence_items(run.run_id)
        findings = await self.u4.list_findings(run.run_id)
        gaps = list(
            dict.fromkeys(
                finding.required_evidence
                for finding in findings
                if finding.status != "resolved"
            )
        )
        return {"items": items, "unresolved_gaps": gaps}

    # ---- Approve / reject plan ----------------------------------------------
    @_u2_timed("u2_approve_handler_ms", stage="approval")
    async def approve_plan(
        self,
        run_id: str,
        parsed_payload: dict[str, Any],
        raw_idempotency_key: str | None,
    ) -> tuple[int, dict[str, Any]]:
        key = validate_idempotency_key(raw_idempotency_key)
        plan_version = parsed_payload.get("plan_version")
        fingerprint = request_fingerprint({"plan_version": plan_version})
        scope_key = scope_lock_key(OPERATION_APPROVE_PLAN, run_id, key)
        should_schedule = False
        recorded_approval = False
        async with self._scope_lock(str(scope_key)):
            async with self.db.transaction() as conn:
                await conn.execute("SELECT pg_advisory_xact_lock(%s)", (scope_key,))
                now = self.clock.now_utc()
                action, record = await self._check_idempotency(
                    OPERATION_APPROVE_PLAN, run_id, key, fingerprint, now
                )
                if action == "replay" and record is not None:
                    stored = decode_stored_response(record.response_body_ref)
                    return record.response_status, dict(stored["body"])
                locked = await self.repos.runs.get_run_for_update(run_id)
                if locked is None:
                    raise unauthorized_run()
                deletion_record = await self.repos.deletions.get_by_run_id(run_id)
                if locked.deletion_state in ("in_progress", "incomplete") or (
                    deletion_record is not None
                    and deletion_record.state in ("in_progress", "incomplete")
                ):
                    raise invalid_state(
                        "This run is being deleted and cannot perform other operations."
                    )
                plan_data = await self.u2.read_plan(run_id)
                if plan_data is None:
                    raise invalid_state("The research plan is not available.")
                plan, _tasks = plan_data
                if plan_version is not None and plan_version != plan.plan_version:
                    raise plan_version_conflict()
                existing_decision = await self.repos.runs.get_approval_decision(run_id)
                if locked.lifecycle_state == "awaiting_approval":
                    if existing_decision is not None:
                        raise invalid_state(
                            "A plan decision has already been recorded."
                        )
                    decision = ApprovalDecision(
                        approval_id=f"ap_{uuid.uuid4().hex}",
                        run_id=run_id,
                        decision="approved",
                        decided_at=now,
                        plan_version=plan.plan_version,
                    )
                    await self.repos.runs.append_approval_decision(decision)
                    await self.u2.update_plan_status(plan.plan_id, "approved")
                    await self.repos.runs.transition_run(
                        run_id,
                        "executing",
                        expected_state="awaiting_approval",
                        fields={
                            "approved_plan_version": plan.plan_version,
                            "updated_at": now,
                        },
                    )
                    thread_id = await self.orchestrator._thread_id_for_checkpoint(
                        run_id
                    )
                    await self.orchestrator._append_checkpoint(
                        run_id,
                        thread_id,
                        "approval_recorded",
                        f"approval_recorded:plan_version={plan.plan_version}",
                        [f"approval_recorded:{plan.plan_version}"],
                    )
                    await self.orchestrator.emit_plan_approved(
                        run_id, plan_version=plan.plan_version, decided_at=now
                    )
                    body: dict[str, Any] = {
                        "lifecycle_state": "executing",
                        "history_status": "In progress",
                        "approval": {
                            "decision": "approved",
                            "decided_at": iso(now),
                            "plan_version": plan.plan_version,
                        },
                    }
                    await self._save_idempotency(
                        operation=OPERATION_APPROVE_PLAN,
                        run_id=run_id,
                        key=key,
                        fingerprint=fingerprint,
                        status=200,
                        body_ref=encode_json_response(body),
                        now=now,
                    )
                    self.metrics.record_transition("awaiting_approval", "executing")
                    should_schedule = True
                    recorded_approval = True
                    result_body = body
                elif (
                    existing_decision is not None
                    and existing_decision.decision == "approved"
                ):
                    result_body = {
                        "lifecycle_state": "executing",
                        "history_status": "In progress",
                        "approval": {
                            "decision": "approved",
                            "decided_at": iso(existing_decision.decided_at),
                            "plan_version": existing_decision.plan_version,
                        },
                    }
                    await self._save_idempotency(
                        operation=OPERATION_APPROVE_PLAN,
                        run_id=run_id,
                        key=key,
                        fingerprint=fingerprint,
                        status=200,
                        body_ref=encode_json_response(result_body),
                        now=now,
                    )
                else:
                    raise invalid_state(
                        "This action is not valid for the run's current state."
                    )
        if recorded_approval:
            self.metrics.increment(
                "u2_approval_recorded", stage="approval", status="approved"
            )
        if should_schedule:
            self.orchestrator.schedule(run_id)
        return 200, result_body

    @_u2_timed("u2_reject_handler_ms", stage="rejection")
    async def reject_plan(
        self,
        run_id: str,
        parsed_payload: dict[str, Any],
        raw_idempotency_key: str | None,
    ) -> tuple[int, dict[str, Any]]:
        key = validate_idempotency_key(raw_idempotency_key)
        fingerprint = request_fingerprint({})
        scope_key = scope_lock_key(OPERATION_REJECT_PLAN, run_id, key)
        async with self._scope_lock(str(scope_key)):
            async with self.db.transaction() as conn:
                await conn.execute("SELECT pg_advisory_xact_lock(%s)", (scope_key,))
                now = self.clock.now_utc()
                action, record = await self._check_idempotency(
                    OPERATION_REJECT_PLAN, run_id, key, fingerprint, now
                )
                if action == "replay" and record is not None:
                    stored = decode_stored_response(record.response_body_ref)
                    return record.response_status, dict(stored["body"])
                locked = await self.repos.runs.get_run_for_update(run_id)
                if locked is None:
                    raise unauthorized_run()
                deletion_record = await self.repos.deletions.get_by_run_id(run_id)
                if locked.deletion_state in ("in_progress", "incomplete") or (
                    deletion_record is not None
                    and deletion_record.state in ("in_progress", "incomplete")
                ):
                    raise invalid_state(
                        "This run is being deleted and cannot perform other operations."
                    )
                if locked.lifecycle_state != "awaiting_approval":
                    raise invalid_state(
                        "This action is not valid for the run's current state."
                    )
                plan_data = await self.u2.read_plan(run_id)
                if plan_data is None:
                    raise invalid_state("The research plan is not available.")
                plan, _tasks = plan_data
                decision = ApprovalDecision(
                    approval_id=f"ap_{uuid.uuid4().hex}",
                    run_id=run_id,
                    decision="rejected",
                    decided_at=now,
                    plan_version=plan.plan_version,
                )
                await self.repos.runs.append_approval_decision(decision)
                await self.u2.update_plan_status(plan.plan_id, "rejected")
                duration = self.orchestrator._duration_ms(run_id)
                await self.repos.runs.transition_run(
                    run_id,
                    "rejected",
                    expected_state="awaiting_approval",
                    fields={
                        "completed_at": now,
                        "completion_duration_ms": duration,
                        "updated_at": now,
                    },
                )
                thread_id = await self.orchestrator._thread_id_for_checkpoint(run_id)
                await self.orchestrator._append_checkpoint(
                    run_id,
                    thread_id,
                    "terminal",
                    "terminal:rejected",
                    ["terminal"],
                )
                await self.orchestrator.emit_run_rejected(
                    run_id, plan_version=plan.plan_version, decided_at=now
                )
                body: dict[str, Any] = {
                    "lifecycle_state": "rejected",
                    "history_status": "Rejected",
                    "approval": {
                        "decision": "rejected",
                        "decided_at": iso(now),
                        "plan_version": plan.plan_version,
                    },
                }
                await self._save_idempotency(
                    operation=OPERATION_REJECT_PLAN,
                    run_id=run_id,
                    key=key,
                    fingerprint=fingerprint,
                    status=200,
                    body_ref=encode_json_response(body),
                    now=now,
                )
                self.metrics.record_transition("awaiting_approval", "rejected")
                self.metrics.record_outcome("REJECTED")
                self.orchestrator._finish_anchor(run_id)
        self.metrics.increment(
            "u2_rejection_recorded", stage="rejection", status="rejected"
        )
        return 200, body

    # ---- Retry failed planning ----------------------------------------------
    @_u2_timed("u2_retry_handler_ms", stage="retry")
    async def retry_failed_planning(
        self,
        failed_run_id: str,
        parsed_payload: dict[str, Any],
        raw_idempotency_key: str | None,
    ) -> tuple[int, dict[str, Any]]:
        key = validate_idempotency_key(raw_idempotency_key)
        fingerprint = request_fingerprint({})
        scope_key = scope_lock_key(OPERATION_RETRY_FAILED_PLANNING, failed_run_id, key)
        new_run_id: str | None = None
        async with self._scope_lock(str(scope_key)):
            try:
                async with self.db.transaction() as conn:
                    await conn.execute("SELECT pg_advisory_xact_lock(%s)", (scope_key,))
                    now = self.clock.now_utc()
                    action, record = await self._check_idempotency(
                        OPERATION_RETRY_FAILED_PLANNING,
                        failed_run_id,
                        key,
                        fingerprint,
                        now,
                    )
                    if action == "replay" and record is not None:
                        stored = decode_stored_response(record.response_body_ref)
                        return record.response_status, dict(stored["body"])
                    await conn.execute(
                        "SELECT pg_advisory_xact_lock(%s)", (admission_lock_key(),)
                    )
                    failed = await self.repos.runs.get_run_for_update(failed_run_id)
                    if failed is None:
                        raise unauthorized_run()
                    deletion_record = await self.repos.deletions.get_by_run_id(
                        failed_run_id
                    )
                    if failed.deletion_state in ("in_progress", "incomplete") or (
                        deletion_record is not None
                        and deletion_record.state in ("in_progress", "incomplete")
                    ):
                        self.metrics.increment(
                            "u2_retry_refused",
                            stage="retry",
                            status="deletion_pending",
                        )
                        raise invalid_state(
                            "This run is being deleted and cannot perform other operations."
                        )
                    if not (
                        failed.lifecycle_state == "failed"
                        and failed.failure_stage == "planning"
                    ):
                        self.metrics.increment(
                            "u2_retry_refused",
                            stage="retry",
                            status="invalid_state",
                        )
                        raise invalid_state(
                            "Only a failed planning attempt can be retried."
                        )
                    if (
                        await self.repos.runs.has_active_run()
                        or await self.repos.deletions.has_pending()
                    ):
                        self.metrics.increment(
                            "u2_retry_refused",
                            stage="retry",
                            status="conflict_active_run",
                        )
                        raise conflict(
                            "Another research run is already active. Resume it or wait for it to finish.",
                            retryable=False,
                            recovery_action="resume",
                        )
                    capability = generate_capability()
                    if not is_valid_capability_shape(capability):
                        raise AppError("internal_error", 500)
                    thread_id = secrets.token_urlsafe(32)
                    new_run = ResearchRun(
                        run_id=capability,
                        idea_text=failed.idea_text,
                        objectives=failed.objectives,
                        constraints=failed.constraints,
                        place=failed.place,
                        created_at=now,
                        updated_at=now,
                        lifecycle_state="submitted",
                        history_status="Planning",
                        deletion_state="none",
                        retry_allowed=False,
                        retry_of_run_id=failed_run_id,
                    )
                    await self.repos.runs.create_run(new_run)
                    await self.event_sink.append(
                        new_run.run_id,
                        "run_created",
                        status_payload(
                            "submitted", "Planning", "Research run created."
                        ),
                    )
                    await self.repos.runs.append_checkpoint(
                        run_id=new_run.run_id,
                        thread_id=thread_id,
                        step="run_created",
                        state_ref="run_created",
                        completed_steps=["run_created"],
                        created_at=now,
                    )
                    body: dict[str, Any] = {
                        "run_id": capability,
                        "lifecycle_state": "submitted",
                        "history_status": "Planning",
                        "created_at": iso(now),
                        "retry_of_failed_attempt": True,
                    }
                    await self._save_idempotency(
                        operation=OPERATION_RETRY_FAILED_PLANNING,
                        run_id=failed_run_id,
                        key=key,
                        fingerprint=fingerprint,
                        status=201,
                        body_ref=encode_json_response(body),
                        now=now,
                    )
                    new_run_id = capability
            except AppError:
                raise
            except Exception as exc:
                if is_unique_violation(exc):
                    raise conflict(
                        "Another research run is already active. Resume it or wait for it to finish.",
                        retryable=False,
                        recovery_action="resume",
                    ) from None
                raise
        if new_run_id is not None:
            self.metrics.increment(
                "u2_retry_accepted", stage="retry", status="accepted"
            )
            self.orchestrator.start_anchor(new_run_id)
            self.orchestrator.schedule(new_run_id)
        return 201, body

    # ---- PDF export ---------------------------------------------------------
    async def export_pdf(
        self,
        run_id: str,
        parsed_payload: dict[str, Any],
        raw_idempotency_key: str | None,
    ) -> PdfExportAttempt:
        key = validate_idempotency_key(raw_idempotency_key)
        report_id = parsed_payload["report_id"]
        depth = parsed_payload["depth"]
        fingerprint = request_fingerprint({"report_id": report_id, "depth": depth})
        scope_key = scope_lock_key(OPERATION_EXPORT_REPORT_PDF, run_id, key)
        async with self._scope_lock(str(scope_key)):
            # Phase 1: replay/conflict check and eligibility snapshot.
            async with self.db.transaction() as conn:
                await conn.execute("SELECT pg_advisory_xact_lock(%s)", (scope_key,))
                now = self.clock.now_utc()
                action, record = await self._check_idempotency(
                    OPERATION_EXPORT_REPORT_PDF, run_id, key, fingerprint, now
                )
                if action == "replay" and record is not None:
                    pdf_bytes, filename, content_type = decode_pdf_response(
                        record.response_body_ref
                    )
                    return PdfExportAttempt(
                        export_id="",
                        report_id=report_id,
                        filename=filename,
                        content_type=content_type,
                        pdf_bytes=pdf_bytes,
                        status="succeeded",
                    )
                run = await self.repos.runs.get_run_for_update(run_id)
                if run is None:
                    raise unauthorized_run()
                deletion_record = await self.repos.deletions.get_by_run_id(run_id)
                if run.deletion_state in ("in_progress", "incomplete") or (
                    deletion_record is not None
                    and deletion_record.state in ("in_progress", "incomplete")
                ):
                    raise invalid_state(
                        "This run is being deleted and cannot perform other operations."
                    )
                if run.lifecycle_state not in (
                    "completed",
                    "completed_with_limitations",
                ):
                    raise invalid_state(
                        "PDF export is only available for completed reports."
                    )
                lifecycle_state = run.lifecycle_state
            attempt = await self.u5.export_pdf(
                run_id, report_id, depth, lifecycle_state=lifecycle_state
            )
            async with self.db.transaction() as conn:
                await conn.execute("SELECT pg_advisory_xact_lock(%s)", (scope_key,))
                now = self.clock.now_utc()
                action, record = await self._check_idempotency(
                    OPERATION_EXPORT_REPORT_PDF, run_id, key, fingerprint, now
                )
                if action == "replay" and record is not None:
                    pdf_bytes, filename, content_type = decode_pdf_response(
                        record.response_body_ref
                    )
                    return PdfExportAttempt(
                        export_id=attempt.export_id,
                        report_id=report_id,
                        filename=filename,
                        content_type=content_type,
                        pdf_bytes=pdf_bytes,
                        status="succeeded",
                    )
                await self._save_idempotency(
                    operation=OPERATION_EXPORT_REPORT_PDF,
                    run_id=run_id,
                    key=key,
                    fingerprint=fingerprint,
                    status=200,
                    body_ref=encode_pdf_response(
                        pdf_bytes=attempt.pdf_bytes,
                        filename=attempt.filename,
                        content_type=attempt.content_type,
                    ),
                    now=now,
                )
            return cast(PdfExportAttempt, attempt)

    # ---- Delete -------------------------------------------------------------
    async def delete_run(
        self, capability: str | None, raw_idempotency_key: str | None
    ) -> dict[str, Any]:
        return await self.deletion.delete_run(capability, raw_idempotency_key)

    # ---- SSE cursor resolution ----------------------------------------------
    async def resolve_stream_start(
        self,
        run_id: str,
        query_cursor: str | None,
        last_event_id: str | None,
    ) -> int:
        start_after = resolve_cursor_sequence(
            self.settings.cursor_secret, run_id, query_cursor, last_event_id
        )
        latest = await self.repos.runs.get_latest_run_event(run_id)
        latest_sequence = latest.sequence if latest is not None else 0
        if start_after > latest_sequence:
            raise invalid_state("The event cursor is ahead of the stored event log.")
        return start_after
