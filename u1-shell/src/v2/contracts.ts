// V2 Research Desk contracts (C-01/S-01 + C-01/S-02, contract-summary.md).
// Local Zod schemas because @sbdc/contracts is the preserved V1 contract
// package owned outside U6; no V1 schema is modified or removed.
import { z } from "zod";

export const LIFECYCLE_STATES = [
  "submitted",
  "planning",
  "awaiting_approval",
  "rejected",
  "executing",
  "auditing",
  "reworking",
  "completed",
  "completed_with_limitations",
  "stopped_with_limitations",
  "failed",
] as const;

export const HISTORY_STATUSES = [
  "Planning",
  "Awaiting approval",
  "In progress",
  "Completed",
  "Completed with limitations",
  "Stopped with limitations",
  "Rejected",
  "Failed",
] as const;

export const OUTCOMES = [
  "COMPLETED",
  "COMPLETED_WITH_LIMITATIONS",
  "STOPPED_WITH_LIMITATIONS",
  "FAILED",
] as const;

export const EVENT_TYPES = [
  "run_created",
  "planning_started",
  "plan_ready",
  "plan_approved",
  "run_rejected",
  "plan_failed",
  "research_started",
  "research_activity",
  "message_start",
  "message_delta",
  "message_complete",
  "tool_queued",
  "tool_started",
  "tool_output_delta",
  "tool_completed",
  "tool_failed",
  "evidence_discovered",
  "auditor_started",
  "auditor_rework",
  "auditor_completed",
  "report_section_delta",
  "report_completed",
  "run_completed",
  "run_stopped",
  "run_failed",
] as const;

export const TERMINAL_EVENT_TYPES = [
  "plan_failed",
  "run_rejected",
  "run_completed",
  "run_stopped",
  "run_failed",
] as const;

export const SECTION_TYPES = [
  "verified_findings",
  "estimates",
  "assumptions",
  "unknowns_limitations",
] as const;

export const SECTION_TITLES: Record<SectionType, string> = {
  verified_findings: "Verified findings",
  estimates: "Estimates",
  assumptions: "Assumptions",
  unknowns_limitations: "Unknowns & limitations",
};

export const LifecycleStateSchema = z.enum(LIFECYCLE_STATES);
export const HistoryStatusSchema = z.enum(HISTORY_STATUSES);
export const OutcomeSchema = z.enum(OUTCOMES);
export const SectionTypeSchema = z.enum(SECTION_TYPES);

export const PlanTaskViewSchema = z.object({
  plan_task_id: z.string().min(1),
  title: z.string().min(1),
  description: z.string(),
  capability: z.enum(["market_intelligence", "competitor_intelligence"]),
  sequence: z.number().int().min(1),
});

export const PlanViewSchema = z.object({
  plan_version: z.number().int().min(1),
  status: z.enum(["awaiting_approval", "approved", "rejected"]),
  tasks: z.array(PlanTaskViewSchema).min(1),
});

export const ApprovalViewSchema = z.object({
  decision: z.enum(["approved", "rejected"]),
  decided_at: z.string(),
  plan_version: z.number().int().min(1),
});

export const AuditorFindingSchema = z.object({
  finding_id: z.string(),
  claim_id: z.string(),
  issue_type: z.string(),
  required_evidence: z.string(),
});

export const AuditorViewSchema = z.object({
  cycle: z.number().int().min(0).max(2),
  max_cycles: z.literal(2),
  state: z.enum(["checking", "rework", "resolved", "stopped"]),
  summary: z.string().optional(),
  findings: z.array(AuditorFindingSchema).optional(),
});

export const RunInputsSchema = z.object({
  idea: z.string(),
  objectives: z.string().optional(),
  constraints: z.string().optional(),
  place: z.string().optional(),
});

export const RunStateSchema = z.object({
  lifecycle_state: LifecycleStateSchema,
  history_status: HistoryStatusSchema,
  outcome: OutcomeSchema.optional(),
  failure_code: z.string().optional(),
  failure_reason: z.string().optional(),
  limitations_notice: z.string().optional(),
  inputs: RunInputsSchema,
  plan: PlanViewSchema.optional(),
  approval: ApprovalViewSchema.optional(),
  auditor: AuditorViewSchema.optional(),
  active: z.boolean(),
  retry_allowed: z.boolean(),
  report_available: z.boolean(),
  pdf_export_eligible: z.boolean(),
  created_at: z.string(),
  updated_at: z.string(),
  completed_at: z.string().optional(),
  completion_duration_ms: z.number().int().min(0).optional(),
});

