"""E2E U1 walking-skeleton verification: real runtime, real PostgreSQL, deterministic external doubles.

Traceability: AC1.1.1, AC1.2.1, AC1.3.1, AC1.5.2, AC1.5.3, AC1.6.4, AC2.1.1, AC2.1.2, AC2.1.4,
AC2.1.6, AC2.2.1-AC2.2.4, AC2.3.1, AC3.3.1, AC3.4.1, AC3.4.2, AC3.6.2, AC4.1.1-AC4.1.4,
AC4.2.1, AC4.2.2, AC4.4.2, AC4.4.3, AC4.4.4, AC4.4.5, AC4.6.1-AC4.6.3, AC4.7.1, AC4.7.2,
AC4.7.3, AC4.7.5; FR1-FR22; NFR1-NFR8; BR1.1-BR7.7 (walking skeleton path).
"""

from __future__ import annotations

import json
from datetime import timedelta

from app.domain.cursor import make_cursor, parse_cursor
from app.orchestrator.deletion import ALL_CATEGORIES
from tests.support.doubles import FakeClock
from tests.support.harness import (
    DEFAULT_CREATE_PAYLOAD,
    Harness,
    bearer_headers,
    create_run,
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


async def test_u1_walking_skeleton_end_to_end_persisted_lifecycle_report_replay_pdf_and_deletion(
    harness_factory, fake_clock: FakeClock
) -> None:
    """Real walking skeleton: create → dynamic plan → approval → restart → mandatory workers/evidence → real Auditor → report → SSE replay → PDF → delete."""
    create_key = new_idempotency_key()
    first: Harness = await harness_factory(clock=fake_clock)
    # 1. Idea submission through the real HTTP gateway.
    created = await create_run(
        first.client, payload=DEFAULT_CREATE_PAYLOAD, key=create_key
    )
    assert created.status_code == 201, created.text
    token = created.json()["run_id"]
    assert created.json()["lifecycle_state"] == "submitted"
    assert created.headers["cache-control"] == "no-store"

    # 2. Dynamic planning and the explicit approval gate; no work before approval.
    await first.runtime.advance(token)
    awaiting = await first.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert awaiting.status_code == 200
    awaiting_body = awaiting.json()
    assert awaiting_body["lifecycle_state"] == "awaiting_approval"
    assert awaiting_body["history_status"] == "Awaiting approval"
    plan = awaiting_body["plan"]
    assert plan["plan_version"] == 1 and plan["status"] == "awaiting_approval"
    assert [t["capability"] for t in plan["tasks"]] == [
        "market_intelligence",
        "competitor_intelligence",
    ]
    assert "Bristol" in json.dumps(plan["tasks"])
    assert first.provider.synthesis_calls == 0
    assert first.web.fetch_calls == []
    assert await first.runtime.repos.evidence.get_evidence_by_run(token) == []

    # 3. Persisted human approval.
    approve_key = new_idempotency_key()
    approved = await first.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, approve_key),
        content=json.dumps({"plan_version": 1}),
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["approval"]["decision"] == "approved"
    decision = await first.runtime.repos.runs.get_approval_decision(token)
    assert (
        decision is not None
        and decision.decision == "approved"
        and decision.plan_version == 1
    )
    plan_data = await first.runtime.u2.read_plan(token)
    assert plan_data is not None and plan_data[0].status == "approved"
    thread_id = (await first.runtime.repos.runs.list_checkpoints(token))[0].thread_id
    await first.aclose()

    # 4. Process restart: recover from persisted checkpoints and continue executing the approved run.
    recovered_clock = FakeClock(
        wall=fake_clock.wall + timedelta(seconds=10), mono_ns=40
    )
    second: Harness = await harness_factory(
        provider=first.provider,
        web=first.web,
        pdf=first.pdf,
        clock=recovered_clock,
    )
    recovery = await second.runtime.recover_startup()
    assert token in recovery["resumed_runs"]
    assert first.provider.plan_calls == 1  # planning was not repeated after restart

    # 5. Mandatory Market and Competitor workers ran with real persistence.
    state = await second.client.get("/api/v2/runs/state", headers=bearer_headers(token))
    assert state.status_code == 200, state.text
    body = state.json()
    assert body["lifecycle_state"] == "completed", body
    assert body["history_status"] == "Completed"
    assert body["outcome"] == "COMPLETED"
    assert body["active"] is False
    assert body["report_available"] is True
    assert body["pdf_export_eligible"] is True
    assert body["completion_duration_ms"] >= 10_000
    assert body["auditor"]["state"] == "resolved" and body["auditor"]["max_cycles"] == 2
    market_execs = await second.runtime.repos.market_executions.list_executions_by_run(
        token
    )
    competitor_execs = (
        await second.runtime.repos.competitor_executions.list_executions_by_run(token)
    )
    assert len(market_execs) == 1 and len(competitor_execs) == 1
    assert (
        market_execs[0].status == "completed"
        and competitor_execs[0].status == "completed"
    )
    assert len(market_execs[0].evidence_record_ids) == 6
    assert len(competitor_execs[0].evidence_record_ids) == 6

    evidence = await second.runtime.repos.evidence.get_evidence_by_run(token)
    assert len(evidence) == 12
    assert await second.runtime.repos.evidence.count_distinct_sources(token) == 12
    assert len({record.dedup_key for record in evidence}) == 12
    assert len({record.independence_key for record in evidence}) == 12
    for record in evidence:
        assert record.source_url.startswith("https://")
        assert record.source_title and record.excerpt and record.raw_excerpt
        assert record.conflict_status == "none"
    claims_data = await second.runtime.u3.get_claims_with_evidence(token)
    assert len(claims_data["claims"]) >= 4
    assert all(
        claim.classification == "verified" and claim.verification_status == "verified"
        for claim in claims_data["claims"]
    )
    assert all(
        link.relationship_type == "supports"
        and link.independence_assessment == "independent"
        for link in claims_data["links"]
    )

    # 6. Real Auditor decision and exactly four-section report with citations.
    assert await second.runtime.u4.list_rework_cycles(token) == []
    findings = await second.runtime.u4.list_findings(token)
    assert findings == []
    report_resp = await second.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report_resp.status_code == 200
    report_view = report_resp.json()
    report_id = report_view["report_id"]
    assert report_view["outcome"] == "COMPLETED"
    sections = report_view["sections"]
    assert [s["section_type"] for s in sections] == [
        "verified_findings",
        "estimates",
        "assumptions",
        "unknowns_limitations",
    ]
    assert len(sections) == 4
    evidence_ids = {record.evidence_id for record in evidence}
    for section in sections:
        assert section["content"]
        assert set(section["citation_evidence_ids"]) <= evidence_ids
    assert "verified observation" in sections[0]["content"]
    assert sections[0]["citation_evidence_ids"]
    assert "limitations_notice" not in report_view

    # 7. Durable ordered RunEvents and tool cards.
    events = await second.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    assert [e.sequence for e in events] == list(range(1, len(events) + 1))
    event_types = [e.event_type for e in events]
    for required in (
        "run_created",
        "planning_started",
        "plan_ready",
        "plan_approved",
        "research_started",
        "research_activity",
        "tool_queued",
        "tool_started",
        "tool_output_delta",
        "tool_completed",
        "evidence_discovered",
        "auditor_started",
        "auditor_completed",
        "report_section_delta",
        "report_completed",
        "run_completed",
    ):
        assert required in event_types, required
    assert event_types.count("evidence_discovered") == 12
    assert event_types.count("report_section_delta") == 4
    assert event_types[-1] == "run_completed"
    assert event_types.index("report_completed") < len(event_types) - 1
    invocations = await second.runtime.repos.tools.list_invocations_by_run(token)
    assert len(invocations) == 14
    invocation_ids = {inv.invocation_id for inv in invocations}
    for event in events:
        if event.event_type.startswith("tool_"):
            payload = json.loads(event.payload_summary)
            assert event.tool_invocation_id == payload["invocation_id"]
            assert event.tool_invocation_id in invocation_ids
            assert "%" not in json.dumps(payload)
    assert len(second.web.fetch_calls) == 12
    assert len(second.web.search_calls) == 2
    assert second.provider.synthesis_calls == 2

    # 8. Durable SSE replay and reconnect: no loss/duplication and no repeated work.
    full_sse = await second.client.get(
        "/api/v2/runs/events", headers=bearer_headers(token)
    )
    assert full_sse.status_code == 200
    assert full_sse.headers["content-type"].startswith("text/event-stream")
    assert full_sse.headers["cache-control"] == "no-store"
    frames = _parse_sse(full_sse.text)
    assert len(frames) == len(events)
    for frame, event in zip(frames, events, strict=True):
        assert frame["event"] == event.event_type
        assert frame["id"] == make_cursor(
            second.settings.cursor_secret, token, event.sequence
        )
        assert (
            parse_cursor(second.settings.cursor_secret, token, frame["id"])
            == event.sequence
        )
        data = json.loads(frame["data"])
        assert data["run_id"] == token and data["sequence"] == event.sequence
        assert data["payload"] == json.loads(event.payload_summary)
    assert frames[-1]["event"] == "run_completed"

    reconnect = await second.client.get(
        "/api/v2/runs/events",
        headers={
            **bearer_headers(token),
            "Last-Event-ID": make_cursor(second.settings.cursor_secret, token, 7),
        },
    )
    assert reconnect.status_code == 200
    reconnect_sequences = [
        json.loads(f["data"])["sequence"] for f in _parse_sse(reconnect.text)
    ]
    assert reconnect_sequences == list(range(8, len(events) + 1))
    assert len(reconnect_sequences) == len(set(reconnect_sequences))
    assert second.provider.synthesis_calls == 2
    assert len(second.web.fetch_calls) == 12
    assert len(second.web.search_calls) == 2
    checkpoints = await second.runtime.repos.runs.list_checkpoints(token)
    assert all(c.thread_id == thread_id for c in checkpoints)
    assert [c.checkpoint_sequence for c in checkpoints] == list(
        range(1, len(checkpoints) + 1)
    )

    # 9. Evidence read and C-10 PDF export through the deterministic renderer boundary.
    evidence_resp = await second.client.get(
        "/api/v2/runs/evidence", headers=bearer_headers(token)
    )
    assert evidence_resp.status_code == 200
    assert len(evidence_resp.json()["items"]) == 12
    pdf_resp = await second.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"report_id": report_id, "depth": "deep"}),
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"].startswith("application/pdf")
    assert pdf_resp.content.startswith(b"%PDF-1.4")
    assert len(second.pdf.payloads) == 1
    pdf_payload = second.pdf.payloads[0]
    assert pdf_payload["report_id"] == report_id
    assert len(pdf_payload["sections"]) == 4
    for forbidden in ("sector", "economics", "regulation", "charts"):
        assert forbidden not in pdf_payload

    # 10. Authorized deletion removes all run-scoped categories and leaves a replayable tombstone.
    delete_key = new_idempotency_key()
    delete_headers = {
        "Authorization": f"Bearer {token}",
        "Idempotency-Key": delete_key,
    }
    deleted = await second.client.post("/api/v2/runs/delete", headers=delete_headers)
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["deleted_categories"] == list(ALL_CATEGORIES)
    assert await second.runtime.repos.runs.get_run(token) is None
    assert await second.runtime.repos.evidence.get_evidence_by_run(token) == []
    assert await second.runtime.repos.reports.get_report_by_run(token) is None
    assert await second.runtime.repos.runs.list_run_events_after(token, 0) == []
    replay_delete = await second.client.post(
        "/api/v2/runs/delete", headers=delete_headers
    )
    assert replay_delete.status_code == 200
    assert replay_delete.json() == deleted.json()
    after_delete = await second.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert after_delete.status_code == 401
    assert after_delete.json()["error"]["code"] == "unauthorized_run"
    # No external network or provider credentials were used in this deterministic E2E path.
    assert second.settings.provider_api_key is None
    log_blob = json.dumps(second.logger.captured_records(), default=str)
    assert token not in log_blob
    assert second.settings.cursor_secret not in log_blob
