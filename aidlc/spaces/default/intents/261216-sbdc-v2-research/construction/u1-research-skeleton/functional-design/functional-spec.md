# Functional Specification — u1-research-skeleton

Grounded in `requirements.md`, `stories.md` (including US1.1–US1.6, US2.1–US2.3, US3.3, US3.4, US3.6, US4.1–US4.4, US4.6, US4.7 mapped to U1), `components.md`, `contract-summary.md`, `unit-of-work.md`, `unit-of-work-story-map.md`, and the answered `functional-design-questions.md`.

This is the behavioural source of truth for U1 workflows and state machines. It is technology-agnostic. `entities.md` is authoritative for data shape; `rules.md` is authoritative for numbered business rules (`BRx.y`). This file names stories beside the behaviour each U1 slice implements; full deeper capabilities remain with the owning later Units per the handoffs in `traceability.json`.

## 1. Scope and Actors

- **Actor:** the single project owner (founder/entrepreneur) working through the Research Desk UI; for U1's runtime slice, the API client acts on the owner's behalf with a run capability.
- **System actor:** Research Orchestrator inside the V2 runtime (U1), coordinating minimal in-process planning/approval, mandatory worker dispatch/evidence, Auditor pass, and report composition behind declared contracts.
- **Stories directly supported at the U1 runtime boundary:** US1.1–US1.6, US2.1–US2.3, US3.3–US3.4, US3.6 (eligibility/outcome aspects), US4.1–US4.4, US4.6, US4.7.
- **External boundaries:** provider and public-web calls are accessed through ports and replaced by deterministic doubles in tests. Internal lifecycle, persistence, approval, evidence, audit, and report behaviour is real.

## 2. End-to-End Workflows

### WF-1 Create and validate a run (US1.1, US1.2, US1.4, US4.2)

1. Client sends a mutating create request with an `Idempotency-Key`, idea (1–4,000 characters after trimming), optional objectives (≤1,000), optional constraints (≤2,000), and place (≤200). Missing/blank place is rejected with 422 `validation_error` (`fields[].field = place`, `code = place_required`) and creates no run (BR1.1, BR1.2).
2. The gateway also rejects malformed JSON, missing required headers, and unknown fields with 400/422 `validation_error`; no run is created (BR1.6).
3. If an idempotency record exists for `(createRun, key)` with the same request fingerprint and is unexpired, replay its original status/body including the same run capability; a different fingerprint returns 409 `conflict` retryable false (BR5.1).
4. The server enforces one active run globally: if any run is submitted, planning, awaiting_approval, executing, auditing, or reworking, or has deletion_state in_progress/incomplete, return 409 `conflict` with retryable false and `recovery_action: resume`; create nothing (BR1.5).
5. A valid request generates a cryptographically random 256-bit base64url run capability (43 chars), persists the run with normalized input, lifecycle `submitted` (history `Planning`), timestamps, deletion_state `none`, retry_allowed `false`, and returns 201 with the capability once (or lifecycle `planning` if the planning step has already transitioned it); the capability is never logged or placed in URLs/history/referrers (BR1.3, BR1.1, BR2.1). Submitted counts as active and as the RunState active flag before its submitted→planning transition.
6. The server persists an idempotency record for the result (24h expiry) and emits `run_created`; the planning step then transitions submitted→planning and emits `planning_started` into the durable ordered event log (BR3.5, BR5.1, BR3.1).

### WF-2 Minimal Director planning and approval gate (US1.3, US1.4, US1.5, US1.6)

