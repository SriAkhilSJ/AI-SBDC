"""Unit tests for Auditor claim evaluation, bounded cycles, and outcome precedence (BR2.3, BR2.5, BR4.5)."""

from __future__ import annotations

from datetime import datetime, timezone

from app.adapters.u4_skeleton import _evaluate_claim
from app.domain.entities import Claim, ClaimEvidenceLink, EvidenceRecord
from app.domain.outcomes import (
    OUTCOME_COMPLETED,
    OUTCOME_COMPLETED_WITH_LIMITATIONS,
    OUTCOME_FAILED,
    OUTCOME_STOPPED_WITH_LIMITATIONS,
    classify_claim_gap,
    decide_outcome,
    has_stated_basis,
    is_classifiable_unsupported,
)
from tests.support.harness import Harness, create_run_token

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _evidence(
    evidence_id: str = "ev_1",
    *,
    url: str = "https://example.org/a",
    dedup: str = "d1",
    independence: str = "ind1",
    metadata: dict | None = None,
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
        dedup_key=dedup,
        independence_key=independence,
        conflict_status="none",
    )


def _claim(
    classification: str = "verified",
    verification_status: str = "verified",
    text: str = "A material claim.",
) -> Claim:
    return Claim(
        claim_id="cl_1",
        run_id="run_1",
        text=text,
        classification=classification,
        verification_status=verification_status,
    )


def _link(
    relationship: str, assessment: str, evidence_id: str = "ev_1"
) -> ClaimEvidenceLink:
    return ClaimEvidenceLink(
        link_id=f"lnk_{relationship}_{evidence_id}",
        run_id="run_1",
        claim_id="cl_1",
        evidence_id=evidence_id,
        relationship_type=relationship,
        independence_assessment=assessment,
    )


def test_supported_verified_claim_has_no_finding() -> None:
    """BR4.5: verified claim with independent support and no conflict passes audit."""
    evidence_map = {"ev_1": _evidence()}
    issue = _evaluate_claim(_claim(), [_link("supports", "independent")], evidence_map)
    assert issue is None
    assert (
        classify_claim_gap(
            classification="verified",
            verification_status="verified",
            supporting_count=1,
            text="A supported fact.",
        )
        == "supported"
    )


def test_verified_claim_with_zero_support_is_critical_unsupportable() -> None:
    """BR2.3: verified concrete claim with zero supporting evidence is critical-unsupportable."""
    issue = _evaluate_claim(_claim("verified", "unsupported"), [], {})
    assert issue is not None
    assert issue.issue_type == "unsupported"
    assert issue.critical is True
    assert issue.classifiable is False
    assert (
        classify_claim_gap(
            classification="verified",
            verification_status="unsupported",
            supporting_count=0,
            text="Exact market size is 999.",
        )
        == "critical"
    )


def test_verified_claim_with_only_corroborating_copies_is_weak_support_not_classifiable() -> (
    None
):
    """BR4.2/BR4.5: duplicate copies never count as independent corroboration; weak support raises finding."""
    evidence_map = {"ev_1": _evidence()}
    issue = _evaluate_claim(
        _claim(), [_link("supports", "corroborating_copy")], evidence_map
    )
    assert issue is not None
    assert issue.issue_type == "weak_support"
    assert issue.critical is False
    assert issue.classifiable is False


def test_conflicting_verified_claim_is_critical_while_classified_conflict_is_classifiable() -> (
    None
):
    """BR2.3: conflicting verified claim stops; explicitly classified estimate with basis is classifiable."""
    evidence_map = {
        "ev_1": _evidence(
            "ev_1", url="https://example.org/a", dedup="d1", independence="i1"
        ),
        "ev_2": _evidence(
            "ev_2", url="https://other.org/b", dedup="d2", independence="i2"
        ),
    }
    links = [
        _link("supports", "independent", "ev_1"),
        _link("contradicts", "conflicting", "ev_2"),
    ]
    verified_issue = _evaluate_claim(_claim(), links, evidence_map)
    assert verified_issue is not None
    assert verified_issue.issue_type == "conflicting"
    assert verified_issue.critical is True

    estimate_claim = _claim(
        "estimate",
        "partially_supported",
        "Market growth is estimated at 5-8% [Basis: survey sample is small].",
    )
    estimate_issue = _evaluate_claim(estimate_claim, links, evidence_map)
    assert estimate_issue is not None
    assert estimate_issue.issue_type == "conflicting"
    assert estimate_issue.classifiable is True
    assert estimate_issue.critical is False


