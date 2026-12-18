"""Unit tests for four-section report composition, citations, and limitations notice (BR7.1, BR7.3)."""

from __future__ import annotations

import json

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


async def _seed_extra_sources(harness: Harness, token: str, *, count: int, start: int):
    registry = harness.runtime.u3.registry
    seeded = []
    for index in range(start, start + count):
        seeded.append(
            await registry.register_evidence(
                run_id=token,
                source_url=f"https://source-{index}.example.org/report-{index}",
                source_title=f"Source {index}",
                excerpt=f"Collected evidence excerpt {index}.",
            )
        )
    return seeded


async def _seed_ten_verified(harness: Harness, token: str):
    registry = harness.runtime.u3.registry
    seeded = []
    for index in range(1, 11):
        evidence = await registry.register_evidence(
            run_id=token,
            source_url=f"https://verified-{index}.example.org/source-{index}",
            source_title=f"Verified source {index}",
            excerpt=f"Verified evidence {index}.",
        )
        await registry.propose_claim(
            run_id=token,
            claim_id=f"cl_verified_{index}",
            text=f"Verified finding {index} from primary evidence.",
            classification="verified",
            supporting_evidence_ids=[evidence.evidence_id],
        )
        seeded.append(evidence)
    return seeded


async def _seed_claims(harness: Harness, token: str):
    registry = harness.runtime.u3.registry
    verified_evidence = await registry.register_evidence(
        run_id=token,
        source_url="https://verified.example.org/a",
        source_title="Verified source",
        excerpt="Verified evidence.",
    )
    await _seed_extra_sources(harness, token, count=9, start=1)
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
    await _seed_ten_verified(harness, token)
    report = await harness.runtime.u5.compose_report(
        token, _audit_result(token, OUTCOME_COMPLETED), harness.runtime.event_sink
    )
    assert report.outcome == OUTCOME_COMPLETED
    assert report.limitations_notice is None
    stored = await harness.runtime.u5.get_report(token)
    assert stored is not None
    sections = stored["sections"]
    content = {s.section_type: s.content for s in sections}
    assert "Verified finding 1 from primary evidence." in content["verified_findings"]
    assert len(sections[0].citation_evidence_ids) == 10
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
    await _seed_extra_sources(harness, token, count=8, start=1)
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


async def test_compose_report_refuses_fewer_than_ten_traceable_sources_and_empty_claims(
    harness: Harness,
) -> None:
    """FR10/FR11: no fabricated/template/empty completion; >=10 distinct traceable sources required."""
    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    for index in range(9):
        evidence = await registry.register_evidence(
            run_id=token,
            source_url=f"https://only-{index}.example.org/source-{index}",
            source_title=f"Only source {index}",
            excerpt="Evidence.",
        )
        await registry.propose_claim(
            run_id=token,
            claim_id=f"cl_only_{index}",
            text=f"Verified finding {index}.",
            classification="verified",
            supporting_evidence_ids=[evidence.evidence_id],
        )
    for outcome in (OUTCOME_COMPLETED, OUTCOME_COMPLETED_WITH_LIMITATIONS):
        with pytest.raises(AppError) as excinfo:
            await harness.runtime.u5.compose_report(
                token, _audit_result(token, outcome), harness.runtime.event_sink
            )
        assert excinfo.value.code == "invalid_state"
        assert excinfo.value.status_code == 409
    assert await harness.runtime.u5.get_report(token) is None
    assert await harness.runtime.repos.runs.get_event_count(token) == 1


async def test_compose_report_refuses_empty_evidence_completion(
    harness: Harness,
) -> None:
    """FR18: a run without collected claims/sources never produces a template or empty report."""
    token = await create_run_token(harness.client)
    with pytest.raises(AppError) as excinfo:
        await harness.runtime.u5.compose_report(
            token, _audit_result(token, OUTCOME_COMPLETED), harness.runtime.event_sink
        )
    assert excinfo.value.code == "invalid_state"
    assert await harness.runtime.u5.get_report(token) is None


