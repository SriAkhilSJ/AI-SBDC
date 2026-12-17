# Entities — u1-research-skeleton

Grounded in `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md` (stories mapped to U1), `requirements.md`, `components.md`, `contract-summary.md`, and the answered `functional-design-questions.md`.

This file is the data-shape source of truth for `u1-research-skeleton`. The YAML block below is authoritative; the human-readable summary follows it. Logical types are technology-agnostic. U1 owns `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, `RunEvent`, plus two technical persistence records outside the 17 Domain Design entities: `IdempotencyRecord` and `RunDeletionRecord`. The remaining Domain Design entities are listed as **minimal skeleton projections** persisted durably for U1's real end-to-end slice. U1 code writes those projections only through isolated U1 skeleton adapter modules that implement the U2–U5-owned repository interfaces; no other U1 code writes those entities directly. Final ownership remains with U2–U5 per `components.md`, and later Units replace those adapters/their schemas and deepen behaviour without changing the declared contracts.

```yaml
entities:
  ResearchRun:
    owner: U1 ResearchOrchestrator
    kind: domain
    description: Central lifecycle aggregate for one research run, identified and accessed by one opaque bearer run capability.
    attributes:
      - name: run_id
        type: string
        required: true
        unique: true
        constraints:
          - Cryptographically random 256-bit base64url value (43 characters), server-generated; no prefix, no encoded idea/objectives/constraints/place/personal data.
          - Treated as bearer secret; never logged in full, never placed in URL/query/browser history/referrer/DOM text/sample data.
      - name: idea_text
        type: string
        required: true
        min: 1
        max: 4000
        constraints: ["Trimmed whitespace must leave at least 1 character; raw user content is never logged."]
      - name: objectives
        type: string
        required: false
        max: 1000
        default: ""
      - name: constraints
        type: string
        required: false
        max: 2000
        default: ""
      - name: place
        type: string
        required: true
        min: 1
        max: 200
        constraints: ["Trimmed non-blank; supplied before planning; never defaulted to a market."]
      - name: lifecycle_state
        type: string
        required: true
        default: submitted
        allowed_values: [submitted, planning, awaiting_approval, rejected, executing, auditing, reworking, completed, completed_with_limitations, stopped_with_limitations, failed]
        constraints: ["Creation persists submitted, then the planning step transitions submitted -> planning per BR2.1; only legal transitions are permitted; terminal states are immutable."]
      - name: history_status
        type: string
        required: true
        allowed_values: [Planning, Awaiting approval, In progress, Completed, Completed with limitations, Stopped with limitations, Rejected, Failed]
        constraints: ["Derived deterministically from lifecycle_state per BR2.2 (submitted/planning -> Planning)."]
      - name: approved_plan_version
        type: integer
        required: false
        min: 1
        constraints: ["Additive extension; set only from the persisted ApprovalDecision.plan_version when approved; omitted otherwise."]
      - name: report_id
        type: reference
        required: false
        references: Report.report_id
        constraints: ["Additive contract extension (listed under contract_extensions.ResearchRun); persisted projection copied from the run-owned Report.report_id when report composition commits for completed/completed_with_limitations runs; set only after a report exists and omitted for stopped/failed/rejected/active runs; removed with run deletion. Does not transfer Report entity ownership from U5."]
      - name: outcome
        type: string
        required: false
        allowed_values: [COMPLETED, COMPLETED_WITH_LIMITATIONS, STOPPED_WITH_LIMITATIONS, FAILED]
        constraints: ["Set only at terminal outcome; omitted while active."]
      - name: failure_code
        type: string
        required: false
        allowed_values: [validation_error, plan_failed, provider_unavailable, provider_timeout, rate_limited, source_blocked, source_timeout, pdf_unavailable, internal_error]
        constraints: ["Additive extension; safe allowlisted code set when outcome is failed or stopped_with_limitations; persisted and returned by RunState after restart."]
      - name: failure_stage
        type: string
        required: false
        allowed_values: [planning, execution, auditing, reporting]
        constraints: ["Additive extension; identifies where a terminal failure/stop occurred; planning failure sets failure_stage=planning."]
      - name: failure_reason
        type: string
        required: false
        constraints: ["Safe plain-language terminal reason for stopped/failed/planning-failure; never stack traces, secrets, raw run IDs, or raw user input."]
      - name: retry_allowed
        type: boolean
        required: true
        default: false
        constraints: ["Additive extension; persisted true only when lifecycle_state=failed AND failure_stage=planning (failed planning attempt eligible for linked POST /runs/retry); false otherwise; survives restart and returned by RunState."]
      - name: limitations_notice
        type: string
        required: false
        constraints: ["Additive extension; present for stopped_with_limitations and completed_with_limitations; prominent notice for the latter in the report."]
      - name: deletion_state
        type: string
        required: true
        default: none
        allowed_values: [none, in_progress, incomplete]
        constraints: ["Additive extension; set to in_progress atomically before any deletion cleanup, changed to incomplete on partial/failed cleanup; while in_progress/incomplete every non-retry-delete operation is rejected 409 invalid_state and no lifecycle transition/execution is acknowledged; cleared only when run-scoped rows are finally removed on complete success."]
      - name: completion_duration_ms
        type: integer
        required: false
        min: 0
        constraints: ["Measured once from run start to terminal acknowledgment using a monotonic clock; never negative."]
      - name: created_at
        type: datetime
        required: true
      - name: updated_at
        type: datetime
        required: true
      - name: completed_at
        type: datetime
        required: false
      - name: retry_of_run_id
        type: reference
        required: false
        references: ResearchRun.run_id
        constraints: ["Nullable; points to the failed prior planning run; server-side only, never exposed in client payloads; does not mutate the prior run."]
    constraints:
      - At most one run may be in an active lifecycle state (submitted, planning, awaiting_approval, executing, auditing, reworking) or have deletion_state in_progress/incomplete across the single-owner MVP API (BR1.5); deletion-in-progress/incomplete runs block new run creation until cleanup succeeds.
      - A terminal run never transitions to another state and its outcome/report reference is immutable (BR2.4).
      - Deleting a run removes this record and all run-scoped owned records through coordinated deletion ports (BR6.1); a technical RunDeletionRecord keyed by capability digest preserves revocation and retry resolution until cleanup completes.
    relationships:
      - target: ApprovalDecision
        direction: outgoing
        cardinality: "1 -> 0..1"
        description: A run has at most one persisted approval/rejection decision overall, recorded against one plan_version.
      - target: RunDeletionRecord
        direction: outgoing
        cardinality: "1 -> 0..1"
        description: Durable deletion progress/revocation record keyed by capability digest; survives removal of the run row for retry/crash recovery.
      - target: WorkflowCheckpoint
        direction: outgoing
        cardinality: "1 -> 0..*"
        description: One unique workflow thread and a monotonic checkpoint sequence belong to one run.
      - target: RunEvent
        direction: outgoing
        cardinality: "1 -> 0..*"
        description: All durable ordered events for the run, sequence starting at 1.
      - target: IdempotencyRecord
        direction: outgoing
        cardinality: "1 -> 0..*"
        description: Run-scoped idempotency records reference the run capability; create-run records have no run reference until success.
      - target: ResearchPlan
        direction: outgoing
        cardinality: "1 -> 0..1"
        description: Minimal skeleton plan persisted for the run; final owner U2.
      - target: Report
        direction: outgoing
        cardinality: "1 -> 0..1"
        description: Present only for completed/completed_with_limitations outcomes; final owner U5.

  ApprovalDecision:
    owner: U1 ResearchOrchestrator (single ApprovalDecision repository/port)
    kind: domain
    description: Persisted human decision to approve or reject a generated research plan; sole persistence owner is U1 even when U2 implements approval use-case files.
    attributes:
      - name: approval_id
        type: string
        required: true
        unique: true
      - name: run_id
        type: reference
        required: true
        unique: true
        references: ResearchRun.run_id
        constraints: ["One persisted decision per run; duplicate approval requests do not create a second decision."]
      - name: decision
        type: string
        required: true
        allowed_values: [approved, rejected]
      - name: decided_at
        type: datetime
        required: true
      - name: plan_version
        type: integer
        required: true
        min: 1
        constraints: ["Must match the persisted ResearchPlan.plan_version; mismatch is 409 plan_version_conflict; recorded exactly."]
    constraints:
      - Written only through U1's single ApprovalDecisionRepository port.
      - One persisted decision per run overall (run_id unique); plan_version records the version decided, not one decision per plan version.
      - Approval is required before any research worker executes; rejection performs no research (BR3.2, BR3.3).
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..1"
        description: The decision belongs to exactly one run.
      - target: ResearchPlan
        direction: outgoing
        cardinality: "1 -> 1"
        description: Approves or rejects one specific plan version.

  WorkflowCheckpoint:
    owner: U1 ResearchOrchestrator
    kind: domain
    description: Durable checkpoint for one run's unique workflow thread, recording resumable step state and completed work markers.
    attributes:
      - name: checkpoint_id
        type: string
        required: true
        unique: true
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
      - name: thread_id
        type: string
        required: true
        constraints: ["One unique workflow thread identity per run; identical across all WorkflowCheckpoint rows of the same run; distinct across runs; never derived from user input and never logged in full."]
      - name: checkpoint_sequence
        type: integer
        required: true
        min: 1
        constraints: ["Strictly monotonic per run; assigned atomically with the checkpoint write."]
      - name: step
        type: string
        required: true
        allowed_values: [run_created, plan_ready_awaiting_approval, approval_recorded, mandatory_worker_completed, auditor_cycle_completed, outcome_decided, report_composed, terminal]
        constraints: ["Major durable boundary name; token-level events are not checkpoints."]
      - name: state_ref
        type: string
        required: true
        constraints: ["Durable snapshot reference or serialized resumable state identifier; bounded and secret-free."]
      - name: completed_steps
        type: array<string>
        required: true
        default: []
        constraints: ["Ordered list of durable step identities already committed; used to avoid repeating completed work on resume."]
      - name: created_at
        type: datetime
        required: true
    constraints:
      - Unique (run_id, checkpoint_sequence).
      - All checkpoints of one run share the same thread_id; the run-level thread binding enforces one thread identity per run, while thread_id is not unique on individual checkpoint rows so multiple checkpoints per run are allowed.
      - Latest checkpoint by checkpoint_sequence is authoritative on restart.
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Checkpoints are run-scoped.

  RunEvent:
    owner: U1 ResearchOrchestrator
    kind: domain
    description: Durable ordered event for replay and SSE transport; payload_summary stores canonical serialized safe payload returned unchanged on replay.
    attributes:
      - name: event_id
        type: string
        required: true
        unique: true
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
      - name: sequence
        type: integer
        required: true
        min: 1
        constraints: ["Strictly monotonic per run starting at 1; unique per run; gap means missed replay; assigned atomically on append."]
      - name: event_type
        type: string
        required: true
        allowed_values: [run_created, planning_started, plan_ready, plan_approved, run_rejected, plan_failed, research_started, research_activity, message_start, message_delta, message_complete, tool_queued, tool_started, tool_output_delta, tool_completed, tool_failed, evidence_discovered, auditor_started, auditor_rework, auditor_completed, report_section_delta, report_completed, run_completed, run_stopped, run_failed]
        constraints: ["Terminal event types: plan_failed, run_rejected, run_completed, run_stopped, run_failed."]
      - name: timestamp
        type: datetime
        required: true
      - name: payload_summary
        type: string
        required: true
        constraints:
          - Canonical serialized JSON of the bounded RunEvent.payload object for event_type; safe summary only (no credentials, secrets, raw prompts, raw personal/business input beyond safe display fields, or raw bearer capability in logs).
          - Emitted unchanged as SSE data.payload for both live delivery and replay.
      - name: tool_invocation_id
        type: reference
        required: false
        references: ToolInvocation.invocation_id
        constraints: ["Present on tool events and equal to payload invocation_id; stable identity."]
    constraints:
      - Unique (run_id, sequence).
      - Persisted durably before SSE delivery/acknowledgment; replay emits stored payload_summary unchanged.
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Events belong to one run and are ordered per run.
      - target: ToolInvocation
        direction: outgoing
        cardinality: "0..* -> 0..1"
        description: Tool events reference one stable tool invocation.

  IdempotencyRecord:
    owner: U1 technical persistence (not a Domain Design domain entity)
    kind: technical
    description: U1-owned durable technical idempotency record for mutating HTTP commands, outside the 17 domain entities.
    attributes:
      - name: idempotency_id
        type: string
        required: true
        unique: true
      - name: operation
        type: string
        required: true
        allowed_values: [createRun, approvePlan, rejectPlan, retryFailedPlanning, deleteRun, exportReportPdf]
      - name: run_id
        type: reference
        required: false
        references: ResearchRun.run_id
        constraints: ["Null only for createRun; required for run-scoped operations."]
      - name: idempotency_key
        type: string
        required: true
        constraints: ["Client-generated UUID; unique within (operation, run_id) or (createRun, key)."]
      - name: request_fingerprint
        type: string
        required: true
        constraints: ["Canonical hash of the request payload relevant to the command."]
      - name: response_status
        type: integer
        required: true
        min: 200
        max: 599
      - name: response_body_ref
        type: string
        required: true
        constraints: ["Serialized response body or durable reference (including new run capability for create/retry and PDF bytes reference or replay descriptor); never logged."]
      - name: created_at
        type: datetime
        required: true
      - name: expires_at
        type: datetime
        required: true
        constraints: ["created_at + 24 hours or run deletion, whichever comes first; create-run records expire after 24 hours."]
    constraints:
      - Unique (operation, run_id, idempotency_key) where run_id is not null; unique (operation, idempotency_key) for createRun.
      - Same key + same fingerprint while unexpired replays stored status/body; same key + different fingerprint returns 409 conflict retryable false.
      - Partial/failed deletion responses (503 deletion_incomplete) are NOT cached as terminal replay outcomes.
      - Run-scoped records (operation != createRun) are removed when their run deletion completes successfully.
      - createRun records have run_id null, are not linked to a run lifecycle, and are retained until their 24-hour expires_at only (not removed by run deletion); replaying one after the created run was deleted returns the original stored 201 response unchanged but does not resurrect run access or create a new run.
    relationships:
      - target: ResearchRun
        direction: outgoing
        cardinality: "0..* -> 0..1"
        description: Run-scoped commands reference the authorized run; createRun records are unscoped until a run is created.

  RunDeletionRecord:
    owner: U1 technical persistence (not a Domain Design domain entity)
    kind: technical
    description: Durable deletion state/tombstone keyed by one-way capability digest; preserves revocation, crash recovery, and partial-cleanup retry after portions of U1 run data are removed.
    attributes:
      - name: deletion_id
        type: string
        required: true
        unique: true
      - name: capability_digest
        type: string
        required: true
        unique: true
        constraints:
          - Keyed one-way digest/HMAC of the opaque run capability (never the raw run capability); lets the server resolve an incoming bearer capability for cleanup retry without storing plaintext or logging the capability.
      - name: run_id
        type: reference
        required: false
        references: ResearchRun.run_id
        constraints: ["Present while ResearchRun row exists; set null when U1 removes the run row during final cleanup; capability_digest remains resolvable for completed tombstone replay/purge."]
      - name: state
        type: string
        required: true
        allowed_values: [in_progress, incomplete, completed]
        constraints:
          - "in_progress: revocation active and cleanup underway; incomplete: partial/failed cleanup with remaining_categories recorded; completed: all categories removed and terminal tombstone retained for idempotency replay until purge_after."
      - name: deleted_categories
        type: array<string>
        required: true
        default: []
      - name: remaining_categories
        type: array<string>
        required: true
        default: []
      - name: delete_idempotency_key
        type: string
        required: false
        constraints: ["Keyed/hashed delete Idempotency-Key associated with terminal success for safe 24h replay; never logged raw."]
      - name: started_at
        type: datetime
        required: true
      - name: updated_at
        type: datetime
        required: true
      - name: completed_at
        type: datetime
        required: false
      - name: purge_after
        type: datetime
        required: false
        constraints: ["For completed tombstones: completed_at + 24h; after purge_after the tombstone is removed and any request with the deleted capability returns 401 unauthorized_run. Content-free metadata only (digest, categories, timestamps); no idea/evidence/approval content."]
    constraints:
      - Unique capability_digest; unique delete_idempotency_key when present.
      - Created/updated atomically with ResearchRun.deletion_state before any cleanup begins; blocks all lifecycle transitions/execution of the target run immediately.
      - Retained while state is in_progress/incomplete regardless of crash; restart resumes remaining cleanup from this record and remaining_categories.
      - After complete cleanup (all providers complete and U1 rows removed), state=completed tombstone retained through purge_after for same-key replay; non-delete operations with that capability return 401 unauthorized_run; after purge all operations return 401 unauthorized_run.
    relationships:
      - target: ResearchRun
        direction: outgoing
        cardinality: "0..1 -> 0..1"
        description: While the run row exists, the deletion record references it and mirrors its deletion_state; survives after the run row is removed as a capability-digest tombstone until purge.

  ResearchPlan:
    owner: U2 ResearchPlanner (minimal U1 skeleton projection; final owner U2)
    kind: domain_skeleton_projection
    description: Minimal durable plan record used by the U1 walking-skeleton slice behind the declared planning contract.
    attributes:
      - name: plan_id
        type: string
        required: true
        unique: true
      - name: run_id
        type: reference
        required: true
        unique: true
        references: ResearchRun.run_id
      - name: plan_version
        type: integer
        required: true
        min: 1
        default: 1
        constraints: ["Starts at 1; increments if a plan is revised/regenerated; persisted version used by PlanView/PlanPayload/ApprovePlanRequest."]
      - name: status
        type: string
        required: true
        allowed_values: [awaiting_approval, approved, rejected]
      - name: created_at
        type: datetime
        required: true
    constraints:
      - One current plan per run in the MVP; approved plan version immutable.
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..1"
        description: Plan belongs to one run.
      - target: PlanTask
        direction: outgoing
        cardinality: "1 -> 1..*"
        description: Plan contains one or more ordered tasks; PlanTask rows are ordered by sequence and referenced by worker executions.

  PlanTask:
    owner: U2 ResearchPlanner (minimal U1 skeleton projection; final owner U2)
    kind: domain_skeleton_projection
    description: One ordered research task in a plan; only mandatory capabilities are allowed.
    attributes:
      - name: plan_task_id
        type: string
        required: true
        unique: true
      - name: plan_id
        type: reference
        required: true
        references: ResearchPlan.plan_id
      - name: title
        type: string
        required: true
        min: 1
      - name: description
        type: string
        required: true
      - name: capability
        type: string
        required: true
        allowed_values: [market_intelligence, competitor_intelligence]
        constraints: ["Only mandatory P0 capabilities; optional P1 capabilities are never assigned automatically."]
      - name: sequence
        type: integer
        required: true
        min: 1
      - name: status
        type: string
        required: true
        allowed_values: [pending, running, completed, blocked, failed]
        default: pending
    constraints:
      - Unique (plan_id, sequence).
    relationships:
      - target: ResearchPlan
        direction: incoming
        cardinality: "1 -> 1..*"
        description: Task belongs to exactly one plan.
      - target: MarketIntelligenceExecution
        direction: outgoing
        cardinality: "0..1 -> 0..*"
        description: Realized by a market execution when capability is market_intelligence.
      - target: CompetitorIntelligenceExecution
        direction: outgoing
        cardinality: "0..1 -> 0..*"
        description: Realized by a competitor execution when capability is competitor_intelligence.

  MarketIntelligenceExecution:
    owner: U3 MarketIntelligenceWorker (minimal U1 skeleton projection; final owner U3)
    kind: domain_skeleton_projection
    description: Execution record for a mandatory Market Intelligence task in the U1 slice.
    attributes:
      - name: execution_id
        type: string
        required: true
        unique: true
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
      - name: plan_task_id
        type: reference
        required: true
        references: PlanTask.plan_task_id
      - name: status
        type: string
        required: true
        allowed_values: [queued, running, completed, partial, error]
      - name: attempt
        type: integer
        required: true
        min: 1
        default: 1
      - name: error
        type: string
        required: false
        constraints: ["Safe error/limitation summary only."]
      - name: evidence_record_ids
        type: array<string>
        required: true
        default: []
        constraints: ["References EvidenceRegistry-owned EvidenceRecord IDs only; workers never duplicate evidence content."]
      - name: retry_state
        type: string
        required: false
        allowed_values: [none, retry_scheduled, retrying, exhausted]
        default: none
      - name: started_at
        type: datetime
        required: false
      - name: finished_at
        type: datetime
        required: false
    constraints:
      - Evidence references must resolve to EvidenceRecord owned by EvidenceRegistry.
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Execution belongs to one run.
      - target: EvidenceRecord
        direction: outgoing
        cardinality: "0..* -> 0..*"
        description: References registry evidence by ID only.

  CompetitorIntelligenceExecution:
    owner: U3 CompetitorIntelligenceWorker (minimal U1 skeleton projection; final owner U3)
    kind: domain_skeleton_projection
    description: Execution record for a mandatory Competitor Intelligence task in the U1 slice.
    attributes:
      - name: execution_id
        type: string
        required: true
        unique: true
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
      - name: plan_task_id
        type: reference
        required: true
        references: PlanTask.plan_task_id
      - name: status
        type: string
        required: true
        allowed_values: [queued, running, completed, partial, error]
      - name: attempt
        type: integer
        required: true
        min: 1
        default: 1
      - name: error
        type: string
        required: false
        constraints: ["Safe error/limitation summary only."]
      - name: evidence_record_ids
        type: array<string>
        required: true
        default: []
        constraints: ["References EvidenceRegistry-owned EvidenceRecord IDs only."]
      - name: retry_state
        type: string
        required: false
        allowed_values: [none, retry_scheduled, retrying, exhausted]
        default: none
      - name: started_at
        type: datetime
        required: false
      - name: finished_at
        type: datetime
        required: false
    constraints:
      - Evidence references must resolve to EvidenceRecord owned by EvidenceRegistry.
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Execution belongs to one run.
      - target: EvidenceRecord
        direction: outgoing
        cardinality: "0..* -> 0..*"
        description: References registry evidence by ID only.

  ToolInvocation:
    owner: U3 ResearchTooling (minimal U1 skeleton projection; final owner U3)
    kind: domain_skeleton_projection
    description: Stable lifecycle record for one logical tool call, used to update one inline tool card in place.
    attributes:
      - name: invocation_id
        type: string
        required: true
        unique: true
        constraints: ["Stable across all status updates for one logical invocation; reused by tool events and card identity; not regenerated on duplicate update."]
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
      - name: tool_name
        type: string
        required: true
      - name: status
        type: string
        required: true
        allowed_values: [queued, running, completed, error]
      - name: started_at
        type: datetime
        required: false
      - name: finished_at
        type: datetime
        required: false
      - name: summary
        type: string
        required: false
        constraints: ["Safe bounded summary."]
      - name: error
        type: string
        required: false
        constraints: ["Safe plain-language error/limitation."]
    constraints:
      - Same completed invocation is never re-executed or displayed as a new card after retry/reconnect (BR5.3).
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Invocation belongs to one run.
      - target: RunEvent
        direction: outgoing
        cardinality: "0..1 -> 0..*"
        description: Tool events reference the stable invocation ID.

  EvidenceRecord:
    owner: U3 EvidenceRegistry (minimal U1 skeleton projection; final owner U3)
    kind: domain_skeleton_projection
    description: Durable source evidence with provenance, deduplication, independence, and conflict metadata.
    attributes:
      - name: evidence_id
        type: string
        required: true
        unique: true
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
      - name: source_url
        type: string
        required: true
        constraints: ["Public URL (http/https); safe read-only source; never a private/local target."]
      - name: source_title
        type: string
        required: true
      - name: source_type
        type: string
        required: false
        constraints: ["Source classification metadata (for example primary/authoritative/secondary); used for quality preference."]
      - name: retrieved_at
        type: datetime
        required: true
      - name: excerpt
        type: string
        required: true
        constraints: ["Supporting excerpt shown as preview."]
      - name: raw_excerpt
        type: string
        required: false
        constraints: ["Full raw excerpt collapsed by default; treated as untrusted data."]
      - name: metadata
        type: object
        required: false
        constraints: ["Technical metadata collapsed by default; no secrets or raw bearer IDs."]
      - name: dedup_key
        type: string
        required: true
        constraints: ["Derived from source identity so repeated copies cannot count as independent corroboration."]
      - name: independence_key
        type: string
        required: true
        constraints: ["Groups records from the same original source/report; duplicate independence keys do not add independent corroboration."]
      - name: conflict_status
        type: string
        required: true
        allowed_values: [none, conflicting, outdated, blocked, unavailable, inaccessible, incomplete]
        default: none
    constraints:
      - Unique evidence_id; dedup_key/independence_key rules prevent double-counting; conflict/limitations never promoted to verified.
      - Verification/classification status lives on Claim.verification_status/classification (single source of truth), not duplicated on EvidenceRecord.
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Evidence belongs to one run.
      - target: ClaimEvidenceLink
        direction: outgoing
        cardinality: "1 -> 0..*"
        description: Links to claims it supports/conflicts with.

  Claim:
    owner: U3 EvidenceRegistry (minimal U1 skeleton projection; final owner U3)
    kind: domain_skeleton_projection
    description: A statement extracted from research that is classified and verified against evidence links.
    attributes:
      - name: claim_id
        type: string
        required: true
        unique: true
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
      - name: text
        type: string
        required: true
      - name: classification
        type: string
        required: true
        allowed_values: [verified, estimate, assumption, unknown]
        default: unknown
        constraints: ["Material claims must be verified with supporting evidence or classified estimate/assumption/unknown; never labelled verified without evidence."]
      - name: verification_status
        type: string
        required: true
        allowed_values: [verified, partially_supported, unsupported]
        default: unsupported
    constraints:
      - Unsupported claim never verification_status verified (BR4.5).
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Claim belongs to one run.
      - target: ClaimEvidenceLink
        direction: outgoing
        cardinality: "1 -> 0..*"
        description: Connects claim to zero or more evidence records.
      - target: AuditFinding
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Auditor may raise findings against a claim.

  ClaimEvidenceLink:
    owner: U3 EvidenceRegistry (minimal U1 skeleton projection; final owner U3)
    kind: domain_skeleton_projection
    description: Relationship between one claim and one evidence record with independence assessment.
    attributes:
      - name: link_id
        type: string
        required: true
        unique: true
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
      - name: claim_id
        type: reference
        required: true
        references: Claim.claim_id
      - name: evidence_id
        type: reference
        required: true
        references: EvidenceRecord.evidence_id
      - name: relationship_type
        type: string
        required: true
        allowed_values: [supports, contradicts, related]
      - name: independence_assessment
        type: string
        required: true
        allowed_values: [independent, corroborating_copy, conflicting, insufficient]
    constraints:
      - Unique (claim_id, evidence_id, relationship_type).
    relationships:
      - target: Claim
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Each link belongs to one claim.
      - target: EvidenceRecord
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Each link points to one evidence record.

  AuditFinding:
    owner: U4 EvidenceAuditor (minimal U1 skeleton projection; final owner U4)
    kind: domain_skeleton_projection
    description: Auditor finding identifying an unsupported, weakly supported, or conflicting claim and the gap to address.
    attributes:
      - name: finding_id
        type: string
        required: true
        unique: true
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
      - name: claim_id
        type: reference
        required: true
        references: Claim.claim_id
      - name: cycle
        type: integer
        required: true
        min: 0
        max: 2
        constraints: ["Maximum two rework cycles; no third cycle finding."]
      - name: issue_type
        type: string
        required: true
        allowed_values: [unsupported, weak_support, conflicting, provenance_failure]
      - name: severity
        type: string
        required: true
        allowed_values: [material, non_material]
        default: material
      - name: required_evidence
        type: string
        required: true
        constraints: ["Specific evidence gap/correction required."]
      - name: status
        type: string
        required: true
        allowed_values: [open, resolved, unresolved]
        default: open
      - name: created_at
        type: datetime
        required: true
    constraints:
      - Cycle bounded to 0..2; critical provenance failure routes outcome per BR2.3/BR2.5.
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Finding belongs to one run.
      - target: Claim
        direction: outgoing
        cardinality: "0..* -> 1"
        description: Each finding challenges one claim.

  ReworkCycle:
    owner: U4 EvidenceAuditor (minimal U1 skeleton projection; final owner U4)
    kind: domain_skeleton_projection
    description: Persisted bounded rework cycle requested by the Auditor.
    attributes:
      - name: rework_id
        type: string
        required: true
        unique: true
      - name: run_id
        type: reference
        required: true
        references: ResearchRun.run_id
      - name: cycle_number
        type: integer
        required: true
        min: 1
        max: 2
        constraints: ["Unique per run; maximum two persisted cycles."]
      - name: started_at
        type: datetime
        required: true
      - name: completed_at
        type: datetime
        required: false
      - name: outcome
        type: string
        required: false
        allowed_values: [resolved, unresolved, stopped]
    constraints:
      - Unique (run_id, cycle_number); no row with cycle_number > 2.
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..*"
        description: Rework cycle belongs to one run.

  Report:
    owner: U5 ReportComposer (minimal U1 skeleton projection; final owner U5)
    kind: domain_skeleton_projection
    description: Four-section evidence-backed report composed for completed outcomes.
    attributes:
      - name: report_id
        type: string
        required: true
        unique: true
      - name: run_id
        type: reference
        required: true
        unique: true
        references: ResearchRun.run_id
      - name: outcome
        type: string
        required: true
        allowed_values: [COMPLETED, COMPLETED_WITH_LIMITATIONS]
        constraints: ["Only completed/completed_with_limitations outcomes have a report."]
      - name: generated_at
        type: datetime
        required: true
      - name: limitations_notice
        type: string
        required: false
        constraints: ["Prominent limitations notice required when outcome is COMPLETED_WITH_LIMITATIONS."]
    constraints:
      - Exactly four ReportSection rows per report; unsupported claims never appear in Verified findings as verified.
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..1"
        description: Report belongs to one run and exists only for completed outcomes.
      - target: ReportSection
        direction: outgoing
        cardinality: "1 -> 4"
        description: Exactly four sections in fixed order/types.
      - target: PdfExport
        direction: outgoing
        cardinality: "1 -> 0..*"
        description: PDF exports render one report; never for stopped/failed.

  ReportSection:
    owner: U5 ReportComposer (minimal U1 skeleton projection; final owner U5)
    kind: domain_skeleton_projection
    description: One of the four required report sections with content and cited evidence IDs.
    attributes:
      - name: section_id
        type: string
        required: true
        unique: true
      - name: report_id
        type: reference
        required: true
        references: Report.report_id
      - name: section_type
        type: string
        required: true
        allowed_values: [verified_findings, estimates, assumptions, unknowns_limitations]
        constraints: ["Exactly one of each type per report; unique (report_id, section_type)."]
      - name: content
        type: string
        required: true
        constraints: ["Never contains an unsupported claim under Verified findings."]
      - name: citation_evidence_ids
        type: array<string>
        required: true
        default: []
        constraints: ["References EvidenceRecord.evidence_id values belonging to the run."]
    constraints:
      - Unique (report_id, section_type); exactly four rows per report.
    relationships:
      - target: Report
        direction: incoming
        cardinality: "4 -> 1"
        description: Each section belongs to one report.
      - target: EvidenceRecord
        direction: outgoing
        cardinality: "0..* -> 0..*"
        description: Cites evidence records by stable ID.

  PdfExport:
    owner: U5 PdfExportAdapter (minimal U1 skeleton projection; final owner U5)
    kind: domain_skeleton_projection
    description: Minimal PDF export record for completed outcomes; full renderer adapter/endpoint deepens in U5.
    attributes:
      - name: export_id
        type: string
        required: true
        unique: true
      - name: report_id
        type: reference
        required: true
        references: Report.report_id
      - name: filename
        type: string
        required: true
      - name: status
        type: string
        required: true
        allowed_values: [pending, in_progress, succeeded, failed]
      - name: generated_at
        type: datetime
        required: true
    constraints:
      - Exists only when report outcome is COMPLETED or COMPLETED_WITH_LIMITATIONS.
      - Export errors are explicit; never false success; full Vercel endpoint/secret integration deepens in U5.
    relationships:
      - target: Report
        direction: incoming
        cardinality: "0..* -> 1"
        description: Each export renders one completed report.

