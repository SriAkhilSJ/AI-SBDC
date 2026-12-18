"""U2 ResearchPlanner adapter: strict plan validation, candidate generation, shared persistence.

Rationale: planning is dynamically derived from the run's four inputs through
the provider port (never a fixed template/catalogue), validated strictly before
any database write, and persisted only through U2's PlanRepository port. The
orchestrator owns the single U1-managed transaction spanning plan/task writes,
run transition, checkpoint, and plan_ready event (Q1=A).
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

from app.domain.clock import Clock, SystemClock
from app.domain.entities import DeletionResult, PlanTask, ResearchPlan
from app.domain.idempotency import canonical_json
from app.persistence.repositories import PlanRepository

ALLOWED_CAPABILITIES = ("market_intelligence", "competitor_intelligence")

_CAPABILITY = Literal["market_intelligence", "competitor_intelligence"]


class PlanOutputError(Exception):
    """Safe planning-output validation failure (mapped to terminal plan_failed)."""

    def __init__(
        self, message: str = "The research plan could not be generated."
    ) -> None:
        self.safe_message = message
        super().__init__(message)


def _trimmed_text(value: str, *, limit: int) -> str:
    trimmed = value.strip()
    if not trimmed or len(trimmed) > limit:
        raise ValueError("invalid planning text")
    return trimmed


class PlanTaskOutput(BaseModel):
    """Strict provider task model: no extra fields, no provider sequence/P1 capability."""

    model_config = ConfigDict(extra="forbid", strict=True)

    title: str
    description: str
    capability: _CAPABILITY

    @field_validator("title")
    @classmethod
    def _validate_title(cls, value: str) -> str:
        return _trimmed_text(value, limit=200)

    @field_validator("description")
    @classmethod
    def _validate_description(cls, value: str) -> str:
        return _trimmed_text(value, limit=2000)


class PlanOutput(BaseModel):
    """Strict provider plan model: exactly one JSON object with tasks array 1..12."""

    model_config = ConfigDict(extra="forbid", strict=True)

    tasks: list[PlanTaskOutput] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def _validate_mandatory_capabilities(self) -> PlanOutput:
        capabilities = {task.capability for task in self.tasks}
        if not set(ALLOWED_CAPABILITIES).issubset(capabilities):
            raise ValueError("missing mandatory capability")
        return self


def validate_plan_output(payload: dict[str, Any]) -> list[PlanTaskOutput]:
    """Validate provider JSON strictly; any failure becomes a safe PlanOutputError."""

    try:
        parsed = PlanOutput.model_validate(payload)
    except (ValidationError, ValueError, TypeError):
        raise PlanOutputError() from None
    return parsed.tasks


def validate_persisted_plan(plan: ResearchPlan, tasks: list[PlanTask]) -> None:
    """Verify a committed plan's shape before resume completes its transition (NFR2.7, NFR1.8)."""

    if plan.plan_version < 1 or not (1 <= len(tasks) <= 12):
        raise PlanOutputError()
    capabilities: set[str] = set()
    for index, task in enumerate(tasks, start=1):
        if (
            task.plan_id != plan.plan_id
            or task.sequence != index
            or task.capability not in ALLOWED_CAPABILITIES
            or not task.title
            or task.title != task.title.strip()
            or len(task.title) > 200
            or not task.description
            or task.description != task.description.strip()
            or len(task.description) > 2000
        ):
            raise PlanOutputError()
        capabilities.add(task.capability)
    if not set(ALLOWED_CAPABILITIES).issubset(capabilities):
        raise PlanOutputError()


def parse_json_object(text: str) -> dict[str, Any]:
    """Parse a provider JSON object response, tolerating fenced code blocks."""

    candidate = text.strip()
    if candidate.startswith("```"):
        lines = candidate.splitlines()
        if len(lines) >= 2:
            candidate = "\n".join(
                lines[1:-1] if lines[-1].strip().startswith("```") else lines[1:]
            )
    try:
        value = json.loads(candidate)
    except (ValueError, TypeError):
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise PlanOutputError() from None
        try:
            value = json.loads(candidate[start : end + 1])
        except (ValueError, TypeError):
            raise PlanOutputError() from None
    if not isinstance(value, dict):
        raise PlanOutputError()
    return value


def build_planning_messages(inputs: dict[str, str]) -> list[dict[str, str]]:
    """Build a data-minimized planning request: four inputs + fixed system instruction only."""

    return [
        {
            "role": "system",
            "content": (
                "You are the minimal research planner. Return a JSON object with a "
                "'tasks' array. Each task needs title, description and capability. "
                "Allowed capabilities are only market_intelligence and "
                "competitor_intelligence; include both mandatory capabilities and "
                "derive tasks from the supplied idea, objectives, constraints and "
                "place. Never use a fixed sector catalogue."
            ),
        },
        {
            "role": "user",
            "content": canonical_json(
                {
                    "task": "plan",
                    "idea": inputs.get("idea", ""),
                    "objectives": inputs.get("objectives", ""),
                    "constraints": inputs.get("constraints", ""),
                    "place": inputs.get("place", ""),
                }
            ),
        },
    ]


