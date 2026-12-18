"""Deterministic U4 Evidence Auditor unit tests: claims, criteria, cycles, classification, deletion.

Traceability: US3.2, US3.3, US3.4, US4.1, US4.4;
AC3.2.2, AC3.2.3, AC3.3.1-AC3.3.4, AC3.4.1-AC3.4.4, AC3.4.6, AC4.1.1, AC4.4.3;
FR8-FR10, FR16, FR20, FR22; BR1.5, BR2.3, BR2.5, BR3.1, BR4.5, BR4.6, BR7.1;
NFR1.12, NFR2.9, NFR4.15, NFR5.4, NFR7.5, NFR8.11.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.adapters.u4_skeleton import (
    EvidenceAuditor,
    OutcomeCriteria,
    _evaluate_claim,
    evaluate_outcome_criteria,
    traceable_distinct_source_count,
)
from app.domain.entities import (
    AuditFinding,
    Claim,
    ClaimEvidenceLink,
    EvidenceRecord,
    ReworkCycle,
)
from app.domain.outcomes import (
    OUTCOME_COMPLETED,
    OUTCOME_COMPLETED_WITH_LIMITATIONS,
    OUTCOME_FAILED,
    OUTCOME_STOPPED_WITH_LIMITATIONS,
)
from app.observability.errors import AppError
from app.persistence.repositories import AuditRepository
from tests.support.harness import Harness, create_run_token

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _evidence(
    evidence_id: str = "ev_1",
    *,
    url: str = "https://example.org/a",
    dedup: str | None = "d1",
    independence: str | None = "ind1",
    metadata: dict | None = None,
    conflict_status: str = "none",
) -> EvidenceRecord:
    return EvidenceRecord(
        evidence_id=evidence_id,
        run_id="run_1",
        source_url=url,
        source_title="Title",
        retrieved_at=NOW,
        excerpt="Excerpt",
        raw_excerpt="Raw",
        metadata=metadata,
        dedup_key=dedup or "",
        independence_key=independence or "",
        conflict_status=conflict_status,
    )


def _claim(
    claim_id: str = "cl_1",
    classification: str = "verified",
    verification_status: str = "verified",
    text: str = "A material claim.",
) -> Claim:
    return Claim(
        claim_id=claim_id,
        run_id="run_1",
        text=text,
        classification=classification,
        verification_status=verification_status,
    )


def _link(
    relationship: str,
    assessment: str,
    evidence_id: str = "ev_1",
    claim_id: str = "cl_1",
) -> ClaimEvidenceLink:
    return ClaimEvidenceLink(
        link_id=f"lnk_{claim_id}_{relationship}_{evidence_id}",
        run_id="run_1",
        claim_id=claim_id,
        evidence_id=evidence_id,
        relationship_type=relationship,
        independence_assessment=assessment,
    )


def test_u4_outcome_criteria_cover_all_four_outcomes_and_precedence() -> None:
    """FR10/BR2.3/BR4.5: technical, stopped conditions, completed, and CWL follow fixed precedence."""
    technical = evaluate_outcome_criteria(
        OutcomeCriteria(
            technical_failure=True,
            technical_code="provider_timeout",
            technical_stage="auditing",
            missing_mandatory_capabilities=("market_intelligence",),
            distinct_traceable_source_count=0,
            critical_unsupportable=True,
            provenance_failure=True,
        )
    )
    assert technical.outcome == OUTCOME_FAILED
    assert technical.lifecycle_state == "failed"
    assert technical.failure_code == "provider_timeout"
    assert technical.failure_stage == "auditing"

    missing_capability = evaluate_outcome_criteria(
        OutcomeCriteria(
            missing_mandatory_capabilities=("competitor_intelligence",),
            distinct_traceable_source_count=12,
        )
    )
    assert missing_capability.outcome == OUTCOME_STOPPED_WITH_LIMITATIONS
    assert missing_capability.failure_code == "provider_unavailable"
    assert missing_capability.failure_stage == "execution"

    critical = evaluate_outcome_criteria(
        OutcomeCriteria(
            distinct_traceable_source_count=12,
            critical_unsupportable=True,
        )
    )
    assert critical.outcome == OUTCOME_STOPPED_WITH_LIMITATIONS
    assert critical.failure_code == "source_blocked"
    assert critical.failure_stage == "auditing"

    provenance = evaluate_outcome_criteria(
        OutcomeCriteria(
            distinct_traceable_source_count=12,
            provenance_failure=True,
        )
    )
    assert provenance.outcome == OUTCOME_STOPPED_WITH_LIMITATIONS
    assert provenance.failure_code == "source_blocked"

    few_sources = evaluate_outcome_criteria(
        OutcomeCriteria(distinct_traceable_source_count=9)
    )
    assert few_sources.outcome == OUTCOME_STOPPED_WITH_LIMITATIONS
    assert "10 distinct" in (few_sources.failure_reason or "")

    non_classifiable = evaluate_outcome_criteria(
        OutcomeCriteria(
            distinct_traceable_source_count=12,
            unresolved_material_gaps=True,
            remaining_unsupported_classifiable=False,
        )
    )
    assert non_classifiable.outcome == OUTCOME_STOPPED_WITH_LIMITATIONS

    report_criteria = evaluate_outcome_criteria(
        OutcomeCriteria(
            distinct_traceable_source_count=12,
            report_criteria_pass=False,
        )
    )
    assert report_criteria.outcome == OUTCOME_STOPPED_WITH_LIMITATIONS
    assert report_criteria.failure_stage == "reporting"

    completed = evaluate_outcome_criteria(
        OutcomeCriteria(distinct_traceable_source_count=10)
    )
    assert completed.outcome == OUTCOME_COMPLETED
    assert completed.lifecycle_state == "completed"
    assert completed.limitations_notice is None

    cwl = evaluate_outcome_criteria(
        OutcomeCriteria(
            distinct_traceable_source_count=12,
            unresolved_material_gaps=True,
            remaining_unsupported_classifiable=True,
        )
    )
    assert cwl.outcome == OUTCOME_COMPLETED_WITH_LIMITATIONS
    assert cwl.lifecycle_state == "completed_with_limitations"
    assert cwl.limitations_notice is not None


def test_u4_traceable_source_count_excludes_untraceable_and_duplicate_sources() -> None:
    """FR10/AC3.2.2: only distinct sources with valid traceable provenance count toward >=10."""
    evidence = [
        _evidence("ev_1", url="https://example.org/a", dedup="d1"),
        _evidence("ev_1_copy", url="https://example.org/a?utm=1", dedup="d1"),
        _evidence("ev_2", url="https://example.org/b", dedup="d2"),
        _evidence("ev_bad_scheme", url="file:///local/raw.txt", dedup="d3"),
        _evidence(
            "ev_bad_provenance",
            url="https://example.org/c",
            dedup="d4",
            metadata={"provenance_failure": True},
        ),
        _evidence("ev_missing_dedup", url="https://example.org/d", dedup=None),
    ]
    assert traceable_distinct_source_count(evidence) == 2


async def test_u4_verification_status_mismatch_is_critical_and_never_reported_verified() -> (
    None
):
    """FR9/BR4.5: inconsistent or unsupported verified claims are critical and never presented verified."""
    evidence_map = {"ev_1": _evidence()}
    inconsistent = _claim(verification_status="partially_supported")
    issue = _evaluate_claim(
        inconsistent, [_link("supports", "independent")], evidence_map
    )
    assert issue is not None
    assert issue.issue_type == "unsupported"
    assert issue.critical is True
    assert issue.classifiable is False

    auditor = object.__new__(EvidenceAuditor)
    claims = [
        _claim("cl_verified", "verified", "verified", "Supported fact."),
        _claim("cl_broken", "verified", "unsupported", "Unsupported fact."),
        _claim(
            "cl_estimate",
            "estimate",
            "unsupported",
            "Estimate with a stated basis.",
        ),
        _claim("cl_inconsistent", "assumption", "verified", "Assumption text."),
    ]
    links = [
        _link("supports", "independent", "ev_1", "cl_verified"),
        _link("supports", "independent", "ev_1", "cl_inconsistent"),
    ]
    findings = [
        AuditFinding(
            finding_id="af_1",
            run_id="run_1",
            claim_id="cl_broken",
            cycle=2,
            issue_type="unsupported",
            required_evidence="Traceable supporting evidence.",
            created_at=NOW,
            status="unresolved",
        )
    ]
    results = await auditor._build_classifications(
        "run_1", claims, links, findings, evidence_map
    )
    by_id = {result.claim_id: result for result in results}
    assert by_id["cl_verified"].classification == "verified"
    assert by_id["cl_verified"].verification_status == "verified"
    assert by_id["cl_broken"].classification == "unknown"
    assert by_id["cl_broken"].verification_status == "unsupported"
    assert by_id["cl_broken"].finding_ids == ["af_1"]
    assert by_id["cl_estimate"].classification == "estimate"
    assert by_id["cl_estimate"].verification_status == "unsupported"
    assert by_id["cl_inconsistent"].classification == "assumption"
    assert by_id["cl_inconsistent"].verification_status == "partially_supported"
    assert all(
        result.verification_status != "verified"
        for result in results
        if result.claim_id != "cl_verified"
    )


async def test_u4_audit_repository_refuses_third_rework_cycle(
    harness: Harness,
) -> None:
    """FR9/BR4.5/C-16: maximum two rework cycles; a third cycle is refused and never persisted."""
    token = await create_run_token(harness.client)
    repo = AuditRepository(harness.runtime.db)
    now = harness.clock.now_utc()
    with pytest.raises(AppError) as excinfo:
        await repo.create_rework_cycle(
            ReworkCycle(
                rework_id="rw_third",
                run_id=token,
                cycle_number=3,
                started_at=now,
                completed_at=None,
                outcome=None,
            )
        )
    assert excinfo.value.code == "invalid_state"
    assert await repo.list_rework_cycles(token) == []

    first = await repo.create_rework_cycle(
        ReworkCycle(
            rework_id="rw_1",
            run_id=token,
            cycle_number=1,
            started_at=now,
        )
    )
    second = await repo.create_rework_cycle(
        ReworkCycle(
            rework_id="rw_2",
            run_id=token,
            cycle_number=2,
            started_at=now,
        )
    )
    assert [first.cycle_number, second.cycle_number] == [1, 2]
    assert [c.cycle_number for c in await repo.list_rework_cycles(token)] == [1, 2]


async def test_u4_delete_by_run_partial_failure_honest_and_retry_completes(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    """FR20/BR3.1/C-20: U4 deletion reports partial failure honestly, leaves records retryable, then converges."""
    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    evidence = await registry.register_evidence(
        run_id=token,
        source_url="https://example.org/a",
        source_title="A",
        excerpt="Evidence A",
    )
    claim = await registry.propose_claim(
        run_id=token,
        claim_id="cl_delete",
        text="Verified supported claim.",
        classification="verified",
        supporting_evidence_ids=[evidence.evidence_id],
    )
    u4 = harness.runtime.u4
    repo = u4._repo
    now = harness.clock.now_utc()
    await repo.create_finding(
        AuditFinding(
            finding_id="af_delete",
            run_id=token,
            claim_id=claim.claim_id,
            cycle=2,
            issue_type="unsupported",
            required_evidence="Traceable supporting evidence.",
            created_at=now,
            status="unresolved",
        )
    )
    await repo.create_rework_cycle(
        ReworkCycle(
            rework_id="rw_delete_1",
            run_id=token,
            cycle_number=1,
            started_at=now,
            completed_at=now,
            outcome="unresolved",
        )
    )

    original_delete_findings = repo.delete_findings
    fail_findings = {"enabled": True}

    async def flaky_delete_findings(run_id: str, conn=None) -> None:
        if fail_findings["enabled"]:
            raise RuntimeError("simulated U4 delete failure SENTINEL-U4-DELETE")
        await original_delete_findings(run_id, conn=conn)

    monkeypatch.setattr(repo, "delete_findings", flaky_delete_findings)
    partial = await u4.delete_by_run(token)
    assert partial.unit == "U4-EvidenceAuditor"
    assert partial.complete is False
    assert "rework_cycles" in partial.deleted_categories
    assert "audit_findings" in partial.remaining_categories
    assert "audit_findings" not in partial.deleted_categories
    assert partial.error and "SENTINEL-U4-DELETE" not in partial.error
    assert await u4.list_findings(token)
    assert await u4.list_rework_cycles(token) == []

    fail_findings["enabled"] = False
    retried = await u4.delete_by_run(token)
    assert retried.complete is True
    assert set(retried.deleted_categories) == {"audit_findings", "rework_cycles"}
    assert retried.remaining_categories == []
    assert retried.error is None
    assert await u4.list_findings(token) == []
    assert await u4.list_rework_cycles(token) == []

    idempotent = await u4.delete_by_run(token)
    assert idempotent.complete is True
    assert idempotent.remaining_categories == []
