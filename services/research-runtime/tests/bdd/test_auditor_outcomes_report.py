"""BDD scenarios for WF-4 bounded audit, outcomes, four-section report, and PDF eligibility (US3.3, US3.4, US3.6, US4.6).

Traceability: AC2.3.3-AC2.3.5, AC3.3.1-AC3.3.4, AC3.4.1-AC3.4.6, AC3.6.2, AC4.1.1;
FR9-FR11, FR15, FR18; NFR5.4; BR2.3-BR2.5, BR4.5, BR4.6, BR7.1-BR7.3, BR7.6.
"""

from __future__ import annotations

import json

from app.observability.errors import safe_message_for
from tests.support.doubles import DeterministicPdfRenderer, ScriptedProvider
from tests.support.harness import (
    Harness,
    bearer_headers,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


async def _finish(harness: Harness, token: str) -> dict:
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
    return dict(state.json())


async def test_given_critical_unsupported_claim_when_audited_then_max_two_rework_cycles_and_stopped_without_report(
    harness_factory,
) -> None:
    """Given a critical-unsupportable claim, When audited, Then at most two cycles run and outcome stops without report/PDF."""
    provider = ScriptedProvider(
        synthesis_mode="critical_unsupported", rework_mode="keep"
    )
    harness: Harness = await harness_factory(provider=provider)
    token = await create_run_token(harness.client)
    state = await _finish(harness, token)
    assert state["lifecycle_state"] == "stopped_with_limitations"
    assert state["history_status"] == "Stopped with limitations"
    assert state["outcome"] == "STOPPED_WITH_LIMITATIONS"
    assert state["failure_code"] == "source_blocked"
    assert state["failure_stage"] == "auditing"
    assert state["failure_reason"]
    assert state["retry_allowed"] is False
    assert state["report_available"] is False
    assert state["pdf_export_eligible"] is False
    assert state["limitations_notice"]
    assert state["auditor"]["state"] == "stopped"
    assert state["auditor"]["cycle"] == 2
    assert state["auditor"]["max_cycles"] == 2

    cycles = await harness.runtime.u4.list_rework_cycles(token)
    assert [c.cycle_number for c in cycles] == [1, 2]
    assert all(c.completed_at is not None for c in cycles)
    # One rework provider call per open material claim per cycle (2 claims x 2 cycles).
    assert provider.rework_calls == 4
    findings = await harness.runtime.u4.list_findings(token)
    assert {f.cycle for f in findings} == {0, 1, 2}
    assert all(f.issue_type == "unsupported" for f in findings)
    assert all(f.required_evidence for f in findings)
    latest_findings = [f for f in findings if f.cycle == 2]
    assert latest_findings and all(f.status == "unresolved" for f in latest_findings)
    claims = await harness.runtime.u3.list_claims(token)
    assert claims and all(c.verification_status != "verified" for c in claims)

    assert await harness.runtime.u5.get_report(token) is None
    report_resp = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report_resp.status_code == 409
    pdf_resp = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"report_id": "rep_any"}),
    )
    assert pdf_resp.status_code == 409
    assert pdf_resp.json()["error"]["code"] == "invalid_state"
    assert len(harness.pdf.payloads) == 0

    evidence_resp = await harness.client.get(
        "/api/v2/runs/evidence", headers=bearer_headers(token)
    )
    assert evidence_resp.status_code == 200
    assert len(evidence_resp.json()["items"]) == 12

    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    event_types = [e.event_type for e in events]
    assert event_types.count("auditor_started") == 3
    assert event_types.count("auditor_rework") == 2
    assert event_types.count("auditor_completed") == 1
    assert "report_completed" not in event_types
    assert "run_completed" not in event_types
    assert event_types[-1] == "run_stopped"
    stopped_payload = json.loads(events[-1].payload_summary)
    assert stopped_payload["outcome"] == "STOPPED_WITH_LIMITATIONS"
    assert stopped_payload["reason_code"] == "source_blocked"
    assert stopped_payload["completion_duration_ms"] >= 0