class U2Planner:
    """U2 plan/approval projection adapter (ApprovalDecision stays on U1's port)."""

    def __init__(
        self,
        db: Any,
        clock: Clock | None = None,
        plan_repository: PlanRepository | None = None,
        metrics: Any = None,
    ) -> None:
        self._db = db
        self._clock: Clock = clock or SystemClock()
        self._plans = plan_repository or PlanRepository(db)
        self._metrics = metrics

    def _observe_duration(self, name: str, started: float, **labels: Any) -> None:
        if self._metrics is not None:
            elapsed_ms = max(0, int((time.perf_counter() - started) * 1000))
            self._metrics.observe_duration_ms(name, elapsed_ms, **labels)

    def _increment(self, name: str, **labels: Any) -> None:
        if self._metrics is not None:
            self._metrics.increment(name, **labels)

    @property
    def repository(self) -> PlanRepository:
        return self._plans

    async def generate_plan_candidate(
        self,
        run_id: str,
        inputs: dict[str, str],
        provider: Any,
    ) -> tuple[ResearchPlan, list[PlanTask]]:
        """Call provider and validate output without any database write."""

        messages = build_planning_messages(inputs)
        response = await provider.complete(messages)
        text = getattr(response, "text", None)
        if not isinstance(text, str):
            raise PlanOutputError()
        validation_started = time.perf_counter()
        try:
            payload = parse_json_object(text)
            validated_tasks = validate_plan_output(payload)
        finally:
            self._observe_duration(
                "u2_plan_validation_ms", validation_started, stage="planning"
            )
        now = self._clock.now_utc()
        plan = ResearchPlan(
            plan_id=f"plan_{uuid.uuid4().hex}",
            run_id=run_id,
            plan_version=1,
            status="awaiting_approval",
            created_at=now,
        )
        tasks = [
            PlanTask(
                plan_task_id=f"pt_{uuid.uuid4().hex}",
                plan_id=plan.plan_id,
                title=item.title,
                description=item.description,
                capability=item.capability,
                sequence=index,
                status="pending",
            )
            for index, item in enumerate(validated_tasks, start=1)
        ]
        return plan, tasks

    async def persist_plan(
        self,
        plan: ResearchPlan,
        tasks: list[PlanTask],
        conn: Any = None,
    ) -> tuple[ResearchPlan, list[PlanTask]]:
        """Persist the plan and ordered tasks through U2's PlanRepository port."""

        started = time.perf_counter()
        try:
            saved = await self._plans.create_plan(plan, tasks, conn=conn)
        finally:
            self._observe_duration("u2_plan_persist_ms", started, stage="planning")
        return saved, tasks

    async def generate_plan(
        self,
        run_id: str,
        inputs: dict[str, str],
        provider: Any,
    ) -> tuple[ResearchPlan, list[PlanTask]]:
        """Compatibility wrapper: generate candidate then persist in its own transaction."""

        plan, tasks = await self.generate_plan_candidate(run_id, inputs, provider)
        async with self._db.transaction() as conn:
            return await self.persist_plan(plan, tasks, conn=conn)

    async def read_plan(
        self, run_id: str, conn: Any = None
    ) -> tuple[ResearchPlan, list[PlanTask]] | None:
        plan = await self._plans.get_plan_by_run(run_id, conn=conn)
        if plan is None:
            return None
        tasks = await self._plans.list_tasks(plan.plan_id, conn=conn)
        return plan, tasks

    async def update_plan_status(
        self, plan_id: str, status: str, conn: Any = None
    ) -> ResearchPlan:
        return await self._plans.update_plan_status(plan_id, status, conn=conn)

    async def update_task_status(
        self, plan_task_id: str, status: str, conn: Any = None
    ) -> PlanTask:
        return await self._plans.update_task_status(plan_task_id, status, conn=conn)

    async def delete_by_run(self, run_id: str, conn: Any = None) -> DeletionResult:
        """Delete only U2 plan/task rows through PlanRepository; report partial failures safely."""

        try:
            async with self._db.use_connection(conn) as c:
                result = await self._plans.delete_by_run(run_id, conn=c)
            if not result.complete:
                self._increment(
                    "u2_plan_delete_partial_failed",
                    stage="plan_deletion",
                    status="incomplete",
                )
                return DeletionResult(
                    unit="U2",
                    deleted_categories=list(result.deleted_categories),
                    remaining_categories=list(result.remaining_categories) or ["plan"],
                    complete=False,
                    error=result.error or "Plan deletion failed.",
                )
            self._increment("u2_plan_deleted", stage="plan_deletion", status="deleted")
            return DeletionResult(
                unit="U2",
                deleted_categories=["plan"],
                remaining_categories=[],
                complete=True,
            )
        except Exception:
            self._increment(
                "u2_plan_delete_partial_failed",
                stage="plan_deletion",
                status="failed",
            )
            return DeletionResult(
                unit="U2",
                deleted_categories=[],
                remaining_categories=["plan"],
                complete=False,
                error="Plan deletion failed.",
            )
