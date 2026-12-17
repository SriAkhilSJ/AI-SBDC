"""Unit tests for four-section report composition, citations, and limitations notice (BR7.1, BR7.3)."""

from __future__ import annotations

import pytest

from app.adapters.u4_skeleton import AuditResult
from app.domain.entities import AuditFinding
from app.domain.outcomes import (
    LIMITATIONS_NOTICE_COMPLETED_WITH_LIMITATIONS,
    OUTCOME_COMPLETED,
    OUTCOME_COMPLETED_WITH_LIMITATIONS,
    OUTCOME_STOPPED_WITH_LIMITATIONS,
)
from app.observability.errors import AppError
from tests.support.harness import Harness, create_run_token


def _audit_result(
    run_id: str,
    outcome: str = OUTCOME_COMPLETED_WITH_LIMITATIONS,
    *,
    findings: list[AuditFinding] | None = None,
) -> AuditResult:
    return AuditResult(
        run_id=run_id,
        outcome_recommendation=outcome,
        cycle_count=0,
        classifications=[],
        findings=findings or [],
        critical_failure=False,
        summary="audit summary",
        needs_rework=False,
    )


async def _seed_claims(harness: Harness, token: str):
    registry = harness.runtime.u3.registry
    verified_evidence = await registry.register_evidence(
        run_id=token,
        source_url="https://verified.example.org/a",
        source_title="Verified source",
        excerpt="Verified evidence.",
    )
    await registry.propose_claim(
        run_id=token,
        claim_id="cl_verified",
        text="Verified finding from primary evidence.",
        classification="verified",
        supporting_evidence_ids=[verified_evidence.evidence_id],
    )
    await registry.propose_claim(
        run_id=token,
        claim_id="cl_estimate",
        text="Market size is estimated.",
        classification="estimate",
        supporting_evidence_ids=[],
        basis="Limited public data.",
    )
    await registry.propose_claim(
        run_id=token,
        claim_id="cl_assumption",
        text="Pricing parity is assumed.",
        classification="assumption",
        supporting_evidence_ids=[],
        basis="No price list was found.",
    )
    await registry.propose_claim(
        run_id=token,
        claim_id="cl_unknown",
        text="Regulatory timeline is unknown.",
        classification="unknown",
        supporting_evidence_ids=[],
        basis="No official schedule was published.",
    )
    unsupported = await registry.propose_claim(
        run_id=token,
        claim_id="cl_unsupported_verified",
        text="Unsupported concrete fact asserted as verified.",
        classification="verified",
        supporting_evidence_ids=[],
    )
    assert unsupported.verification_status == "unsupported"
    return verified_evidence, unsupported


async def test_compose_report_produces_exactly_four_sections_fixed_order_and_citations(
    harness: Harness,
) -> None:
    """BR7.1: report has exactly four fixed sections with citations and never promotes unsupported claims."""
    token = await create_run_token(harness.client)
    evidence, unsupported = await _seed_claims(harness, token)
    finding = AuditFinding(
        finding_id="af_1",
        run_id=token,
        claim_id=unsupported.claim_id,
        cycle=0,
        issue_type="unsupported",
        required_evidence="Independent evidence for the unsupported fact.",
        created_at=harness.clock.now_utc(),
        status="unresolved",
    )
    report = await harness.runtime.u5.compose_report(
        token, _audit_result(token, findings=[finding]), harness.runtime.event_sink
    )
    assert report.outcome == OUTCOME_COMPLETED_WITH_LIMITATIONS
    assert report.limitations_notice == LIMITATIONS_NOTICE_COMPLETED_WITH_LIMITATIONS
    stored = await harness.runtime.u5.get_report(token)
    assert stored is not None
    sections = stored["sections"]
    assert [s.section_type for s in sections] == [
        "verified_findings",
        "estimates",
        "assumptions",
        "unknowns_limitations",
    ]
    assert len(sections) == 4
    by_type = {s.section_type: s for s in sections}
    verified = by_type["verified_findings"]
    assert "Verified finding from primary evidence." in verified.content
    assert "Unsupported concrete fact asserted as verified." not in verified.content
    assert verified.citation_evidence_ids == [evidence.evidence_id]
    assert "Market size is estimated." in by_type["estimates"].content
    assert "Basis:" in by_type["estimates"].content
    assert "Pricing parity is assumed." in by_type["assumptions"].content
    assert "Regulatory timeline is unknown." in by_type["unknowns_limitations"].content
    assert (
        "Unresolved evidence gap: Independent evidence for the unsupported fact."
        in by_type["unknowns_limitations"].content
    )
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=100)
    event_types = [e.event_type for e in events]
    assert event_types.count("report_section_delta") == 4
    assert event_types.count("report_completed") == 1
    assert event_types[-1] == "report_completed"


