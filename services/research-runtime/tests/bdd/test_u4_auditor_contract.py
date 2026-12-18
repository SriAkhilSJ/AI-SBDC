"""BDD scenarios for U4 Evidence Auditor: claims, bounded rework, classifications, outcomes, deletion.

Traceability: US3.2, US3.3, US3.4, US4.1, US4.4;
AC3.2.2, AC3.2.3, AC3.3.1-AC3.3.4, AC3.4.1-AC3.4.4, AC3.4.6, AC4.1.1, AC4.4.3;
FR8, FR9, FR10, FR16, FR20, FR22; BR1.5, BR2.3, BR2.5, BR3.1, BR4.5, BR4.6, BR7.1;
NFR1.12, NFR2.9, NFR4.15, NFR5.4, NFR7.5, NFR8.11.
"""

from __future__ import annotations

import json

import pytest

from app.adapters.u3_skeleton import stable_id
from app.domain.entities import (
    EvidenceRecord,
    PlanTask,
    ResearchPlan,
    ResearchRun,
    ReworkCycle,
    WorkerExecution,
)
from app.domain.outcomes import (
    OUTCOME_COMPLETED,
    OUTCOME_COMPLETED_WITH_LIMITATIONS,
    OUTCOME_STOPPED_WITH_LIMITATIONS,
)
from app.observability.errors import AppError
from tests.support.harness import Harness, create_run_token


async def _seed_run_row(harness: Harness, *, label: str) -> str:
    now = harness.clock.now_utc()
    run_id = stable_id("runseed", label)
    await harness.runtime.repos.runs.create_run(
        ResearchRun(
            run_id=run_id,
            idea_text="A directly seeded run for U4 isolation coverage.",
            objectives="Audit material claims against evidence.",
            constraints="Deterministic test only.",
            place="Bristol, United Kingdom",
            created_at=now,
            updated_at=now,
            lifecycle_state="completed",
            history_status="Completed",
            outcome=OUTCOME_COMPLETED,
        )
    )
    return run_id


async def _register_sources(
    harness: Harness, token: str, *, count: int = 12
) -> list[EvidenceRecord]:
    registry = harness.runtime.u3.registry
    records: list[EvidenceRecord] = []
    for index in range(1, count + 1):
        records.append(
            await registry.register_evidence(
                run_id=token,
                source_url=f"https://source-{index}.example.org/report",
                source_title=f"Source {index}",
                excerpt=f"Traceable excerpt from source {index}.",
            )
        )
    return records


async def _save_bad_provenance_evidence(
    harness: Harness, token: str, index: int
) -> EvidenceRecord:
    now = harness.clock.now_utc()
    record = EvidenceRecord(
        evidence_id=stable_id("evbad", token, str(index)),
        run_id=token,
        source_url=f"https://untraceable-{index}.example.org/report",
        source_title="Untraceable source",
        retrieved_at=now,
        excerpt="Excerpt with corrupted provenance.",
        raw_excerpt="Excerpt with corrupted provenance.",
        dedup_key=stable_id("badkey", token, str(index)),
        independence_key=stable_id("badind", token, str(index)),
        metadata={"provenance_failure": True},
        conflict_status="none",
    )
    return await harness.runtime.u3.registry.save_evidence(record)


