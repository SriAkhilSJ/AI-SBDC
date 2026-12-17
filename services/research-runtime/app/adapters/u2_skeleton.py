"""Minimal real U2 ResearchPlanner skeleton adapter (C-03, C-14, C-18).

Rationale: planning is dynamic and context-specific through the provider port
(no fixed sector/template fallback), persists ResearchPlan/PlanTask projections,
and is the only U1 skeleton module allowed to write those projection tables.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from app.domain.clock import Clock, SystemClock
from app.domain.entities import DeletionResult, PlanTask, ResearchPlan
from app.domain.idempotency import canonical_json
from app.persistence.repositories import PlanRepository

ALLOWED_CAPABILITIES = ("market_intelligence", "competitor_intelligence")


class PlanOutputError(Exception):
    """Safe planning-output validation failure (mapped to terminal plan_failed)."""

    def __init__(
        self, message: str = "The research plan could not be generated."
    ) -> None:
        self.safe_message = message
        super().__init__(message)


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


class U2Planner:
    """U2 plan/approval projection adapter (ApprovalDecision stays on U1's port)."""

    def __init__(
        self,
        db: Any,
        clock: Clock | None = None,
        plan_repository: PlanRepository | None = None,
    ) -> None:
        self._db = db
        self._clock: Clock = clock or SystemClock()
        self._plans = plan_repository or PlanRepository(db)

    @property
    def repository(self) -> PlanRepository:
        return self._plans

    async def generate_plan(
        self,
        run_id: str,
        inputs: dict[str, str],
        provider: Any,
    ) -> tuple[ResearchPlan, list[PlanTask]]:
        messages = [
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
        response = await provider.complete(messages)
        text = getattr(response, "text", None)
        if not isinstance(text, str):
            raise PlanOutputError()
        payload = parse_json_object(text)
        raw_tasks = payload.get("tasks")
        if not isinstance(raw_tasks, list) or not raw_tasks:
            raise PlanOutputError()
        if len(raw_tasks) > 12:
            raise PlanOutputError("The research plan is too large.")
        normalized: list[dict[str, str]] = []
        seen: set[str] = set()
        for item in raw_tasks:
            if not isinstance(item, dict):
                raise PlanOutputError()
            title = item.get("title")
            description = item.get("description")
            capability = item.get("capability")
            if (
                not isinstance(title, str)
                or not title.strip()
                or len(title.strip()) > 200
                or not isinstance(description, str)
                or not description.strip()
                or len(description.strip()) > 2000
                or capability not in ALLOWED_CAPABILITIES
            ):
                raise PlanOutputError()
            seen.add(capability)
            normalized.append(
                {
                    "title": title.strip(),
                    "description": description.strip(),
                    "capability": capability,
                }
            )
        if not set(ALLOWED_CAPABILITIES).issubset(seen):
            raise PlanOutputError()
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
                title=item["title"],
                description=item["description"],
                capability=item["capability"],
                sequence=index,
                status="pending",
            )
            for index, item in enumerate(normalized, start=1)
        ]
        async with self._db.transaction():
            saved = await self._plans.create_plan(plan, tasks)
        return saved, tasks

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
        try:
            async with self._db.transaction():
                return await self._plans.delete_by_run(run_id, conn=conn)
        except Exception:
            return DeletionResult(
                unit="U2-ResearchPlanner",
                deleted_categories=[],
                remaining_categories=["plan"],
                complete=False,
                error="Plan deletion failed.",
            )
