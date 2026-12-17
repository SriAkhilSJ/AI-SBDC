# Business Rules — u2-director-approval

Grounded in `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md` (US1.3, US1.4, US1.5, US1.6, US2.1, US4.1, US4.4, US4.6, US4.7), `requirements.md` (FR3, FR4, FR5, FR6, FR16, FR17, FR20, FR22, NFR1, NFR7), `components.md`, `contract-summary.md` (C-01, C-03, C-14, C-18, error/idempotency rules, contract completeness item 1), the U1 design baseline, and the answered `functional-design-questions.md` (Q1–Q4 = A).

This file is the decision-logic source of truth for `u2-director-approval` and is confirmed by the consolidated summary decision (Q1–Q4 = A). The YAML block below is authoritative; the summary table follows it. Rules that deepen U1's runtime-wide lifecycle, approval, failure, and deletion rules are scoped to U2's planning, approval, rejection, failure/retry, and plan-deletion behaviour and never contradict them.

```yaml
rules:
  - id: BR1.1
    statement: The Director generates a context-specific research plan derived from the submitted idea, objectives, constraints, and place, never from a fixed sector catalogue, hardcoded template, or automatic P1 task.
    category: policy
    applies_to: ResearchPlan generation, PlanTask titles/descriptions/capabilities, ProviderGateway planning call
    trigger: A persisted run is in planning and its planning step requests the Director plan (U1 initiated the run and transitioned submitted -> planning).
    logic: >-
      Build the planning request from the run's persisted idea_text, objectives, constraints, and place only (never the run
      capability, ApprovalDecision, cursor, provider credentials, or unrelated data), and call ProviderGateway for a structured
      plan whose tasks describe the areas and evidence gaps to investigate for this specific idea/context. Derive task titles and
      descriptions from that context; do not select tasks from a fixed sector list, hardcoded template, or exhaustive catalogue,
      and do not include optional P1 capabilities. Everything returned is validated by BR1.2 before persistence. Provider transport
      failures follow ProviderGateway's bounded retry policy; invalid output or exhausted retries take BR2.3.
    violation_behavior: Refuse to persist a template/fixed-catalogue plan or any P1 capability; route planning failure to BR2.3 without fabricating tasks.
    source: [FR3, FR6]

  - id: BR1.2
    statement: A plan is valid only when it has 1–12 context-derived tasks, both mandatory capabilities, well-formed trimmed bounds, and contiguous ordering; invalid plans take the planning-failure path.
    category: validation
    applies_to: Planner output validation, ResearchPlan, PlanTask
    trigger: The Director receives the provider's structured plan output and validates it before any database write.
    logic: >-
      Validate the candidate plan before persisting anything: exactly one plan object with a tasks array of 1 to 12 items; each
      item has a title and description that are strings whose trimmed values are non-empty, title length <= 200 characters and
      description length <= 2,000 characters; capability is exactly one of market_intelligence or competitor_intelligence
      (never P1); the set of task capabilities includes at least one market_intelligence and at least one competitor_intelligence;
      assign contiguous sequence values 1..N in returned task order. Trim title/description before storing. If any check fails,
      the plan is invalid and no ResearchPlan or PlanTask row is written (BR2.3); never repair with a template task, never drop
      invalid tasks silently, and never accept a missing mandatory capability for later limitation handling.
    violation_behavior: Treat any failed check as an invalid plan and follow BR2.3; persist no partial plan or tasks.
    source: [FR3, FR6, FR10]

  - id: BR1.3
    statement: A valid plan is persisted atomically as plan_version 1 with status awaiting_approval and ordered pending tasks; one current plan exists per run.
    category: constraint
    applies_to: ResearchPlan, PlanTask, PlanRepository
    trigger: A plan passes BR1.2 validation during the planning step.
    logic: >-
      In one transaction through U2's PlanRepository, create the ResearchPlan with a server-generated opaque plan_id, the run_id,
      plan_version=1, status=awaiting_approval, and created_at, together with all PlanTask rows (plan_task_id, plan_id, trimmed
      title, trimmed description, capability, contiguous sequence 1..N, status=pending). If the transaction fails, no partial
      plan or task rows remain and the planning step takes BR2.3. Only one current ResearchPlan exists per run; plan_version
      increments only if a plan for the same run is revised or regenerated (the MVP never re-plans the same run, so U2-created
      plans use version 1 and the version field still governs stale-version checks). Task status is initialized pending and is
      not advanced by U2 planning/approval/rejection/failure use cases; U3 owns worker execution status. U2 never writes U1 or
      other Units' tables; U1's ResearchOrchestrator transitions the run to awaiting_approval and emits plan_ready after the
      durable plan/task commit.
    violation_behavior: Roll back the whole plan write on failure; never leave partial rows or a plan without its tasks; never overwrite another run's plan.
    source: [FR3, FR16, FR22]

  - id: BR1.4
    statement: No research worker executes, no evidence is collected, and no report is generated before the plan is explicitly approved.
    category: authorization
    applies_to: ResearchPlan.status, planning/approval handoff, worker dispatch boundary
    trigger: The planning step completes and the plan awaits approval; or any execution path attempts to start research.
    logic: >-
      After BR1.3 commits, the plan remains status awaiting_approval and the run remains lifecycle awaiting_approval/history
      Awaiting approval until a persisted ApprovalDecision(approved) exists (BR2.1). readPlan returns the current plan and its
      ordered tasks so the UI can show the plan and "no research has started" state. Any attempt to dispatch workers, register
      evidence, compose a report, or export a PDF while the plan is not approved is refused with 409 invalid_state and performs
      no work. Workers may receive tasks only from a plan whose status is approved and whose approval decision records the same
      plan_version. Rejection leaves the plan permanently unexecutable (BR2.2).
    violation_behavior: Refuse execution/dispatch with 409 invalid_state while awaiting_approval or rejected; perform no evidence/report work.
    source: [FR4, FR6]

  - id: BR2.1
    statement: Approval is an explicit persisted decision that resumes execution exactly once; duplicate approvals are idempotent and stale plan versions are rejected before any decision.
    category: authorization
    applies_to: POST /runs/plan/approve, ApprovalDecision, ResearchPlan.status, ResearchRun.lifecycle_state
    trigger: An authorize-run approve-plan command arrives for a run capability.
    logic: >-
      Require a valid run capability (401 unauthorized_run otherwise) and no deletion in progress/incomplete (409 invalid_state).
      Require lifecycle_state awaiting_approval and a current plan, else 409 invalid_state. If the request supplies plan_version
      and it differs from the persisted ResearchPlan.plan_version, return 409 plan_version_conflict before any decision is
      recorded. Persist exactly one ApprovalDecision(decision=approved, decided_at, plan_version=persisted plan_version) through
      U1's single ApprovalDecisionRepository port; update ResearchPlan.status to approved through U2's PlanRepository; have U1
      set lifecycle_state executing/history In progress and approved_plan_version, persist the approval_recorded checkpoint, and
      emit plan_approved. Same Idempotency-Key with the same body replays the stored 200 response. A different-key approval of
      an already-approved run returns 200 with the stored approval (no second decision, no second execution). A failed
      transition/decision write leaves no partial approval; restart before approval preserves the same awaiting plan and allows
      approval; restart after approval resumes execution from the approval_recorded checkpoint without recording another decision.
    violation_behavior: 409 invalid_state or 409 plan_version_conflict before any change; no execution before approval; no duplicate decision or second execution.
    source: [FR4, FR16, FR17]

  - id: BR2.2
    statement: Rejecting a plan records a terminal rejected decision and run with no research, no evidence, no report, no PDF, and no automatic same-run re-planning.
    category: constraint
    applies_to: POST /runs/plan/reject, ApprovalDecision, ResearchPlan.status, ResearchRun.lifecycle_state
    trigger: An authorize-run reject-plan command arrives for a run capability.
    logic: >-
      Require a valid run capability and no deletion in progress/incomplete; require lifecycle_state awaiting_approval and a
      current plan, else 409 invalid_state (including a run where any decision is already recorded or that has already been
      rejected). Same Idempotency-Key with the same body replays the stored 200 response. Persist
      ApprovalDecision(decision=rejected, decided_at, plan_version) through U1's single ApprovalDecisionRepository port; update
      ResearchPlan.status to rejected through U2's PlanRepository; have U1 set lifecycle_state rejected/history Rejected, persist
      the terminal checkpoint, and emit run_rejected. Perform no research, evidence collection, report, or PDF for the rejected
      run; mark the plan permanently non-executable; and never automatically re-plan the same run. Revising requires a new
      research run from the composer (BR2.4 applies only to failed planning attempts, not rejection). A different-key approve
      after rejection returns 409 invalid_state.
    violation_behavior: 409 invalid_state on invalid rejection/re-approval; persist no research work for rejected runs; never auto-replan the same run.
    source: [FR5, FR22]

  - id: BR2.3
    statement: A planning failure before executable work records a terminal failed run with failure_code plan_failed, failure_stage planning, retry_allowed true, a safe reason, and no approval or partial plan.
    category: policy
    applies_to: ResearchRun, ResearchPlan, planning step, plan_failed event
    trigger: The Director cannot produce a valid plan because ProviderGateway exhausts its bounded retries (provider_unavailable, provider_timeout, rate_limited, configuration/auth failure) or the provider response fails BR1.2 validation, or plan persistence fails before any plan/task row is committed.
    logic: >-
      Record lifecycle_state failed/history Failed, outcome FAILED, failure_code plan_failed, failure_stage planning,
      retry_allowed=true, and a safe plain-language failure_reason that contains no stack trace, internal path, raw run ID,
      provider credential, or raw user input. Persist no ResearchPlan/PlanTask rows, no approvable ApprovalDecision, no worker
      execution, evidence, report, or PDF; never label the attempt Completed or Completed with limitations. Emit plan_failed with
      safe message, retryable flag (false for auth/configuration, true for transient provider failures), and retry_allowed=true;
      persist the terminal run state and terminal checkpoint before acknowledging. Preserve the four run inputs on the failed
      run for a later linked retry (BR2.4) and do not auto-start that retry. An invalid plan output is never repaired with a
      schema-repair prompt or template/fallback tasks; ProviderGateway owns bounded retries for transient transport failures.
    violation_behavior: Route to terminal failed/plan_failed with a safe reason; leave no partial plan or executable work; never mark completed.
    source: [FR3, FR22]

  - id: BR2.4
    statement: Safe retry of a planning failure creates a new linked planning run with a new capability and preserved inputs, without mutating the failed run.
    category: policy
    applies_to: POST /runs/retry, ResearchRun, planning step
    trigger: A retry command arrives with the valid capability of a failed run.
    logic: >-
      Require a valid run capability and no deletion of the failed run in progress/incomplete. Retry is eligible only when
      lifecycle_state=failed AND failure_stage=planning (equivalently retry_allowed=true); otherwise return 409 invalid_state
      (active, rejected, stopped, completed, or non-planning-failed runs are not retryable). Require no active run globally and no
      deletion pending, else 409 conflict retryable=false recovery_action=resume. Create a NEW run with a new cryptographically
      random 256-bit opaque capability; copy idea_text, objectives, constraints, and place exactly; store retry_of_run_id=failed
      run capability server-side only (never in client payloads); persist lifecycle submitted/history Planning and the run_created
      checkpoint; emit run_created; start planning for the new run. Leave the failed run's terminal state, failure metadata, and
      inputs unchanged; never re-plan the same run. Same Idempotency-Key replays the same new-run capability/201 under scope
      (retry, failed run capability); a different key creates another linked attempt only when no run is active globally. Retry
      idempotency records follow 24h-or-failed-run-deletion retention and are removed when the failed run is deleted. Retry of
      a planning-failed attempt whose inputs/place were preserved never defaults a market.
    violation_behavior: 409 invalid_state or 409 conflict as specified; never mutate the failed run; never return a reused capability or place default.
    source: [FR3, FR16, FR17]

  - id: BR2.5
    statement: Concurrent or duplicate approval/rejection decisions are serialized per run so exactly one terminal decision is persisted and duplicate requests never start a second execution.
    category: constraint
    applies_to: approvePlan, rejectPlan, ApprovalDecision, ResearchPlan.status
    trigger: Two or more approve/reject requests (same or different Idempotency-Key) target the same run concurrently or after a decision.
    logic: >-
      Serialize decision handling on the run (database/run lock and lifecycle optimistic check) so one request observes
      awaiting_approval and persists the single ApprovalDecision plus plan status transition; every other concurrent request
      observes the resulting state. Same-key/same-body duplicates replay the stored response. The losing concurrent request
      returns 409 invalid_state (409 plan_version_conflict when it supplied a stale plan_version, checked before recording), makes
      no mutation, and starts no execution. After a decision, only the stored-approval 200 for a different-key approve remains
      available; a different-key reject or post-rejection approve returns 409 invalid_state. One persisted ApprovalDecision per
      run overall; approval/resume schedules at most one execution start.
    violation_behavior: Exactly one decision/execution persists; return 409 on the loser; never overwrite a recorded decision.
    source: [FR4, FR5, FR17]

  - id: BR3.1
    statement: U2 deletes only its own run-scoped ResearchPlan and PlanTask rows through its repository port and reports partial or failed deletion explicitly for retry.
    category: constraint
    applies_to: PlanRepository.deleteByRun, coordinated run deletion, retention cleanup
    trigger: U1's deletion coordinator invokes U2's deleteByRun(run_id) for owner-requested deletion or retention cleanup.
    logic: >-
      Delete ResearchPlan and PlanTask rows for run_id only through U2's PlanRepository port, in foreign-key-safe order (tasks
      then plan), idempotently. Return the shared DeletionResult: on success unit=U2, deleted_categories=["plan"],
      remaining_categories=[], complete=true; on any failure return complete=false, deleted_categories listing only what was
      actually removed, remaining_categories=["plan"] (if plan/task rows remain), and a safe error string with no secrets,
      stack traces, raw run IDs, or raw inputs. Partial/failed deletion is never reported as success; retrying the same
      deleteByRun continues removing remaining rows and may return complete=true once done. U2 never deletes U1, U3, U4, or U5
      rows and never reports other Units' categories as deleted.
    violation_behavior: Never claim complete=true with remaining rows; never touch another Unit's tables; report safe error and leave remaining rows retryable.
    source: [FR20, NFR2]

  - id: BR3.2
    statement: Plans, tasks, and approval state survive runtime restart through PostgreSQL and resume from the latest durable checkpoint without duplicate plans, decisions, or executions.
    category: constraint
    applies_to: ResearchPlan, PlanTask, planning/approval resume
    trigger: The runtime starts or resumes a run whose workflow was interrupted during planning or awaiting approval.
    logic: >-
      Load the run by its capability and read its persisted ResearchPlan/PlanTask rows and latest WorkflowCheckpoint.
      Awaiting-approval plans return the same plan_id, plan_version, status awaiting_approval, and ordered tasks; approving or
      rejecting resumes from the durable checkpoint without creating a second plan or decision. A recorded approval resumes
      execution from the approval_recorded checkpoint without repeating completed steps or creating another ApprovalDecision; a
      recorded rejection remains terminal. An uncommitted planning attempt is retried as the same run's planning step, not as a
      second plan write or duplicate events. Plans/tasks are never held only in process memory; no duplicate plan or task rows
      may be created for one run.
    violation_behavior: Reload durable plan/checkpoint state; never duplicate plan rows, decisions, or executions on resume.
    source: [FR4, FR16, NFR2]

  - id: BR3.3
    statement: Director planning sends only the needed run inputs to the provider boundary and keeps capabilities, credentials, raw input, and internal identifiers out of logs, errors, events, and browser storage.
    category: authorization
    applies_to: ProviderGateway planning request, RunEvent payloads, logs, error responses, functional errors
    trigger: The Director builds a planning request or any U2 code produces a log, event payload, or error response.
    logic: >-
      Send only the persisted idea_text, objectives, constraints, and place needed for planning through ProviderGateway; never
      include the run capability, SSE cursor, ApprovalDecision, provider credentials, or secrets in the planning prompt or any
      logged/streamed payload. Provider credentials remain server-side in the provider boundary and are never committed, logged,
      returned, or stored in browser storage. Use structured allowlisted log/event fields with safe bounded summaries for
      planning events (run state transitions, plan_version, task counts); redact full run IDs, cursors, raw personal/business
      input, and raw provider output from logs and non-public metadata; emit plain-language safe errors with no stack traces or
      internal paths. U2 never writes browser storage and never places run-scoped data in URLs/query/cookies. The run capability
      remains a U1-owned bearer authorization secret with U6's documented local history exception untouched by U2.
    violation_behavior: Refuse or redact secret/identifier leakage; safe error only; never log/return capabilities, credentials, raw input, or stack traces.
    source: [FR19, NFR1, NFR7]
```

