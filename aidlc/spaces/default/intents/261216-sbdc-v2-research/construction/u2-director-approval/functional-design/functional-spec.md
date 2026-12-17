# Functional Specification — u2-director-approval

Grounded in `requirements.md` (FR3, FR4, FR5, FR6, FR10, FR16, FR17, FR19, FR20, FR22, NFR1, NFR2, NFR7), `stories.md` (stories mapped to U2: US1.3, US1.4, US1.5, US1.6, US2.1, US4.1, US4.4, US4.6, US4.7), `components.md` (ResearchPlanner, ResearchOrchestrator), `contract-summary.md` (C-01, C-03, C-14, C-18, error/idempotency rules, contract completeness item 1), `unit-of-work.md`, `unit-of-work-story-map.md`, the U1 design baseline (`construction/u1-research-skeleton/functional-design/`), and the answered `functional-design-questions.md` (Q1–Q4 = A).

This file is the behavioural source of truth for U2 workflows and the plan-approval state machine and is confirmed by the consolidated summary decision (Q1–Q4 = A). It is technology-agnostic. `entities.md` is authoritative for data shape; `rules.md` is authoritative for numbered business rules (`BRx.y`). U2 is an embedded module in the U1-owned Python runtime; U1 remains the sole owner of `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, and `RunEvent`.

## 1. Scope and Actors

- **Actor:** the single project owner (founder/entrepreneur) working through the Research Desk UI; at the U2 boundary the API client acts for the owner with a valid run capability.
- **System actors:** `ResearchPlanner` (Director) generates and owns `ResearchPlan`/`PlanTask`; `ResearchOrchestrator` (U1) owns the run lifecycle, the single `ApprovalDecision` repository port, checkpoints, and events; `ProviderGateway` provides the LLM boundary with timeouts and bounded retries; `ResearchDeskUI` (U6) presents the planning/awaiting/failed/rejected/retry states.
- **Stories directly supported at the U2 boundary:** US1.3 (dynamic plan), US1.4 (planning failure and linked retry), US1.5 (approval gate, persistence, idempotency), US1.6 (rejection and no same-run re-planning), plus U2-owned contributions to US2.1, US4.1, US4.4, US4.7. UI-only criteria and runtime-wide concerns are handed off in `traceability.json`.
- **External boundaries:** the LLM provider is reached only through `ProviderGateway` (deterministic doubles in tests; no live network or API keys). PostgreSQL persistence goes only through U2's `PlanRepository` port. U2 performs no direct cross-Unit table reads or writes.

## 2. End-to-End Workflows

### WF-1 Dynamic Director planning (US1.3, US2.1, US4.1)

1. After a valid run is durably created, U1 moves it from `submitted` to `planning` (history `Planning`) and emits `planning_started`; U2's planning step is invoked with `run_id`, the four persisted inputs (`idea`, `objectives`, `constraints`, `place`), and U1's `EventSink` (C-03). Place is always required at creation (U1 Functional Design Q1); U2 consumes the persisted place and never defaults a market (BR1.1, BR3.3).
2. The Director builds a structured planning request from only the four run inputs and calls `ProviderGateway` for the plan; provider credentials stay inside the provider boundary, and the run capability, cursor, and any secrets are never sent in the prompt or event payloads (BR1.1, BR3.3). Transient provider transport failures follow `ProviderGateway`'s existing bounded retry policy (timeout/attempt/backoff owned by that boundary; no nested retries in U2).
3. The Director validates the returned structured plan before any persistence (BR1.2, Q1 = A): 1–12 tasks; each task has a non-empty trimmed title (≤200 characters) and description (≤2,000 characters); capability is exactly `market_intelligence` or `competitor_intelligence`; both mandatory capabilities are represented by at least one task; sequence is contiguous `1..N` in returned order; optional P1 capabilities are invalid. Valid tasks are the areas/evidence gaps derived from this idea/context — no fixed sector catalogue, no hardcoded template, no template-repair task (BR1.1, BR1.2).
4. On valid output, U2 atomically persists `ResearchPlan(plan_id, run_id, plan_version=1, status=awaiting_approval, created_at)` and all `PlanTask` rows (`plan_task_id`, `plan_id`, trimmed title/description, capability, contiguous sequence 1..N, `status=pending`) through `PlanRepository` in one transaction (BR1.3). If the plan/task write fails, nothing of the plan remains; the attempt follows BR2.3.
5. U1 persists the `plan_ready_awaiting_approval` checkpoint, emits `plan_ready`, and moves the run to `awaiting_approval`/history `Awaiting approval`; the plan status and plan_version are readable through `readPlan`/`RunState.plan`. No worker executes, no evidence is registered, and no report exists while the plan awaits approval (BR1.4).
6. For the UI (U6): S3 `Director planning/loading` reflects `Planning`; S5 `Plan awaiting approval` displays the plan's ordered tasks with the awaiting status and states that no research has started; optional P1 areas are not shown as automatic tasks. UI presentation is traced to U6.

### WF-2 Explicit approval, persistence, and execution start (US1.5, US4.1, US4.2)

1. A client sends `POST /runs/plan/approve` with the Authorization Bearer run capability, an `Idempotency-Key`, and an optional body `{ "plan_version": <integer≥1> }` (C-01). Missing/malformed/unknown/foreign/deleted capability returns 401 `unauthorized_run`; deletion `in_progress`/`incomplete` returns 409 `invalid_state` (BR2.1, BR3.2).
2. U1 serializes the decision on the run and checks idempotency (scope `(approve_plan, run capability, key)`): same key + same payload replays the stored response without side effects; same key + different payload returns 409 `conflict` retryable false (BR2.1, BR2.5).
3. Require `lifecycle_state = awaiting_approval` and a persisted current plan; otherwise return 409 `invalid_state` with no mutation. If `plan_version` is supplied and differs from `ResearchPlan.plan_version`, return 409 `plan_version_conflict` before recording any decision or status change (BR2.1, Q3 = A).
4. Persist exactly one `ApprovalDecision(approval_id, run_id, decision=approved, decided_at, plan_version=persisted plan plan_version)` through U1's single `ApprovalDecisionRepository` port; update `ResearchPlan.status` to `approved` through U2's `PlanRepository`; U1 sets `lifecycle_state=executing`/history `In progress` and `approved_plan_version`, persists the `approval_recorded` checkpoint, and emits `plan_approved` (BR2.1).
5. Return 200 `{ lifecycle_state: "executing", history_status: "In progress", approval: { decision: "approved", decided_at, plan_version } }`. The orchestrator then starts/resumes execution from the approved plan version; workers receive tasks only from that approved plan (BR1.4, BR2.1).
6. A different-key approval of an already-approved run returns 200 with the stored approval (no second decision, no second execution; BR2.1, BR2.5). Concurrent approve/reject requests are serialized so exactly one persists; the loser returns 409 `invalid_state`, or 409 `plan_version_conflict` if its supplied version is stale (BR2.5, Q3 = A). A reject after approval, or approve after rejection, returns 409 `invalid_state` (BR2.1, BR2.2).
7. Restart before a decision: the persisted plan remains `awaiting_approval` with the same `plan_version` and ordered tasks; the user can approve or reject after restart (BR3.2). Restart after approval: execution resumes from the `approval_recorded` checkpoint without a second decision or repeated completed work (BR2.1, BR3.2).

### WF-3 Plan rejection and new-run flow (US1.6, US4.1, US4.2)

1. A client sends `POST /runs/plan/reject` with the valid run capability and `Idempotency-Key`. Require no deletion in progress/incomplete and `lifecycle_state = awaiting_approval` with a current plan; otherwise return 409 `invalid_state` (BR2.2).
2. Same-key/same-body duplicate replays the stored 200 rejection; any other duplicate once a decision is recorded—or an approve after rejection—returns 409 `invalid_state` (BR2.2, BR2.5, Q3 = A).
3. Persist `ApprovalDecision(decision=rejected, decided_at, plan_version=persisted plan plan_version)` through U1's single port; update `ResearchPlan.status` to `rejected` via `PlanRepository`; U1 sets `lifecycle_state=rejected`/history `Rejected`, persists the `terminal` checkpoint, and emits `run_rejected` (BR2.2).
4. Return 200 `{ lifecycle_state: "rejected", history_status: "Rejected", approval: { decision: "rejected", decided_at, plan_version } }`. Perform no research, evidence collection, report, or PDF; the plan and run are permanently non-executable; the MVP performs no automatic same-run re-planning (BR2.2).
5. To change direction, the user submits a new research run from the composer (new run capability, new plan); the rejected plan stays immutably `rejected` (BR2.2). U6 returns focus to the composer for S6; that UI focus behavior is U6's responsibility (AC1.6.1 UI portion).

### WF-4 Planning failure and linked safe retry (US1.4, US4.1, US4.2)

1. **Failure triggers:** `ProviderGateway` exhausts its bounded retries for a transient provider/network failure (`provider_unavailable`, `provider_timeout`, `rate_limited`, auth/configuration failure); or the returned plan fails BR1.2 validation (malformed/non-JSON output, missing/over-bound fields, missing a mandatory capability, unsupported/P1 capability, non-contiguous plan); or atomic plan/task persistence fails before any row commits (BR1.2, BR2.3, Q2 = A).
2. **Terminal failure record:** Before any executable work exists, U1/U2 record `lifecycle_state=failed`/history `Failed`, `outcome=FAILED`, `failure_code=plan_failed`, `failure_stage=planning`, `retry_allowed=true`, and a safe plain-language `failure_reason` (no stack traces, internal paths, raw run ID, secrets, or raw input); no `ResearchPlan`/`PlanTask`, no approving `ApprovalDecision`, no worker execution, evidence, report, or PDF is created (BR2.3).
3. U1 persists the terminal checkpoint and emits `plan_failed` with safe `message`, `retryable` (`false` for auth/configuration errors, `true` for transient provider failures), and `retry_allowed: true`. The failed run is never labelled `Completed` or `Completed with limitations`; the reasons/messages shown in the conversation and history (S4/S13) are rendered by U6.
4. No schema-repair prompt, no deterministic template plan, no silent dropping of invalid tasks, and no partial plan is ever produced; the provider's bounded transient retry policy is the only automatic retry (BR2.3, Q2 = A).
5. **Retry:** `POST /runs/retry` with the valid failed-run capability and `Idempotency-Key` is eligible only when the run is `failed` with `failure_stage=planning` (`retry_allowed=true`), and only when no run is active globally (including submitted/planning/awaiting_approval/executing/auditing/reworking or deletion-pending), otherwise 409 `invalid_state` or 409 `conflict` retryable false `recovery_action=resume` respectively (BR2.4, Q4 = A).
6. On eligible retry, create a NEW run with a new 256-bit opaque capability, copy the failed run's `idea_text`, `objectives`, `constraints`, and `place` exactly, store `retry_of_run_id` server-side only (never in the client response), persist lifecycle `submitted`/history `Planning` plus the `run_created` checkpoint, emit `run_created`, and start planning for the new run (BR2.4). The failed run stays terminal and immutable (BR2.4).
7. Return 201 `{ run_id: <new capability>, lifecycle_state: "submitted", history_status: "Planning", created_at, retry_of_failed_attempt: true }`. Same-key/same-body retry replays the same new-run capability/201 (scope `(retry, failed run capability)`); a different key can create another linked attempt only when no run is active globally; retry idempotency records are retained 24h or until the failed run is deleted. Any active, rejected, stopped, completed, or non-planning-failed run returns 409 `invalid_state`; the MVP never re-plans the same run (BR2.4).
8. U6 shows `Failed` in history with the error and safe retry action (S4/S13) and starts a new turn with `Building your research plan` while retrying; UI presentation and AT coverage are U6/U7 handoffs.

### WF-5 Restart, resume, and plan durability (US1.5, US4.1, US4.7)

1. Every `ResearchPlan`/`PlanTask` write is committed in PostgreSQL through `PlanRepository` before the planning step acknowledges/emits `plan_ready`; no plan state lives only in process memory (BR1.3, BR3.2).
2. On restart during planning: the run reloads from its persisted state and unique workflow thread; an uncommitted planning attempt is retried as the same run's planning step, never producing duplicate plans or duplicate task rows (BR3.2, U1 BR3.8).
3. On restart while awaiting approval: `readPlan` returns the same `plan_id`, `plan_version`, `status=awaiting_approval`, and ordered tasks; approve/reject after restart behaves exactly as WF-2/WF-3 and creates no second plan or decision (BR3.2, BR2.1, BR2.2).
4. On restart after an approval decision: the orchestrator resumes from the `approval_recorded` checkpoint without recording a second `ApprovalDecision`, repeating completed work, or creating a second execution; a rejection remains terminal (BR2.1, BR2.2, BR3.2).
5. Plan/task rows are isolated by `run_id`; a request authorized for run A can never read, approve, reject, or delete run B's plan or tasks (BR1.3, BR3.3; U1 capability isolation).

### WF-6 Plan/task deletion in coordinated run deletion (US4.4)

1. U1's deletion coordinator invokes U2's `deleteByRun(run_id)` port as part of owner-requested deletion or retention cleanup (C-18, BR3.1). U2 deletes only its own `PlanTask` rows then `ResearchPlan` rows for that run through `PlanRepository`, idempotently.
2. On complete success U2 returns `DeletionResult { unit: "U2", deleted_categories: ["plan"], remaining_categories: [], complete: true }`. Missing rows are treated as already deleted (idempotent success).
3. On any failure U2 returns `complete: false` with `deleted_categories` naming only what was actually removed, `remaining_categories: ["plan"]` when plan/task rows remain, and a safe error string without stack traces, raw IDs, or raw inputs. U2 never reports success while rows remain and never deletes or reports other Units' rows; retrying `deleteByRun` continues cleanup until `complete: true` (BR3.1).
4. U1 aggregates all providers' results; partial deletion returns 503 `deletion_incomplete` retryable true with `recovery_action: retry_delete` and is not cached (U1 BR6.1). U2 also removes its retry-idempotency records for the failed run when that run is deleted through the same deletion flow.

## 3. State Machines

### 3.1 ResearchPlan.status and PlanTask.status

```mermaid
stateDiagram-v2
  [*] --> awaiting_approval: valid plan + tasks persisted atomically (plan_version=1)
  awaiting_approval --> approved: approvePlan (ApprovalDecision approved, U1 lifecycle executing)
  awaiting_approval --> rejected: rejectPlan (ApprovalDecision rejected, U1 lifecycle rejected)
  approved --> [*]
  rejected --> [*]
