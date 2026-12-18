"""U7 deterministic qualification: AT-01 through AT-10, isolation, security, restart and deletion.

Traceability: AT-01-AT-10 (scope-document / requirements NFR5), AC4.6.1-AC4.6.3,
FR1-FR22, NFR1-NFR8, BR1.1-BR7.7. External LLM, public-web and PDF boundaries
use deterministic doubles; runtime orchestration, repositories, and PostgreSQL
are real. No provider keys, network access, or live endpoints are used.
"""

from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from app.adapters.provider_gateway import ProviderResponse
from app.adapters.research_tooling import RawFetchResponse, WebTransportError
from app.adapters.u5_skeleton import HttpPdfRenderer
from app.orchestrator.deletion import ALL_CATEGORIES
from app.observability.logging import ALLOWED_LOG_FIELDS
from tests.support.doubles import (
    FakeClock,
    ScriptedProvider,
    ScriptedWebTransport,
)
from tests.support.harness import (
    Harness,
    bearer_headers,
    create_run,
    create_run_token,
    json_headers,
    new_idempotency_key,
)

UNFAMILIAR_PAYLOAD: dict[str, str] = {
    "idea": (
        "A solar-powered cold storage subscription for fisherfolk cooperatives "
        "landing catch at small harbours."
    ),
    "objectives": "Validate demand, pricing, and local competitors.",
    "constraints": "Pilot budget under ten lakh rupees.",
    "place": "Kochi, Kerala, India",
}

SECOND_SECTOR_PAYLOAD: dict[str, str] = {
    "idea": "A mobile two-wheeler EV repair and battery-swap service for couriers.",
    "objectives": "Estimate fleet demand and map local workshops.",
    "constraints": "One bay and two technicians for the pilot.",
    "place": "Pune, Maharashtra, India",
}


@dataclass
class AllClassificationsProvider(ScriptedProvider):
    """Deterministic provider double that emits all four claim classifications."""

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        model_profile: str = "default",
        response_format: dict[str, Any] | None = None,
        timeout_ms: int | None = None,
        max_attempts: int | None = None,
    ) -> ProviderResponse:
        ctx = self._context(messages)
        if (
            str(ctx.get("task", "")) == "synthesize"
            and self.synthesis_mode == "all_classifications"
        ):
            response = await super().complete(
                messages,
                model_profile=model_profile,
                response_format=response_format,
                timeout_ms=timeout_ms,
                max_attempts=max_attempts,
            )
            payload = json.loads(response.text)
            title = str(ctx.get("task_title", "Research"))
            payload["claims"].extend(
                [
                    {
                        "text": f"{title}: estimated demand growth is moderate.",
                        "classification": "estimate",
                        "supporting_source_indexes": [],
                        "contradicting_source_indexes": [],
                        "basis": "Only indicative public signals were collected.",
                    },
                    {
                        "text": (
                            f"{title}: assumes local licensing remains unchanged "
                            "during the pilot."
                        ),
                        "classification": "assumption",
                        "supporting_source_indexes": [],
                        "contradicting_source_indexes": [],
                        "basis": "Licensing conditions were not independently verified.",
                    },
                    {
                        "text": f"{title}: unknown share of repeat customers.",
                        "classification": "unknown",
                        "supporting_source_indexes": [],
                        "contradicting_source_indexes": [],
                        "basis": "No public source reported repeat-customer data.",
                    },
                ]
            )
            return ProviderResponse(
                text=json.dumps(payload), attempts=response.attempts
            )
        return await super().complete(
            messages,
            model_profile=model_profile,
            response_format=response_format,
            timeout_ms=timeout_ms,
            max_attempts=max_attempts,
        )


async def _approve_and_finish(
    harness: Harness, token: str, *, export_pdf: bool = False
) -> dict[str, Any]:
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200, approve.text
    await harness.runtime.advance(token)
    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.status_code == 200, state.text
    body = dict(state.json())
    if export_pdf:
        report = await harness.client.get(
            "/api/v2/runs/report", headers=bearer_headers(token)
        )
        assert report.status_code == 200
        export = await harness.client.post(
            "/api/v2/runs/pdf-export",
            headers=json_headers(token, new_idempotency_key()),
            content=json.dumps({"report_id": report.json()["report_id"]}),
        )
        assert export.status_code == 200, export.text
    return body