export const CreateRunRequestSchema = z.object({
  idea: z.string().min(1).max(4000),
  objectives: z.string().max(1000).optional(),
  constraints: z.string().max(2000).optional(),
  place: z.string().max(200).optional(),
});

export type CreateRunRequest = z.infer<typeof CreateRunRequestSchema>;

export const CreateRunResponseSchema = z.object({
  run_id: z.string().min(1),
  lifecycle_state: LifecycleStateSchema,
  history_status: HistoryStatusSchema,
  created_at: z.string(),
});

export type CreateRunResponse = z.infer<typeof CreateRunResponseSchema>;

export const RetryRunResponseSchema = z.object({
  run_id: z.string().min(1),
  lifecycle_state: LifecycleStateSchema,
  history_status: HistoryStatusSchema,
  created_at: z.string(),
  retry_of_failed_attempt: z.literal(true),
});

export type RetryRunResponse = z.infer<typeof RetryRunResponseSchema>;

export const ApprovalResultSchema = z.object({
  lifecycle_state: LifecycleStateSchema,
  history_status: HistoryStatusSchema,
  approval: ApprovalViewSchema,
});

export type ApprovalResult = z.infer<typeof ApprovalResultSchema>;

export const RejectResultSchema = z.object({
  lifecycle_state: LifecycleStateSchema,
  history_status: HistoryStatusSchema,
  approval: ApprovalViewSchema,
});

export type RejectResult = z.infer<typeof RejectResultSchema>;

export const ReportSectionSchema = z.object({
  section_id: z.string(),
  section_type: SectionTypeSchema,
  content: z.string(),
  citation_evidence_ids: z.array(z.string()),
});

export type ReportSection = z.infer<typeof ReportSectionSchema>;

export const ReportViewSchema = z.object({
  report_id: z.string().min(1),
  outcome: z.enum(["COMPLETED", "COMPLETED_WITH_LIMITATIONS"]),
  generated_at: z.string(),
  limitations_notice: z.string().optional(),
  sections: z.array(ReportSectionSchema).length(4),
});

export type ReportView = z.infer<typeof ReportViewSchema>;

export const EvidenceItemSchema = z.object({
  evidence_id: z.string(),
  source_url: z.string(),
  source_title: z.string(),
  retrieved_at: z.string(),
  excerpt: z.string(),
  raw_excerpt: z.string().optional(),
  metadata: z.record(z.unknown()).optional(),
  conflict_status: z.string(),
  supported_claim_ids: z.array(z.string()).optional(),
});

export type EvidenceItem = z.infer<typeof EvidenceItemSchema>;

export const EvidenceViewResponseSchema = z.object({
  items: z.array(EvidenceItemSchema),
  unresolved_gaps: z.array(z.string()).optional(),
});

export type EvidenceViewResponse = z.infer<typeof EvidenceViewResponseSchema>;

export const DeleteResultSchema = z.object({
  status: z.literal("deleted"),
  deleted_categories: z.array(z.string()),
  deleted_at: z.string(),
});

export type DeleteResult = z.infer<typeof DeleteResultSchema>;

export const ERROR_CODES = [
  "validation_error",
  "unauthorized_run",
  "not_found",
  "conflict",
  "invalid_state",
  "plan_version_conflict",
  "deletion_incomplete",
  "plan_failed",
  "provider_unavailable",
  "provider_timeout",
  "rate_limited",
  "source_blocked",
  "source_timeout",
  "pdf_unavailable",
  "internal_error",
] as const;

export const FieldErrorSchema = z.object({
  field: z.string(),
  code: z.enum(["required", "too_long", "place_required", "invalid"]),
  message: z.string(),
});

export const ErrorDetailSchema = z.object({
  code: z.string(),
  message: z.string(),
  retryable: z.boolean(),
  recovery_action: z
    .enum(["retry", "resume", "start_new_research", "review_evidence", "retry_delete", "check_configuration"])
    .optional(),
  fields: z.array(FieldErrorSchema).optional(),
});

export type ErrorDetail = z.infer<typeof ErrorDetailSchema>;

export const ErrorEnvelopeSchema = z.object({ error: ErrorDetailSchema });

// C-01/S-02 payload variants.
export const StatusPayloadSchema = z.object({
  lifecycle_state: LifecycleStateSchema,
  history_status: HistoryStatusSchema,
  summary: z.string().optional(),
});

export const PlanPayloadSchema = z.object({
  lifecycle_state: z.literal("awaiting_approval"),
  history_status: z.literal("Awaiting approval"),
  plan_version: z.number().int().min(1),
  tasks: z.array(PlanTaskViewSchema).min(1),
});