```

- **ResearchPlan transitions:** only `awaiting_approval -> approved` (BR2.1) and `awaiting_approval -> rejected` (BR2.2). `approved` and `rejected` are terminal for the plan; no transition exists between them, and no same-run re-planning or automatic plan regeneration occurs in the MVP. Any other transition attempt returns 409 `invalid_state` (or 409 `plan_version_conflict` for a stale approval `plan_version`) and makes no change (BR2.1, BR2.2, BR2.5).
- **plan_version:** starts at 1 (Q1–Q2 = A) and increments only if a plan for the same run is revised/regenerated (not performed in the MVP); the persisted value is authoritative for `ApprovePlanRequest.plan_version` and `ApprovalDecision.plan_version`.
- **PlanTask.status:** initialized `pending` in the plan-creation transaction (BR1.3). U2 planning/approval/rejection/failure use cases do not mutate it; U3 worker execution status is owned by `MarketIntelligenceExecution`/`CompetitorIntelligenceExecution` records, and no other Unit writes PlanTask rows.
- **Run lifecycle mapping (U1-owned, referenced):** `planning -> awaiting_approval` when a valid plan is durable (BR1.3/BR1.4); `awaiting_approval -> executing` on approval (BR2.1); `awaiting_approval -> rejected` on rejection (BR2.2); `planning -> failed` with `failure_stage=planning`, `failure_code=plan_failed`, `retry_allowed=true` on planning failure (BR2.3). See U1's full lifecycle state machine for all other states; U2 introduces no new lifecycle states.

### 3.2 Approval/retry decision outcomes

| Request condition | Result | Rule |
|---|---|---|
| Same `Idempotency-Key` + same body on approve/reject/retry | Stored response replayed (same decision or same new-run capability; 200/201) | BR2.1, BR2.2, BR2.4, BR2.5 |
| Same key + different body | 409 `conflict` retryable false; no mutation | BR2.1, BR2.2, BR2.4 |
| Approve with stale/mismatched supplied `plan_version` | 409 `plan_version_conflict` before any decision | BR2.1, BR2.5 |
| Approve on non-`awaiting_approval` run | 409 `invalid_state` (except different-key approve on already-approved run → stored 200) | BR2.1, BR2.5 |
| Different-key approve after approval | 200 stored approval; no second decision/execution | BR2.1, BR2.5 |
| Reject after any decision, or approve after rejection | 409 `invalid_state` | BR2.1, BR2.2, BR2.5 |
| Concurrent approve vs reject (or duplicates) | Serialized; exactly one decision; loser 409 `invalid_state`/`plan_version_conflict` | BR2.5 |
| Retry on failed planning run, no active run | 201 new run/capability with copied inputs and server-side link | BR2.4 |
| Retry on failed planning run while another run is active | 409 `conflict` retryable false `recovery_action=resume` | BR2.4 |
| Retry on active/rejected/stopped/completed/non-planning-failed run | 409 `invalid_state` | BR2.4 |
| Invalid plan output or exhausted provider planning retries | Terminal `failed`, `plan_failed`, `retry_allowed=true`, no plan rows | BR1.2, BR2.3 |
| Deletion in progress/incomplete while approving/rejecting/retrying | 409 `invalid_state`; no work | BR2.1, BR2.2, BR2.4 |

## 4. Entity-Relationship Diagram (Derived from `entities.md`)

```mermaid
erDiagram
  ResearchRun ||--o| ResearchPlan : "planned_by"
  ResearchPlan ||--|{ PlanTask : "contains 1..12"
  ResearchPlan ||--o| ApprovalDecision : "decided_by_version"
  ResearchRun ||--o{ WorkflowCheckpoint : "checkpoints (U1)"
  ResearchRun ||--o{ RunEvent : "emits (U1)"
  PlanTask ||--o{ MarketIntelligenceExecution : "realized_by (U3)"
  PlanTask ||--o{ CompetitorIntelligenceExecution : "realized_by (U3)"
```

`ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, and `RunEvent` are U1-owned and shown for relationship context only; U2 writes only `ResearchPlan` and `PlanTask` through its repository port, with `ApprovalDecision` persisted only through U1's single repository port.

## 5. Derived Rules Summary (from `rules.md`)

| Rule | Summary |
|---|---|
| BR1.1 | Dynamic context-derived Director planning from idea/objectives/constraints/place; no fixed sector catalogue/template; no automatic P1 |
| BR1.2 | Valid plan: 1–12 tasks, both mandatory capabilities, trimmed title ≤200 / description ≤2,000, contiguous sequence 1..N; invalid plan never repaired |
| BR1.3 | Atomic plan + ordered `pending` tasks as `plan_version=1`/`awaiting_approval`; one current plan per run; status not advanced by U2 planning/approval |
| BR1.4 | No workers/evidence/report/PDF before explicit persisted approval; workers receive tasks only from an approved plan version |
| BR2.1 | Approve requires `awaiting_approval`; stale `plan_version` → 409 `plan_version_conflict`; decision only through U1 port; duplicate approve idempotent; restart resume |
| BR2.2 | Reject requires `awaiting_approval`; terminal `rejected`; no research/evidence/report/PDF; no same-run re-planning; post-decision reject 409 |
| BR2.3 | Planning failure → terminal `failed`/Failed, `plan_failed`/`planning`, `retry_allowed=true`, safe reason, no partial plan/approval/work, no repair/template fallback |
| BR2.4 | Retry creates new linked run/capability with copied inputs, server-side link, failed run immutable, one-active-run guard, same-key replay, non-eligible 409 `invalid_state` |
| BR2.5 | Approve/reject serialized per run; exactly one decision/execution; loser 409; duplicate same-key replay |
| BR3.1 | `deleteByRun` removes only U2 plan/task rows idempotently; `DeletionResult` reports partial failure honestly and remains retryable |
| BR3.2 | Durable plan/task/approval state survives restart and resumes from checkpoint without duplicate plans/decisions/executions |
| BR3.3 | Planning prompt gets only needed inputs; no capability/credentials/raw input/stack traces in logs/errors/events; U2 never writes browser storage |

## 6. Edge Cases and Explicit Handling

| Condition | Expected Behaviour | Rule |
|---|---|---|
| Provider returns non-JSON, missing fields, >12 tasks, >200 title, >2,000 description, missing/unsupported capability, P1 capability, or duplicate/non-contiguous order | Invalid plan; no plan/task rows; terminal `failed` with `plan_failed`/`planning`, `retry_allowed=true`, safe reason; no repair prompt/template/partial persistence | BR1.2, BR2.3 |
| Provider has only market or only competitor task | Invalid plan (missing mandatory capability); planning failure path; never accepted for later limitation | BR1.2, BR2.3 |
| Transient provider outage/timeout/rate limit during planning | `ProviderGateway` bounded retries exhausted → planning failure path with retryable true; no template fallback | BR1.1, BR2.3 |
| Auth/configuration provider error during planning | Terminal `failed`/`plan_failed`; `retryable: false` in `plan_failed`, `retry_allowed: true` for later linked retry after config fix; safe reason | BR2.3, BR2.4 |
| Plan persistence transaction fails halfway | Roll back; no partial plan/tasks; planning failure path; restart/idempotency safe | BR1.3, BR2.3 |
| Approve while run not `awaiting_approval` | 409 `invalid_state`; no decision/execution | BR2.1 |
| Approve with stale/mismatched `plan_version` | 409 `plan_version_conflict` before any decision; persisted plan_version authoritative | BR2.1, BR2.5 |
| Duplicate approve, same key | Stored 200 response replayed; no second decision/execution | BR2.1, BR2.5 |
| Duplicate approve, new key after approval | Stored approval 200; no second decision/execution | BR2.1, BR2.5 |
| Reject after approval, or approve after rejection | 409 `invalid_state`; no mutation | BR2.1, BR2.2, BR2.5 |
| Concurrent approve and reject | Serialized; exactly one decision persists; loser 409 `invalid_state` | BR2.5 |
| Restart while awaiting approval | Same plan/version/tasks reload; approve/reject works; no duplicate plan/decision | BR2.1, BR3.2 |
| Restart after approval | Resume from `approval_recorded`; no second decision or duplicate execution | BR2.1, BR2.5, BR3.2 |
| Retry from failed planning run, no active run | 201 new run/new capability/copied inputs/server-side `retry_of_run_id`; failed run immutable | BR2.4 |
| Retry same key | Replays same new-run capability/201; no extra run | BR2.4 |
| Retry different key while active run exists | 409 `conflict` retryable false `recovery_action=resume` | BR2.4 |
| Retry on active/rejected/stopped/completed/non-planning-failed run | 409 `invalid_state`; no mutation | BR2.4 |
| Failed run deleted, then retry requested with its former capability | 401 `unauthorized_run`; deleted capability cannot be used; retry idempotency records removed with failed run | BR2.4, BR3.1 |
| Approval/rejection/retry during deletion `in_progress`/`incomplete` | 409 `invalid_state`; no work | BR2.1, BR2.2, BR2.4 |
| Plan/task deletion partial failure | `DeletionResult complete=false`, `remaining_categories=["plan"]`, safe error, retryable; never false success | BR3.1 |
| Another run's plan accessed with wrong capability | 401 `unauthorized_run`; no plan/task data | BR1.3, BR3.3 |
| Logs/events/errors inspected | No run capability, cursor, credentials, raw input, raw provider output, stack traces, or internal paths; planning prompt excludes run capability/secrets | BR3.3 |
| Lost run capability | Failed run cannot be retried/reopened/deleted via bearer path; no account recovery; existing capability path only | BR2.4, U1 BR6.1 |

## 7. Traceability Handoffs

`traceability.json` lists every acceptance criterion of every story mapped to U2 (39 ACs across US1.3, US1.4, US1.5, US1.6, US2.1, US4.1, US4.4, US4.6, US4.7). U2 covers the planning, approval, rejection, planning-failure/retry, durable-restart, and plan-deletion criteria with `BR1.1`–`BR3.3`. UI presentation and focus/display criteria are handed to U6; worker/tool/evidence/auditor/report/PDF criteria are handed to U3/U4/U5/U1 as named in `traceability.json`; deterministic full-workflow AT-01–AT-10 harness criteria are handed to U7; runtime-wide capability/auth/event/retention criteria are handed to U1. No unowned acceptance criterion remains, and every rule not directly mapped to an AC is explained in `reverse` (BR3.3 privacy/redaction derives from NFR1/NFR7).