contract_extensions:
  description: >-
    Additive, non-breaking optional field extensions to contract-pinned repository
    field lists in C-13, C-15, and C-16. Existing fields/required behaviour remain
    unchanged; the owning Units adopt these fields additively without a version change.
  ResearchRun: [approved_plan_version, report_id, failure_code, failure_stage, retry_allowed, limitations_notice, deletion_state]
  WorkflowCheckpoint: [state_ref, completed_steps]
  EvidenceRecord: [source_type]
  AuditFinding: [severity]
  technical_records: [IdempotencyRecord, RunDeletionRecord]
```

## Human-Readable Entity Summary

| Entity | Owner | Purpose | Key Constraints |
|---|---|---|---|
| `ResearchRun` | U1 | Central run lifecycle and stored context | Opaque 256-bit capability; entry `submitted` then `planning`; one active run incl. `submitted`; failure_code/stage + retry_allowed persisted; deletion_state durable; immutable terminal state; no default place |
| `ApprovalDecision` | U1 | Persisted approve/reject decision | Only through U1's single repository port; one decision per run recorded against one `plan_version` |
| `WorkflowCheckpoint` | U1 | Durable resume point on one unique thread | `thread_id` shared across run's checkpoints (not unique per row); unique `(run_id, checkpoint_sequence)`; major boundaries only |
| `RunEvent` | U1 | Durable ordered event log for SSE/replay | Monotonic `sequence` per run; `payload_summary` canonical serialized payload emitted unchanged |
| `IdempotencyRecord` | U1 (technical) | Scoped idempotency replay/conflict state | Outside 17 domain entities; unique scoped key; run-scoped records removed on delete, createRun retained 24h; partial delete not cached |
| `RunDeletionRecord` | U1 (technical) | Durable deletion revocation/tombstone | Capability digest keyed; in_progress/incomplete blocks work and survives crash/partial delete; completed tombstone retained 24h for same-key replay, then purged |
| `ResearchPlan` | U2 (U1 skeleton projection) | Minimal persisted plan with version | `plan_version` starts 1; one current plan per run; status awaiting/approved/rejected |
| `PlanTask` | U2 (U1 skeleton projection) | Ordered task in a plan | Only `market_intelligence` or `competitor_intelligence`; no automatic P1; unique plan/sequence |
| `MarketIntelligenceExecution` | U3 (U1 skeleton projection) | Market task execution | References evidence by ID only; status/attempt/retry state bounded |
| `CompetitorIntelligenceExecution` | U3 (U1 skeleton projection) | Competitor task execution | References evidence by ID only; status/attempt/retry state bounded |
| `ToolInvocation` | U3 (U1 skeleton projection) | Stable inline tool lifecycle | Stable `invocation_id`; queued/running/completed/error; never duplicate on retry/reconnect |
| `EvidenceRecord` | U3 (U1 skeleton projection) | Traceable source evidence | URL/title/retrieved_at/excerpt/raw excerpt/metadata; dedup/independence/conflict; never fabricated |
| `Claim` | U3 (U1 skeleton projection) | Classified claim | Never verified without supporting evidence; estimates/assumptions/unknowns explicit |
| `ClaimEvidenceLink` | U3 (U1 skeleton projection) | Claim-evidence relationship | Independence assessment; unique claim/evidence/relationship |
| `AuditFinding` | U4 (U1 skeleton projection) | Auditor gap finding | Cycle 0..2 only; material/non-material; required evidence named |
| `ReworkCycle` | U4 (U1 skeleton projection) | Bounded rework history | Cycle number 1..2; never a third cycle |
| `Report` | U5 (U1 skeleton projection) | Completed report metadata | Only COMPLETED/COMPLETED_WITH_LIMITATIONS; limitations notice for limitations outcome |
| `ReportSection` | U5 (U1 skeleton projection) | Four required report sections | Exactly one of each four types; citations reference run evidence |
| `PdfExport` | U5 (U1 skeleton projection) | PDF export eligibility record | Only completed outcomes; explicit failures; never for stopped/failed |

## Key Structural Invariants

- **Single ownership and skeleton adapters:** U1 directly persists `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, and `RunEvent` through U1-owned repository ports, plus the technical `IdempotencyRecord` and `RunDeletionRecord`. For the walking-skeleton slice, isolated U1 skeleton adapter modules implement the U2–U5-owned repository interfaces for the projection entities; no other U1 code writes those entities directly, and later Units replace those adapters/schemas while preserving the declared contracts.
- **No shared mutable tables:** every entity has one logical owner; other components reference by ID only.
- **Durable before acknowledgment:** completed writes persist before lifecycle transitions are acknowledged; a crash between external work and persistence leaves an uncommitted step that is retried idempotently rather than duplicated.
- **Bounded cardinalities:** one unique thread identity per run (shared by its multiple checkpoints); strictly monotonic event/checkpoint sequence per run; at most two rework cycles; exactly four report sections; at most one active run globally including `submitted` and deletion-in-progress/incomplete runs.
- **Contract extensions are additive:** the fields listed under `contract_extensions` extend contract repository field sets without breaking existing required fields; verification/classification status lives only on `Claim`, not duplicated on `EvidenceRecord`.
