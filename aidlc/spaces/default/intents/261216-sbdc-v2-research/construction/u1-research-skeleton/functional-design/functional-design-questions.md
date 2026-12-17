# Functional Design Questions — u1-research-skeleton

## Design Plan

- **Unit:** `u1-research-skeleton` (U1, kind `service`, walking skeleton).
- **Inputs:** `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md` (stories mapped to U1: US1.1–US1.6, US2.1–US2.3, US3.3, US3.4, US3.6, US4.1–US4.4, US4.6, US4.7 and their acceptance criteria), `requirements.md`, `components.md`, `contract-summary.md`.
- **Outputs:** `entities.md` (source-of-truth YAML + summary), `rules.md` (BRx.y source-of-truth YAML + summary table), `functional-spec.md` (workflows, state machines, derived ER and rules views), `traceability.json` (all U1-mapped ACs covered or handed to another Unit on the same story row).
- **Corner sweep (Standard depth):** empty/whitespace and over-limit inputs; place needed but absent; duplicate/race requests; process restart at each durable step; provider timeout/error/rate limit; missing/foreign run capability; cursor replay/duplicates/gaps; partial deletion failure; terminal-state immutability; log/secret redaction. Only decisions not settled by approved requirements/contracts are asked below; settled corners become rules/assumptions.

## Q1. [product] When is a place "needed" for a U1 run, and what does U1 do when it is missing?

Context: FR1 makes the place field optional input (0–200 chars), AC1.1.4 says ask for place when needed and use a place supplied in text or the field, and S2A says never assume a default market. The exact trigger is left to Functional Design.

A. Treat place as always required for planning: a creation request with blank `place` returns 422 `validation_error` with `fields[]` naming `place` and code `place_required`, creating no run; when the user supplied place only inside idea text, the UI copies/enters it into the place field before Send; never default to a market. (Recommended)
B. Accept blank place at run creation; minimal Director planning asks for it or fills it from text; no run is persisted as planning-ready until place is known.
C. Accept blank place and plan without any place (global, placeless plan).
D. Default the place to a configured market.
X. Other (please specify)

[Answer]: A. Treat place as always required for planning: blank `place` returns 422 `validation_error` with `fields[]` naming `place` and code `place_required`, creating no run; the UI copies a place supplied in idea text into the place field before Send; never default to a market. [2026-12-17T14:32:46Z, **Mode:** chat]

## Q2. [architect] How real must U1's walking-skeleton path be for capabilities assigned to later Units?

Context: U1's definition requires a real minimal end-to-end path through plan, approval interrupt/resume, mandatory Market/Competitor execution with deterministic external doubles, real evidence registration, bounded Auditor pass, report composition, and minimal PDF adapter boundary; U2–U5 later deepen those capabilities. Components/entities have final single owners.

A. U1 includes minimal but real in-process implementations behind the declared contracts for planning/approval, worker dispatch/evidence registration, bounded Auditor/outcome gate, and report composition/minimal PDF boundary, with durable minimal repository adapters isolated inside the U1 skeleton; later U2–U5 replace/deepen those implementations while preserving contracts and final entity ownership. Internal lifecycle/persistence/approval/evidence/audit/report stays real; only external provider/web boundaries use deterministic doubles. (Recommended)
B. U1 uses non-persistent test-double stubs for every U2–U5 boundary so only U1's own four entity tables are durable.
C. U1 implements all U2–U5 features fully now.
D. U1 stops at the runtime/API/database skeleton and leaves the end-to-end path until after U5.
X. Other (please specify)

[Answer]: A. U1 includes minimal but real in-process implementations behind the declared contracts for planning/approval, worker dispatch/evidence registration, bounded Auditor/outcome gate, and report composition/minimal PDF boundary with durable minimal repository adapters isolated inside the U1 skeleton; later U2–U5 replace/deepen them while preserving contracts and final entity ownership. Only external provider/web boundaries are doubled. [2026-12-17T14:32:46Z, **Mode:** chat]

## Q3. [architect] How does U1 enforce "one active run per conversation"?

Context: FR12/FR17 and the interaction spec disable the composer during an active run; the API contract has no conversation identifier, and the MVP has one project owner in a single conversation context.

A. Enforce one active run globally across the MVP API: `POST /runs` returns 409 `conflict` (`retryable: false`, `recovery_action: resume`) while any run is in `planning`, `awaiting_approval`, `executing`, `auditing`, or `reworking`; terminal runs do not block new runs and remain in history. The UI also disables the composer. (Recommended)
B. Enforce only in the UI; the API permits unlimited concurrent active runs.
C. Add a client-supplied `conversation_id` field to every run request and enforce per conversation (changes the API contract).
D. Block new runs until every prior run is deleted, not just terminal.
X. Other (please specify)

[Answer]: A. Enforce one active run globally across the MVP API: `POST /runs` returns 409 `conflict` (`retryable: false`, `recovery_action: resume`) while any run is in `planning`, `awaiting_approval`, `executing`, `auditing`, or `reworking`; terminal runs do not block new runs and remain in history. The UI also disables the composer. [2026-12-17T14:32:46Z, **Mode:** chat]

## Q4. [security] What run-capability and SSE-cursor format/signing secret should U1 use?

Context: FR2 requires an unguessable opaque run ID containing no user data and treated as a bearer secret; the contract requires a run-bound HMAC cursor for SSE replay validated against the authorized run capability, surviving process restart.