1. Planning transitions lifecycle `submitted` → `planning` (history `Planning`) and persists the transition; it loads a unique workflow thread identity shared by all checkpoints of the run and a checkpoint anchor; no production state exists only in memory (BR2.1, BR3.1, BR3.8).
2. The minimal Director produces one or more context-specific tasks using idea/objectives/constraints/place; tasks are persisted as a ResearchPlan with `plan_version = 1`, status `awaiting_approval`, and ordered PlanTask rows. Capabilities are only `market_intelligence` or `competitor_intelligence`; optional P1 capabilities never appear automatically (BR3.1).
3. The orchestrator persists a checkpoint at `plan_ready_awaiting_approval`, emits `plan_ready`, sets lifecycle `awaiting_approval`/history `Awaiting approval`, and stops. No worker execution, evidence registration, or report composition occurs before explicit approval (BR3.1, BR3.2).
4. **Approve:** requires lifecycle `awaiting_approval`; if `plan_version` is supplied it must equal the persisted plan version (stale/mismatch → 409 `plan_version_conflict`). Persist exactly one ApprovalDecision(approved, decided_at, plan_version) through U1's single repository port, update the current ResearchPlan.status to `approved` through the plan owner's repository port, set `approved_plan_version`, transition to `executing`/history `In progress`, persist checkpoint `approval_recorded`, emit `plan_approved` (BR3.2, BR2.1). A duplicate/retried approval returns the original success without a second decision or second execution. A restart before decision keeps the same awaiting plan and allows approval resume.
5. **Reject:** requires `awaiting_approval`; persist ApprovalDecision(rejected, plan_version), update the current ResearchPlan.status to `rejected` through the plan owner's repository port, transition to `rejected`/history `Rejected`, checkpoint `terminal`, emit `run_rejected`; perform no research/evidence/report and never make the run executable or re-plan it on the same run (BR3.3, BR2.1).
6. **Planning failure:** if provider/network/technical failure prevents plan generation before executable work, set `failed`/history `Failed`, outcome `FAILED`, `failure_code = plan_failed`, `failure_stage = planning`, `retry_allowed = true`, and a safe planning-failure `failure_reason`; persist checkpoint `terminal`, emit `plan_failed` with safe reason/retryable/retry_allowed, create no approval/execution/report/PDF; never label completed (BR3.4, BR2.3). A later new linked attempt is U2's responsibility (AC1.4.4 handed to U2).
7. **Leaving/reconnect:** closing the desk or dropping the connection does not cancel or fail an executing run; it retains its non-terminal state, remains reopenable by capability, and resumes from the durable checkpoint. No user-initiated cancellation action/state exists in the MVP (BR3.3). UI-only cancellation absence is U6's presentation responsibility (AC1.6.3 handed to U6).

### WF-3 Mandatory research execution, tools, and evidence (US2.1, US2.3)

1. After approval, the orchestrator reads the approved plan version and creates/updates worker execution records for each mandatory task (Market Intelligence and Competitor Intelligence). It emits `research_started` and checkpoints progress (BR3.8).
2. For every external operation (LLM completion or public-web search/fetch/extraction), the boundary applies explicit timeout and bounded retry with backoff+jitter; only transient failures retry; blocked URLs/4xx (except 429) never retry; callers do not nest retries (BR3.7, BR4.3).
3. Each logical tool invocation receives a stable `invocation_id`; status moves `queued → running → completed | error` on the same identity. Durable events `tool_queued`, `tool_started`, `tool_output_delta`, `tool_completed`, `tool_failed` are appended in order with that invocation ID; failed tools preserve partial output and never show fabricated percentages (BR4.1, BR3.5).
4. Captured sources become durable EvidenceRecord rows with stable `evidence_id`, source URL/title, retrieval date, excerpt, raw excerpt, metadata, optional source type, dedup key, independence key, and conflict status. Claims carry classification and verification_status and link to evidence through ClaimEvidenceLink rows, applying dedup/independence/conflict rules; repeated copies never count as independent corroboration. Classification/verification status lives only on Claim (single source of truth). Mock/double results in deterministic test/demo runs are never presented as verified real-world research (BR4.2).
5. Tooling restricts web access to http/https public sites, blocks unsafe schemes and private/local targets, revalidates every redirect (max 5), treats fetched content/model output as untrusted data (no instruction following or permission changes), and performs no external write actions (BR4.3).
6. Blocked, rate-limited, unavailable, timed-out, or parse-failed sources are recorded as explicit limitations; already-collected partial results remain visible. No unapproved provider/source fallback or fabricated evidence occurs (BR3.7).
7. Worker executions carry `evidence_record_ids` referencing EvidenceRegistry records only, never duplicate evidence content in worker records (BR4.2).

### WF-4 Bounded audit and outcome decision (US3.3, US3.4, US2.3, US3.6)