def test_unsupported_classifiable_boundary_requires_estimate_assumption_or_unknown_with_basis() -> (
    None
):
    """BR2.3/BR4.5: unsupported claim is classifiable only when explicitly classified and basis stated."""
    estimate = _claim(
        "estimate",
        "unsupported",
        "Pricing is likely around 20 EUR [Basis: no public price list].",
    )
    issue = _evaluate_claim(estimate, [], {})
    assert issue is not None
    assert issue.issue_type == "unsupported"
    assert issue.classifiable is True and issue.critical is False

    for classification in ("assumption", "unknown"):
        claim = _claim(
            classification,
            "unsupported",
            f"{classification.title()} with a stated limitation basis.",
        )
        result = _evaluate_claim(claim, [], {})
        assert (
            result is not None
            and result.classifiable is True
            and result.critical is False
        )

    no_basis = _claim("estimate", "unsupported", "Pricing will be 20 EUR.")
    issue_no_basis = _evaluate_claim(no_basis, [], {})
    assert issue_no_basis is not None
    assert issue_no_basis.classifiable is False and issue_no_basis.critical is True

    assert has_stated_basis("Estimate with basis") is True
    assert has_stated_basis("Concrete fact.") is False
    assert is_classifiable_unsupported("verified", "unsupported", "Basis: x") is False
    assert (
        is_classifiable_unsupported("unknown", "unsupported", "Unknown with limitation")
        is True
    )


def test_provenance_failure_is_critical_regardless_of_claim_classification() -> None:
    """BR2.3/BR4.2: untraceable or corrupted evidence provenance is a critical integrity failure."""
    bad_url = _evidence(url="file:///local/raw.txt")
    issue = _evaluate_claim(
        _claim(), [_link("supports", "independent")], {"ev_1": bad_url}
    )
    assert issue is not None
    assert issue.issue_type == "provenance_failure"
    assert issue.critical is True

    flagged = _evidence(metadata={"provenance_failure": True})
    issue2 = _evaluate_claim(
        _claim("unknown", "unsupported", "Unknown with basis."),
        [_link("supports", "independent")],
        {"ev_1": flagged},
    )
    assert (
        issue2 is not None
        and issue2.issue_type == "provenance_failure"
        and issue2.critical is True
    )

    missing_evidence = _evaluate_claim(
        _claim(), [_link("supports", "independent", "ev_missing")], {}
    )
    assert (
        missing_evidence is not None
        and missing_evidence.issue_type == "provenance_failure"
    )
    assert (
        classify_claim_gap(
            classification="verified",
            verification_status="verified",
            supporting_count=1,
            text="Supported",
            provenance_failed=True,
        )
        == "critical"
    )


def test_non_verified_claim_with_support_and_no_conflict_is_not_an_issue() -> None:
    """BR4.5: a disclosed estimate/assumption/unknown with support and no conflict needs no finding."""
    issue = _evaluate_claim(
        _claim("estimate", "partially_supported", "Estimate with support and basis."),
        [_link("supports", "independent")],
        {"ev_1": _evidence()},
    )
    assert issue is None
    assert (
        classify_claim_gap(
            classification="estimate",
            verification_status="unsupported",
            supporting_count=0,
            text="Estimate with basis",
        )
        == "classifiable"
    )


def test_outcome_precedence_follows_fixed_order_and_sets_failure_metadata() -> None:
    """BR2.3/BR2.5: technical failure, stopped conditions, completed criteria, and CWL precedence are fixed."""
    technical = decide_outcome(
        technical_failure=True,
        technical_code="provider_timeout",
        technical_stage="auditing",
        critical_unsupportable=True,
        distinct_source_count=0,
    )
    assert technical.lifecycle_state == "failed"
    assert technical.outcome == OUTCOME_FAILED
    assert technical.failure_code == "provider_timeout"
    assert technical.failure_stage == "auditing"
    assert technical.retry_allowed is False

    planning_failed = decide_outcome(
        technical_failure=True, technical_code="plan_failed", technical_stage="planning"
    )
    assert (
        planning_failed.failure_stage == "planning"
        and planning_failed.retry_allowed is True
    )
    bounded = decide_outcome(
        technical_failure=True, technical_code="bogus", technical_stage="bogus"
    )
    assert (
        bounded.failure_code == "internal_error" and bounded.failure_stage == "auditing"
    )

    missing_capability = decide_outcome(
        missing_mandatory_capabilities=["competitor_intelligence"],
        distinct_source_count=12,
    )
    assert missing_capability.lifecycle_state == "stopped_with_limitations"
    assert missing_capability.outcome == OUTCOME_STOPPED_WITH_LIMITATIONS
    assert missing_capability.failure_code == "provider_unavailable"
    assert missing_capability.failure_stage == "execution"
    assert missing_capability.retry_allowed is False
    assert missing_capability.limitations_notice

    critical = decide_outcome(critical_unsupportable=True, distinct_source_count=12)
    assert critical.lifecycle_state == "stopped_with_limitations"
    assert critical.failure_code == "source_blocked"
    assert critical.failure_stage == "auditing"
    provenance = decide_outcome(provenance_failure=True, distinct_source_count=12)
    assert provenance.lifecycle_state == "stopped_with_limitations"

    few_sources = decide_outcome(distinct_source_count=9)
    assert few_sources.lifecycle_state == "stopped_with_limitations"
    assert "10 distinct" in (few_sources.failure_reason or "")

    unresolved = decide_outcome(
        distinct_source_count=12,
        unresolved_material_gaps=True,
        remaining_unsupported_classifiable=False,
    )
    assert unresolved.lifecycle_state == "stopped_with_limitations"

    report_fail = decide_outcome(distinct_source_count=12, report_criteria_pass=False)
    assert report_fail.lifecycle_state == "stopped_with_limitations"
    assert report_fail.failure_stage == "reporting"

    completed = decide_outcome(distinct_source_count=12)
    assert (
        completed.lifecycle_state == "completed"
        and completed.outcome == OUTCOME_COMPLETED
    )
    assert completed.failure_code is None and completed.retry_allowed is False

    cwl = decide_outcome(
        distinct_source_count=12,
        unresolved_material_gaps=True,
        remaining_unsupported_classifiable=True,
    )
    assert cwl.lifecycle_state == "completed_with_limitations"
    assert cwl.outcome == OUTCOME_COMPLETED_WITH_LIMITATIONS
    assert cwl.limitations_notice is not None
    assert cwl.retry_allowed is False


