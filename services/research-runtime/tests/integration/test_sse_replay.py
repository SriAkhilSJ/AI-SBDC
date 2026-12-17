"""Integration tests for the real FastAPI SSE route: replay, cursor errors, headers, and restart persistence."""

from __future__ import annotations

import json

from app.api.sse import event_stream
from app.domain.cursor import make_cursor
from tests.support.harness import (
    Harness,
    bearer_headers,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


def _parse_sse(text: str) -> list[dict[str, str]]:
    frames: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for line in text.splitlines():
        if not line.strip():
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


async def _complete(harness: Harness, token: str) -> None:
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200
    await harness.runtime.advance(token)


async def test_sse_route_streams_durable_frames_and_closes_at_terminal_with_headers(
    harness: Harness,
) -> None:
    """C-01/S-02: GET /runs/events returns text/event-stream frames id/event/data and closes after terminal."""
    token = await create_run_token(harness.client)
    await _complete(harness, token)
    durable = await harness.runtime.repos.runs.list_run_events_after(
        token, 0, limit=500
    )
    response = await harness.client.get(
        "/api/v2/runs/events", headers=bearer_headers(token)
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-accel-buffering"] == "no"
    frames = _parse_sse(response.text)
    assert len(frames) == len(durable)
    for frame, event in zip(frames, durable, strict=True):
        assert frame["event"] == event.event_type
        assert frame["id"] == make_cursor(
            harness.settings.cursor_secret, token, event.sequence
        )
        data = json.loads(frame["data"])
        assert data["sequence"] == event.sequence
        assert data["run_id"] == token
        assert data["payload"] == json.loads(event.payload_summary)
    assert frames[-1]["event"] == "run_completed"
    assert token not in harness.runtime.wakeups._events
    assert token not in harness.runtime.orchestrator._anchors
    assert token not in harness.runtime.orchestrator._advance_locks


async def test_sse_cursor_validation_precedes_stream_and_last_event_id_precedence(
    harness: Harness,
) -> None:
    """C-01/S-02: malformed/foreign/tampered 400, ahead 409 before streaming; Last-Event-ID overrides query."""
    token = await create_run_token(harness.client)
    await _complete(harness, token)
    total = await harness.runtime.repos.runs.get_event_count(token)
    secret = harness.settings.cursor_secret
    valid = make_cursor(secret, token, 2)
    tampered = valid[:-1] + ("A" if valid[-1] != "A" else "B")
    for cursor, expected in [
        ("1", 400),
        ("v1.0.abc", 400),
        (tampered, 400),
        (make_cursor(secret, "A" * 43, 1), 400),
        (make_cursor(secret, token, total + 1), 409),
    ]:
        response = await harness.client.get(
            "/api/v2/runs/events",
            params={"cursor": cursor},
            headers=bearer_headers(token),
        )
        assert response.status_code == expected, (cursor, response.text)
        assert response.headers["content-type"].startswith("application/json")
        assert response.headers["cache-control"] == "no-store"
        expected_code = "validation_error" if expected == 400 else "invalid_state"
        assert response.json()["error"]["code"] == expected_code

    precedence = await harness.client.get(
        "/api/v2/runs/events",
        params={"cursor": make_cursor(secret, token, total - 2)},
        headers={
            **bearer_headers(token),
            "Last-Event-ID": make_cursor(secret, token, total - 4),
        },
    )
    assert precedence.status_code == 200
    frames = _parse_sse(precedence.text)
    assert [json.loads(f["data"])["sequence"] for f in frames] == list(
        range(total - 3, total + 1)
    )
    assert frames[-1]["event"] == "run_completed"


async def test_sse_replay_survives_runtime_restart_without_new_execution(
    harness_factory, fake_clock
) -> None:
    """BR3.6/BR3.8: durable events replay identically after process restart; reconnect triggers no work."""
    from tests.support.doubles import FakeClock

    first: Harness = await harness_factory(clock=fake_clock)
    token = await create_run_token(first.client)
    await _complete(first, token)
    expected = await first.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    first_response = await first.client.get(
        "/api/v2/runs/events", headers=bearer_headers(token)
    )
    first_text = first_response.text
    first_fetches = len(first.web.fetch_calls)
    first_synth = first.provider.synthesis_calls
    await first.aclose()

    second: Harness = await harness_factory(
        provider=first.provider,
        web=first.web,
        pdf=first.pdf,
        clock=FakeClock(wall=fake_clock.wall, mono_ns=10),
    )
    await second.runtime.recover_startup()
    replay = await second.client.get(
        "/api/v2/runs/events", headers=bearer_headers(token)
    )
    assert replay.status_code == 200
    assert replay.text == first_text
    frames = _parse_sse(replay.text)
    assert [json.loads(f["data"])["sequence"] for f in frames] == [
        e.sequence for e in expected
    ]
    assert len(second.web.fetch_calls) == first_fetches
    assert second.provider.synthesis_calls == first_synth


async def test_sse_live_generator_after_restart_boundary_delivers_remaining_events_once(
    harness_factory, fake_clock
) -> None:
    """BR3.5/BR3.8: a client reconnecting after execution boundary receives remaining persisted events once."""
    first: Harness = await harness_factory(clock=fake_clock)
    token = await create_run_token(first.client)
    await first.runtime.advance(token)
    approve = await first.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200
    await first.runtime.orchestrator.perform_execution(token)
    await first.aclose()

    second: Harness = await harness_factory(
        provider=first.provider,
        web=first.web,
        pdf=first.pdf,
        clock=fake_clock,
    )
    await second.runtime.recover_startup()
    events = await second.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    terminal_sequence = events[-1].sequence
    start_after = 4
    frames: list[str] = []
    async for chunk in event_stream(second.runtime, token, start_after):
        frames.append(chunk)
    sequences = [
        json.loads(_parse_sse_text_single(chunk)["data"])["sequence"]
        for chunk in frames
    ]
    assert sequences == list(range(start_after + 1, terminal_sequence + 1))
    assert _parse_sse_text_single(frames[-1])["event"] == "run_completed"


def _parse_sse_text_single(chunk: str) -> dict[str, str]:
    parsed = _parse_sse(chunk)
    assert len(parsed) == 1
    return parsed[0]