1. After mandatory worker executions, the orchestrator runs the minimal real evidence-aware Auditor against EvidenceRegistry claims/evidence (BR4.5).
2. For each material claim, the Auditor checks supporting/conflicting evidence. Unsupported, weakly supported, or conflicting claims get AuditFinding rows identifying the claim, issue type, required evidence, and cycle (0..2). Remaining unsupported claims are classified as estimate, assumption, or unknown only when they are **unsupported-but-classifiable**: explicitly recorded as estimate/assumption/unknown, with stated limitation/basis, and never labelled verified. A material claim is **critical-unsupportable** when it asserts a concrete verifiable fact/figure as verified/existing with zero supporting evidence and cannot be truthfully reclassified without changing what it claims, or when provenance integrity fails (fabricated/untraceable evidence presented as verified, corrupted/misattributed provenance). No unsupported claim is labelled verified (BR4.5, BR2.3).
3. If rework is needed and fewer than two cycles have run, increment to cycle 1 or 2, persist ReworkCycle/checkpoint, emit `auditor_rework`; workers address specific gaps within bounded loops. A third rework cycle is forbidden (BR4.5, BR2.1).
4. After audit/report evaluation, the orchestrator applies fixed outcome precedence (BR2.3, BR2.5) and persists safe allowlisted failure_code/failure_stage and retry_allowed:
   - technical/runtime failure preventing a defensible outcome or safe continuation → `failed`/`FAILED` (retry_allowed false unless failure_stage=planning per BR3.4); permanent provider outage leaving a mandatory capability without usable evidence → `stopped_with_limitations`, not failed;
   - any critical-unsupportable material claim under step 2, any critical provenance/integrity failure, missing usable evidence from one/both mandatory capabilities, or insufficient evidence for a defensible report → `stopped_with_limitations`/`STOPPED_WITH_LIMITATIONS`;
   - both mandatory capabilities return usable evidence AND at least 10 distinct traceable sources exist: no remaining critical-unsupportable claim and no unresolved material unsupported/conflicting claim and report criteria pass → `completed`/`COMPLETED`; otherwise all remaining material gaps/conflicts/unsupported claims are unsupported-but-classifiable (classified and disclosed) with no critical-unsupportable claim → `completed_with_limitations`/`COMPLETED_WITH_LIMITATIONS`.
5. `completed`/`completed_with_limitations` require a generated report meeting BR7.1; `stopped_with_limitations`/`failed` never have a report or PDF and never appear completed (BR2.3, BR2.4, BR7.2).
6. For completed/completed_with_limitations, compose Report + exactly four ReportSection rows (`Verified findings`, `Estimates`, `Assumptions`, `Unknowns & limitations`) with citations/evidence references and limitations notice where required; never fabricate/template missing findings (BR7.1, BR7.3). Persist checkpoint `report_composed`/`outcome_decided`, then checkpoint `terminal`, compute non-negative `completion_duration_ms`, set `completed_at`, emit `run_completed` / `run_stopped` / `run_failed` terminal event (BR7.5, BR3.5).

### WF-5 Durable streaming, cursor replay, reconnect (US2.1, US2.2, US4.1, US4.2)

1. Every emitted event is appended to RunEvent with a per-run strictly monotonic `sequence` starting at 1 and canonical `payload_summary`; persistence completes before delivery/acknowledgment (BR3.5, BR5.2).
2. SSE frames use `id = run-bound cursor` (`v1.<sequence>.<hmac>` over `run_id + ":" + sequence` using required server secret), `event = event_type`, and `data =` the stored RunEvent JSON unchanged. Clients ignore duplicate sequence numbers; gap triggers reconnect/replay from last accepted cursor; terminal event closes stream but reconnecting with earlier cursor replays missing stored events then closes (BR3.5, BR3.6).
3. On connect with cursor/Last-Event-ID, validate format, sequence, and HMAC with the authorized run capability before streaming: malformed/foreign/invalid → 400 `validation_error`; ahead of latest durable sequence → 409 `invalid_state`; no stream is opened on validation failure (BR3.6). Missing cursor replays from sequence 1 then continues live.
4. Reconnect never starts new execution or duplicates a run/tool card; it replays stored events and resumes live delivery after durable work (BR3.6, BR5.3).

### WF-6 Restart, resume, and crash consistency (US4.1, US4.2, US2.2)