async def test_compose_completed_report_has_no_limitations_notice_and_honest_empty_sections(
    harness: Harness,
) -> None:
    """BR7.1/BR7.3: completed report omits limitations notice; missing categories state absence honestly."""
    token = await create_run_token(harness.client)
    report = await harness.runtime.u5.compose_report(
        token, _audit_result(token, OUTCOME_COMPLETED), harness.runtime.event_sink
    )
    assert report.outcome == OUTCOME_COMPLETED
    assert report.limitations_notice is None
    stored = await harness.runtime.u5.get_report(token)
    assert stored is not None
    content = {s.section_type: s.content for s in stored["sections"]}
    assert content["verified_findings"] == (
        "No verified findings were established from the collected evidence."
    )
    assert content["estimates"] == "No estimates were recorded."
    assert content["assumptions"] == "No assumptions were recorded."
    assert content["unknowns_limitations"] == (
        "No additional unknowns or limitations were recorded."
    )


async def test_compose_report_is_idempotent_for_existing_report_and_emits_no_duplicate_events(
    harness: Harness,
) -> None:
    """BR3.8/BR5.3: recomposing an existing report returns it without duplicate rows or events."""
    token = await create_run_token(harness.client)
    await _seed_claims(harness, token)
    first = await harness.runtime.u5.compose_report(
        token, _audit_result(token), harness.runtime.event_sink
    )
    events_after_first = await harness.runtime.repos.runs.get_event_count(token)
    second = await harness.runtime.u5.compose_report(
        token, _audit_result(token), harness.runtime.event_sink
    )
    assert second.report_id == first.report_id
    stored = await harness.runtime.u5.get_report(token)
    assert stored is not None and len(stored["sections"]) == 4
    assert await harness.runtime.repos.runs.get_event_count(token) == events_after_first


async def test_compose_report_refuses_stopped_or_failed_outcome_with_harness(
    harness: Harness,
) -> None:
    """BR2.4: compose_report raises invalid_state for stopped/failed recommendations and creates no report."""
    token = await create_run_token(harness.client)
    for outcome in (OUTCOME_STOPPED_WITH_LIMITATIONS, "FAILED"):
        with pytest.raises(AppError) as excinfo:
            await harness.runtime.u5.compose_report(
                token, _audit_result(token, outcome), harness.runtime.event_sink
            )
        assert excinfo.value.code == "invalid_state"
        assert excinfo.value.status_code == 409
    assert await harness.runtime.u5.get_report(token) is None
    assert await harness.runtime.repos.runs.get_event_count(token) == 1


async def test_report_citations_are_filtered_to_run_evidence_and_unknowns_include_worker_limitations(
    harness: Harness,
) -> None:
    """C-06/BR4.6: citations reference run evidence only and explicit limitations remain visible."""
    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    evidence = await registry.register_evidence(
        run_id=token,
        source_url="https://cited.example.org/a",
        source_title="Cited source",
        excerpt="Cited.",
    )
    await registry.register_evidence(
        run_id=token,
        source_url="https://uncited.example.org/b",
        source_title="Uncited source",
        excerpt="Uncited.",
        conflict_status="outdated",
    )
    await registry.propose_claim(
        run_id=token,
        claim_id="cl_cited",
        text="Claim citing one source.",
        classification="verified",
        supporting_evidence_ids=[evidence.evidence_id],
    )
    report = await harness.runtime.u5.compose_report(
        token, _audit_result(token), harness.runtime.event_sink
    )
    stored = await harness.runtime.u5.get_report(token)
    assert stored is not None
    run_evidence_ids = {
        e.evidence_id
        for e in await harness.runtime.repos.evidence.get_evidence_by_run(token)
    }
    for section in stored["sections"]:
        assert set(section.citation_evidence_ids) <= run_evidence_ids
    unknowns = next(
        s for s in stored["sections"] if s.section_type == "unknowns_limitations"
    )
    assert "outdated" in unknowns.content
    assert report.report_id