async def test_given_classifiable_unsupported_claim_when_cycles_exhausted_then_completed_with_limitations_four_sections_and_notice(
    harness_factory,
) -> None:
    """Given classifiable unsupported gaps, When two cycles exhaust, Then completed_with_limitations report has four sections and notice."""
    provider = ScriptedProvider(
        synthesis_mode="classifiable_unsupported", rework_mode="keep"
    )
    harness: Harness = await harness_factory(provider=provider)
    token = await create_run_token(harness.client)
    state = await _finish(harness, token)
    assert state["lifecycle_state"] == "completed_with_limitations"
    assert state["history_status"] == "Completed with limitations"
    assert state["outcome"] == "COMPLETED_WITH_LIMITATIONS"
    assert state["active"] is False
    assert state["report_available"] is True
    assert state["pdf_export_eligible"] is True
    assert state["limitations_notice"]
    assert state["auditor"]["cycle"] == 2
    assert state["auditor"]["state"] == "resolved"
    assert provider.rework_calls == 4  # 2 classifiable claims x 2 bounded cycles
    cycles = await harness.runtime.u4.list_rework_cycles(token)
    assert [c.cycle_number for c in cycles] == [1, 2]
    assert all(c.completed_at is not None for c in cycles)

    claims = await harness.runtime.u3.list_claims(token)
    estimate_claims = [c for c in claims if c.classification == "estimate"]
    assert estimate_claims
    assert all(c.verification_status != "verified" for c in estimate_claims)
    assert all("Basis:" in c.text for c in estimate_claims)

    report_resp = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report_resp.status_code == 200
    report_view = report_resp.json()
    assert report_view["outcome"] == "COMPLETED_WITH_LIMITATIONS"
    assert report_view["limitations_notice"]
    sections = report_view["sections"]
    assert [s["section_type"] for s in sections] == [
        "verified_findings",
        "estimates",
        "assumptions",
        "unknowns_limitations",
    ]
    assert len(sections) == 4
    evidence_ids = {
        item["evidence_id"]
        for item in (
            await harness.client.get(
                "/api/v2/runs/evidence", headers=bearer_headers(token)
            )
        ).json()["items"]
    }
    for section in sections:
        assert section["section_id"]
        assert section["content"]
        assert set(section["citation_evidence_ids"]) <= evidence_ids
        assert len(section["citation_evidence_ids"]) == len(
            set(section["citation_evidence_ids"])
        )
    verified_section = sections[0]
    estimates_section = sections[1]
    assert all(
        claim.text not in verified_section["content"] for claim in estimate_claims
    )
    assert all(claim.text in estimates_section["content"] for claim in estimate_claims)
    assert verified_section["citation_evidence_ids"]
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    event_types = [e.event_type for e in events]
    assert event_types.count("auditor_rework") == 2
    assert event_types.count("report_section_delta") == 4
    assert event_types.count("report_completed") == 1
    assert event_types[-1] == "run_completed"
    payload = json.loads(events[-1].payload_summary)
    assert payload["outcome"] == "COMPLETED_WITH_LIMITATIONS"
    assert payload["limitations_notice"]


async def test_given_bounded_rework_supports_claim_when_audited_again_then_resolved_in_one_cycle_and_completed(
    harness_factory,
) -> None:
    """Given a rework cycle that links supporting evidence, When re-audited, Then one cycle resolves and run completes."""
    provider = ScriptedProvider(synthesis_mode="needs_support", rework_mode="resolve")
    harness: Harness = await harness_factory(provider=provider)
    token = await create_run_token(harness.client)
    state = await _finish(harness, token)
    assert state["lifecycle_state"] == "completed"
    assert state["outcome"] == "COMPLETED"
    assert (
        provider.rework_calls == 2
    )  # one call per capability claim in the single cycle
    cycles = await harness.runtime.u4.list_rework_cycles(token)
    assert [c.cycle_number for c in cycles] == [1]
    assert cycles[0].outcome == "resolved"
    findings = await harness.runtime.u4.list_findings(token)
    assert findings
    assert all(f.status == "resolved" for f in findings)
    claims = await harness.runtime.u3.list_claims(token)
    assert all(c.verification_status == "verified" for c in claims)
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    event_types = [e.event_type for e in events]
    assert event_types.count("auditor_rework") == 1
    assert event_types[-1] == "run_completed"
    report = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report.status_code == 200
    assert report.json()["outcome"] == "COMPLETED"
    assert "limitations_notice" not in report.json()