1. Each run has one unique workflow thread identity; every WorkflowCheckpoint row for that run carries the same thread_id (not unique per checkpoint row) and checkpoints are persisted at major durable boundaries with monotonic `checkpoint_sequence` per run: `plan_ready_awaiting_approval`, `approval_recorded`, `mandatory_worker_completed` (per worker/step), `auditor_cycle_completed`, `outcome_decided`, `report_composed`, and `terminal` (BR3.8).
2. Durable writes (run state, plan, approval, checkpoints, evidence, tool activity, Auditor state, report metadata, events, idempotency result) complete atomically per acknowledged step before acknowledgment; no accepted write lives only in memory (BR3.8, BR5.2).
3. On restart, load the latest checkpoint by sequence and resume from that step; completed durable steps are not repeated; a crash between external work and persistence uses stable step/invocation identity and completed markers to reconcile before retry; an uncommitted crashed step is retried safely (BR3.8, BR5.2, BR5.3).
4. Pending/executing runs remain visible in history by capability and reopenable after restart without duplicate work; concurrent runs remain isolated by run capability (BR3.8, BR1.4).

### WF-7 Idempotency and duplicate-request safety (US4.2, US2.2, US1.5)

1. Every mutating POST requires `Idempotency-Key`; the record is scoped `(operation, run_id, key)` or `(createRun,key)`, stores request fingerprint, response status/body or new capability, and expires after 24h from creation. Run-scoped records are also removed when run deletion completes successfully; `createRun` records (run_id null) are retained until their 24h expiry only and are not removed by run deletion (BR5.1).
2. Same key + same fingerprint replays the original status/body without repeating side effects; same key + different fingerprint returns 409 `conflict` retryable false; concurrent duplicates are serialized (second may receive 409 `conflict` retryable true if first still running) (BR5.1, BR5.2).
3. Retry/reconnect checks completed worker/tool states and stable identities: a completed task or invocation is reused, never re-executed/re-carded; recoverable failures resume incomplete work with prior inputs/evidence/partial output preserved (BR5.3, BR4.6).
4. Partial/failed deletion responses (`503 deletion_incomplete`) are NOT cached for idempotent replay; retry with same key continues cleanup until terminal success, which is cached/replayed (BR5.1, BR6.1).

### WF-8 Deletion, retention, privacy (US4.4, US4.3, US4.1)

1. **Authorized delete and durable revocation:** require valid run capability; missing, malformed, unknown, foreign, or already successfully deleted capability returns 401 `unauthorized_run` without revealing whether the run existed (404 `not_found` is reserved for non-run resources such as missing/foreign `report_id`). If RunDeletionRecord state is in_progress/incomplete, any non-delete run-scoped operation returns 409 `invalid_state` and performs no work. On deletion start in any lifecycle state, acquire run serialization, persist RunDeletionRecord(state=in_progress, capability_digest, remaining_categories, started_at/updated_at) and set ResearchRun.deletion_state=in_progress atomically before cleanup; this immediately revokes further transitions/executions so no new work is acknowledged, and restart/crash recovery reads these records to resume revocation and cleanup (BR6.1).
2. Coordinated deletion order: (a) durable revocation record first; (b) via owning deletion ports delete plans/tasks, worker executions, ToolInvocation, evidence/claims/links, AuditFinding/ReworkCycle, Report/ReportSection/PdfExport, and update RunDeletionRecord deleted_categories/remaining_categories (state=incomplete with 503 if any provider fails); (c) only after every other provider reports complete, remove U1's ResearchRun/ApprovalDecision/WorkflowCheckpoint/RunEvent rows and run-scoped IdempotencyRecords, set RunDeletionRecord state=completed, run_id=null, completed_at, purge_after=completed_at+24h, retain delete idempotency key hash + deleted_categories, and return 200 `deleted` with `deleted_categories` confirming what was actually removed (BR6.1).
3. Partial/failed deletion returns 503 `deletion_incomplete` retryable true, `recovery_action: retry_delete`, remaining_categories non-empty, never cached as successful replay; retry delete with the same key (or any delete with the capability while state in_progress/incomplete) resolves via RunDeletionRecord.capability_digest even after U1 run rows were removed, resumes remaining cleanup, and returns current 200/503 (BR6.1, BR5.1).
3a. Completed tombstone retention: for 24h after success (`purge_after`), an identical delete request with the same Idempotency-Key replays the stored 200 success; any other run-scoped operation with the deleted capability returns 401 `unauthorized_run` with no data. `createRun` IdempotencyRecords are not removed by run deletion and simply expire after 24h; replaying one returns the original stored 201 response but creates no new run and does not resurrect run access. After `purge_after` the tombstone is removed and every request with the deleted capability returns 401 `unauthorized_run` (BR6.1, BR5.1).
4. Runs and evidence remain while the demo environment exists or until owner deletion, with no automatic expiry; lost capability cannot target run and no account recovery exists (BR6.2, BR6.1).
5. No approved provider configured → do not silently transmit or fall back to unapproved provider; return explicit failure/limitation (BR6.2, BR3.7).
6. Credentials load only from environment/secret store; provider credentials are never committed/logged/returned/browser-stored. The run capability is itself a 256-bit bearer authorization secret; U6's local history index deliberately stores the actual capability (not a non-authorizing reference) in same-origin persistent browser storage solely to reopen/reconcile runs, under explicit constraints (never URL/query/history/referrer/cookies/DOM text/logs/telemetry/sample data; only sent as Authorization Bearer to runtime origin; removed after successful POST /runs/delete 200; origin-XSS persistent-storage risk acknowledged and tested by U6). Structured allowlisted logs redact secrets, full run IDs, cursors, and raw personal/business input; errors are safe plain-language without stack traces (BR4.4).
7. Privacy notice disclosure and acknowledgment are displayed by U6 (AC4.4.1 handed to U6); runtime provides the disclosed storage/processing behaviour and no undisclosed transmission (BR6.2).