A. Run capability: cryptographically random 256-bit base64url string (43 characters), server-generated, no prefix or encoded data, treated as bearer secret. SSE cursor: `v1.<sequence>.<hmac>` where HMAC-SHA256 covers `run_id + ":" + sequence` using a dedicated server-side env secret `SBDC_CURSOR_SECRET` (required at startup with no default); reconnect replay works after process restart. Run ID, cursor, and secrets are redacted from logs/telemetry. (Recommended)
B. Random UUIDv4 run IDs and unsigned integer sequence cursors.
C. Self-describing base64 run IDs and per-process random cursor signing key lost on restart.
D. Sign cursors with the LLM provider API key and log full run IDs for debugging.
X. Other (please specify)

[Answer]: A. Run capability is a cryptographically random 256-bit base64url string (43 characters), server-generated, no prefix or encoded data, treated as a bearer secret. SSE cursor is `v1.<sequence>.<hmac>` where HMAC-SHA256 covers `run_id + ":" + sequence` using dedicated server env secret `SBDC_CURSOR_SECRET` (required at startup, no default); reconnect works after process restart. Run ID, cursor, and secrets are redacted from logs/telemetry. [2026-12-17T14:32:46Z, **Mode:** chat]

## Q5. [architect] How should idempotency records be stored for U1 commands?

Context: the contract requires `Idempotency-Key` on mutating POSTs with scoped uniqueness, 24-hour-or-run-deletion retention, duplicate replay or deterministic 409, serialization of concurrent duplicates, and non-cached partial/failed deletion outcomes. The 17 domain entities from Domain Design do not include an idempotency record.

A. U1-owned PostgreSQL technical persistence record `IdempotencyRecord` (not a Domain Design domain entity): unique `(operation, run_id, key)` for run-scoped commands and `(createRun, key)` for creation; stores request fingerprint, serialized response status/body (or the new run capability), created_at, expires_at (24h or run deletion, whichever first); concurrent same-key requests serialized; partial/failed deletion responses excluded from replay caching; records removed with run deletion. (Recommended)
B. Store idempotency in process memory only.
C. Store idempotency in browser local storage/UI only.
D. No persisted idempotency records; rely only on lifecycle-state checks.
X. Other (please specify)

[Answer]: A. U1-owned PostgreSQL technical persistence record `IdempotencyRecord` (outside the 17 Domain Design entities): unique `(operation, run_id, key)` or `(createRun, key)`; stores request fingerprint, serialized response status/body or new run capability, `created_at`, `expires_at` (24h or run deletion, whichever first); concurrent same-key requests serialized; partial/failed deletion excluded from replay caching; records removed with run deletion. [2026-12-17T14:32:46Z, **Mode:** chat]

## Q6. [architect] What is U1's checkpoint and restart-resume granularity?

Context: FR16/NFR2 require one unique LangGraph thread per run, durable PostgreSQL checkpoints, and resuming from the last persisted checkpoint without repeating completed steps or losing accepted work.

A. One unique thread per run; persist a `WorkflowCheckpoint` at each major durable boundary (after plan ready/awaiting approval, after approval before execution, after each mandatory worker execution, after each Auditor cycle/outcome decision, after report composition, and at terminal outcome) with monotonic `checkpoint_sequence` per run. On restart load the latest checkpoint and resume from that step without repeating completed durable work; an uncommitted crashed step is retried. (Recommended)
B. Persist a checkpoint only at terminal outcome; restart re-runs from the beginning.
C. Keep checkpoints in process memory; no PostgreSQL persistence.
D. Persist a checkpoint after every streamed token/event.
X. Other (please specify)

[Answer]: A. One unique thread per run; persist a `WorkflowCheckpoint` at each major durable boundary (plan ready/awaiting approval, approval before execution, after each mandatory worker execution, after each Auditor cycle/outcome decision, after report composition, and at terminal outcome) with monotonic `checkpoint_sequence` per run. Restart loads the latest checkpoint and resumes without repeating completed durable work; an uncommitted crashed step is retried. [2026-12-17T14:32:46Z, **Mode:** chat]

## Q7. [architect] How much Auditor/outcome and report logic must U1's skeleton implement versus leave to U4/U5?

Context: U1's slice must include real bounded audit, evidence linking, and report composition; U4 deepens Auditor findings/rework/classification/outcome criteria, and U5 owns full report formatting and PDF export.

A. U1 implements minimal-but-real logic: validate material claims against EvidenceRegistry; create findings/rework with maximum two cycles and never mark an unsupported claim verified; apply the four terminal outcome criteria (mandatory capabilities + at least 10 distinct traceable sources; Completed vs Completed with limitations; Stopped with limitations for missing capability/insufficient evidence/critical integrity failure; Failed for technical/runtime failure); compose four sections with citations and limitations notice; minimal PDF adapter boundary. U4/U5 later deepen classifications, full rework edge cases, report formatting, and the Vercel PDF endpoint. (Recommended)
B. U1 emits `COMPLETED` whenever basic tasks finish, leaving all outcome criteria to U4.
C. U1 omits Auditor and report entirely and ends at raw evidence; later Units add them.
D. U1 implements all full U4/U5 behaviour and tests now.
X. Other (please specify)

[Answer]: A. U1 implements minimal-but-real logic: validate material claims against EvidenceRegistry; create findings/rework with max two cycles; never mark unsupported claims verified; apply four terminal outcome criteria (mandatory capabilities + at least 10 distinct traceable sources; Completed vs Completed with limitations; Stopped with limitations on missing capability/insufficient evidence/critical integrity failure; Failed on technical/runtime failure); compose four sections with citations and limitations notice; minimal PDF adapter boundary. U4/U5 later deepen classifications, full rework edge cases, report formatting, and the Vercel PDF endpoint. [2026-12-17T14:32:46Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