def _delete_headers(token: str, key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Idempotency-Key": key}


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


async def test_at01_complete_end_to_end_workflow_with_unfamiliar_idea_and_cleanup(
    harness: Harness,
) -> None:
    """AT-01: unfamiliar idea completes the persisted workflow, report, PDF, SSE and deletion."""
    created = await create_run(
        harness.client, payload=UNFAMILIAR_PAYLOAD, key=new_idempotency_key()
    )
    assert created.status_code == 201, created.text
    token = created.json()["run_id"]
    assert created.headers["cache-control"] == "no-store"
    assert harness.settings.provider_api_key is None

    body = await _approve_and_finish(harness, token, export_pdf=True)
    assert body["lifecycle_state"] == "completed", body
    assert body["history_status"] == "Completed"
    assert body["outcome"] == "COMPLETED"
    assert body["active"] is False
    assert body["report_available"] is True
    assert body["pdf_export_eligible"] is True
    assert body["completion_duration_ms"] >= 0
    assert body["auditor"]["state"] == "resolved"
    assert body["auditor"]["max_cycles"] == 2

    evidence = await harness.runtime.repos.evidence.get_evidence_by_run(token)
    assert len(evidence) == 12
    assert len({record.source_url for record in evidence}) == 12
    assert await harness.runtime.repos.evidence.count_distinct_sources(token) == 12
    assert all(record.run_id == token for record in evidence)

    report = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report.status_code == 200
    report_view = report.json()
    assert report_view["outcome"] == "COMPLETED"
    assert [s["section_type"] for s in report_view["sections"]] == [
        "verified_findings",
        "estimates",
        "assumptions",
        "unknowns_limitations",
    ]
    assert all(section["content"] for section in report_view["sections"])

    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    assert [event.sequence for event in events] == list(range(1, len(events) + 1))
    event_types = [event.event_type for event in events]
    assert event_types[0] == "run_created"
    assert "plan_ready" in event_types and "plan_approved" in event_types
    assert event_types[-1] == "run_completed"
    assert event_types.count("run_completed") == 1

    sse = await harness.client.get("/api/v2/runs/events", headers=bearer_headers(token))
    assert sse.status_code == 200
    frames = _parse_sse(sse.text)
    assert len(frames) == len(events)
    assert frames[-1]["event"] == "run_completed"
    assert len(harness.pdf.payloads) == 1
    payload = harness.pdf.payloads[0]
    assert len(payload["sections"]) == 4
    for forbidden in ("sector", "economics", "regulation", "charts"):
        assert forbidden not in payload

    deleted = await harness.client.post(
        "/api/v2/runs/delete",
        headers=_delete_headers(token, new_idempotency_key()),
    )
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["deleted_categories"] == list(ALL_CATEGORIES)
    assert await harness.runtime.repos.runs.get_run(token) is None
    assert await harness.runtime.repos.evidence.get_evidence_by_run(token) == []
    assert await harness.runtime.repos.reports.get_report_by_run(token) is None
    revoked = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert revoked.status_code == 401
    assert revoked.json()["error"]["code"] == "unauthorized_run"


async def test_at02_director_plan_is_relevant_and_not_hardcoded_across_sectors(
    harness: Harness,
) -> None:
    """AT-02: two unrelated ideas produce context-specific plans with both mandatory capabilities."""
    seen_plans: list[dict[str, Any]] = []
    for payload in (UNFAMILIAR_PAYLOAD, SECOND_SECTOR_PAYLOAD):
        token = await create_run_token(harness.client, payload=payload)
        await harness.runtime.advance(token)
        state = await harness.client.get(
            "/api/v2/runs/state", headers=bearer_headers(token)
        )
        assert state.status_code == 200
        body = state.json()
        assert body["lifecycle_state"] == "awaiting_approval"
        plan = body["plan"]
        tasks = plan["tasks"]
        assert 1 <= len(tasks) <= 12
        capabilities = [task["capability"] for task in tasks]
        assert "market_intelligence" in capabilities
        assert "competitor_intelligence" in capabilities
        assert set(capabilities) <= {
            "market_intelligence",
            "competitor_intelligence",
        }
        assert [task["sequence"] for task in tasks] == list(range(1, len(tasks) + 1))
        assert any(payload["place"] in task["title"] for task in tasks)
        joined = json.dumps(tasks)
        assert payload["place"] in joined
        assert payload["idea"].split()[0] in joined
        seen_plans.append(plan)
        rejected = await harness.client.post(
            "/api/v2/runs/plan/reject",
            headers=json_headers(token, new_idempotency_key()),
            content="{}",
        )
        assert rejected.status_code == 200
        assert rejected.json()["lifecycle_state"] == "rejected"
        assert harness.provider.synthesis_calls == 0
        assert harness.web.search_calls == []
        assert harness.web.fetch_calls == []

    first_titles = {t["title"] for t in seen_plans[0]["tasks"]}
    second_titles = {t["title"] for t in seen_plans[1]["tasks"]}
    assert first_titles != second_titles
    assert seen_plans[0]["tasks"] != seen_plans[1]["tasks"]


async def test_at03_execution_cannot_begin_before_human_approval_or_after_rejection(
    harness: Harness,
) -> None:
    """AT-03: awaiting and rejected runs perform no research, tools, evidence, report, or PDF."""
    token = await create_run_token(harness.client, payload=UNFAMILIAR_PAYLOAD)
    await harness.runtime.advance(token)
    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.status_code == 200
    assert state.json()["lifecycle_state"] == "awaiting_approval"
    assert state.json()["plan"]["status"] == "awaiting_approval"
    assert harness.provider.synthesis_calls == 0
    assert harness.web.search_calls == []
    assert harness.web.fetch_calls == []
    assert await harness.runtime.repos.evidence.get_evidence_by_run(token) == []
    assert await harness.runtime.repos.tools.list_invocations_by_run(token) == []
    assert (
        await harness.runtime.repos.market_executions.list_executions_by_run(token)
        == []
    )
    assert await harness.runtime.u5.get_report(token) is None

    report = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report.status_code == 409
    assert report.json()["error"]["code"] == "invalid_state"
    pdf = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"report_id": "rep_not_ready"}),
    )
    assert pdf.status_code == 409
    assert pdf.json()["error"]["code"] == "invalid_state"
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    assert "research_started" not in [e.event_type for e in events]
    assert not any(e.event_type.startswith("tool_") for e in events)

    rejected = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["lifecycle_state"] == "rejected"
    assert rejected.json()["history_status"] == "Rejected"
    await harness.runtime.advance(token)
    after = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert after.json()["lifecycle_state"] == "rejected"
    assert harness.provider.synthesis_calls == 0
    assert harness.web.fetch_calls == []
    assert await harness.runtime.repos.evidence.get_evidence_by_run(token) == []
    assert await harness.runtime.u5.get_report(token) is None


