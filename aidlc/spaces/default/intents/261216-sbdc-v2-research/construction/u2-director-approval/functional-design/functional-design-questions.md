# Functional Design Questions — u2-director-approval

## Design Plan

- **Unit:** `u2-director-approval` (U2, kind `service`, embedded module in the U1-owned Python runtime service; depends on U1).
- **Inputs:** `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md` (stories mapped to U2: US1.3, US1.4, US1.5, US1.6, US2.1, US4.1, US4.4, US4.6, US4.7 and their acceptance criteria), `requirements.md`, `components.md`, `contract-summary.md` (C-01, C-03, C-14, C-18, error/idempotency rules, contract completeness item 1), plus the U1 design baseline it deepens (`construction/u1-research-skeleton/functional-design/`).
- **Outputs:** `entities.md` (U2-owned `ResearchPlan`/`PlanTask` source-of-truth YAML + summary), `rules.md` (BRx.y source-of-truth YAML + summary table), `functional-spec.md` (workflows, plan/approval state machine, derived ER, rules summary, edge cases, traceability handoffs), `traceability.json` (every AC of stories mapped to U2 covered by U2 rules or explicitly handed to an owning Unit on the same story row).
- **Carried from approved requirements/contracts/U1 design (not open questions):** place is always required at creation (blank `place` returns 422 `validation_error`, field `place`, code `place_required`; U1 Functional Design Q1); the run capability is the sole bearer authorization secret and never appears in prompts/logs/URLs; approval is an explicit persisted gate and duplicate approval never starts a second execution; a rejected run performs no research and has no same-run re-planning; a planning failure is terminal `failed` with `failure_code=plan_failed`, `failure_stage=planning`, `retry_allowed=true`, no approval card and no executable work; `POST /runs/retry` creates a new linked run with a new capability and server-side-only `retry_of_run_id` without mutating the failed run; `plan_version` starts at 1, stale/mismatched approval `plan_version` returns 409 `plan_version_conflict`; `ApprovalDecision` is written only through U1's single repository port; U2 deletes only its own `ResearchPlan`/`PlanTask` rows through its repository port and returns the shared `DeletionResult`.
- **Corner sweep (Standard depth):** empty/malformed/over-bound provider plan output; missing mandatory capability; duplicate or racing approve/reject; stale `plan_version`; restart before/after approval; retry from every non-retryable run state; duplicate retry keys; plan persistence failure/partial plan; deletion failure/retry; concurrent run isolation; secret/input/log redaction. Only decisions not settled by the approved inputs are asked below.

## Q1. [product] What must a valid generated research plan contain, and what bounds apply to its tasks?

Context: `contract-summary.md` C-14 defines `ResearchPlan` (`plan_version`, `status`) and `PlanTask` (`title`, `description`, `capability`, `sequence`, `status`); FR3/FR6 and AC1.3.2/AC2.1.6 require context-derived tasks using the two mandatory capabilities with no fixed catalogue/template and no automatic P1 tasks. The exact minimum/maximum task shape and bounds must be pinned so plan validation is testable.

A. Every generated plan must contain 1–12 tasks, include at least one `market_intelligence` task and at least one `competitor_intelligence` task, and every task must have a non-empty trimmed `title` (≤200 characters) and `description` (≤2,000 characters), a capability from those two values only, and contiguous `sequence` values 1..N in plan order. A plan that fails any check is an invalid plan (handled per Q2), never repaired with a template task. (Recommended)
B. Allow a plan with only one mandatory capability and no per-task length bound; a missing capability is only surfaced later as `Stopped with limitations`.
C. Always produce exactly three fixed-shape tasks (market demand, competitor landscape, evidence gaps) derived from a template.
D. Allow optional P1 capabilities when the model proposes them.

[Answer]: A. Every generated plan must contain 1–12 tasks, include at least one `market_intelligence` task and at least one `competitor_intelligence` task, every task non-empty trimmed title ≤200/description ≤2,000, only the two mandatory capabilities, contiguous sequence 1..N, and an invalid plan is never repaired with a template task. [2026-12-17T22:02:16Z, **Mode:** chat, confirmed via ChatGPT architecture session]

## Q2. [architect] How should malformed or schema-invalid planner output be handled?

Context: the Director generates the plan through the LLM provider boundary (`ProviderGateway`, which already owns bounded transient retries) and must validate the returned content before persisting any plan. The contract makes a planning failure terminal `failed`/`plan_failed` with `retry_allowed=true` and no approval card or executable work. It is a design choice whether to spend extra provider calls trying to repair bad output or to fail the attempt.