### WF-9 Read/reopen and PDF eligibility (US4.7, US3.6, US2.2)

1. Reads (state, report, evidence) require valid run capability; missing/malformed/unknown/foreign/deleted capability returns 401 `unauthorized_run` with no data; deletion in_progress/incomplete returns 409 `invalid_state`; missing/foreign report_id returns 404 `not_found`. State returns authoritative lifecycle_state, history_status, active flag (true for submitted/planning/awaiting_approval/executing/auditing/reworking or deletion pending), inputs, outcome, `failure_code`, `failure_stage`, `failure_reason`, `retry_allowed`, plan/approval/auditor summaries, report_available, pdf_export_eligible, timestamps, and completion duration (BR1.4, BR7.7).
2. Completed/completed_with_limitations runs return persisted report sections/citations and evidence; stopped/failed return terminal reason, unresolved gaps/limitations, and read-only evidence when evidence exists; they never return/offer report or PDF (BR7.7, BR4.6).
3. Reopening/reconnecting to a terminal run returns the same terminal outcome/stored report/evidence and starts no new execution (BR7.7, BR3.6).
4. PDF export command requires valid capability plus `report_id` belonging to that authorized run; eligible only for `completed`/`completed_with_limitations` with a report; missing/unknown/foreign report → 404 `not_found`; stopped/failed/rejected/nonterminal → 409 `invalid_state`; U1 verifies ownership/eligibility and passes run_id/report_id/depth to U5's PdfExportAdapter/minimal boundary; explicit error on unavailable renderer, never false success (BR7.2). Full Vercel-side V2 PDF endpoint and internal-secret integration are U5's later deepening (AC3.6.1, AC3.6.3 handed to U5; AC3.6.4 to U6).

## 3. State Machine

### 3.1 Lifecycle State Transitions

```mermaid
stateDiagram-v2
  [*] --> submitted: valid create run persisted
  submitted --> planning: planning step begins
  planning --> awaiting_approval: minimal plan ready
  planning --> failed: planning failure
  awaiting_approval --> executing: approve
  awaiting_approval --> rejected: reject
  executing --> auditing: mandatory execution complete
  executing --> failed: technical runtime failure
  auditing --> reworking: bounded rework requested (max 2)
  auditing --> completed: criteria pass, report generated
  auditing --> completed_with_limitations: gaps classified/disclosed, report generated
  auditing --> stopped_with_limitations: critical/missing capability/insufficient evidence
  auditing --> failed: unrecoverable technical failure
  reworking --> auditing: rework cycle complete
  reworking --> stopped_with_limitations: cycles exhausted/critical gap
  reworking --> failed: technical runtime failure
  completed --> [*]
  completed_with_limitations --> [*]
  stopped_with_limitations --> [*]
  failed --> [*]
  rejected --> [*]
```