async def test_auditor_persists_findings_and_at_most_two_rework_cycles_with_events(
    harness: Harness,
) -> None:
    """BR4.5/BR3.8: Auditor creates deterministic findings, cycles 1..2, emits events, and refuses a third cycle."""
    token = await create_run_token(harness.client)
    registry = harness.runtime.u3.registry
    evidence = await registry.register_evidence(
        run_id=token,
        source_url="https://example.org/a",
        source_title="A",
        excerpt="Evidence A",
    )
    await registry.propose_claim(
        run_id=token,
        claim_id="cl_critical",
        text="A verified concrete fact with no support.",
        classification="verified",
        supporting_evidence_ids=[],
    )
    # Seed plan/tasks and a completed evidence-backed worker pair so outcome computation can run.
    from app.domain.entities import PlanTask, ResearchPlan, WorkerExecution

    now = harness.clock.now_utc()
    plan = ResearchPlan(
        plan_id="plan_1",
        run_id=token,
        plan_version=1,
        status="approved",
        created_at=now,
    )
    tasks = [
        PlanTask(
            plan_task_id="pt_market",
            plan_id=plan.plan_id,
            title="Market",
            description="Market research",
            capability="market_intelligence",
            sequence=1,
        ),
        PlanTask(
            plan_task_id="pt_competitor",
            plan_id=plan.plan_id,
            title="Competitor",
            description="Competitor research",
            capability="competitor_intelligence",
            sequence=2,
        ),
    ]
    await harness.runtime.repos.plans.create_plan(plan, tasks)
    for repo, cap in (
        (harness.runtime.repos.market_executions, "market"),
        (harness.runtime.repos.competitor_executions, "competitor"),
    ):
        await repo.save_execution(
            WorkerExecution(
                execution_id=f"exec_{cap}",
                run_id=token,
                plan_task_id=f"pt_{cap}",
                status="completed",
                evidence_record_ids=[evidence.evidence_id],
                started_at=now,
                finished_at=now,
            )
        )
    first = await harness.runtime.u4.audit(token, harness.runtime.event_sink)
    assert first.needs_rework is True
    assert first.findings and first.findings[0].cycle == 0
    assert first.critical_failure is True
    cycles = await harness.runtime.u4.list_rework_cycles(token)
    assert [c.cycle_number for c in cycles] == [1]
    assert cycles[0].completed_at is None

    second = await harness.runtime.u4.audit(token, harness.runtime.event_sink)
    assert second.needs_rework is True
    cycles2 = await harness.runtime.u4.list_rework_cycles(token)
    assert [c.cycle_number for c in cycles2] == [1, 2]
    assert cycles2[0].completed_at is not None
    assert cycles2[0].outcome == "stopped"

    third = await harness.runtime.u4.audit(token, harness.runtime.event_sink)
    assert third.needs_rework is False
    assert third.outcome_recommendation == OUTCOME_STOPPED_WITH_LIMITATIONS
    cycles3 = await harness.runtime.u4.list_rework_cycles(token)
    assert [c.cycle_number for c in cycles3] == [1, 2]
    assert all(c.completed_at is not None for c in cycles3)
    assert (
        third.decision is not None and third.decision.failure_code == "source_blocked"
    )
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=100)
    assert [e.event_type for e in events].count("auditor_rework") == 2
    assert events[-1].event_type == "auditor_completed"
    outcome_view = await harness.runtime.u4.get_outcome_classification(token)
    assert outcome_view["classifications"] and outcome_view["findings"]