A. Fail the planning attempt immediately after validation fails: terminal `failed`, `failure_code=plan_failed`, `failure_stage=planning`, `retry_allowed=true`, safe plain-language reason; no schema-repair prompt, no template/fallback plan, no partial plan or tasks persisted. Transient transport/provider failures follow `ProviderGateway`'s existing bounded retry policy before this failure is recorded. (Recommended)
B. Retry once with a schema-repair prompt to the provider before recording a planning failure.
C. Generate a deterministic template plan from the user's inputs as a fallback when the model output is invalid.
D. Persist whatever valid tasks were returned and silently drop invalid tasks.

[Answer]: A. Fail the planning attempt immediately after validation fails: terminal `failed`, `failure_code=plan_failed`, `failure_stage=planning`, `retry_allowed=true`, safe plain-language reason; no schema-repair prompt, no template/fallback plan, no partial plan or tasks persisted; transient transport/provider failures follow ProviderGateway's existing bounded retry policy before this failure is recorded. [2026-12-17T22:02:16Z, **Mode:** chat, confirmed via ChatGPT architecture session]

## Q3. [architect] What should duplicate or racing approve/reject requests do?

Context: FR4/AC1.5.4 and the contract say duplicate approval never starts a second execution and "duplicate approval of an already approved run is idempotent"; the contract says rejection requires `awaiting_approval`, and `plan_version` mismatches return `plan_version_conflict`. The behavior for new keys after a decision and for concurrent approve/reject must be pinned.

A. Same `Idempotency-Key` with the same body replays the stored response. A different-key approve on an already-approved run returns 200 with the stored approval (no second decision, no second execution). A different-key reject once any decision is recorded, or approve after rejection, returns 409 `invalid_state`. Concurrent approve/reject requests are serialized on the run so exactly one decision persists; the loser returns 409 `invalid_state` (or 409 `plan_version_conflict` when a supplied `plan_version` is stale). Any supplied stale/mismatched `plan_version` returns 409 `plan_version_conflict` before recording a decision. (Recommended)
B. Any repeated approve/reject with a different idempotency key returns 409 `invalid_state`.
C. Duplicate rejections also idempotently return the stored 200 rejection like approvals.
D. Do not serialize concurrent decisions; the last write wins.

[Answer]: A. Same Idempotency-Key with the same body replays the stored response; a different-key approve on an already-approved run returns 200 with the stored approval (no second decision/execution); a different-key reject once any decision is recorded, or approve after rejection, returns 409 `invalid_state`; concurrent approve/reject requests are serialized on the run so exactly one decision persists with the loser returning 409 `invalid_state` (or 409 `plan_version_conflict` when a supplied `plan_version` is stale); any supplied stale/mismatched `plan_version` returns 409 `plan_version_conflict` before recording a decision. [2026-12-17T22:02:16Z, **Mode:** chat, confirmed via ChatGPT architecture session]

## Q4. [product] What are the exact semantics of retrying a failed planning attempt?

Context: FR3/AC1.4.4 and the contract's `POST /runs/retry` say safe retry creates a new linked planning attempt using preserved inputs and never mutates the failed run; one active run globally; duplicate requests with the same `Idempotency-Key` return the same new capability. Edge behavior for multiple keys and non-eligible runs needs to be pinned.

A. Retrying a run that is `failed` with `failure_stage=planning` (equivalently `retry_allowed=true`) creates a NEW run with a new opaque capability, copies the four preserved inputs exactly, stores `retry_of_run_id` server-side only, and starts planning for the new run; the failed run stays terminal and immutable. Same `Idempotency-Key` replays the same new-run capability/201; a different key creates another linked attempt only when no run is active globally (otherwise 409 `conflict` `recovery_action: resume`). Retry against any active, rejected, stopped, completed, or non-planning-failed run returns 409 `invalid_state`; the MVP never re-plans the same run. (Recommended)
B. Retry resets the same failed run back to `planning` with the same capability and clears its failure metadata.
C. Only one retry attempt is ever allowed per failed run across all keys; later keys replay the first retry.
D. Retry returns 404 `not_found` once the failed run appears in history.

[Answer]: A. Retrying a run that is `failed` with `failure_stage=planning` (equivalently `retry_allowed=true`) creates a NEW run with a new opaque capability, copies the four preserved inputs exactly, stores `retry_of_run_id` server-side only, and starts planning for the new run; the failed run stays terminal and immutable. Same `Idempotency-Key` replays the same new-run capability/201; a different key creates another linked attempt only when no run is active globally (otherwise 409 `conflict` `recovery_action: resume`). Retry against any active, rejected, stopped, completed, or non-planning-failed run returns 409 `invalid_state`; the MVP never re-plans the same run. [2026-12-17T22:02:16Z, **Mode:** chat, confirmed via ChatGPT architecture session]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
