"""Durable SSE framing, keyset replay, wakeup, and <=500 ms poll fallback (C-01/S-02).

Rationale: SSE is transport only; durable RunEvent rows are the truth. Each
subscriber keeps only a last sequence cursor and reads bounded keyset pages of
100 events, emitting the stored payload_summary unchanged. The in-process
wakeup is an optimization; a bounded <= 500 ms poll fallback recovers missed
notifications/restarts.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

from app.domain.cursor import make_cursor
from app.domain.entities import RunEvent
from app.domain.payloads import event_to_sse_data
from app.orchestrator.events import TERMINAL_EVENT_TYPES

SSE_PAGE_SIZE = 100
SSE_POLL_SECONDS = 0.5


def format_sse_frame(secret: str, event: RunEvent) -> str:
    cursor = make_cursor(secret, event.run_id, event.sequence)
    data = event_to_sse_data(event)
    return f"id: {cursor}\nevent: {event.event_type}\ndata: {data}\n\n"


async def event_stream(
    runtime: object, run_id: str, start_after_sequence: int
) -> AsyncIterator[str]:
    """Yield durable SSE frames, then release the per-run wakeup entry on exit."""

    try:
        async for frame in _event_stream_impl(runtime, run_id, start_after_sequence):
            yield frame
    finally:
        wakeups = runtime.wakeups  # type: ignore[attr-defined]
        wakeups.discard(run_id)


async def _event_stream_impl(
    runtime: object, run_id: str, start_after_sequence: int
) -> AsyncIterator[str]:
    secret = runtime.settings.cursor_secret  # type: ignore[attr-defined]
    repos = runtime.repos  # type: ignore[attr-defined]
    wakeups = runtime.wakeups  # type: ignore[attr-defined]
    last_sequence = start_after_sequence
    while True:
        wake = wakeups.event_for(run_id)
        wake.clear()
        events = await repos.runs.list_run_events_after(
            run_id, last_sequence, SSE_PAGE_SIZE
        )
        if events:
            for event in events:
                yield format_sse_frame(secret, event)
                last_sequence = event.sequence
                if event.event_type in TERMINAL_EVENT_TYPES:
                    return
            continue
        run = await repos.runs.get_run(run_id)
        if run is None:
            return
        if run.deletion_state in ("in_progress", "incomplete"):
            return
        latest = await repos.runs.get_latest_run_event(run_id)
        if (
            latest is not None
            and latest.event_type in TERMINAL_EVENT_TYPES
            and last_sequence >= latest.sequence
        ):
            return
        if latest is not None and latest.sequence > last_sequence:
            continue
        try:
            await asyncio.wait_for(wake.wait(), timeout=SSE_POLL_SECONDS)
        except asyncio.TimeoutError:
            continue
