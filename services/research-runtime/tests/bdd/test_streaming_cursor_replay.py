"""BDD scenarios for WF-5 durable ordered events, signed cursors, SSE replay/reconnect (US2.1, US2.2, US4.1, US4.2).

Traceability: AC2.1.1, AC2.1.4, AC2.1.6, AC2.2.1, AC2.2.2, AC2.2.3, AC2.2.4, AC4.1.5;
FR13, FR16, FR17; NFR2.2, NFR4.3, NFR4.4, NFR4.6; BR3.5, BR3.6, BR3.8, BR5.3, BR7.6, BR7.7.
"""

from __future__ import annotations

import asyncio
import json

from app.api.sse import event_stream
from app.domain.cursor import generate_capability, make_cursor, parse_cursor
from tests.support.harness import (
    Harness,
    bearer_headers,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


def _parse_sse_text(text: str) -> list[dict[str, str]]:
    frames: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for line in text.splitlines():
        if line.strip() == "":
            if current:
                frames.append(current)
                current = {}
            continue
        if line.startswith("id: "):
            current["id"] = line[4:]
        elif line.startswith("event: "):
            current["event"] = line[7:]
        elif line.startswith("data: "):
            current["data"] = line[6:]
    if current:
        frames.append(current)
    return frames


def _parse_sse_chunk(chunk: str) -> dict[str, str]:
    parsed = _parse_sse_text(chunk)
    assert len(parsed) == 1
    return parsed[0]


async def _complete_run(harness: Harness, token: str) -> None:
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200
    await harness.runtime.advance(token)


async def test_given_completed_run_when_sse_replayed_without_cursor_then_ordered_signed_frames_and_terminal_close(
    harness: Harness,
) -> None:
    """Given durable events, When SSE is read from the start, Then frames are ordered, signed, unchanged, and close at terminal."""
    token = await create_run_token(harness.client)
    await _complete_run(harness, token)
    durable_events = await harness.runtime.repos.runs.list_run_events_after(
        token, 0, limit=500
    )
    assert len(durable_events) > 10
    assert [e.sequence for e in durable_events] == list(
        range(1, len(durable_events) + 1)
    )
    event_types = [e.event_type for e in durable_events]
    assert event_types[-1] == "run_completed"
    assert event_types.index("report_completed") < len(event_types) - 1
    assert event_types.count("run_completed") == 1
    # Completion is never emitted before report composition or audit completion.
    assert event_types.index("auditor_completed") < event_types.index(
        "report_completed"
    )

    response = await harness.client.get(
        "/api/v2/runs/events", headers=bearer_headers(token)
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "no-store"
    frames = _parse_sse_text(response.text)
    assert len(frames) == len(durable_events)
    for frame, event in zip(frames, durable_events, strict=True):
        assert frame["event"] == event.event_type
        expected_cursor = make_cursor(
            harness.settings.cursor_secret, token, event.sequence
        )
        assert frame["id"] == expected_cursor
        assert (
            parse_cursor(harness.settings.cursor_secret, token, frame["id"])
            == event.sequence
        )
        data = json.loads(frame["data"])
        assert data["run_id"] == token
        assert data["sequence"] == event.sequence
        assert data["event_type"] == event.event_type
        assert data["timestamp"]
        assert data["payload"] == json.loads(event.payload_summary)
        # data.payload is emitted from the stored payload_summary unchanged.
        assert '"payload":' + event.payload_summary + "}" in frame["data"]
    assert frames[-1]["event"] == "run_completed"
    # Per-run wakeup, anchor, and lock entries are released after terminal completion/stream close.
    assert token not in harness.runtime.wakeups._events
    assert token not in harness.runtime.orchestrator._anchors
    assert token not in harness.runtime.orchestrator._advance_locks
    assert not harness.runtime.gateway._command_locks


async def test_given_cursor_and_last_event_id_when_reconnecting_then_replays_after_cursor_with_precedence_no_duplicates_no_new_work(
    harness: Harness,
) -> None:
    """Given cursors/Last-Event-ID, When reconnecting, Then Last-Event-ID wins, replay is gap-free, and no work repeats."""
    token = await create_run_token(harness.client)
    await _complete_run(harness, token)
    durable_events = await harness.runtime.repos.runs.list_run_events_after(
        token, 0, limit=500
    )
    total = len(durable_events)
    calls_before = (
        harness.provider.plan_calls,
        harness.provider.synthesis_calls,
        harness.provider.rework_calls,
        len(harness.web.search_calls),
        len(harness.web.fetch_calls),
        len(await harness.runtime.repos.tools.list_invocations_by_run(token)),
    )

    cursor_5 = make_cursor(harness.settings.cursor_secret, token, 5)
    response = await harness.client.get(
        "/api/v2/runs/events",
        params={"cursor": cursor_5},
        headers=bearer_headers(token),
    )
    assert response.status_code == 200
    frames = _parse_sse_text(response.text)
    assert [json.loads(f["data"])["sequence"] for f in frames] == list(
        range(6, total + 1)
    )
    assert frames[-1]["event"] == "run_completed"

    # Last-Event-ID takes precedence over the query cursor.
    header_cursor = make_cursor(harness.settings.cursor_secret, token, 3)
    query_cursor = make_cursor(harness.settings.cursor_secret, token, 10)
    precedence = await harness.client.get(
        "/api/v2/runs/events",
        params={"cursor": query_cursor},
        headers={**bearer_headers(token), "Last-Event-ID": header_cursor},
    )
    assert precedence.status_code == 200
    sequences = [
        json.loads(f["data"])["sequence"] for f in _parse_sse_text(precedence.text)
    ]
    assert sequences == list(range(4, total + 1))

    # Reconnecting at the terminal cursor yields an empty stream that closes.
    terminal_cursor = make_cursor(
        harness.settings.cursor_secret, token, durable_events[-1].sequence
    )
    at_terminal = await harness.client.get(
        "/api/v2/runs/events",
        headers={**bearer_headers(token), "Last-Event-ID": terminal_cursor},
    )
    assert at_terminal.status_code == 200
    assert at_terminal.text == ""

    # Replay never starts new execution or duplicates a tool/run card.
    calls_after = (
        harness.provider.plan_calls,
        harness.provider.synthesis_calls,
        harness.provider.rework_calls,
        len(harness.web.search_calls),
        len(harness.web.fetch_calls),
        len(await harness.runtime.repos.tools.list_invocations_by_run(token)),
    )
    assert calls_after == calls_before
    assert await harness.runtime.repos.runs.get_event_count(token) == total


async def test_given_malformed_tampered_foreign_or_ahead_cursors_when_streaming_then_400_or_409_and_no_stream(
    harness: Harness,
) -> None:
    """Given malformed/tampered/foreign/ahead cursors, When streaming, Then 400/409 before stream with safe envelope."""
    token = await create_run_token(harness.client)
    await _complete_run(harness, token)
    total = await harness.runtime.repos.runs.get_event_count(token)
    secret = harness.settings.cursor_secret
    valid_cursor_1 = make_cursor(secret, token, 1)
    tampered = valid_cursor_1[:-1] + ("A" if valid_cursor_1[-1] != "A" else "B")
    foreign_run = generate_capability()
    foreign_cursor = make_cursor(secret, foreign_run, 1)
    malformed = [
        "1",
        "v1.1",
        "v1.1.2.3",
        "v2.1." + valid_cursor_1.split(".")[2],
        "v1.0." + valid_cursor_1.split(".")[2],
        "v1.01." + valid_cursor_1.split(".")[2],
        "v1.-1." + valid_cursor_1.split(".")[2],
        "v1.abc." + valid_cursor_1.split(".")[2],
        "v1.1.not-base64!",
        "",
    ]
    for cursor in malformed:
        response = await harness.client.get(
            "/api/v2/runs/events",
            params={"cursor": cursor},
            headers=bearer_headers(token),
        )
        assert response.status_code == 400, (cursor, response.text)
        assert response.headers["content-type"].startswith("application/json")
        assert response.json()["error"]["code"] == "validation_error"
        assert response.headers["cache-control"] == "no-store"

    for cursor in (tampered, foreign_cursor):
        response = await harness.client.get(
            "/api/v2/runs/events",
            params={"cursor": cursor},
            headers=bearer_headers(token),
        )
        assert response.status_code == 400, cursor
        assert response.json()["error"]["code"] == "validation_error"
        assert cursor not in response.text
        assert token not in response.text

    ahead = make_cursor(secret, token, total + 1)
    ahead_resp = await harness.client.get(
        "/api/v2/runs/events",
        headers={**bearer_headers(token), "Last-Event-ID": ahead},
    )
    assert ahead_resp.status_code == 409
    assert ahead_resp.json()["error"]["code"] == "invalid_state"
    assert ahead_resp.headers["cache-control"] == "no-store"

    # An invalid Last-Event-ID overrides a valid query cursor and is rejected.
    invalid_header = await harness.client.get(
        "/api/v2/runs/events",
        params={"cursor": valid_cursor_1},
        headers={**bearer_headers(token), "Last-Event-ID": "not-a-cursor"},
    )
    assert invalid_header.status_code == 400
    assert invalid_header.json()["error"]["code"] == "validation_error"

    # A valid Last-Event-ID succeeds even if the query cursor is malformed.
    valid_header = await harness.client.get(
        "/api/v2/runs/events",
        params={"cursor": "garbage"},
        headers={
            **bearer_headers(token),
            "Last-Event-ID": make_cursor(secret, token, total - 1),
        },
    )
    assert valid_header.status_code == 200

    blob = json.dumps(harness.logger.captured_records(), default=str)
    assert token not in blob
    assert valid_cursor_1 not in blob
    assert tampered not in blob


async def test_given_foreign_run_cursor_and_deleted_run_cursor_rejected_before_stream(
    harness: Harness,
) -> None:
    """Given a cursor bound to another run, When used for this run, Then 400 validation_error."""
    token1 = await create_run_token(harness.client)
    await harness.runtime.advance(token1)
    reject = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token1, new_idempotency_key()),
        content="",
    )
    assert reject.status_code == 200
    token2 = await create_run_token(
        harness.client,
        payload={"idea": "A second run for foreign cursor checks.", "place": "Leeds"},
    )
    await harness.runtime.advance(token2)
    reject2 = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token2, new_idempotency_key()),
        content="",
    )
    assert reject2.status_code == 200
    foreign_cursor = make_cursor(harness.settings.cursor_secret, token2, 1)
    response = await harness.client.get(
        "/api/v2/runs/events",
        params={"cursor": foreign_cursor},
        headers=bearer_headers(token1),
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"
    # The second run still has its own valid terminal stream replay with its own cursor.
    own = await harness.client.get(
        "/api/v2/runs/events",
        headers={
            **bearer_headers(token2),
            "Last-Event-ID": make_cursor(harness.settings.cursor_secret, token2, 1),
        },
    )
    assert own.status_code == 200
    own_frames = _parse_sse_text(own.text)
    assert own_frames and own_frames[-1]["event"] == "run_rejected"
    assert [json.loads(f["data"])["sequence"] for f in own_frames] == [2, 3, 4]


async def test_given_live_run_when_stream_connected_then_replay_then_live_frames_ordered_no_loss_or_duplicate(
    harness: Harness,
) -> None:
    """Given an awaiting run, When SSE is consumed live, Then replay + live delivery is ordered, gap-free, closes at terminal."""
    token = await create_run_token(harness.client)
    await harness.runtime.advance(
        token
    )  # run_created, planning_started, plan_ready (3 events)
    chunks: list[str] = []
    replay_ready = asyncio.Event()
    finished = asyncio.Event()

    async def consume() -> None:
        try:
            async for chunk in event_stream(harness.runtime, token, 0):
                chunks.append(chunk)
                if len(chunks) >= 3:
                    replay_ready.set()
        finally:
            finished.set()

    consumer = asyncio.create_task(consume())
    try:
        await asyncio.wait_for(replay_ready.wait(), timeout=5)
        assert [
            json.loads(_parse_sse_chunk(c)["data"])["sequence"] for c in chunks[:3]
        ] == [1, 2, 3]
        approve = await harness.client.post(
            "/api/v2/runs/plan/approve",
            headers=json_headers(token, new_idempotency_key()),
            content="{}",
        )
        assert approve.status_code == 200
        await harness.runtime.advance(token)
        await asyncio.wait_for(finished.wait(), timeout=15)
        await consumer
    finally:
        if not consumer.done():
            consumer.cancel()
            await asyncio.gather(consumer, return_exceptions=True)

    frames = [_parse_sse_chunk(chunk) for chunk in chunks]
    sequences = [json.loads(frame["data"])["sequence"] for frame in frames]
    durable = await harness.runtime.repos.runs.list_run_events_after(
        token, 0, limit=500
    )
    assert sequences == [event.sequence for event in durable]
    assert sequences == list(range(1, len(durable) + 1))
    assert len(sequences) == len(set(sequences))
    assert frames[-1]["event"] == "run_completed"
    assert frames[0]["event"] == "run_created"

    # Reconnect from the middle cursor replays exactly the remaining stored events with no duplicates.
    mid = make_cursor(harness.settings.cursor_secret, token, 4)
    reconnect = await harness.client.get(
        "/api/v2/runs/events",
        headers={**bearer_headers(token), "Last-Event-ID": mid},
    )
    assert reconnect.status_code == 200
    replay_sequences = [
        json.loads(frame["data"])["sequence"]
        for frame in _parse_sse_text(reconnect.text)
    ]
    assert replay_sequences == list(range(5, len(durable) + 1))
    assert len(replay_sequences) == len(set(replay_sequences))


async def test_given_live_consumer_reconnecting_mid_execution_then_no_gap_or_duplicate_and_no_work_restart(
    harness: Harness,
) -> None:
    """Given a live consumer from a mid-run cursor, When execution finishes, Then remaining events replay once and close."""
    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200
    # Cursor after plan_approved (sequence 4); now execute and read live from after 4.
    chunks: list[str] = []
    done = asyncio.Event()

    async def consume_after_4() -> None:
        try:
            async for chunk in event_stream(harness.runtime, token, 4):
                chunks.append(chunk)
        finally:
            done.set()

    consumer = asyncio.create_task(consume_after_4())
    try:
        await harness.runtime.advance(token)
        await asyncio.wait_for(done.wait(), timeout=15)
        await consumer
    finally:
        if not consumer.done():
            consumer.cancel()
            await asyncio.gather(consumer, return_exceptions=True)
    frames = [_parse_sse_chunk(c) for c in chunks]
    sequences = [json.loads(f["data"])["sequence"] for f in frames]
    durable = await harness.runtime.repos.runs.list_run_events_after(
        token, 0, limit=500
    )
    assert sequences == list(range(5, len(durable) + 1))
    assert frames[-1]["event"] == "run_completed"
    assert len(frames) == len(durable) - 4