- **Terminal states:** `completed`, `completed_with_limitations`, `stopped_with_limitations`, `failed`, `rejected`. No outgoing transitions; outcome/report immutable; invalid transitions → 409 `invalid_state` (BR2.1, BR2.4).
- **State → history status map:** submitted/planning→Planning; awaiting_approval→Awaiting approval; executing/auditing/reworking→In progress; completed→Completed; completed_with_limitations→Completed with limitations; stopped_with_limitations→Stopped with limitations; rejected→Rejected; failed→Failed (BR2.2).
- **Submitted** is a real durable entry state persisted on valid create; the planning step performs submitted→planning, both map to history `Planning`, and both count as active for the one-active-run guard and RunState `active`. A run with deletion_state in_progress/incomplete also counts as active for the new-run guard.
- **Failure metadata:** terminal failed/stopped runs persist allowlisted `failure_code`, `failure_stage`, safe `failure_reason`, and `retry_allowed` (true only for failed with failure_stage=planning); RunState returns them after restart.
- **Leave/reconnect:** does not change an executing/auditing/reworking run to Cancelled/Failed; it stays in its current non-terminal state and resumes from checkpoint (BR3.3, BR3.8).

### 3.2 Streaming Cursor and Event Validity

- Valid cursor: `v1.<positive integer sequence>.<hmac>` verified with authorized run capability and server secret; absent cursor starts at sequence 1; Last-Event-ID overrides query cursor.
- Invalid/malformed/foreign cursor → 400 `validation_error` before stream; sequence ahead of durable log → 409 `invalid_state` before stream; duplicate sequence ignored by client; gap requires reconnect/replay; terminal event closes stream; reconnect to terminal replays remaining persisted events then closes (BR3.6, BR3.5).

### 3.3 Idempotency/Delete State Rules

- Create/plan/retry/export commands store success or deterministic error response with key/fingerprint; replay only same fingerprint; conflicting fingerprint → 409 `conflict` retryable false.
- Delete: complete success cached/replayed; partial/failed deletion (503 `deletion_incomplete`) is never cached; same key re-attempts remaining cleanup until terminal success (BR5.1, BR6.1).

## 4. Entity-Relationship Diagram (Derived from `entities.md`)

```mermaid
erDiagram
  ResearchRun ||--o| ApprovalDecision : "decided_by"
  ResearchRun ||--o{ WorkflowCheckpoint : "checkpoints"
  ResearchRun ||--o{ RunEvent : "emits"
  ResearchRun ||--o| ResearchPlan : "planned_by"
  ResearchPlan ||--|{ PlanTask : "contains"
  ResearchRun ||--o{ MarketIntelligenceExecution : "market_work"
  ResearchRun ||--o{ CompetitorIntelligenceExecution : "competitor_work"
  PlanTask ||--o{ MarketIntelligenceExecution : "realized_by"
  PlanTask ||--o{ CompetitorIntelligenceExecution : "realized_by"
  ResearchRun ||--o{ ToolInvocation : "tools"
  ToolInvocation ||--o{ RunEvent : "tool_events"
  ResearchRun ||--o{ EvidenceRecord : "evidence"
  ResearchRun ||--o{ Claim : "claims"
  Claim ||--o{ ClaimEvidenceLink : "links"
  EvidenceRecord ||--o{ ClaimEvidenceLink : "linked_by"
  ResearchRun ||--o{ AuditFinding : "findings"
  Claim ||--o{ AuditFinding : "challenged_by"
  ResearchRun ||--o{ ReworkCycle : "rework"
  ResearchRun ||--o| Report : "report"
  Report ||--|{ ReportSection : "sections"
  Report ||--o{ PdfExport : "pdf_exports"
  EvidenceRecord ||--o{ ReportSection : "cited_by"
  ResearchRun ||--o{ IdempotencyRecord : "idempotency"
  ResearchRun ||--o| RunDeletionRecord : "deletion_tombstone"
  ResearchRun ||--o{ ResearchRun : "retry_of"
```

## 5. Derived Rules Summary (from `rules.md`)