export const ApprovalPayloadSchema = z.object({
  decision: z.enum(["approved", "rejected"]),
  decided_at: z.string(),
  plan_version: z.number().int().min(1),
  lifecycle_state: z.enum(["executing", "rejected"]),
  history_status: z.enum(["In progress", "Rejected"]),
});

export const PlanningFailedPayloadSchema = z.object({
  lifecycle_state: z.literal("failed"),
  history_status: z.literal("Failed"),
  failure_code: z.literal("plan_failed"),
  message: z.string(),
  retryable: z.boolean(),
  retry_allowed: z.boolean(),
});

export const ResearchActivityPayloadSchema = z.object({
  stage: z.string(),
  summary: z.string(),
  status: z.enum(["queued", "running", "completed", "error"]).optional(),
});

export const MessagePayloadSchema = z.object({
  message_id: z.string(),
  delta: z.string().optional(),
  text: z.string().optional(),
  done: z.boolean(),
});

export const ToolPayloadSchema = z.object({
  invocation_id: z.string(),
  tool_name: z.string(),
  status: z.enum(["queued", "running", "completed", "error"]),
  summary: z.string().optional(),
  output_delta: z.string().optional(),
  error: ErrorDetailSchema.optional(),
});

export const EvidencePayloadSchema = z.object({
  evidence_id: z.string(),
  source_url: z.string(),
  source_title: z.string(),
  retrieved_at: z.string(),
  excerpt: z.string(),
  conflict_status: z.string().optional(),
});

export const AuditorPayloadSchema = z.object({
  cycle: z.number().int().min(0).max(2),
  max_cycles: z.literal(2),
  state: z.enum(["checking", "rework", "resolved", "stopped"]),
  summary: z.string().optional(),
  findings: z.array(AuditorFindingSchema).optional(),
});

export const ReportSectionPayloadSchema = z.object({
  report_id: z.string(),
  section_id: z.string(),
  section_type: SectionTypeSchema,
  content_delta: z.string(),
  citation_evidence_ids: z.array(z.string()).optional(),
});

export const ReportCompletedPayloadSchema = z.object({
  report_id: z.string(),
  outcome: z.enum(["COMPLETED", "COMPLETED_WITH_LIMITATIONS"]),
  generated_at: z.string(),
  limitations_notice: z.string().optional(),
  sections: z.array(ReportSectionSchema).length(4),
});

export const RunOutcomePayloadSchema = z.object({
  outcome: OutcomeSchema,
  lifecycle_state: z.enum(["completed", "completed_with_limitations", "stopped_with_limitations", "failed"]),
  history_status: z.enum(["Completed", "Completed with limitations", "Stopped with limitations", "Failed"]),
  reason_code: z.string().optional(),
  message: z.string().optional(),
  limitations_notice: z.string().optional(),
  report_id: z.string().optional(),
  completion_duration_ms: z.number().int().min(0).optional(),
});

export const RunEventSchema = z.object({
  run_id: z.string().min(1),
  sequence: z.number().int().min(1),
  event_type: z.enum(EVENT_TYPES),
  timestamp: z.string(),
  tool_invocation_id: z.string().optional(),
  payload: z.record(z.unknown()),
});

export type RunEvent = z.infer<typeof RunEventSchema>;
export type LifecycleState = z.infer<typeof LifecycleStateSchema>;
export type HistoryStatus = z.infer<typeof HistoryStatusSchema>;
export type Outcome = z.infer<typeof OutcomeSchema>;
export type SectionType = z.infer<typeof SectionTypeSchema>;
export type PlanTaskView = z.infer<typeof PlanTaskViewSchema>;
export type PlanView = z.infer<typeof PlanViewSchema>;
export type ApprovalView = z.infer<typeof ApprovalViewSchema>;
export type AuditorView = z.infer<typeof AuditorViewSchema>;
export type AuditorFinding = z.infer<typeof AuditorFindingSchema>;
export type RunState = z.infer<typeof RunStateSchema>;
export type ReportSectionView = z.infer<typeof ReportSectionSchema>;

export function isTerminalEvent(eventType: string): boolean {
  return (TERMINAL_EVENT_TYPES as readonly string[]).includes(eventType);
}

export function isActiveLifecycle(state: LifecycleState): boolean {
  return (
    state === "submitted" ||
    state === "planning" ||
    state === "awaiting_approval" ||
    state === "executing" ||
    state === "auditing" ||
    state === "reworking"
  );
}