async def _seed_worker_pair(
    harness: Harness,
    token: str,
    evidence_ids: list[str],
    *,
    market_status: str = "completed",
    market_error: str | None = None,
    competitor_status: str = "completed",
    competitor_error: str | None = None,
) -> None:
    now = harness.clock.now_utc()
    plan_id = stable_id("plan", token)
    market_task_id = stable_id("pt", token, "market")
    competitor_task_id = stable_id("pt", token, "competitor")
    plan = ResearchPlan(
        plan_id=plan_id,
        run_id=token,
        plan_version=1,
        status="approved",
        created_at=now,
    )
    tasks = [
        PlanTask(
            plan_task_id=market_task_id,
            plan_id=plan_id,
            title="Market intelligence",
            description="Assess market evidence.",
            capability="market_intelligence",
            sequence=1,
        ),
        PlanTask(
            plan_task_id=competitor_task_id,
            plan_id=plan_id,
            title="Competitor intelligence",
            description="Assess competitor evidence.",
            capability="competitor_intelligence",
            sequence=2,
        ),
    ]
    await harness.runtime.repos.plans.create_plan(plan, tasks)
    midpoint = max(1, len(evidence_ids) // 2)
    market_ids = evidence_ids[:midpoint]
    competitor_ids = evidence_ids[midpoint:] or evidence_ids[:midpoint]
    await harness.runtime.repos.market_executions.save_execution(
        WorkerExecution(
            execution_id=stable_id("exec", token, "market"),
            run_id=token,
            plan_task_id=market_task_id,
            status=market_status,
            error=market_error,
            evidence_record_ids=list(market_ids),
            retry_state="none",
            started_at=now,
            finished_at=now,
        )
    )
    await harness.runtime.repos.competitor_executions.save_execution(
        WorkerExecution(
            execution_id=stable_id("exec", token, "competitor"),
            run_id=token,
            plan_task_id=competitor_task_id,
            status=competitor_status,
            error=competitor_error,
            evidence_record_ids=list(competitor_ids),
            retry_state="none",
            started_at=now,
            finished_at=now,
        )
    )


async def test_given_supported_claim_both_capabilities_and_ten_traceable_sources_when_audited_then_completed(
    harness: Harness,
) -> None:
    """AC3.4.1/FR10/BR4.5: both capabilities + >=10 traceable sources + no unresolved gaps -> COMPLETED."""
    token = await create_run_token(harness.client)
    records = await _register_sources(harness, token, count=12)
    await _seed_worker_pair(harness, token, [r.evidence_id for r in records])
    claim = await harness.runtime.u3.registry.propose_claim(
        run_id=token,
        claim_id="cl_supported",
        text="Verified material finding supported by an independent source.",
        classification="verified",
        supporting_evidence_ids=[records[0].evidence_id],
    )
    result = await harness.runtime.u4.audit(token, harness.runtime.event_sink)
    assert result.needs_rework is False
    assert result.critical_failure is False
    assert result.cycle_count == 0
    assert result.outcome_recommendation == OUTCOME_COMPLETED
    assert result.decision is not None
    assert result.decision.outcome == OUTCOME_COMPLETED
    assert result.decision.limitations_notice is None
    assert await harness.runtime.u4.list_findings(token) == []
    assert await harness.runtime.u4.list_rework_cycles(token) == []
    classifications = result.classifications
    assert len(classifications) == 1
    assert classifications[0].claim_id == claim.claim_id
    assert classifications[0].classification == "verified"
    assert classifications[0].verification_status == "verified"
    view = await harness.runtime.u4.get_outcome_classification(token)
    assert view["outcome"] == OUTCOME_COMPLETED
    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=100)
    event_types = [event.event_type for event in events]
    assert event_types.count("auditor_started") == 1
    assert event_types.count("auditor_completed") == 1
    assert "auditor_rework" not in event_types


async def test_given_fewer_than_ten_traceable_sources_when_audited_then_stopped_with_limitations_source_blocked(
    harness: Harness,
) -> None:
    """AC3.4.3/FR10: untraceable rows do not count; fewer than 10 distinct traceable sources stops as source_blocked."""
    token = await create_run_token(harness.client)
    good = await _register_sources(harness, token, count=9)
    for index in range(1, 4):
        await _save_bad_provenance_evidence(harness, token, index)
    await _seed_worker_pair(harness, token, [r.evidence_id for r in good])
    await harness.runtime.u3.registry.propose_claim(
        run_id=token,
        claim_id="cl_supported",
        text="Verified material finding supported by an independent source.",
        classification="verified",
        supporting_evidence_ids=[good[0].evidence_id],
    )
    summary = await harness.runtime.u3.get_evidence_summary(token)
    assert summary["distinct_source_count"] == 12
    result = await harness.runtime.u4.audit(token, harness.runtime.event_sink)
    assert result.needs_rework is False
    assert result.outcome_recommendation == OUTCOME_STOPPED_WITH_LIMITATIONS
    assert result.decision is not None
    assert result.decision.lifecycle_state == "stopped_with_limitations"
    assert result.decision.failure_code == "source_blocked"
    assert result.decision.failure_stage == "auditing"
    assert "10 distinct" in (result.decision.failure_reason or "")
    assert await harness.runtime.u4.list_rework_cycles(token) == []