| Rule | Summary |
|---|---|
| BR1.1 | Input trimming, length limits, 422 field errors, no run on invalid input |
| BR1.2 | Required place, `place_required` field error, never default market |
| BR1.3 | Random opaque 256-bit run capability, returned once, never logged/URL-exposed |
| BR1.4 | Bearer-only run auth; 401 invalid/foreign; strict per-run read/write isolation |
| BR1.5 | One active run globally incl. submitted/deletion-pending; 409 conflict while active; terminal runs don't block |
| BR1.6 | Boundary validation; reject malformed/unknown fields; untrusted web/model data |
| BR2.1 | Legal lifecycle transitions only; rejected never executes; invalid → 409 |
| BR2.2 | Deterministic lifecycle→history status mapping; never mislabel |
| BR2.3 | Fixed terminal outcome criteria/precedence with testable critical-unsupportable vs classifiable-unsupported claim boundary; failure_code/stage/retry_allowed persisted |
| BR2.4 | Terminal immutability; stopped/failed no report/PDF |
| BR2.5 | Technical Auditor/runtime failure → failed, not stopped |
| BR3.1 | Context-specific minimal plan using mandatory capabilities only; awaiting approval first |
| BR3.2 | Persisted approval gate; ResearchPlan.status→approved; plan_version check; duplicate approval idempotent; restart-safe |
| BR3.3 | Rejection→rejected + ResearchPlan.status→rejected, no research/no replan; leaving/reconnect never cancels/fails active run |
| BR3.4 | Planning failure: failed + failure_code=plan_failed/failure_stage=planning/retry_allowed=true; no approval/executable work |
| BR3.5 | Durable ordered RunEvent; canonical payload; SSE replay; terminal event closes |
| BR3.6 | Signed run-bound cursor validation; foreign/malformed 400; ahead 409; gap replay |
| BR3.7 | Explicit timeouts/bounded retries; explicit limitations/failure; no silent fallback |
| BR3.8 | Unique thread; durable checkpoints; restart resumes without repeating committed work |
| BR4.1 | Stable tool invocation lifecycle; no duplicate card on retry; no fake percentages |
| BR4.2 | Evidence provenance/dedup/independence/conflicts/claim links; mocks not verified real research |
| BR4.3 | Safe read-only public-web tools; block unsafe/private/local targets; untrusted content |
| BR4.4 | Credentials only env/secret-store; logs/errors redact secrets, run IDs, cursors, raw input |
| BR4.5 | Auditor findings; max two rework cycles; classifications; never verify unsupported claim |
| BR4.6 | Preserve partial output/evidence read-only on stop/fail; retry preserves state |
| BR5.1 | Idempotency keys/fingerprints/replay-or-409; run-scoped records deleted on success; createRun 24h only; partial delete not cached |
| BR5.2 | Atomic step persistence; reconcile uncommitted work; serialize conflicting transitions |
| BR5.3 | Completed task/tool invocation never re-executed or re-carded on retry/reconnect |
| BR6.1 | Authorized durable deletion record/tombstone; immediate revocation; ordered crash-safe cleanup; 503 partial; 401 deleted capability; no false success |
| BR6.2 | Retention until owner deletion/no auto-expiry; no undisclosed transmission/silent provider |
| BR7.1 | Four-section report with citations/limitations notice; ≥10 distinct sources when completed |
| BR7.2 | PDF only for eligible completed report of authorized run; explicit errors/no false success |
| BR7.3 | No fabricated/template/empty completion on missing evidence/provider failure |
| BR7.4 | Deterministic doubles/no key/network tests; live checks separate optional |
| BR7.5 | Monotonic completion duration measured; no uptime/throughput SLO claims |
| BR7.6 | Progressive real events; never complete before terminal event; replay-safe payloads |
| BR7.7 | Reopen/read returns authoritative state incl. failure_code/retry_allowed, report/evidence/reason; 401 invalid/deleted capability; no new execution |

## 6. Edge Cases and Explicit Handling