## Human-Readable Rules Summary

| Rule | Category | Summary |
|---|---|---|
| BR1.1 | policy | Director dynamically derives context-specific tasks from idea/objectives/constraints/place; no fixed sector catalogue/template; no automatic P1 tasks |
| BR1.2 | validation | Valid plan = 1–12 tasks, both mandatory capabilities, trimmed non-empty title ≤200 / description ≤2,000, contiguous sequence 1..N; invalid plan is never repaired |
| BR1.3 | constraint | Plan + ordered `pending` tasks persisted atomically as `plan_version=1`, status `awaiting_approval`, one current plan per run |
| BR1.4 | authorization | No workers/evidence/report/PDF before explicit persisted approval; tasks handed off only from an approved plan version |
| BR2.1 | authorization | Approve requires `awaiting_approval`; stale `plan_version` → 409 `plan_version_conflict`; decision written only through U1's single port; duplicate approve idempotent (stored 200); resume without duplicate work |
| BR2.2 | constraint | Reject requires `awaiting_approval`; plan `rejected`, run `rejected`/Rejected; no research/evidence/report/PDF; never re-plan same run; post-decision reject 409 `invalid_state` |
| BR2.3 | policy | Planning failure → terminal `failed`/Failed, `failure_code=plan_failed`, `failure_stage=planning`, `retry_allowed=true`, safe reason; no partial plan/approval/executable work; no repair/template fallback |
| BR2.4 | policy | Retry creates a new linked run with a new capability and copied inputs; failed run immutable; one active run guard; same-key replay; non-planning-failed → 409 `invalid_state` |
| BR2.5 | constraint | Approve/reject serialized per run; exactly one decision/execution; loser 409; duplicate same-key replay |
| BR3.1 | constraint | `deleteByRun` deletes only U2 plan/task rows idempotently and returns `DeletionResult`; partial failure complete=false, remaining ["plan"], safe error, retryable |
| BR3.2 | constraint | Plans/tasks/approval survive restart in PostgreSQL and resume from the latest checkpoint without duplicate plans/decisions/executions |
| BR3.3 | authorization | Planning prompt carries only needed inputs; no capability/credentials/raw input/stack traces in logs/errors/events; U2 never writes browser storage |