async def test_given_completed_report_when_pdf_exported_then_c10_boundary_eligibility_payload_and_idempotency_enforced(
    harness: Harness,
) -> None:
    """Given completed report, When exported/exported again/exported ineligible, Then C-10 boundary and idempotency hold."""
    token = await create_run_token(harness.client)
    state = await _finish(harness, token)
    assert state["lifecycle_state"] == "completed"
    report_resp = await harness.client.get(
        "/api/v2/runs/report", headers=bearer_headers(token)
    )
    assert report_resp.status_code == 200
    report_view = report_resp.json()
    report_id = report_view["report_id"]
    assert report_view["outcome"] == "COMPLETED"
    assert [s["section_type"] for s in report_view["sections"]] == [
        "verified_findings",
        "estimates",
        "assumptions",
        "unknowns_limitations",
    ]
    assert len(report_view["sections"]) == 4
    assert "limitations_notice" not in report_view

    # Missing/blank/unknown report_id -> 404 not_found (C-01/BR7.2/WF-9).
    for missing_payload in ({}, {"report_id": ""}, {"report_id": "   "}):
        missing_field = await harness.client.post(
            "/api/v2/runs/pdf-export",
            headers=json_headers(token, new_idempotency_key()),
            content=json.dumps(missing_payload),
        )
        assert missing_field.status_code == 404
        assert missing_field.json()["error"]["code"] == "not_found"
        assert missing_field.headers["cache-control"] == "no-store"
    missing_report = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"report_id": "rep_does_not_exist"}),
    )
    assert missing_report.status_code == 404
    assert missing_report.json()["error"]["code"] == "not_found"
    assert len(harness.pdf.payloads) == 0

    key = new_idempotency_key()
    export = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, key),
        content=json.dumps({"report_id": report_id, "depth": "deep"}),
    )
    assert export.status_code == 200, export.text
    assert export.headers["content-type"].startswith("application/pdf")
    assert (
        'attachment; filename="sbdc-research-report.pdf"'
        in export.headers["content-disposition"]
    )
    assert export.headers["cache-control"] == "no-store"
    assert export.content.startswith(b"%PDF-1.4")
    assert len(harness.pdf.payloads) == 1
    payload = harness.pdf.payloads[0]
    assert payload["run_id"] == token
    assert payload["report_id"] == report_id
    assert payload["outcome"] == "COMPLETED"
    assert payload["depth"] == "deep"
    assert len(payload["sections"]) == 4
    assert {s["section_type"] for s in payload["sections"]} == {
        "verified_findings",
        "estimates",
        "assumptions",
        "unknowns_limitations",
    }
    assert isinstance(payload["citations"], list)
    for forbidden_key in ("sector", "economics", "regulation", "charts"):
        assert forbidden_key not in payload
    assert harness.settings.pdf_adapter_secret not in export.text
    assert harness.pdf.timeout_values == [120.0]

    # Same-key replay returns the stored PDF without re-rendering.
    replay = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, key),
        content=json.dumps({"report_id": report_id, "depth": "deep"}),
    )
    assert replay.status_code == 200
    assert replay.content == export.content
    assert len(harness.pdf.payloads) == 1

    conflict = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, key),
        content=json.dumps({"report_id": report_id, "depth": "short"}),
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "conflict"

    second = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, new_idempotency_key()),
        content=json.dumps({"report_id": report_id, "depth": "short"}),
    )
    assert second.status_code == 200
    assert len(harness.pdf.payloads) == 2
    assert harness.pdf.payloads[1]["depth"] == "short"
    exports = await harness.runtime.u5.list_pdf_exports(token)
    assert len(exports) == 2
    assert all(e.status == "succeeded" for e in exports)

    # Nonterminal/awaiting run rejects PDF export with 409 invalid_state.
    token2 = await create_run_token(
        harness.client,
        payload={"idea": "A second idea for approval gate.", "place": "York"},
    )
    await harness.runtime.advance(token2)
    early = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token2, new_idempotency_key()),
        content=json.dumps({"report_id": report_id}),
    )
    assert early.status_code == 409
    assert early.json()["error"]["code"] == "invalid_state"

    log_blob = json.dumps(harness.logger.captured_records(), default=str)
    assert harness.settings.pdf_adapter_secret not in log_blob
    assert token not in log_blob