async def test_at04_approval_and_workflow_resume_after_runtime_restart(
    harness_factory: Any, fake_clock: FakeClock
) -> None:
    """AT-04: awaiting plan and persisted approval survive process restart and resume once."""
    first: Harness = await harness_factory(clock=fake_clock)
    token = await create_run_token(first.client, payload=UNFAMILIAR_PAYLOAD)
    await first.runtime.advance(token)
    before = await first.client.get("/api/v2/runs/state", headers=bearer_headers(token))
    assert before.status_code == 200
    assert before.json()["lifecycle_state"] == "awaiting_approval"
    plan_before = await first.runtime.u2.read_plan(token)
    assert plan_before is not None
    checkpoints_before = await first.runtime.repos.runs.list_checkpoints(token)
    thread_id = checkpoints_before[0].thread_id
    event_count_before = await first.runtime.repos.runs.get_event_count(token)
    assert first.provider.plan_calls == 1
    await first.aclose()

    recovered_clock = FakeClock(
        wall=fake_clock.wall + timedelta(seconds=30), mono_ns=17
    )
    second: Harness = await harness_factory(
        provider=first.provider,
        web=first.web,
        pdf=first.pdf,
        clock=recovered_clock,
    )
    recovery = await second.runtime.recover_startup()
    assert recovery["resumed_runs"] == [token]
    assert second.provider.plan_calls == 1
    restored = await second.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert restored.status_code == 200
    assert restored.json()["lifecycle_state"] == "awaiting_approval"
    plan_after = await second.runtime.u2.read_plan(token)
    assert plan_after is not None
    assert plan_after[0].plan_id == plan_before[0].plan_id
    assert [task.plan_task_id for task in plan_after[1]] == [
        task.plan_task_id for task in plan_before[1]
    ]
    assert await second.runtime.repos.runs.get_event_count(token) == event_count_before

    approved = await second.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"plan_version": 1}),
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["approval"]["decision"] == "approved"
    await second.runtime.advance(token)
    final = await second.client.get("/api/v2/runs/state", headers=bearer_headers(token))
    body = final.json()
    assert body["lifecycle_state"] == "completed", body
    assert body["outcome"] == "COMPLETED"
    assert body["completion_duration_ms"] >= 30_000
    decision = await second.runtime.repos.runs.get_approval_decision(token)
    assert decision is not None and decision.decision == "approved"
    checkpoints = await second.runtime.repos.runs.list_checkpoints(token)
    assert all(checkpoint.thread_id == thread_id for checkpoint in checkpoints)
    assert [c.checkpoint_sequence for c in checkpoints] == list(
        range(1, len(checkpoints) + 1)
    )
    events = await second.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    event_types = [event.event_type for event in events]
    assert event_types.count("plan_ready") == 1
    assert event_types.count("plan_approved") == 1
    assert event_types.count("run_completed") == 1
    assert second.provider.plan_calls == 1