| Condition | Expected Behaviour | Rule |
|---|---|---|
| Empty/whitespace/over-limit idea or optional field | 422 field-level error, preserve client input, no run created | BR1.1 |
| Blank/missing place | 422 field `place` code `place_required`; no run; never default | BR1.2 |
| Missing/malformed/unknown/foreign/deleted run capability | 401 `unauthorized_run`, no data; no distinction between foreign/unknown/deleted (404 reserved for non-run resources like `report_id`) | BR1.4, BR6.1, BR7.7 |
| Second active run request (incl. submitted or deletion-pending run) | 409 `conflict` retryable false `recovery_action: resume`; no new run | BR1.5 |
| Newly created run before planning step | Persisted as `submitted` (history Planning), counts active; planning transitions submitted→planning | BR2.1, BR1.5 |
| Duplicate create/approve/retry/export with same key/payload | Replay original result including same capability; no duplicate work | BR5.1 |
| Same key different payload | 409 `conflict` retryable false; no mutation | BR5.1 |
| Duplicate/concurrent approve | One ApprovalDecision/one execution; duplicate returns original success | BR3.2, BR5.1 |
| Planning provider failure | Terminal `failed`/Failed with safe reason; no approval card/work/report; `plan_failed` event | BR3.4 |
| Reject plan | `rejected`/Rejected; no research/evidence/report; no same-run replan | BR3.3 |
| Client disconnects/leaves during execution | Run continues or resumes from checkpoint; non-terminal state retained; no Cancelled/Failed | BR3.3, BR3.8 |
| Duplicate SSE event or cursor reuse | Duplicate sequence ignored; replay stored payload unchanged; no duplicate cards/tools | BR3.5, BR3.6 |
| Gap in event sequence | Reconnect/replay from last accepted cursor; never silently skip | BR3.5, BR3.6 |
| Malformed/foreign cursor | 400 validation_error before streaming | BR3.6 |
| Cursor ahead of log | 409 invalid_state before streaming | BR3.6 |
| Restart during planning/approval/execution/audit | Load latest checkpoint; resume step; no repeated committed work | BR3.8, BR5.2 |
| Crash between external work and persistence | Reconcile via stable step/invocation identity before retry; no duplicate side effect | BR5.2, BR5.3 |
| Provider timeout/rate limit/5xx | Bounded retry/backoff; explicit error/limitation; never unbounded/hang | BR3.7 |
| Blocked/unsafe/private URL | Block before network request; explicit limitation; no fetch | BR4.3, BR3.7 |
| Permanent provider outage with missing mandatory evidence | `stopped_with_limitations`, not `failed`; no report/PDF | BR2.3, BR3.7 |
| Technical runtime/Auditor error | `failed`/Failed; preserve safely persisted evidence; no report/PDF | BR2.5, BR2.3 |
| Unsupported claim after max two cycles | Classify only if unsupported-but-classifiable (explicit estimate/assumption/unknown with basis, never verified); critical-unsupportable → stopped; no third cycle | BR4.5, BR2.3 |
| Fewer than 10 distinct sources / missing mandatory capability | Cannot be Completed; stopped or completed-with-limitations only per criteria | BR2.3, BR7.1 |
| Stopped/failed run inspection/reopen | Terminal reason, read-only evidence if any, no report/PDF, no new execution | BR2.4, BR4.6, BR7.7 |
| PDF requested for stopped/failed/nonterminal | 409 invalid_state; no PDF | BR7.2 |
| PDF requested with missing/foreign report_id | 404 not_found; no PDF | BR7.2 |
| Partial/failed delete failure | Durable RunDeletionRecord state=incomplete, capability digest preserved; 503 deletion_incomplete retryable true/retry_delete; remaining_categories; retry same capability/key resumes cleanup after crash | BR6.1, BR5.1 |
| Non-delete operation while deletion in progress/incomplete | 409 `invalid_state`, no work/execution | BR6.1, BR7.7 |
| Deleted capability after completed tombstone | Same-key delete replay 200 for 24h; any other op 401 unauthorized_run; after purge all 401 | BR6.1 |
| createRun idempotency record after created run deleted | Not removed by run deletion; expires at 24h; replay returns original 201 but no run access/resurrection | BR5.1, BR6.1 |
| Two-run concurrency isolation under global one-active-run guard | Tested at repository/port/archived-history level (one terminal + one active or seeded run aggregates); capability A never reads/writes B | BR1.4, BR4.2 |
| Lost run capability | Cannot target/delete/reopen run; 401 unauthorized_run; no account recovery | BR6.1, BR1.4 |
| No approved provider configured | No silent transmission/fallback; explicit failure/limitation | BR6.2, BR3.7 |
| Logs/errors/telemetry inspection | No full run ID/cursor/secret/credential/raw user input/stack trace | BR4.4 |

## 7. Traceability Handoffs

`traceability.json` lists every acceptance criterion of every story mapped to U1. U1 covers backend/runtime criteria with `BRx.y` rules. UI-only criteria or deeper later-Unit criteria are marked `N/A` with an explicit owning Unit on the same story row: AC1.4.1→U6, AC1.4.4→U2, AC1.6.3→U6, AC2.1.3→U6, AC2.1.5→U6, AC2.2.5→U6, AC3.3.5→U6, AC3.6.1→U5, AC3.6.3→U5, AC3.6.4→U6, AC4.4.1→U6, AC4.7.4→U6. Every other criterion of the 18 U1-mapped stories maps to one or more `BR1.1`–`BR7.7` rules. No unowned acceptance criterion remains.