async def test_given_one_mandatory_capability_without_usable_evidence_when_audited_then_stopped_provider_unavailable(
    harness: Harness,
) -> None:
    """AC3.4.3/FR10: one mandatory capability without usable evidence stops with provider_unavailable at execution."""
    token = await create_run_token(harness.client)
    records = await _register_sources(harness, token, count=12)
    await _seed_worker_pair(
        harness,
        token,
        [r.evidence_id for r in records],
        competitor_status="error",
        competitor_error="Competitor sources were unavailable.",
    )
    result = await harness.runtime.u4.audit(token, harness.runtime.event_sink)
    assert result.needs_rework is False
    assert result.outcome_recommendation == OUTCOME_STOPPED_WITH_LIMITATIONS
    assert result.decision is not None
    assert result.decision.failure_code == "provider_unavailable"
    assert result.decision.failure_stage == "execution"
    assert result.decision.limitations_notice is not None


async def test_given_provenance_failure_when_audited_then_bounded_two_cycles_never_third_and_stopped(
    harness: Harness,
) -> None:
    """AC3.3.2-AC3.3.4/AC3.4.3/FR9/FR10: provenance failure creates critical findings, max two cycles, never verified."""
    token = await create_run_token(harness.client)
    good = await _register_sources(harness, token, count=12)
    bad = await _save_bad_provenance_evidence(harness, token, 1)
    await _seed_worker_pair(harness, token, [r.evidence_id for r in good])
    await harness.runtime.u3.registry.propose_claim(
        run_id=token,
        claim_id="cl_bad_provenance",
        text="Claim linked to corrupted provenance presented as verified.",
        classification="verified",
        supporting_evidence_ids=[bad.evidence_id],
    )
    first = await harness.runtime.u4.audit(token, harness.runtime.event_sink)
    assert first.needs_rework is True
    assert first.critical_failure is True
    assert any(f.issue_type == "provenance_failure" for f in first.findings)
    cycles = await harness.runtime.u4.list_rework_cycles(token)
    assert [c.cycle_number for c in cycles] == [1]
    assert cycles[0].completed_at is None

    second = await harness.runtime.u4.audit(token, harness.runtime.event_sink)
    assert second.needs_rework is True
    cycles2 = await harness.runtime.u4.list_rework_cycles(token)
    assert [c.cycle_number for c in cycles2] == [1, 2]
    assert cycles2[0].completed_at is not None

    third = await harness.runtime.u4.audit(token, harness.runtime.event_sink)
    assert third.needs_rework is False
    assert third.critical_failure is True
    assert third.outcome_recommendation == OUTCOME_STOPPED_WITH_LIMITATIONS
    assert third.decision is not None
    assert third.decision.failure_code == "source_blocked"
    assert third.decision.failure_stage == "auditing"
    cycles3 = await harness.runtime.u4.list_rework_cycles(token)
    assert [c.cycle_number for c in cycles3] == [1, 2]
    assert all(c.completed_at is not None for c in cycles3)
    findings = await harness.runtime.u4.list_findings(token)
    assert {f.cycle for f in findings} == {0, 1, 2}
    assert all(f.issue_type == "provenance_failure" for f in findings)
    assert all(f.required_evidence for f in findings)
    latest = [f for f in findings if f.cycle == 2]
    assert latest and all(f.status == "unresolved" for f in latest)
    classification = third.classifications[0]
    assert classification.classification == "unknown"
    assert classification.verification_status == "unsupported"
    assert classification.verification_status != "verified"

    with pytest.raises(AppError) as excinfo:
        await harness.runtime.u4._repo.create_rework_cycle(
            ReworkCycle(
                rework_id="rw_third",
                run_id=token,
                cycle_number=3,
                started_at=harness.clock.now_utc(),
            )
        )
    assert excinfo.value.code == "invalid_state"
    assert len(await harness.runtime.u4.list_rework_cycles(token)) == 2

    events = await harness.runtime.repos.runs.list_run_events_after(token, 0, limit=200)
    event_types = [event.event_type for event in events]
    assert event_types.count("auditor_rework") == 2
    assert event_types.count("auditor_completed") == 1
    completed_event = next(
        event for event in events if event.event_type == "auditor_completed"
    )
    payload = json.loads(completed_event.payload_summary)
    assert payload["cycle"] == 2
    assert payload["max_cycles"] == 2
    assert payload["state"] == "stopped"