async def test_at05_concurrent_run_creation_and_repository_port_isolation(
    harness: Harness,
) -> None:
    """AT-05: one-active-run admission and run-scoped ports isolate two runs from each other."""
    outcomes = await asyncio.gather(
        create_run(harness.client, payload=UNFAMILIAR_PAYLOAD),
        create_run(harness.client, payload=SECOND_SECTOR_PAYLOAD),
    )
    statuses = sorted(response.status_code for response in outcomes)
    assert statuses == [201, 409]
    winner = next(response for response in outcomes if response.status_code == 201)
    loser = next(response for response in outcomes if response.status_code == 409)
    assert loser.json()["error"]["code"] == "conflict"
    assert loser.json()["error"]["recovery_action"] == "resume"
    runs = await harness.runtime.repos.runs.list_runs()
    assert len(runs) == 1
    token_a = winner.json()["run_id"]
    state_a = await _approve_and_finish(harness, token_a)
    assert state_a["lifecycle_state"] == "completed"

    token_b = await create_run_token(harness.client, payload=SECOND_SECTOR_PAYLOAD)
    assert token_b != token_a
    state_b = await _approve_and_finish(harness, token_b)
    assert state_b["lifecycle_state"] == "completed"

    state_a = (
        await harness.client.get("/api/v2/runs/state", headers=bearer_headers(token_a))
    ).json()
    state_b = (
        await harness.client.get("/api/v2/runs/state", headers=bearer_headers(token_b))
    ).json()
    assert state_a["inputs"]["idea"] == UNFAMILIAR_PAYLOAD["idea"]
    assert state_b["inputs"]["idea"] == SECOND_SECTOR_PAYLOAD["idea"]
    report_a = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token_a)
    )
    report_b = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token_b)
    )
    assert report_a.json()["report_id"] != report_b.json()["report_id"]

    evidence_a = await harness.runtime.repos.evidence.get_evidence_by_run(token_a)
    evidence_b = await harness.runtime.repos.evidence.get_evidence_by_run(token_b)
    assert evidence_a and evidence_b
    assert all(record.run_id == token_a for record in evidence_a)
    assert all(record.run_id == token_b for record in evidence_b)
    assert {record.evidence_id for record in evidence_a}.isdisjoint(
        {record.evidence_id for record in evidence_b}
    )
    events_a = await harness.runtime.repos.runs.list_run_events_after(
        token_a, 0, limit=500
    )
    events_b = await harness.runtime.repos.runs.list_run_events_after(
        token_b, 0, limit=500
    )
    assert events_a and events_b
    assert all(event.run_id == token_a for event in events_a)
    assert all(event.run_id == token_b for event in events_b)
    assert {event.event_id for event in events_a}.isdisjoint(
        {event.event_id for event in events_b}
    )
    plan_a = await harness.runtime.repos.plans.get_plan_by_run(token_a)
    plan_b = await harness.runtime.repos.plans.get_plan_by_run(token_b)
    assert plan_a is not None and plan_b is not None
    assert plan_a.plan_id != plan_b.plan_id

    # A run capability can never read another run's report via export ownership checks.
    foreign_export = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token_a, new_idempotency_key()),
        content=json.dumps({"report_id": report_b.json()["report_id"]}),
    )
    assert foreign_export.status_code == 404
    assert foreign_export.json()["error"]["code"] == "not_found"

    # Repository-port isolation: evidence from run B cannot be linked to a run A claim.
    await harness.runtime.u3.registry.propose_claim(
        run_id=token_a,
        claim_id="clm_u7_cross_run_isolation",
        text="Cross-run evidence must never verify this claim.",
        classification="verified",
        supporting_evidence_ids=[evidence_b[0].evidence_id],
    )
    claims_a = await harness.runtime.u3.get_claims_with_evidence(token_a)
    claim = next(
        item
        for item in claims_a["claims"]
        if item.claim_id == "clm_u7_cross_run_isolation"
    )
    assert claim.verification_status == "unsupported"
    links = [
        link
        for link in claims_a["links"]
        if link.claim_id == "clm_u7_cross_run_isolation"
    ]
    assert links == []

    # Deleting run A leaves run B intact and accessible.
    deleted = await harness.client.post(
        "/api/v2/runs/delete",
        headers=_delete_headers(token_a, new_idempotency_key()),
    )
    assert deleted.status_code == 200
    assert (
        await harness.client.get("/api/v2/runs/state", headers=bearer_headers(token_a))
    ).status_code == 401
    still_b = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token_b)
    )
    assert still_b.status_code == 200
    assert still_b.json()["lifecycle_state"] == "completed"


