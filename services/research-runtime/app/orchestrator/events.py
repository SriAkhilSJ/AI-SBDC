"""Durable EventSink and in-process SSE wakeup registry (C-02, BR3.5, NFR4.4).

Rationale: EventSink assigns sequence and persists the canonical RunEvent
before returning; SSE notification is only an optimization and durable events
remain the truth.
"""

from __future__ import annotations

import asyncio
from typing import Any, cast

from psycopg import AsyncConnection

from app.domain.clock import Clock, SystemClock
from app.domain.entities import RunEvent
from app.domain.idempotency import canonical_json
from app.observability.logging import SafeLogger
from app.observability.metrics import MetricsRegistry

ALLOWED_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "run_created",
        "planning_started",
        "plan_ready",
        "plan_approved",
        "run_rejected",
        "plan_failed",
        "research_started",
        "research_activity",
        "message_start",
        "message_delta",
        "message_complete",
        "tool_queued",
        "tool_started",
        "tool_output_delta",
        "tool_completed",
        "tool_failed",
        "evidence_discovered",
        "auditor_started",
        "auditor_rework",
        "auditor_completed",
        "report_section_delta",
        "report_completed",
        "run_completed",
        "run_stopped",
        "run_failed",
    }
)

TERMINAL_EVENT_TYPES: frozenset[str] = frozenset(
    {"plan_failed", "run_rejected", "run_completed", "run_stopped", "run_failed"}
)


class WakeupRegistry:
    """Per-run asyncio events waking SSE subscribers after durable appends."""

    def __init__(self) -> None:
        self._events: dict[str, asyncio.Event] = {}

    def event_for(self, run_id: str) -> asyncio.Event:
        event = self._events.get(run_id)
        if event is None:
            event = asyncio.Event()
            self._events[run_id] = event
        return event

    def notify(self, run_id: str) -> None:
        event = self._events.get(run_id)
        if event is not None:
            event.set()

    def discard(self, run_id: str) -> None:
        self._events.pop(run_id, None)


class EventSink:
    """Durable event append callback shared by orchestrator and skeleton adapters."""

    def __init__(
        self,
        run_repo: Any,
        clock: Clock | None = None,
        metrics: MetricsRegistry | None = None,
        logger: SafeLogger | None = None,
        wakeups: WakeupRegistry | None = None,
    ) -> None:
        self._run_repo = run_repo
        self._clock: Clock = clock or SystemClock()
        self._metrics = metrics
        self._logger = logger
        self._wakeups = wakeups

    async def append(
        self,
        run_id: str,
        event_type: str,
        payload: dict[str, Any],
        tool_invocation_id: str | None = None,
        conn: AsyncConnection[Any] | None = None,
    ) -> RunEvent:
        if event_type not in ALLOWED_EVENT_TYPES:
            raise ValueError("unsupported event type")
        if not isinstance(payload, dict):
            raise ValueError("event payload must be an object")
        payload_summary = canonical_json(payload)
        event = await self._run_repo.append_run_event(
            run_id,
            event_type,
            payload_summary,
            timestamp=self._clock.now_utc(),
            tool_invocation_id=tool_invocation_id,
            conn=conn,
        )
        if self._metrics is not None:
            self._metrics.record_event(run_id=run_id)
            self._metrics.increment("event_count_total", event_count=1)
        if self._wakeups is not None:
            self._wakeups.notify(run_id)
            if event_type in TERMINAL_EVENT_TYPES:
                # Terminal runs never append again; release this run's wakeup entry.
                self._wakeups.discard(run_id)
        return cast(RunEvent, event)