async def test_given_pdf_renderer_failure_when_exported_then_503_not_cached_never_false_success_and_retry_can_succeed(
    harness_factory,
) -> None:
    """Given renderer unavailable, When exported, Then 503 pdf_unavailable, no cached failure, failed record, retry succeeds."""
    pdf = DeterministicPdfRenderer(fail=True)
    harness: Harness = await harness_factory(pdf=pdf)
    token = await create_run_token(harness.client)
    state = await _finish(harness, token)
    assert state["lifecycle_state"] == "completed"
    report_id = (
        await harness.client.get("/api/v2/runs/report", headers=bearer_headers(token))
    ).json()["report_id"]
    key = new_idempotency_key()
    failed = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, key),
        content=json.dumps({"report_id": report_id}),
    )
    assert failed.status_code == 503
    error = failed.json()["error"]
    assert error["code"] == "pdf_unavailable"
    assert error["retryable"] is True
    assert error["message"] == safe_message_for("pdf_unavailable")
    assert "application/pdf" not in failed.headers.get("content-type", "")
    assert harness.settings.pdf_adapter_secret not in failed.text
    exports = await harness.runtime.u5.list_pdf_exports(token)
    assert len(exports) == 1 and exports[0].status == "failed"

    # Temporary failure with the same key is not cached; once renderer recovers the retry succeeds.
    pdf.fail = False
    retry = await harness.client.post(
        "/api/v2/runs/pdf-export",
        headers=json_headers(token, key),
        content=json.dumps({"report_id": report_id}),
    )
    assert retry.status_code == 200
    assert retry.content.startswith(b"%PDF-1.4")
    exports = await harness.runtime.u5.list_pdf_exports(token)
    assert [e.status for e in exports][-1] == "succeeded"
    log_blob = json.dumps(harness.logger.captured_records(), default=str)
    assert harness.settings.pdf_adapter_secret not in log_blob


async def test_given_auditor_technical_failure_when_driven_then_failed_not_stopped_with_evidence_preserved(
    harness: Harness,
) -> None:
    """Given an Auditor technical failure, When driven, Then outcome failed/internal_error/auditing, not stopped."""
    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200

    async def _boom(*_args, **_kwargs):
        raise RuntimeError("simulated auditor technical failure SENTINEL-AUDITOR")

    harness.runtime.u4.audit = _boom  # type: ignore[method-assign]
    await harness.runtime.advance(token)
    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    body = state.json()
    assert body["lifecycle_state"] == "failed"
    assert body["history_status"] == "Failed"
    assert body["outcome"] == "FAILED"
    assert body["failure_code"] == "internal_error"
    assert body["failure_stage"] == "auditing"
    assert (
        body["failure_reason"] == safe_message_for("internal_error")
        or body["failure_reason"]
    )
    assert body["retry_allowed"] is False
    assert body["report_available"] is False
    assert body["pdf_export_eligible"] is False
    assert await harness.runtime.u5.get_report(token) is None
    evidence_resp = await harness.client.get(
        "/api/v2/runs/evidence", headers=bearer_headers(token)
    )
    assert evidence_resp.status_code == 200
    assert len(evidence_resp.json()["items"]) == 12
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=500)
    assert events[-1].event_type == "run_failed"
    assert "SENTINEL-AUDITOR" not in json.dumps(
        harness.logger.captured_records(), default=str
    )
    assert "SENTINEL-AUDITOR" not in state.text


async def test_given_conflicting_verified_claim_or_no_claims_when_driven_then_no_fabricated_report(
    harness_factory,
) -> None:
    """Given conflicting evidence or zero claims, When driven, Then no fabricated/template report is produced."""
    conflict_provider = ScriptedProvider(synthesis_mode="conflict", rework_mode="keep")
    harness: Harness = await harness_factory(provider=conflict_provider)
    token = await create_run_token(harness.client)
    state = await _finish(harness, token)
    assert state["lifecycle_state"] == "stopped_with_limitations"
    assert state["outcome"] == "STOPPED_WITH_LIMITATIONS"
    assert state["failure_stage"] == "auditing"
    assert await harness.runtime.u5.get_report(token) is None
    evidence = await harness.runtime.repos.evidence.get_evidence_by_run(token)
    assert any(record.conflict_status == "conflicting" for record in evidence)
    findings = await harness.runtime.u4.list_findings(token)
    assert any(f.issue_type == "conflicting" for f in findings)

    empty_provider = ScriptedProvider(synthesis_mode="empty")
    harness2: Harness = await harness_factory(provider=empty_provider)
    token2 = await create_run_token(harness2.client)
    state2 = await _finish(harness2, token2)
    assert state2["lifecycle_state"] == "stopped_with_limitations"
    assert state2["outcome"] == "STOPPED_WITH_LIMITATIONS"
    assert state2["failure_stage"] == "reporting"
    assert state2["report_available"] is False
    assert await harness2.runtime.u5.get_report(token2) is None
    events2 = await harness2.runtime.repos.runs.list_run_events_after(
        token2, 0, limit=500
    )
    assert events2[-1].event_type == "run_stopped"
    assert "report_completed" not in [e.event_type for e in events2]