async def test_at06_evidence_records_retain_source_url_retrieval_date_and_excerpt(
    harness: Harness, fake_clock: FakeClock
) -> None:
    """AT-06: every evidence record exposes URL, retrieval timestamp, and supporting excerpt."""
    token = await create_run_token(harness.client, payload=UNFAMILIAR_PAYLOAD)
    state = await _approve_and_finish(harness, token)
    assert state["lifecycle_state"] == "completed"
    evidence = await harness.runtime.repos.evidence.get_evidence_by_run(token)
    assert len(evidence) >= 10
    for record in evidence:
        assert record.run_id == token
        assert record.source_url.startswith("https://")
        assert record.source_title
        assert record.retrieved_at == fake_clock.now_utc()
        assert isinstance(record.retrieved_at, datetime)
        assert record.excerpt and len(record.excerpt) > 10
        assert record.raw_excerpt and record.excerpt in record.raw_excerpt
    response = await harness.client.get(
        "/api/v2/runs/evidence", headers=bearer_headers(token)
    )
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == len(evidence)
    evidence_ids = {record.evidence_id for record in evidence}
    for item in items:
        assert item["evidence_id"] in evidence_ids
        assert item["source_url"].startswith("https://")
        assert item["source_title"]
        assert datetime.fromisoformat(item["retrieved_at"]) == fake_clock.now_utc()
        assert item["excerpt"]


async def test_at07_auditor_requests_bounded_rework_and_stops_after_two_cycles(
    harness_factory: Any,
) -> None:
    """AT-07: unsupported claims trigger at most two bounded rework cycles, never a third."""
    provider = ScriptedProvider(
        synthesis_mode="critical_unsupported", rework_mode="keep"
    )
    harness: Harness = await harness_factory(provider=provider)
    token = await create_run_token(harness.client, payload=UNFAMILIAR_PAYLOAD)
    state = await _approve_and_finish(harness, token)
    assert state["lifecycle_state"] == "stopped_with_limitations"
    assert state["outcome"] == "STOPPED_WITH_LIMITATIONS"
    assert state["history_status"] == "Stopped with limitations"
    assert state["report_available"] is False
    assert state["pdf_export_eligible"] is False
    assert state["auditor"]["cycle"] == 2
    assert state["auditor"]["max_cycles"] == 2
    assert state["auditor"]["state"] == "stopped"

    cycles = await harness.runtime.u4.list_rework_cycles(token)
    assert [cycle.cycle_number for cycle in cycles] == [1, 2]
    assert all(cycle.completed_at is not None for cycle in cycles)
    assert len(cycles) <= 2
    assert provider.rework_calls == 4  # two claims x two cycles; no third cycle
    findings = await harness.runtime.u4.list_findings(token)
    assert {finding.cycle for finding in findings} == {0, 1, 2}
    assert all(
        finding.status == "unresolved" for finding in findings if finding.cycle == 2
    )
    claims = await harness.runtime.u3.list_claims(token)
    assert claims and all(claim.verification_status != "verified" for claim in claims)
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    event_types = [event.event_type for event in events]
    assert event_types.count("auditor_rework") == 2
    assert event_types.count("run_stopped") == 1
    assert "report_completed" not in event_types
    assert await harness.runtime.u5.get_report(token) is None
    report = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report.status_code == 409
    pdf = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"report_id": "rep_any"}),
    )
    assert pdf.status_code == 409
    assert len(harness.pdf.payloads) == 0
    evidence = await harness.client.get(
        "/api/v2/runs/evidence", headers=bearer_headers(token)
    )
    assert evidence.status_code == 200
    assert len(evidence.json()["items"]) == 12


