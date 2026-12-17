"""Durable entity dataclasses matching entities.md field lists exactly."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class ResearchRun:
    run_id: str
    idea_text: str
    objectives: str
    constraints: str
    place: str
    created_at: datetime
    updated_at: datetime
    lifecycle_state: str = "submitted"
    history_status: str = "Planning"
    approved_plan_version: int | None = None
    report_id: str | None = None
    outcome: str | None = None
    failure_code: str | None = None
    failure_stage: str | None = None
    failure_reason: str | None = None
    retry_allowed: bool = False
    limitations_notice: str | None = None
    deletion_state: str = "none"
    completion_duration_ms: int | None = None
    completed_at: datetime | None = None
    retry_of_run_id: str | None = None


@dataclass
class ApprovalDecision:
    approval_id: str
    run_id: str
    decision: str
    decided_at: datetime
    plan_version: int


@dataclass
class WorkflowCheckpoint:
    checkpoint_id: str
    run_id: str
    thread_id: str
    checkpoint_sequence: int
    step: str
    state_ref: str
    created_at: datetime
    completed_steps: list[str] = field(default_factory=list)


@dataclass
class RunEvent:
    event_id: str
    run_id: str
    sequence: int
    event_type: str
    timestamp: datetime
    payload_summary: str
    tool_invocation_id: str | None = None


@dataclass
class IdempotencyRecord:
    idempotency_id: str
    operation: str
    run_id: str | None
    idempotency_key: str
    request_fingerprint: str
    response_status: int
    response_body_ref: str
    created_at: datetime
    expires_at: datetime


@dataclass
class RunDeletionRecord:
    deletion_id: str
    capability_digest: str
    run_id: str | None
    state: str
    deleted_categories: list[str]
    remaining_categories: list[str]
    delete_idempotency_key: str | None
    started_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None
    purge_after: datetime | None = None


@dataclass
class ResearchPlan:
    plan_id: str
    run_id: str
    plan_version: int
    status: str
    created_at: datetime


@dataclass
class PlanTask:
    plan_task_id: str
    plan_id: str
    title: str
    description: str
    capability: str
    sequence: int
    status: str = "pending"


@dataclass
class WorkerExecution:
    execution_id: str
    run_id: str
    plan_task_id: str
    status: str
    attempt: int = 1
    error: str | None = None
    evidence_record_ids: list[str] = field(default_factory=list)
    retry_state: str = "none"
    started_at: datetime | None = None
    finished_at: datetime | None = None


@dataclass
class ToolInvocation:
    invocation_id: str
    run_id: str
    tool_name: str
    status: str
    started_at: datetime | None = None
    finished_at: datetime | None = None
    summary: str | None = None
    error: str | None = None


@dataclass
class EvidenceRecord:
    evidence_id: str
    run_id: str
    source_url: str
    source_title: str
    retrieved_at: datetime
    excerpt: str
    dedup_key: str
    independence_key: str
    source_type: str | None = None
    raw_excerpt: str | None = None
    metadata: dict[str, Any] | None = None
    conflict_status: str = "none"


@dataclass
class Claim:
    claim_id: str
    run_id: str
    text: str
    classification: str = "unknown"
    verification_status: str = "unsupported"


@dataclass
class ClaimEvidenceLink:
    link_id: str
    run_id: str
    claim_id: str
    evidence_id: str
    relationship_type: str
    independence_assessment: str


@dataclass
class AuditFinding:
    finding_id: str
    run_id: str
    claim_id: str
    cycle: int
    issue_type: str
    required_evidence: str
    created_at: datetime
    severity: str = "material"
    status: str = "open"


@dataclass
class ReworkCycle:
    rework_id: str
    run_id: str
    cycle_number: int
    started_at: datetime
    completed_at: datetime | None = None
    outcome: str | None = None


@dataclass
class Report:
    report_id: str
    run_id: str
    outcome: str
    generated_at: datetime
    limitations_notice: str | None = None


@dataclass
class ReportSection:
    section_id: str
    report_id: str
    section_type: str
    content: str
    citation_evidence_ids: list[str] = field(default_factory=list)


@dataclass
class PdfExport:
    export_id: str
    report_id: str
    filename: str
    status: str
    generated_at: datetime


@dataclass
class DeletionResult:
    unit: str
    deleted_categories: list[str]
    remaining_categories: list[str]
    complete: bool
    error: str | None = None
