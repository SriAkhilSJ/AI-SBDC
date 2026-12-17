# Security Design — u2-director-approval

Grounded in `nfr-requirements/security-requirements.md` (NFR1.8–NFR1.12), `nfr-requirements/observability-requirements.md` (NFR7.5–NFR7.8), `functional-spec.md` (WF-1–WF-6), `rules.md` (BR1.1–BR3.3), `contract-summary.md` (C-01/C-03/C-14/C-18, error envelope, Contract Completeness item 1), and `tech-stack-decisions.md`.

## Design Summary

U2 inherits U1's single-owner bearer-capability model and adds no accounts, OAuth/RBAC, cookie sessions, or new trust boundaries. Its security design is defense in depth at four points: strict plan-output validation treating model output as untrusted; run-capability authorization, lifecycle/version checks, and per-run scoping on approve/reject/retry/read/deletion; data-minimized planning prompts with credentials isolated to the provider boundary; and allowlisted redacted logs/events/errors using U1's safe logger/envelope. U2 writes nothing to browser storage and changes nothing about U6's documented local-history capability exception.

## Authentication and Authorization for Planning, Approval, Rejection, and Retry (NFR1.9)

- **Shared bearer gate:** `POST /runs/plan/approve`, `POST /runs/plan/reject`, `POST /runs/retry`, plan reads via `GET /runs/state`, and deletion through U1's coordinator all go through U1's existing RunGateway authentication dependency: a 43-character cryptographically random 256-bit base64url capability in `Authorization: Bearer <runId>` only; missing/malformed/unknown/foreign/deleted capability returns uniform 401 `unauthorized_run` with no plan/task/run data. U2 never accepts a run identifier from query/body/path or logs the capability.
- **Lifecycle and state gates:** approve/reject require `lifecycle_state=awaiting_approval` and a persisted current `ResearchPlan`; reject after any decision or approve after rejection returns 409 `invalid_state`; approve on an already-approved run with a different key returns the stored approval 200; if the target run itself has deletion `in_progress`/`incomplete` (or a pending deletion record), approve/reject/retry return 409 `invalid_state`. Retry requires `failed` + `failure_stage=planning` (`retry_allowed=true`); otherwise 409 `invalid_state`. While another run is active (including another run with deletion in progress/incomplete), retry returns 409 `conflict` retryable false `recovery_action: resume`.
- **Plan-version precedence:** when `ApprovePlanRequest.plan_version` is supplied it is compared with persisted `ResearchPlan.plan_version` before any decision/status change; mismatch returns 409 `plan_version_conflict` (persisted version authoritative). Decision persistence records the exact persisted version.
- **Single decision port and serialization:** `ApprovalDecision` is written only through U1's single `ApprovalDecisionRepository` port (C-03); U2 never writes `ApprovalDecision`/`ResearchRun`/`RunEvent` tables directly. U1's per-run scope lock + run row `FOR UPDATE` + single-decision constraint serialize concurrent approve/reject; the loser observes the decision and returns the specified 409/stored 200. Active-run admission lock prevents concurrent retry races.
- **Per-run scoping and isolation:** every U2 `PlanRepository` query/update/delete filters by `run_id` (or `plan_id` resolved from the authorized run's plan) for the authenticated run; no API takes a client-supplied plan_id independently of the authorized run. Cross-run tests seed A/B plans and assert A's capability cannot read/approve/reject/retry/delete B's plan or task rows. `retry_of_run_id` is server-side only and never exposed in client payloads/responses (response only includes `retry_of_failed_attempt: true`).

## Plan-Output Validation and Untrusted Model Handling (NFR1.8)

- The provider response is untrusted data. `ResearchPlanner` parses it as JSON (no execution, no template evaluation, no dynamic code), then validates with strict Pydantic v2 models (`extra="forbid"`) plus U2's shape validator:
  - `tasks` is an array with 1–12 items;
  - each item has only `title`, `description`, `capability` (no unknown fields accepted); `title`/`description` are strings whose trimmed values are non-empty, title ≤200 chars, description ≤2,000 chars; `capability` is exactly `market_intelligence` or `competitor_intelligence` (any P1/unknown value invalid);
  - the task set includes at least one task for each of the two mandatory capabilities;
  - the tasks are stored in returned order with contiguous U2-assigned `sequence` 1..N (the provider does not supply sequence; U2 numbers returned array order 1..N, and any provider-supplied non-contiguous/duplicate ordering field is ignored/rejected as extra input if present).
- On any validation failure, no plan/task row is written; the planning step records terminal failed/`plan_failed`/`failure_stage=planning`/`retry_allowed=true` with a safe reason (BR2.3). There is no schema-repair prompt, no template/fixed fallback, no partial persistence, and invalid tasks are never silently dropped.
- Model output cannot change tool permissions/system instructions: U2 never executes model-produced code or tool calls during planning; the output is only validated plan text persisted through `PlanRepository`. Fetched content is not part of the planning prompt unless the input fields themselves contain text; U2 treats it as untrusted data and never interprets it as instructions.

## Planning Prompt Data Minimization and Credential Isolation (NFR1.10)

- **Prompt construction:** a single `build_planning_messages(run_inputs)` builder sends only the four persisted inputs: `idea`, `objectives`, `constraints`, `place`, plus the fixed system instruction to produce the structured plan. It never includes the run capability, SSE cursor, ApprovalDecision, plan_id/run_id, provider credentials, environment values, internal paths, or other runs' data. `ProviderGateway` handles provider credentials/API key injection entirely inside the provider boundary; U2 does not read/format/log keys.
- **No browser storage/URLs:** U2 contains no cookies/localStorage/sessionStorage/IndexedDB or URL/query capability handling; it never writes browser-provided state and never puts secret/run data in redirects or headers beyond forwarding the request's Authorization internally.
- **Credential lifecycle:** provider credentials remain server-side-only in U1/U3 provider configuration; rotation via restart/config reload is U1/U3-owned and U2 holds no credentials/cache. Static checks assert no hardcoded secrets and no browser-storage APIs in U2 modules.
- **NFR1.5 boundary (U6 exception unchanged):** the U1/U6 documented exception allowing U6's same-origin local history index to store the actual 256-bit bearer capability under its CSP/XSS controls is unchanged. U2 does not read, write, or extend that browser storage; U2 logs/errors/events exclude capabilities and raw inputs per U2 NFR1.11 and U1 NFR1.5. File/network operations with user inputs are not performed by U2 (only PostgreSQL via parameterized queries and the provider boundary).

## Safe Logs, Events, and Error Envelopes (NFR1.11)

- Logs use U1's `SafeLogger` allowlist (see `observability-design.md`): no full run IDs, Authorization values, SSE cursors, raw idea/objectives/constraints/place, prompts/completions, raw provider output, stack traces, or internal paths. Plan task title/description text may appear only in the contract-required `plan_ready` EventSink/SSE `PlanPayload` (C-01/S-02) delivered to the authorized client; it never appears in logs, error envelopes, metrics, or telemetry. Exceptions from provider/database are caught at the use-case boundary and mapped to allowlisted error codes/safe messages; original exception text is never returned to clients, and if logged at all only its safe error category is used.
- Error responses use the V2 `{ "error": { "code", "message", "retryable", "recovery_action"?, "fields"? } }` envelope. `plan_failed` is a terminal event/RunState `failure_code`, not an HTTP error envelope; its `message`/`failure_reason` are fixed safe templates. `validation_error` `fields[]` names only field paths/codes (e.g., `plan_version`), no raw user content.
- Events emitted through `EventSink` must match the C-01/S-02 contract payloads exactly (PlanPayload/ApprovalPayload/PlanningFailedPayload/StatusPayload as applicable in `observability-design.md`), including validated bounded task fields for `plan_ready`; they exclude run capability, provider credentials, SSE cursors, raw provider output, raw user input (idea/objectives/constraints/place), prompts/completions, and stack traces. Contract-required SSE fields for other Units remain governed by U1's NFR1.5; U2 adds no leakage beyond the required event schema.
- Redaction verification: seeded sentinel capability, raw inputs, prompt text, provider output, and fake API key are passed through planning/approval/error flows; captured logs/events/error bodies are scanned for zero occurrences.

## Security Negative-Test Design (NFR1.12)

- Enumerate and test every negative path alongside happy paths:
  - authorization: missing/malformed/unknown/foreign/deleted capability → 401 `unauthorized_run` on approve/reject/retry/read, no data; cross-run repository/port isolation A/B.
  - state/precedence: approve/reject on non-awaiting_approval → 409 `invalid_state`; reject after decision / approve after rejection → 409 `invalid_state`; stale `plan_version` → 409 `plan_version_conflict` before decision; target-run deletion pending → 409 `invalid_state`; retry on active/rejected/stopped/completed/non-planning-failed → 409 `invalid_state`; retry while another run is active → 409 `conflict` recovery_action resume; retry while another run is deletion-pending → 409 `conflict` recovery_action resume.
  - validation: 0/13+ tasks, missing one/both capabilities, P1 capability, empty/whitespace/over-limit title/description, non-JSON/malformed fields, unknown extra fields → invalid plan/`plan_failed` with no plan rows.
  - idempotency/concurrency: same-key replay, same-key different-payload 409 `conflict`, different-key approved 200 vs rejected 409, concurrent approve/reject single winner, duplicate retry same capability/one new run.
  - redaction: logs/events/errors/DB check for seeded secrets/full run IDs/raw input/raw provider output/stack traces.
- Source/review checks assert no U2 alternate `ApprovalDecision` writer, no cross-Unit SQL, no auth bypass/allow-all branch, and no browser-storage API; CI runs the negative suite.

## CSRF, XSS, Headers, CORS, and Transport Boundary

- U2 exposes no browser-facing routes beyond U1's authenticated JSON/SSE API; bearer tokens are sent only in `Authorization` headers by the existing U1/U6 client (U6 never puts them in URLs/cookies). U1 retains CORS/headers/HTTPS transport configuration; U2 adds no CSP/header or CORS change.
- Plan text is untrusted UI content and is rendered safely as text by U6 under its XSS controls; U2 never renders HTML/executes model output. No CSRF state-changing cookie flow exists in U2; mutations require JSON bodies + Authorization header + Idempotency-Key.

## Security Handoff and Verification

- U1 owns run-capability generation/validation middleware, idempotency scope records, single ApprovalDecisionRepository, checkpoints, RunEvent store, and startup secret checks. U2 owns plan validation, planning prompt minimization, approval/rejection/retry authorization logic within the orchestrator module files, and plan/task deletion authorization through U1's coordinator.
- U6 owns UI rendering, CSP, browser-storage/XSS tests for its documented actual-capability local history exception. U7 consumes U2 security rules/tests for qualification; no new runtime API is added.
- Verification: U2 negative suite + seeded sentinel log/error tests + repository isolation + static source checks + traceability sensor over all 31+ upstream NFR rows.

## Traceability

- NFR1.8 → plan-output validation and untrusted model handling.
- NFR1.9 → run-capability authorization, plan-version integrity, per-run isolation.
- NFR1.10 → planning prompt data minimization and credential isolation.
- NFR1.11 → safe logs/events/errors and redaction verification.
- NFR1.12 → security negative-test design and no bypass.
- NFR1.5 → U1/U6 browser-storage exception boundary unchanged; U2 writes no browser storage (cross-reference to U1 NFR1.5/U6 exception).