async def test_at08_final_report_distinguishes_verified_estimates_assumptions_and_unknowns(
    harness_factory: Any,
) -> None:
    """AT-08: the four fixed report sections separate verified, estimate, assumption and unknown claims."""
    provider = AllClassificationsProvider(synthesis_mode="all_classifications")
    harness: Harness = await harness_factory(provider=provider)
    token = await create_run_token(harness.client, payload=UNFAMILIAR_PAYLOAD)
    state = await _approve_and_finish(harness, token)
    assert state["lifecycle_state"] == "completed_with_limitations", (
        state.get("lifecycle_state"),
        state.get("failure_code"),
        state.get("failure_stage"),
        state.get("failure_reason"),
    )
    assert state["outcome"] == "COMPLETED_WITH_LIMITATIONS"
    assert state["report_available"] is True
    report = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report.status_code == 200
    report_view = report.json()
    sections = {section["section_type"]: section for section in report_view["sections"]}
    assert list(sections) == [
        "verified_findings",
        "estimates",
        "assumptions",
        "unknowns_limitations",
    ]
    verified = sections["verified_findings"]["content"]
    estimates = sections["estimates"]["content"]
    assumptions = sections["assumptions"]["content"]
    unknowns = sections["unknowns_limitations"]["content"]
    assert "verified observation" in verified
    assert "estimated demand growth" in estimates
    assert "estimated demand growth" not in verified
    assert "assumes local licensing" in assumptions
    assert "assumes local licensing" not in verified
    assert "unknown share of repeat customers" in unknowns
    assert "unknown share of repeat customers" not in verified
    assert "Basis:" in estimates and "Basis:" in assumptions and "Basis:" in unknowns
    assert sections["verified_findings"]["citation_evidence_ids"]
    assert report_view["outcome"] == "COMPLETED_WITH_LIMITATIONS"
    assert report_view["limitations_notice"]


