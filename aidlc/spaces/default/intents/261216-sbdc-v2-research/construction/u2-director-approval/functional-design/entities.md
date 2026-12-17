# Entities — u2-director-approval

Grounded in `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md` (stories mapped to U2: US1.3, US1.4, US1.5, US1.6, US2.1, US4.1, US4.4, US4.6, US4.7), `requirements.md` (FR3, FR4, FR5, FR6, FR16, FR17, FR20, FR22), `components.md`, `contract-summary.md` (C-03, C-14, C-18, error/idempotency rules), the U1 design baseline it deepens, and the answered `functional-design-questions.md` (Q1–Q4 = A).

This file is the data-shape source of truth for `u2-director-approval` and is confirmed by the consolidated summary decision (Q1–Q4 = A). The YAML block below is authoritative; the human-readable summary follows it. Logical types are technology-agnostic. U2 owns exactly two Domain Design entities: `ResearchPlan` and `PlanTask` (C-14). U2 references `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, and `RunEvent` owned by U1 without writing them directly; `ApprovalDecision` is persisted only through U1's single repository port (C-03) and U2 never performs cross-Unit table writes.

```yaml
entities:
  ResearchPlan:
    owner: U2 ResearchPlanner
    kind: domain
    description: One Director-generated, dynamically derived research plan for a run, versioned and awaiting human approval; one current plan exists per run.
    attributes:
      - name: plan_id
        type: string
        required: true
        unique: true
        constraints:
          - Server-generated opaque identifier; never derived from user input, never a run capability, never used for authorization.
      - name: run_id
        type: reference
        required: true
        unique: true
        references: ResearchRun.run_id
        constraints:
          - One current ResearchPlan per run; the plan belongs to exactly one run and is unreadable across run capabilities (BR1.3, BR3.3).
      - name: plan_version
        type: integer
        required: true
        min: 1
        default: 1
        constraints:
          - Starts at 1 for the first generated plan for a run (Q1–Q2 = A).
          - Increments by 1 only if a plan for the same run is revised or regenerated; the MVP performs no same-run re-planning after rejection or failure, so every U2-generated plan in the MVP has plan_version = 1 (BR1.3, BR2.2).
          - Authoritative value compared against ApprovePlanRequest.plan_version; a stale/mismatched value returns 409 plan_version_conflict (BR2.1).
          - Recorded exactly on the persisted ApprovalDecision it decided.
      - name: status
        type: string
        required: true
        allowed_values: [awaiting_approval, approved, rejected]
        constraints:
          - Created atomically as awaiting_approval with the plan's tasks (BR1.3).
          - awaiting_approval -> approved only through approvePlan in lifecycle awaiting_approval (BR2.1).
          - awaiting_approval -> rejected only through rejectPlan in lifecycle awaiting_approval (BR2.2).
          - approved and rejected are terminal for the plan; no transition between them and no automatic same-run regeneration (BR2.1, BR2.2).
          - No approved plan exists without a persisted ApprovalDecision(decision=approved, plan_version); no rejected plan exists without ApprovalDecision(decision=rejected, plan_version).
      - name: created_at
        type: datetime
        required: true
        constraints: ["Set once at atomic plan creation; UTC."]
    constraints:
      - One current plan per run (run_id unique) across the single-owner MVP.
      - Plan and all its PlanTask rows are persisted atomically in one transaction; any failure leaves no partial plan or partial task set (BR1.3).
      - An approved plan version is immutable; no task or plan_version change after approval (BR2.1).
      - Only valid plans (Q1 = A, BR1.2) are ever persisted; invalid planner output creates no ResearchPlan row and follows the planning-failure rule BR2.3.
      - Deleted only through U2's PlanRepository.deleteByRun port when U1 coordinates run deletion; partial/failed deletion leaves remaining rows retryable and reports complete=false (BR3.1).
    relationships:
      - target: ResearchRun
        direction: incoming
        cardinality: "1 -> 0..1"
        description: The plan belongs to exactly one run; a run has at most one current ResearchPlan.
      - target: ApprovalDecision
        direction: outgoing
        cardinality: "1 -> 0..1"
        description: The currently persisted decision references this plan version and is written only through U1's single ApprovalDecisionRepository port.
      - target: PlanTask
        direction: outgoing
        cardinality: "1 -> 1..12"
        description: A valid plan contains 1 to 12 ordered tasks; PlanTask rows are ordered by contiguous sequence 1..N.

  PlanTask:
    owner: U2 ResearchPlanner
    kind: domain
    description: One ordered, context-derived research task in a ResearchPlan, assigned only to a mandatory P0 capability.
    attributes:
      - name: plan_task_id
        type: string
        required: true
        unique: true
        constraints:
          - Server-generated opaque identifier; never derived from user input and never a run capability.
      - name: plan_id
        type: reference
        required: true
        references: ResearchPlan.plan_id
        constraints:
          - Task belongs to exactly one ResearchPlan; tasks are created/read/deleted with their plan.
      - name: title
        type: string
        required: true
        min: 1
        max: 200
        constraints:
          - Trimmed non-empty; trimmed length <= 200 characters; derived from the submitted idea/objectives/constraints/place context, not from a fixed sector catalogue or hardcoded template (Q1 = A, BR1.1, BR1.2).
      - name: description
        type: string
        required: true
        min: 1
        max: 2000
        constraints:
          - Trimmed non-empty; trimmed length <= 2,000 characters; states the area/evidence gap to investigate for this context (Q1 = A, BR1.1, BR1.2).
      - name: capability
        type: string
        required: true
        allowed_values: [market_intelligence, competitor_intelligence]
        constraints:
          - Only the two mandatory P0 capabilities; optional P1 capabilities are never assigned automatically and are invalid in a plan (Q1 = A, BR1.2).
          - Every valid plan includes at least one task for each of the two capabilities (Q1 = A, BR1.2).
      - name: sequence
        type: integer
        required: true
        min: 1
        max: 12
        constraints:
          - Position in the plan, contiguous 1..N in plan order for N tasks (Q1 = A, BR1.2); unique per plan.
      - name: status
        type: string
        required: true
        default: pending
        allowed_values: [pending, running, completed, blocked, failed]
        constraints:
          - Initialized to pending on plan creation (BR1.3).
          - U2 planning, approval, rejection, and failure use cases do not mutate task status; worker execution status is owned by U3 execution records (MarketIntelligenceExecution/CompetitorIntelligenceExecution) and no other Unit writes PlanTask rows (BR1.3, BR3.1).
    constraints:
      - Unique (plan_id, sequence).
      - 1 to 12 tasks per plan, at least one market_intelligence and at least one competitor_intelligence task; 1..N contiguous sequence values; every task title/description non-empty after trimming within the length caps (Q1 = A, BR1.2).
      - PlanTask rows are never shared between plans and never written by another Unit; U3 reads tasks by reference and owns its own execution records.
      - Deleted with their ResearchPlan only through U2's PlanRepository.deleteByRun port; partial failure leaves remaining rows retryable and reports complete=false (BR3.1).
    relationships:
      - target: ResearchPlan
        direction: incoming
        cardinality: "1 -> 1"
        description: Task belongs to exactly one ResearchPlan.
      - target: MarketIntelligenceExecution
        direction: outgoing
        cardinality: "0..1 -> 0..*"
        description: U3-owned execution record references plan_task_id when capability is market_intelligence; U2 does not write it.
      - target: CompetitorIntelligenceExecution
        direction: outgoing
        cardinality: "0..1 -> 0..*"
        description: U3-owned execution record references plan_task_id when capability is competitor_intelligence; U2 does not write it.