async def test_compose_report_refuses_completed_with_unresolved_gaps_or_critical_failure(
    harness: Harness,
) -> None:
    """FR10: COMPLETED cannot hide unresolved findings or non-verified claims; critical failure cannot be CWL."""
    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    evidence = await registry.register_evidence(
        run_id=token,
        source_url="https://verified.example.org/a",
        source_title="Verified source",
        excerpt="Verified evidence.",
    )
    await _seed_extra_sources(harness, token, count=9, start=1)
    await registry.propose_claim(
        run_id=token,
        claim_id="cl_verified",
        text="Verified finding.",
        classification="verified",
        supporting_evidence_ids=[evidence.evidence_id],
    )
    finding = AuditFinding(
        finding_id="af_open",
        run_id=token,
        claim_id="cl_verified",
        cycle=0,
        issue_type="unsupported",
        required_evidence="Missing corroboration.",
        created_at=harness.clock.now_utc(),
        status="unresolved",
    )
    with pytest.raises(AppError) as unresolved:
        await harness.runtime.u5.compose_report(
            token,
            _audit_result(token, OUTCOME_COMPLETED, findings=[finding]),
            harness.runtime.event_sink,
        )
    assert unresolved.value.code == "invalid_state"

    await registry.propose_claim(
        run_id=token,
        claim_id="cl_unsupported_completed",
        text="Unsupported claim still labelled verified.",
        classification="verified",
        supporting_evidence_ids=[],
    )
    with pytest.raises(AppError) as unsupported:
        await harness.runtime.u5.compose_report(
            token, _audit_result(token, OUTCOME_COMPLETED), harness.runtime.event_sink
        )
    assert unsupported.value.code == "invalid_state"

    critical = _audit_result(token, OUTCOME_COMPLETED_WITH_LIMITATIONS)
    critical.critical_failure = True
    with pytest.raises(AppError) as critical_error:
        await harness.runtime.u5.compose_report(
            token, critical, harness.runtime.event_sink
        )
    assert critical_error.value.code == "invalid_state"

    wrong_run = _audit_result(token, OUTCOME_COMPLETED_WITH_LIMITATIONS)
    wrong_run.run_id = "different_run"
    with pytest.raises(AppError) as mismatch:
        await harness.runtime.u5.compose_report(
            token, wrong_run, harness.runtime.event_sink
        )
    assert mismatch.value.code == "invalid_state"
    assert await harness.runtime.u5.get_report(token) is None


async def test_compose_report_discloses_unsupported_claim_as_unknown_and_references_all_sources(
    harness: Harness,
) -> None:
    """FR11: unsupported verified-classified claim is disclosed in Unknowns & limitations, never verified."""
    token = await create_run_token(harness.client)
    evidence, unsupported = await _seed_claims(harness, token)
    report = await harness.runtime.u5.compose_report(
        token,
        _audit_result(token, OUTCOME_COMPLETED_WITH_LIMITATIONS),
        harness.runtime.event_sink,
    )
    stored = await harness.runtime.u5.get_report(token)
    assert stored is not None
    by_type = {s.section_type: s for s in stored["sections"]}
    assert (
        "Unsupported concrete fact asserted as verified."
        not in by_type["verified_findings"].content
    )
    assert (
        "Unresolved claim not shown as verified:"
        in by_type["unknowns_limitations"].content
    )
    assert "Source reference:" in by_type["unknowns_limitations"].content
    all_cited = {
        evidence_id
        for section in stored["sections"]
        for evidence_id in section.citation_evidence_ids
    }
    run_evidence = await harness.runtime.repos.evidence.get_evidence_by_run(token)
    assert len(all_cited) >= len(run_evidence) - 0
    distinct_sources = {
        record.dedup_key for record in run_evidence if record.evidence_id in all_cited
    }
    assert len(distinct_sources) >= 10
    assert by_type["verified_findings"].citation_evidence_ids == [evidence.evidence_id]
    assert report.limitations_notice is not None
    assert len(unsupported.claim_id) > 0


async def test_compose_report_events_carry_exact_section_payloads_and_order(
    harness: Harness,
) -> None:
    """C-01/S-02: four report_section_delta payloads in fixed order precede report_completed with limitations notice."""
    token = await create_run_token(harness.client)
    await _seed_claims(harness, token)
    report = await harness.runtime.u5.compose_report(
        token,
        _audit_result(token, OUTCOME_COMPLETED_WITH_LIMITATIONS),
        harness.runtime.event_sink,
    )
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=100)
    report_events = [
        e
        for e in events
        if e.event_type in ("report_section_delta", "report_completed")
    ]
    assert [e.event_type for e in report_events] == [
        "report_section_delta",
        "report_section_delta",
        "report_section_delta",
        "report_section_delta",
        "report_completed",
    ]
    deltas = [json.loads(e.payload_summary) for e in report_events[:4]]
    assert [d["section_type"] for d in deltas] == [
        "verified_findings",
        "estimates",
        "assumptions",
        "unknowns_limitations",
    ]
    assert all(d["report_id"] == report.report_id for d in deltas)
    assert all(d["content_delta"] for d in deltas)
    assert all(isinstance(d["citation_evidence_ids"], list) for d in deltas)
    completed = json.loads(report_events[-1].payload_summary)
    assert completed["report_id"] == report.report_id
    assert completed["outcome"] == OUTCOME_COMPLETED_WITH_LIMITATIONS
    assert (
        completed["limitations_notice"] == LIMITATIONS_NOTICE_COMPLETED_WITH_LIMITATIONS
    )
    assert len(completed["sections"]) == 4
    assert [s["section_type"] for s in completed["sections"]] == [
        "verified_findings",
        "estimates",
        "assumptions",
        "unknowns_limitations",
    ]