async def test_at09_workflow_is_deterministic_without_keys_or_network(
    harness_factory: Any, fake_clock: FakeClock, monkeypatch: Any
) -> None:
    """AT-09: workflow runs keyless and network-free with deterministic doubles and repeats identically."""
    from app.adapters.provider_gateway import HttpProviderTransport

    async def _forbidden(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError(
            "live network boundary must not be called in deterministic tests"
        )

    monkeypatch.setattr(HttpProviderTransport, "complete", _forbidden)
    monkeypatch.setattr(HttpPdfRenderer, "render", _forbidden)

    harness: Harness = await harness_factory(clock=fake_clock)
    assert harness.settings.provider_api_key is None

    async def _run_once() -> tuple[str, list[tuple[str, str]], int]:
        token = await create_run_token(harness.client, payload=UNFAMILIAR_PAYLOAD)
        state = await _approve_and_finish(harness, token, export_pdf=True)
        assert state["lifecycle_state"] == "completed"
        report = await harness.client.get(
            "/api/v2/runs/report", headers=bearer_headers(token)
        )
        assert report.status_code == 200
        sections = [
            (section["section_type"], section["content"])
            for section in report.json()["sections"]
        ]
        evidence = await harness.runtime.repos.evidence.get_evidence_by_run(token)
        key = new_idempotency_key()
        deleted = await harness.client.post(
            "/api/v2/runs/delete", headers=_delete_headers(token, key)
        )
        assert deleted.status_code == 200
        return token, sections, len(evidence)

    token_a, sections_a, count_a = await _run_once()
    token_b, sections_b, count_b = await _run_once()
    assert token_a != token_b
    assert count_a == count_b == 12
    assert harness.provider.synthesis_calls == 4
    assert len(harness.web.search_calls) == 4
    assert len(harness.web.fetch_calls) == 24
    assert len(harness.pdf.payloads) == 2
    assert harness.pdf.timeout_values == [120.0, 120.0]

    def _normalize(content: str) -> str:
        without_ids = re.sub(r"ev_[0-9a-f]{24}", "<ev>", content)
        return "\n".join(sorted(without_ids.splitlines()))

    assert [
        (section_type, _normalize(content)) for section_type, content in sections_a
    ] == [(section_type, _normalize(content)) for section_type, content in sections_b]
    assert harness.settings.cursor_secret not in json.dumps(sections_a, default=str)


async def test_at10_unavailable_or_blocked_sources_are_reported_as_limitations_not_fabricated(
    harness_factory: Any,
) -> None:
    """AT-10: blocked source is disclosed as limitation with other evidence preserved."""
    web = ScriptedWebTransport()
    blocked_url = "https://market-1.example.org/article-1"
    web.pages[blocked_url] = RawFetchResponse(
        status_code=302,
        headers={"Location": "http://10.0.0.9/internal"},
        content_type="text/plain",
    )
    harness: Harness = await harness_factory(web=web)
    token = await create_run_token(harness.client, payload=UNFAMILIAR_PAYLOAD)
    state = await _approve_and_finish(harness, token)
    assert state["lifecycle_state"] == "completed_with_limitations", state
    assert state["outcome"] == "COMPLETED_WITH_LIMITATIONS"
    assert state["history_status"] == "Completed with limitations"
    assert state["report_available"] is True
    assert state["limitations_notice"]
    market_execs = await harness.runtime.repos.market_executions.list_executions_by_run(
        token
    )
    assert market_execs[0].status == "partial"
    assert "could not be accessed safely" in (market_execs[0].error or "")
    assert "10.0.0.9" not in (market_execs[0].error or "")
    evidence = await harness.runtime.repos.evidence.get_evidence_by_run(token)
    assert len(evidence) == 11
    assert all(record.source_url != blocked_url for record in evidence)
    assert all("10.0.0.9" not in record.source_url for record in evidence)
    report = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report.status_code == 200
    report_view = report.json()
    assert report_view["limitations_notice"]
    sections = {s["section_type"]: s for s in report_view["sections"]}
    assert "could not be accessed safely" in sections["unknowns_limitations"]["content"]
    assert "10.0.0.9" not in report.text


async def test_at10_permanent_source_outage_stops_honestly_without_fabricated_evidence(
    harness: Harness,
) -> None:
    """AT-10: permanent competitor source outage yields explicit stop, no fake evidence or report."""
    harness.web.search_failures["competitor"] = [
        WebTransportError("timeout"),
        WebTransportError("timeout"),
        WebTransportError("timeout"),
    ]
    token = await create_run_token(harness.client, payload=UNFAMILIAR_PAYLOAD)
    state = await _approve_and_finish(harness, token)
    assert state["lifecycle_state"] == "stopped_with_limitations"
    assert state["outcome"] == "STOPPED_WITH_LIMITATIONS"
    assert state["history_status"] == "Stopped with limitations"
    assert state["report_available"] is False
    assert state["pdf_export_eligible"] is False
    assert state["failure_reason"]
    assert state["limitations_notice"]
    market_execs = await harness.runtime.repos.market_executions.list_executions_by_run(
        token
    )
    competitor_execs = (
        await harness.runtime.repos.competitor_executions.list_executions_by_run(token)
    )
    assert market_execs[0].status == "completed"
    assert competitor_execs[0].status == "error"
    assert competitor_execs[0].evidence_record_ids == []
    assert competitor_execs[0].error
    evidence = await harness.client.get(
        "/api/v2/runs/evidence", headers=bearer_headers(token)
    )
    assert evidence.status_code == 200
    items = evidence.json()["items"]
    assert len(items) == 6
    assert all("competitor" not in item["source_url"] for item in items)
    assert all(item["source_url"].startswith("https://") for item in items)
    report = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report.status_code == 409
    assert report.json()["error"]["code"] == "invalid_state"
    assert await harness.runtime.u5.get_report(token) is None
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    assert events[-1].event_type == "run_stopped"
    assert "report_completed" not in [event.event_type for event in events]


async def test_unauthorized_capabilities_and_negative_validation_are_uniform_and_safe(
    harness: Harness,
) -> None:
    """Security negative: missing/malformed/unknown/foreign capabilities return uniform 401 and invalid input creates no run."""
    token = await create_run_token(harness.client, payload=UNFAMILIAR_PAYLOAD)
    await harness.runtime.advance(token)

    negative_headers: list[dict[str, str]] = [
        {},
        {"Authorization": "Bearer not-a-valid-capability"},
        {"Authorization": "Basic abc"},
        {"Authorization": "Bearer " + "A" * 43},
    ]
    for headers in negative_headers:
        state = await harness.client.get("/api/v2/runs/state", headers=headers)
        assert state.status_code == 401
        assert state.json()["error"]["code"] == "unauthorized_run"
        assert "run_id" not in state.json()
    state_token = await _approve_and_finish(harness, token)
    assert state_token["lifecycle_state"] == "completed"

    other = await create_run_token(harness.client, payload=SECOND_SECTOR_PAYLOAD)
    await harness.runtime.advance(other)
    # A valid capability for one run cannot act on another run's state or plan.
    state_other = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(other)
    )
    assert state_other.status_code == 200
    assert state_other.json()["inputs"]["place"] == SECOND_SECTOR_PAYLOAD["place"]
    assert token not in state_other.text
    rejected_other = await harness.client.post(
        "/api/v2/runs/plan/reject",
        headers=json_headers(other, new_idempotency_key()),
        content="{}",
    )
    assert rejected_other.status_code == 200

    # Validation: empty idea, missing place, unknown field, malformed JSON, invalid idempotency key.
    for payload, expected_status, expected_code in (
        ({"idea": "  ", "place": "Kochi"}, 422, "validation_error"),
        ({"idea": "Valid idea"}, 422, "validation_error"),
        (
            {"idea": "Valid idea", "place": "Kochi", "unexpected": "x"},
            422,
            "validation_error",
        ),
    ):
        before = len(await harness.runtime.repos.runs.list_runs())
        response = await create_run(harness.client, payload=payload)
        assert response.status_code == expected_status, response.text
        assert response.json()["error"]["code"] == expected_code
        assert len(await harness.runtime.repos.runs.list_runs()) == before
    missing_place = await create_run(
        harness.client, payload={"idea": "Valid idea", "place": "  "}
    )
    assert missing_place.status_code == 422
    fields = missing_place.json()["error"]["fields"]
    assert any(
        field["field"] == "place" and field["code"] == "place_required"
        for field in fields
    )
    malformed = await harness.client.post(
        "/api/v2/runs",
        headers={
            "Content-Type": "application/json",
            "Idempotency-Key": new_idempotency_key(),
        },
        content="{not json",
    )
    assert malformed.status_code == 400
    assert malformed.json()["error"]["code"] == "validation_error"
    bad_key = await harness.client.post(
        "/api/v2/runs",
        headers={"Content-Type": "application/json", "Idempotency-Key": "not-a-uuid"},
        content=json.dumps(UNFAMILIAR_PAYLOAD),
    )
    assert bad_key.status_code == 400
    assert bad_key.json()["error"]["code"] == "validation_error"

    # Error envelopes never echo raw input, capability, or internals.
    log_blob = json.dumps(harness.logger.captured_records(), default=str)
    assert token not in log_blob
    assert other not in log_blob
    assert harness.settings.cursor_secret not in log_blob
    assert "Traceback" not in log_blob
    for record in harness.logger.captured_records():
        assert set(record).issubset(ALLOWED_LOG_FIELDS)
    for response in (missing_place, malformed, bad_key):
        assert UNFAMILIAR_PAYLOAD["idea"] not in response.text
        assert token not in response.text
        assert "Traceback" not in response.text