contract_extensions: {}

referenced_u1_owned_entities:
  - name: ResearchRun
    owner: U1
    usage: U2 reads lifecycle_state/input fields through U1-coordinated orchestration and never writes the row directly; planning failures, approvals, and rejections transition it only through U1's ResearchOrchestrator commands.
  - name: ApprovalDecision
    owner: U1
    usage: U2 approval/rejection use cases persist approved/rejected decisions only through U1's single ApprovalDecisionRepository port (C-03); approval_id/run_id/decision/decided_at/plan_version match the contract and exactly one decision per run exists.
  - name: WorkflowCheckpoint
    owner: U1
    usage: U1 persists plan_ready_awaiting_approval, approval_recorded, and terminal checkpoints; U2 contributes no checkpoint rows of its own.
  - name: RunEvent
    owner: U1
    usage: U2 emits run_created/plan_ready/plan_approved/run_rejected/plan_failed through U1's EventSink only; U2 never writes RunEvent rows directly.
```

## Human-Readable Entity Summary

| Entity | Owner | Purpose | Key Constraints |
|---|---|---|---|
| `ResearchPlan` | U2 | One dynamically derived, versioned plan awaiting human approval | One per run; `plan_version` starts at 1; created atomically with tasks as `awaiting_approval`; only `awaiting_approval -> approved \| rejected`; terminal plan states immutable; no same-run re-planning in the MVP |
| `PlanTask` | U2 | One ordered task assigned to a mandatory capability | 1–12 tasks; both `market_intelligence` and `competitor_intelligence` required; trimmed title ≤200 / description ≤2,000; contiguous `sequence` 1..N; `pending` initial status; no P1 capability; unique `(plan_id, sequence)` |

## Key Structural Invariants

- **Single owner and boundary:** U2 owns only `ResearchPlan` and `PlanTask` and writes them only through its `PlanRepository` port (C-14). `ApprovalDecision` is persisted only through U1's single repository port; `ResearchRun`, `WorkflowCheckpoint`, and `RunEvent` are U1-owned. No cross-Unit table write exists.
- **Atomic valid plan:** A plan row and its 1–12 task rows appear together in one transaction only after Q1 validation passes; invalid planner output creates neither plan nor task rows and takes the BR2.3 planning-failure path.
- **Dynamic, not templated:** Task titles/descriptions are generated from the submitted idea, objectives, constraints, and place through `ProviderGateway`; there is no fixed sector catalogue, hardcoded task template, or automatic P1 task. Every valid plan includes both mandatory capabilities.
- **Version authority:** `ResearchPlan.plan_version` is the authoritative plan version; `ApprovePlanRequest.plan_version` when supplied must equal it, else 409 `plan_version_conflict`; `ApprovalDecision.plan_version` records the exact version decided.
- **Terminal decisions immutable:** A plan in `approved` or `rejected` never changes status or version and never triggers automatic same-run re-planning; retry of failed planning creates a new run, not a new version of the same run.
- **Deletion contract:** `PlanRepository.deleteByRun(run_id)` deletes only U2-owned plan/task rows idempotently and returns the shared `DeletionResult`; a partial/failed deletion reports `complete: false`, `remaining_categories: ["plan"]`, and a safe error, and remains retryable without affecting other Units' rows.
