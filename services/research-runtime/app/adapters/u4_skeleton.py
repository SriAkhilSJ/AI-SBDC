"""Minimal real U4 EvidenceAuditor skeleton adapter (C-07, C-08, C-16, C-20).

Rationale: the Auditor is deterministic, evidence-aware application logic (not
an external double): it raises findings for unsupported/weak/conflicting or
provenance-failed claims, persists at most two rework cycles, never labels an
unsupported claim verified, and recommends outcomes using the fixed BR2.3
precedence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.adapters.u3_skeleton import U3Workers, _provenance_ok, stable_id
from app.domain.clock import Clock, SystemClock
from app.domain.entities import (
    AuditFinding,
    Claim,
    ClaimEvidenceLink,
    DeletionResult,
    EvidenceRecord,
    ReworkCycle,
)
from app.domain.outcomes import (
    OUTCOME_COMPLETED_WITH_LIMITATIONS,
    OUTCOME_STOPPED_WITH_LIMITATIONS,
    OutcomeDecision,
    decide_outcome,
    is_classifiable_unsupported,
)
from app.domain.payloads import auditor_payload
from app.persistence.repositories import AuditRepository

ALLOWED_ISSUE_TYPES = (
    "unsupported",
    "weak_support",
    "conflicting",
    "provenance_failure",
)


@dataclass
class ClaimClassificationResult:
    claim_id: str
    text: str
    classification: str
    verification_status: str
    evidence_ids: list[str] = field(default_factory=list)
    finding_ids: list[str] = field(default_factory=list)


@dataclass
class AuditResult:
    run_id: str
    outcome_recommendation: str
    cycle_count: int
    classifications: list[ClaimClassificationResult]
    findings: list[AuditFinding]
    critical_failure: bool
    summary: str
    needs_rework: bool = False
    decision: OutcomeDecision | None = None


@dataclass
class _ClaimIssue:
    issue_type: str
    required_evidence: str
    critical: bool
    classifiable: bool


def _evaluate_claim(
    claim: Claim,
    links: list[ClaimEvidenceLink],
    evidence_map: dict[str, EvidenceRecord],
) -> _ClaimIssue | None:
    claim_links = [link for link in links if link.claim_id == claim.claim_id]
    supports = [link for link in claim_links if link.relationship_type == "supports"]
    contradicts = [
        link for link in claim_links if link.relationship_type == "contradicts"
    ]
    linked_ids = {link.evidence_id for link in claim_links}
    provenance_failed = False
    for evidence_id in linked_ids:
        record = evidence_map.get(evidence_id)
        if record is None or not _provenance_ok(record):
            provenance_failed = True
            break
    if provenance_failed:
        return _ClaimIssue(
            issue_type="provenance_failure",
            required_evidence="Traceable evidence provenance (source URL, dedup and independence keys).",
            critical=True,
            classifiable=False,
        )
    independent_supports = [
        link for link in supports if link.independence_assessment == "independent"
    ]
    classification = claim.classification
    if classification == "verified":
        if not supports:
            return _ClaimIssue(
                issue_type="unsupported",
                required_evidence="Traceable supporting evidence for this verified claim.",
                critical=True,
                classifiable=False,
            )
        if contradicts:
            return _ClaimIssue(
                issue_type="conflicting",
                required_evidence="Resolution of conflicting evidence for this verified claim.",
                critical=True,
                classifiable=False,
            )
        if not independent_supports:
            return _ClaimIssue(
                issue_type="weak_support",
                required_evidence="Independent corroborating evidence beyond repeated copies.",
                critical=False,
                classifiable=False,
            )
        return None
    # Non-verified classifications are explicitly disclosed when they carry a basis.
    if not supports:
        classifiable = is_classifiable_unsupported(
            classification, claim.verification_status, claim.text
        )
        return _ClaimIssue(
            issue_type="unsupported",
            required_evidence="Traceable supporting evidence or an explicit limitation basis.",
            critical=not classifiable,
            classifiable=classifiable,
        )
    if contradicts:
        classifiable = is_classifiable_unsupported(
            classification, claim.verification_status, claim.text
        )
        return _ClaimIssue(
            issue_type="conflicting",
            required_evidence="Resolution of conflicting evidence for this material claim.",
            critical=not classifiable,
            classifiable=classifiable,
        )
    return None


class EvidenceAuditor:
    """U4 Auditor/outcome-recommendation adapter over the U3 EvidenceReadPort."""

    def __init__(
        self,
        db: Any,
        *,
        evidence_port: U3Workers,
        clock: Clock | None = None,
        event_sink: Any = None,
        audit_repo: AuditRepository | None = None,
    ) -> None:
        self._db = db
        self._evidence_port = evidence_port
        self._clock: Clock = clock or SystemClock()
        self._event_sink = event_sink
        self._repo = audit_repo or AuditRepository(db)

    async def _cycles(self, run_id: str) -> list[ReworkCycle]:
        return await self._repo.list_rework_cycles(run_id)

    async def _findings(self, run_id: str) -> list[AuditFinding]:
        return await self._repo.list_findings_by_run(run_id)

    async def _build_classifications(
        self,
        run_id: str,
        claims: list[Claim],
        links: list[ClaimEvidenceLink],
        findings: list[AuditFinding],
    ) -> list[ClaimClassificationResult]:
        results: list[ClaimClassificationResult] = []
        for claim in claims:
            evidence_ids: list[str] = []
            for link in links:
                if (
                    link.claim_id == claim.claim_id
                    and link.evidence_id not in evidence_ids
                ):
                    evidence_ids.append(link.evidence_id)
            finding_ids = [
                finding.finding_id
                for finding in findings
                if finding.claim_id == claim.claim_id
            ]
            results.append(
                ClaimClassificationResult(
                    claim_id=claim.claim_id,
                    text=claim.text,
                    classification=claim.classification,
                    verification_status=claim.verification_status,
                    evidence_ids=evidence_ids,
                    finding_ids=finding_ids,
                )
            )
        return results

    async def _compute_recommendation(
        self,
        run_id: str,
        *,
        claims: list[Claim],
        issues: dict[str, tuple[_ClaimIssue, AuditFinding]],
    ) -> OutcomeDecision:
        worker_summary = await self._evidence_port.read_worker_summary(run_id)
        missing_capabilities: list[str] = []
        for summary in (worker_summary.market, worker_summary.competitor):
            if not summary.usable_evidence:
                missing_capabilities.append(summary.capability)
        evidence_summary = await self._evidence_port.get_evidence_summary(run_id)
        distinct_sources = int(evidence_summary["distinct_source_count"])
        critical_any = any(issue.critical for issue, _ in issues.values())
        provenance_any = any(
            issue.issue_type == "provenance_failure" for issue, _ in issues.values()
        )
        unresolved_material_gaps = bool(issues)
        classifiable_all = (
            all(issue.classifiable for issue, _ in issues.values()) and not critical_any
        )
        return decide_outcome(
            technical_failure=False,
            critical_unsupportable=critical_any and not provenance_any,
            provenance_failure=provenance_any,
            missing_mandatory_capabilities=missing_capabilities,
            distinct_source_count=distinct_sources,
            unresolved_material_gaps=unresolved_material_gaps,
            remaining_unsupported_classifiable=classifiable_all,
            report_criteria_pass=bool(claims),
        )

    async def audit(self, run_id: str, event_sink: Any = None) -> AuditResult:
        sink = event_sink or self._event_sink
        if sink is None:
            raise RuntimeError("EventSink is required for audit")
        data = await self._evidence_port.get_claims_with_evidence(run_id)
        claims: list[Claim] = data["claims"]
        evidence: list[EvidenceRecord] = data["evidence"]
        links: list[ClaimEvidenceLink] = data["links"]
        evidence_map = {record.evidence_id: record for record in evidence}
        cycles = await self._cycles(run_id)
        current_cycle = min(len(cycles), 2)
        existing_findings = await self._findings(run_id)
        existing_by_id = {finding.finding_id: finding for finding in existing_findings}

        await sink.append(
            run_id,
            "auditor_started",
            auditor_payload(
                cycle=current_cycle,
                state="checking",
                summary="Auditing material claims against collected evidence.",
            ),
        )

        issues: dict[str, tuple[_ClaimIssue, AuditFinding]] = {}
        for claim in claims:
            issue = _evaluate_claim(claim, links, evidence_map)
            if issue is None:
                continue
            finding_id = stable_id(
                "af", run_id, claim.claim_id, str(current_cycle), issue.issue_type
            )
            finding = existing_by_id.get(finding_id)
            if finding is None:
                finding = await self._repo.create_finding(
                    AuditFinding(
                        finding_id=finding_id,
                        run_id=run_id,
                        claim_id=claim.claim_id,
                        cycle=current_cycle,
                        issue_type=issue.issue_type,
                        required_evidence=issue.required_evidence,
                        created_at=self._clock.now_utc(),
                        severity="material",
                        status="open",
                    )
                )
            issues[claim.claim_id] = (issue, finding)

        # Close historical open findings as resolved/unresolved against current state.
        for finding in existing_findings:
            if finding.cycle < current_cycle and finding.status == "open":
                new_status = "unresolved" if finding.claim_id in issues else "resolved"
                await self._repo.update_finding_status(finding.finding_id, new_status)

        needs_rework = bool(issues) and current_cycle < 2
        if needs_rework:
            critical_any = any(issue.critical for issue, _ in issues.values())
            # Complete any previous open rework cycle before requesting the next one.
            if cycles and cycles[-1].completed_at is None:
                previous_outcome = (
                    "stopped"
                    if critical_any
                    else ("unresolved" if issues else "resolved")
                )
                await self._repo.complete_rework_cycle(
                    cycles[-1].rework_id,
                    previous_outcome,
                    self._clock.now_utc(),
                )
            new_cycle_number = current_cycle + 1
            existing_cycle = next(
                (cycle for cycle in cycles if cycle.cycle_number == new_cycle_number),
                None,
            )
            if existing_cycle is None:
                await self._repo.create_rework_cycle(
                    ReworkCycle(
                        rework_id=stable_id("rw", run_id, str(new_cycle_number)),
                        run_id=run_id,
                        cycle_number=new_cycle_number,
                        started_at=self._clock.now_utc(),
                        completed_at=None,
                        outcome=None,
                    )
                )
            await sink.append(
                run_id,
                "auditor_rework",
                auditor_payload(
                    cycle=new_cycle_number,
                    state="rework",
                    summary="Bounded rework requested for material evidence findings.",
                    findings=[finding for _, finding in issues.values()],
                ),
            )
            findings_now = await self._findings(run_id)
            cycles_now = await self._cycles(run_id)
            recommendation = (
                OUTCOME_STOPPED_WITH_LIMITATIONS
                if critical_any
                else OUTCOME_COMPLETED_WITH_LIMITATIONS
            )
            return AuditResult(
                run_id=run_id,
                outcome_recommendation=recommendation,
                cycle_count=max((c.cycle_number for c in cycles_now), default=0),
                classifications=await self._build_classifications(
                    run_id, claims, links, findings_now
                ),
                findings=findings_now,
                critical_failure=critical_any,
                summary="Bounded rework requested for material evidence findings.",
                needs_rework=True,
            )

        # Final audit pass: mark current-cycle findings unresolved; close open rework cycle.
        for issue, finding in issues.values():
            if finding.status == "open":
                await self._repo.update_finding_status(finding.finding_id, "unresolved")
        critical_any = any(issue.critical for issue, _ in issues.values())
        cycles_now = await self._cycles(run_id)
        latest_cycle = cycles_now[-1] if cycles_now else None
        if latest_cycle is not None and latest_cycle.completed_at is None:
            if critical_any:
                outcome = "stopped"
            elif issues:
                outcome = "unresolved"
            else:
                outcome = "resolved"
            await self._repo.complete_rework_cycle(
                latest_cycle.rework_id, outcome, self._clock.now_utc()
            )
            cycles_now = await self._cycles(run_id)
        decision = await self._compute_recommendation(
            run_id, claims=claims, issues=issues
        )
        recommendation = decision.outcome
        findings_now = await self._findings(run_id)
        auditor_state = (
            "stopped"
            if recommendation in (OUTCOME_STOPPED_WITH_LIMITATIONS, "FAILED")
            else "resolved"
        )
        summary = (
            "Audit completed with unresolved material gaps."
            if issues
            else "Audit completed with no unresolved material gaps."
        )
        await sink.append(
            run_id,
            "auditor_completed",
            auditor_payload(
                cycle=current_cycle,
                state=auditor_state,
                summary=summary,
                findings=findings_now,
            ),
        )
        return AuditResult(
            run_id=run_id,
            outcome_recommendation=recommendation,
            cycle_count=max((c.cycle_number for c in cycles_now), default=0),
            classifications=await self._build_classifications(
                run_id, claims, links, findings_now
            ),
            findings=findings_now,
            critical_failure=critical_any,
            summary=summary,
            needs_rework=False,
            decision=decision,
        )

    async def get_outcome_classification(self, run_id: str) -> dict[str, Any]:
        data = await self._evidence_port.get_claims_with_evidence(run_id)
        findings = await self._findings(run_id)
        classifications = await self._build_classifications(
            run_id, data["claims"], data["links"], findings
        )
        return {
            "outcome": None,
            "classifications": classifications,
            "findings": findings,
        }

    async def list_findings(self, run_id: str) -> list[AuditFinding]:
        return await self._findings(run_id)

    async def list_rework_cycles(self, run_id: str) -> list[ReworkCycle]:
        return await self._cycles(run_id)

    async def delete_by_run(self, run_id: str, conn: Any = None) -> DeletionResult:
        deleted: list[str] = []
        remaining: list[str] = []
        for name, operation in (
            ("audit_findings", self._repo.delete_findings),
            ("rework_cycles", self._repo.delete_rework_cycles),
        ):
            try:
                async with self._db.transaction():
                    await operation(run_id, conn=conn)
                deleted.append(name)
            except Exception:
                remaining.append(name)
        return DeletionResult(
            unit="U4-EvidenceAuditor",
            deleted_categories=deleted,
            remaining_categories=remaining,
            complete=not remaining,
            error="Some U4 categories could not be deleted." if remaining else None,
        )