async def test_deletion_removes_all_run_data_and_revokes_capability_across_restart(
    harness_factory: Any, fake_clock: FakeClock
) -> None:
    """Restart/deletion: completed run deletion survives restart, removes all categories, and replays tombstone."""
    first: Harness = await harness_factory(clock=fake_clock)
    token = await create_run_token(first.client, payload=UNFAMILIAR_PAYLOAD)
    state = await _approve_and_finish(first, token, export_pdf=True)
    assert state["lifecycle_state"] == "completed"
    assert await first.runtime.repos.reports.list_pdf_exports_by_run(token)
    await first.aclose()

    second: Harness = await harness_factory(
        provider=first.provider,
        web=first.web,
        pdf=first.pdf,
        clock=fake_clock,
    )
    await second.runtime.recover_startup()
    delete_key = new_idempotency_key()
    deleted = await second.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, delete_key)
    )
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["deleted_categories"] == list(ALL_CATEGORIES)
    assert await second.runtime.repos.runs.get_run(token) is None
    assert await second.runtime.repos.runs.get_approval_decision(token) is None
    assert await second.runtime.repos.runs.list_checkpoints(token) == []
    assert await second.runtime.repos.runs.list_run_events_after(token, 0) == []
    assert await second.runtime.repos.plans.get_plan_by_run(token) is None
    assert await second.runtime.repos.evidence.get_evidence_by_run(token) == []
    assert await second.runtime.repos.audit.list_findings_by_run(token) == []
    assert await second.runtime.repos.audit.list_rework_cycles(token) == []
    assert await second.runtime.repos.reports.get_report_by_run(token) is None
    assert await second.runtime.repos.reports.list_pdf_exports_by_run(token) == []
    revoked = await second.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert revoked.status_code == 401
    await second.aclose()

    third: Harness = await harness_factory(
        provider=first.provider,
        web=first.web,
        pdf=first.pdf,
        clock=fake_clock,
    )
    recovery = await third.runtime.recover_startup()
    assert token not in recovery["resumed_runs"]
    still_revoked = await third.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert still_revoked.status_code == 401
    replay = await third.client.post(
        "/api/v2/runs/delete", headers=_delete_headers(token, delete_key)
    )
    assert replay.status_code == 200
    assert replay.json() == deleted.json()
    other_key = await third.client.post(
        "/api/v2/runs/delete",
        headers=_delete_headers(token, new_idempotency_key()),
    )
    assert other_key.status_code == 401
