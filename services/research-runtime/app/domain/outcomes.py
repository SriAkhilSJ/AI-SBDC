"""Fixed terminal outcome precedence and claim classification boundaries (BR2.3, BR2.5, BR4.5).

Rationale: outcome decisions are pure functions so critical-unsupportable vs
unsupported-but-classifiable claim handling and failure metadata stay testable
and deterministic across orchestration and restart.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.state_machine import (
    ALLOWED_FAILURE_CODES,
    ALLOWED_FAILURE_STAGES,
    retry_allowed_for,
)

OUTCOME_COMPLETED = "COMPLETED"
OUTCOME_COMPLETED_WITH_LIMITATIONS = "COMPLETED_WITH_LIMITATIONS"
OUTCOME_STOPPED_WITH_LIMITATIONS = "STOPPED_WITH_LIMITATIONS"
OUTCOME_FAILED = "FAILED"

MIN_DISTINCT_SOURCES = 10

LIMITATIONS_NOTICE_COMPLETED_WITH_LIMITATIONS = (
    "This report includes limitations: some material claims are estimates, "
    "assumptions, or unknowns and are disclosed as such rather than verified findings."
)
LIMITATIONS_NOTICE_STOPPED = (
    "This research run stopped with limitations. No final report or PDF is available; "
    "only safely collected evidence and the stated limitation are shown."
)


@dataclass(frozen=True)
class OutcomeDecision:
    lifecycle_state: str
    outcome: str
    failure_code: str | None = None
    failure_stage: str | None = None
    failure_reason: str | None = None
    limitations_notice: str | None = None
    retry_allowed: bool = False


def has_stated_basis(text: str) -> bool:
    lowered = text.lower()
    markers = (
        "basis",
        "limitation",
        "because",
        "not verified",
        "assum",
        "estimat",
        "unknown",
    )
    return any(marker in lowered for marker in markers)


def is_classifiable_unsupported(
    classification: str, verification_status: str, text: str
) -> bool:
    """Unsupported claim explicitly recorded as estimate/assumption/unknown with basis."""

    return (
        classification in ("estimate", "assumption", "unknown")
        and verification_status != "verified"
        and bool(text.strip())
        and has_stated_basis(text)
    )


def classify_claim_gap(
    *,
    classification: str,
    verification_status: str,
    supporting_count: int,
    text: str,
    provenance_failed: bool = False,
) -> str:
    """Return 'supported', 'classifiable', or 'critical' for one material claim."""

    if provenance_failed:
        return "critical"
    if (
        classification == "verified"
        and verification_status == "verified"
        and supporting_count >= 1
    ):
        return "supported"
    if classification == "verified" and supporting_count == 0:
        return "critical"
    if is_classifiable_unsupported(classification, verification_status, text):
        return "classifiable"
    return "critical"


def _safe_code(code: str | None) -> str:
    return code if code and code in ALLOWED_FAILURE_CODES else "internal_error"


def _safe_stage(stage: str | None, default: str = "auditing") -> str:
    return stage if stage and stage in ALLOWED_FAILURE_STAGES else default


def decide_outcome(
    *,
    technical_failure: bool = False,
    technical_code: str | None = None,
    technical_stage: str | None = "auditing",
    technical_reason: str | None = None,
    critical_unsupportable: bool = False,
    provenance_failure: bool = False,
    missing_mandatory_capabilities: list[str] | None = None,
    permanent_provider_outage: bool = False,
    distinct_source_count: int = 0,
    unresolved_material_gaps: bool = False,
    remaining_unsupported_classifiable: bool = True,
    report_criteria_pass: bool = True,
) -> OutcomeDecision:
    """Apply the fixed BR2.3/BR2.5 outcome precedence."""

    if technical_failure:
        stage = _safe_stage(technical_stage, "auditing")
        return OutcomeDecision(
            lifecycle_state="failed",
            outcome=OUTCOME_FAILED,
            failure_code=_safe_code(technical_code or "internal_error"),
            failure_stage=stage,
            failure_reason=technical_reason
            or "A technical runtime failure prevented a defensible outcome.",
            limitations_notice=None,
            retry_allowed=retry_allowed_for("failed", stage),
        )

    missing = list(missing_mandatory_capabilities or [])
    if missing or permanent_provider_outage:
        return OutcomeDecision(
            lifecycle_state="stopped_with_limitations",
            outcome=OUTCOME_STOPPED_WITH_LIMITATIONS,
            failure_code="provider_unavailable",
            failure_stage="execution",
            failure_reason=(
                "A mandatory research capability could not return usable evidence "
                "because the approved provider was unavailable."
            ),
            limitations_notice=LIMITATIONS_NOTICE_STOPPED,
            retry_allowed=False,
        )

    if critical_unsupportable or provenance_failure:
        return OutcomeDecision(
            lifecycle_state="stopped_with_limitations",
            outcome=OUTCOME_STOPPED_WITH_LIMITATIONS,
            failure_code="source_blocked",
            failure_stage="auditing",
            failure_reason=(
                "A material claim could not be supported by traceable evidence and "
                "could not be truthfully reclassified."
            ),
            limitations_notice=LIMITATIONS_NOTICE_STOPPED,
            retry_allowed=False,
        )

    if distinct_source_count < MIN_DISTINCT_SOURCES:
        return OutcomeDecision(
            lifecycle_state="stopped_with_limitations",
            outcome=OUTCOME_STOPPED_WITH_LIMITATIONS,
            failure_code="source_blocked",
            failure_stage="auditing",
            failure_reason=(
                "Fewer than 10 distinct traceable sources were available for a "
                "defensible report."
            ),
            limitations_notice=LIMITATIONS_NOTICE_STOPPED,
            retry_allowed=False,
        )

    if unresolved_material_gaps and not remaining_unsupported_classifiable:
        return OutcomeDecision(
            lifecycle_state="stopped_with_limitations",
            outcome=OUTCOME_STOPPED_WITH_LIMITATIONS,
            failure_code="source_blocked",
            failure_stage="auditing",
            failure_reason=(
                "Unresolved material evidence gaps prevent a defensible report."
            ),
            limitations_notice=LIMITATIONS_NOTICE_STOPPED,
            retry_allowed=False,
        )

    if not report_criteria_pass:
        return OutcomeDecision(
            lifecycle_state="stopped_with_limitations",
            outcome=OUTCOME_STOPPED_WITH_LIMITATIONS,
            failure_code="source_blocked",
            failure_stage="reporting",
            failure_reason="A defensible report could not be composed from the available evidence.",
            limitations_notice=LIMITATIONS_NOTICE_STOPPED,
            retry_allowed=False,
        )

    if not unresolved_material_gaps:
        return OutcomeDecision(
            lifecycle_state="completed",
            outcome=OUTCOME_COMPLETED,
        )

    return OutcomeDecision(
        lifecycle_state="completed_with_limitations",
        outcome=OUTCOME_COMPLETED_WITH_LIMITATIONS,
        limitations_notice=LIMITATIONS_NOTICE_COMPLETED_WITH_LIMITATIONS,
    )
