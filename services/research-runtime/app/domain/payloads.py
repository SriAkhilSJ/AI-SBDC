"""Canonical RunEvent payload builders matching C-01/S-02 schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.domain.entities import (
    AuditFinding,
    Claim,
    EvidenceRecord,
    PlanTask,
    Report,
    ReportSection,
    ResearchPlan,
    RunEvent,
)


def iso(dt: datetime) -> str:
    return dt.isoformat()


def status_payload(
    lifecycle_state: str, history_status: str, summary: str | None = None
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "lifecycle_state": lifecycle_state,
        "history_status": history_status,
    }
    if summary is not None:
        payload["summary"] = summary
    return payload


def plan_task_payload(task: PlanTask) -> dict[str, Any]:
    return {
        "plan_task_id": task.plan_task_id,
        "title": task.title,
        "description": task.description,
        "capability": task.capability,
        "sequence": task.sequence,
    }


def plan_payload(plan: ResearchPlan, tasks: list[PlanTask]) -> dict[str, Any]:
    return {
        "lifecycle_state": "awaiting_approval",
        "history_status": "Awaiting approval",
        "plan_version": plan.plan_version,
        "tasks": [plan_task_payload(task) for task in tasks],
    }


def approval_payload(
    *,
    decision: str,
    decided_at: datetime,
    plan_version: int,
    lifecycle_state: str,
    history_status: str,
) -> dict[str, Any]:
    return {
        "decision": decision,
        "decided_at": iso(decided_at),
        "plan_version": plan_version,
        "lifecycle_state": lifecycle_state,
        "history_status": history_status,
    }


def planning_failed_payload(
    message: str, *, retryable: bool = False, retry_allowed: bool = True
) -> dict[str, Any]:
    return {
        "lifecycle_state": "failed",
        "history_status": "Failed",
        "failure_code": "plan_failed",
        "message": message,
        "retryable": retryable,
        "retry_allowed": retry_allowed,
    }


def research_activity_payload(
    stage: str, summary: str, status: str | None = None
) -> dict[str, Any]:
    payload: dict[str, Any] = {"stage": stage, "summary": summary}
    if status is not None:
        payload["status"] = status
    return payload


def tool_payload(
    *,
    invocation_id: str,
    tool_name: str,
    status: str,
    summary: str | None = None,
    output_delta: str | None = None,
    error: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "invocation_id": invocation_id,
        "tool_name": tool_name,
        "status": status,
    }
    if summary is not None:
        payload["summary"] = summary
    if output_delta is not None:
        payload["output_delta"] = output_delta
    if error is not None:
        payload["error"] = error
    return payload


def evidence_payload(record: EvidenceRecord) -> dict[str, Any]:
    return {
        "evidence_id": record.evidence_id,
        "source_url": record.source_url,
        "source_title": record.source_title,
        "retrieved_at": iso(record.retrieved_at),
        "excerpt": record.excerpt,
        "conflict_status": record.conflict_status,
    }


def auditor_payload(
    *,
    cycle: int,
    state: str,
    summary: str | None = None,
    findings: list[AuditFinding] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"cycle": cycle, "max_cycles": 2, "state": state}
    if summary is not None:
        payload["summary"] = summary
    if findings:
        payload["findings"] = [
            {
                "finding_id": finding.finding_id,
                "claim_id": finding.claim_id,
                "issue_type": finding.issue_type,
                "required_evidence": finding.required_evidence,
            }
            for finding in findings
        ]
    return payload


def report_section_payload(
    *,
    report_id: str,
    section_id: str,
    section_type: str,
    content_delta: str,
    citation_evidence_ids: list[str],
) -> dict[str, Any]:
    return {
        "report_id": report_id,
        "section_id": section_id,
        "section_type": section_type,
        "content_delta": content_delta,
        "citation_evidence_ids": list(citation_evidence_ids),
    }


def report_completed_payload(
    report: Report, sections: list[ReportSection]
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "report_id": report.report_id,
        "outcome": report.outcome,
        "generated_at": iso(report.generated_at),
        "sections": [
            {
                "section_id": section.section_id,
                "section_type": section.section_type,
                "content": section.content,
                "citation_evidence_ids": list(section.citation_evidence_ids),
            }
            for section in sections
        ],
    }
    if report.limitations_notice is not None:
        payload["limitations_notice"] = report.limitations_notice
    return payload


def outcome_payload(
    *,
    outcome: str,
    lifecycle_state: str,
    history_status: str,
    reason_code: str | None = None,
    message: str | None = None,
    limitations_notice: str | None = None,
    report_id: str | None = None,
    completion_duration_ms: int | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "outcome": outcome,
        "lifecycle_state": lifecycle_state,
        "history_status": history_status,
    }
    if reason_code is not None:
        payload["reason_code"] = reason_code
    if message is not None:
        payload["message"] = message
    if limitations_notice is not None:
        payload["limitations_notice"] = limitations_notice
    if report_id is not None:
        payload["report_id"] = report_id
    if completion_duration_ms is not None:
        payload["completion_duration_ms"] = completion_duration_ms
    return payload


def event_to_sse_data(event: RunEvent) -> str:
    """Serialize RunEvent JSON around the stored payload_summary unchanged."""

    import json

    head = {
        "run_id": event.run_id,
        "sequence": event.sequence,
        "event_type": event.event_type,
        "timestamp": iso(event.timestamp),
    }
    if event.tool_invocation_id is not None:
        head["tool_invocation_id"] = event.tool_invocation_id
    prefix = json.dumps(head, separators=(",", ":"))[:-1]
    return prefix + ',"payload":' + event.payload_summary + "}"


def evidence_supported_claim_ids(links: list[Any]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for link in links:
        result.setdefault(link.evidence_id, [])
        if link.claim_id not in result[link.evidence_id]:
            result[link.evidence_id].append(link.claim_id)
    return result


def claim_payload(claim: Claim) -> dict[str, Any]:
    return {
        "claim_id": claim.claim_id,
        "text": claim.text,
        "classification": claim.classification,
        "verification_status": claim.verification_status,
    }