async def test_given_classifiable_unsupported_claims_when_cycles_exhausted_then_completed_with_limitations_never_verified(
    harness: Harness,
) -> None:
    """AC3.3.3/AC3.3.4/AC3.4.2/FR9/FR10: classifiable gaps after two cycles -> COMPLETED_WITH_LIMITATIONS, never verified."""
    token = await create_run_token(harness.client)
    records = await _register_sources(harness, token, count=12)
    await _seed_worker_pair(harness, token, [r.evidence_id for r in records])
    registry = harness.runtime.u3.registry
    await registry.propose_claim(
        run_id=token,
        claim_id="cl_verified",
        text="Verified finding supported by traceable evidence.",
        classification="verified",
        supporting_evidence_ids=[records[0].evidence_id],
    )
    estimate = await registry.propose_claim(
        run_id=token,
        claim_id="cl_estimate",
        text="Pricing is likely moderate.",
        classification="estimate",
        basis="Public pricing data are incomplete.",
    )
    assumption = await registry.propose_claim(
        run_id=token,
        claim_id="cl_assumption",
        text="Demand is steady among local shops.",
        classification="assumption",
        basis="No representative survey exists.",
    )
    unknown = await registry.propose_claim(
        run_id=token,
        claim_id="cl_unknown",
        text="Regulatory timing is unclear.",
        classification="unknown",
        basis="Public notices are inconsistent.",
    )
    for _ in range(3):
        result = await harness.runtime.u4.audit(token, harness.runtime.event_sink)
    assert result.needs_rework is False
    assert result.critical_failure is False
    assert result.outcome_recommendation == OUTCOME_COMPLETED_WITH_LIMITATIONS
    assert result.decision is not None
    assert result.decision.lifecycle_state == "completed_with_limitations"
    assert result.decision.limitations_notice is not None
    cycles = await harness.runtime.u4.list_rework_cycles(token)
    assert [c.cycle_number for c in cycles] == [1, 2]
    assert all(c.completed_at is not None for c in cycles)
    findings = await harness.runtime.u4.list_findings(token)
    assert {f.cycle for f in findings} == {0, 1, 2}
    assert all(f.issue_type == "unsupported" for f in findings)
    latest = [f for f in findings if f.cycle == 2]
    assert len(latest) == 3
    assert all(f.status == "unresolved" for f in latest)
    by_id = {c.claim_id: c for c in result.classifications}
    assert by_id["cl_verified"].classification == "verified"
    assert by_id["cl_verified"].verification_status == "verified"
    for claim in (estimate, assumption, unknown):
        assert by_id[claim.claim_id].classification == claim.classification
        assert by_id[claim.claim_id].verification_status != "verified"
    for persisted in await harness.runtime.u3.list_claims(token):
        if persisted.classification != "verified":
            assert persisted.verification_status != "verified"
            assert "Basis:" in persisted.text
    view = await harness.runtime.u4.get_outcome_classification(token)
    assert view["outcome"] == OUTCOME_COMPLETED_WITH_LIMITATIONS


async def test_given_blocked_source_or_conflicting_evidence_when_audited_then_completed_with_limitations_not_completed(
    harness: Harness,
) -> None:
    """AC3.2.3/AC3.4.2/FR10: remaining blocked-source limitations and conflicts yield COMPLETED_WITH_LIMITATIONS."""
    token = await create_run_token(harness.client)
    records = await _register_sources(harness, token, count=12)
    await _seed_worker_pair(
        harness,
        token,
        [r.evidence_id for r in records],
        market_status="partial",
        market_error="Some market sources were blocked or unavailable.",
    )
    await harness.runtime.u3.registry.propose_claim(
        run_id=token,
        claim_id="cl_verified",
        text="Verified finding supported by traceable evidence.",
        classification="verified",
        supporting_evidence_ids=[records[0].evidence_id],
    )
    result = await harness.runtime.u4.audit(token, harness.runtime.event_sink)
    assert result.needs_rework is False
    assert result.outcome_recommendation == OUTCOME_COMPLETED_WITH_LIMITATIONS
    assert result.decision is not None
    assert result.decision.limitations_notice is not None
    assert await harness.runtime.u4.list_rework_cycles(token) == []

    token2 = await _seed_run_row(harness, label="conflict-run")
    records2 = await _register_sources(harness, token2, count=12)
    await _seed_worker_pair(harness, token2, [r.evidence_id for r in records2])
    await harness.runtime.repos.evidence.update_evidence_conflict_status(
        records2[1].evidence_id, "conflicting"
    )
    await harness.runtime.u3.registry.propose_claim(
        run_id=token2,
        claim_id="cl_verified_2",
        text="Verified finding supported by traceable evidence.",
        classification="verified",
        supporting_evidence_ids=[records2[0].evidence_id],
    )
    result2 = await harness.runtime.u4.audit(token2, harness.runtime.event_sink)
    assert result2.needs_rework is False
    assert result2.outcome_recommendation == OUTCOME_COMPLETED_WITH_LIMITATIONS
    assert result2.decision is not None
    assert result2.decision.limitations_notice is not None


async def test_given_u4_runs_with_findings_and_cycles_when_deleted_then_only_that_run_is_removed_idempotently(
    harness: Harness,
) -> None:
    """AC4.4.3/FR20/BR3.1/C-20: U4 deleteByRun removes only that run's findings/cycles idempotently."""
    target = await create_run_token(harness.client)
    other = await _seed_run_row(harness, label="deletion-other-run")
    for token in (target, other):
        records = await _register_sources(harness, token, count=12)
        await _seed_worker_pair(harness, token, [r.evidence_id for r in records])
        await harness.runtime.u3.registry.propose_claim(
            run_id=token,
            claim_id=stable_id("cl_unsupported", token),
            text="Unsupported estimate without evidence.",
            classification="estimate",
            basis="Evidence is incomplete.",
        )
        first = await harness.runtime.u4.audit(token, harness.runtime.event_sink)
        assert first.needs_rework is True
        assert await harness.runtime.u4.list_findings(token)
        assert len(await harness.runtime.u4.list_rework_cycles(token)) == 1

    result = await harness.runtime.u4.delete_by_run(target)
    assert result.unit == "U4-EvidenceAuditor"
    assert result.complete is True
    assert set(result.deleted_categories) == {"audit_findings", "rework_cycles"}
    assert result.remaining_categories == []
    assert result.error is None
    assert await harness.runtime.u4.list_findings(target) == []
    assert await harness.runtime.u4.list_rework_cycles(target) == []
    assert await harness.runtime.u4.list_findings(other)
    assert len(await harness.runtime.u4.list_rework_cycles(other)) == 1

    repeated = await harness.runtime.u4.delete_by_run(target)
    assert repeated.complete is True
    assert repeated.remaining_categories == []
