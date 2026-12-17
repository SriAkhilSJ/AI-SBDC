# NFR Requirements Questions — u1-research-skeleton

## Context and Scope

- **Unit:** `u1-research-skeleton` (U1, walking-skeleton runtime service).
- **Inputs:** `functional-spec.md`, `rules.md`, `requirements.md` (FR1–FR22, NFR1–NFR8), `contract-summary.md` (timeout/retry, idempotency, internal secret, error mapping), `technology-stack.md` (existing V1 TypeScript/Next.js/Vercel stack; V2 Python/LangGraph/FastAPI/PostgreSQL planned only).
- **Purpose:** turn the inception NFRs into per-Unit measurable `NFRx.y` requirements across performance, security, scalability, reliability, observability, and technology-stack choices for U1. Already settled and not re-asked: 12-hour demo window/no paid/AWS dependency; 80% per-package line coverage; BDD scenario-first; pytest for Python and Vitest for TypeScript; Ruff/Black and Prettier/ESLint; existing Next.js/Vercel frontend and React PDF renderer preserved; no production SLO claims; demo-grade duration measurement; explicit LLM 30s/3-attempt and web 15s/3-attempt contract timeouts; deterministic tests with no keys/network.

## Q1. [architect] What concrete demo-grade performance targets should U1 commit to?

Context: NFR4 rejects uptime/availability/throughput SLO promises and requires measured end-to-end completion duration plus progressive streaming. U1 still needs measurable local/demo targets for performance verification without claiming production SLOs.

A. Demo targets (not SLO claims): validation/create-run request handling (excluding planning/provider time) p95 ≤ 1s; state/report/evidence reads p95 ≤ 500ms; durable RunEvent append latency p95 ≤ 100ms; SSE delivery of a persisted event within ≤ 2s in the local/demo environment; replay starts streaming within ≤ 1s; completion_duration_ms measured monotonically from run start to terminal acknowledgment and reported per run; no uptime/throughput SLO claimed. (Recommended)
B. No numeric latency targets; only measure/report end-to-end completion duration.
C. Adopt production-style SLOs (99.9% availability, p95 ≤ 200ms for all APIs) and claim them in the MVP.
D. Only a streaming delivery target; no request/read/append targets.
X. Other (please specify)

[Answer]: A. Demo targets (not SLO claims): validation/create-run handling excluding planning/providers p95 ≤1s; state/report/evidence reads p95 ≤500ms; durable RunEvent append p95 ≤100ms; SSE delivery of a persisted event ≤2s local; replay starts streaming ≤1s; monotonic `completion_duration_ms` measured/reported per run; no uptime/throughput SLO claimed. [2026-12-17T15:29:45Z, **Mode:** chat]

## Q2. [architect] What durability and recovery targets should U1 promise?

Context: NFR2 requires PostgreSQL as source of truth, durable writes before acknowledgment, and restart proof with no duplicate execution; U1 also has durable deletion state/tombstones and crash consistency.

A. RPO 0 for acknowledged writes (durable commit before acknowledgment); on process restart resume from latest checkpoint with no repeated completed durable work; demo RTO best-effort ≤ 30 seconds for local/free-tier runtime; recovery of in-progress/incomplete deletion from RunDeletionRecord; no production availability SLO claimed. (Recommended)
B. RPO up to 60 seconds (async writes); restart restarts the run from scratch.
C. No recovery target; in-memory state acceptable for demo.
D. Production multi-AZ failover and 99.99% availability commitments.
X. Other (please specify)

[Answer]: A. RPO 0 for acknowledged writes (durable commit before acknowledgment); on process restart resume from latest checkpoint with no repeated completed durable work; demo RTO best-effort ≤30 seconds for local/free-tier runtime (not a guaranteed hosted-service promise); recovery of in-progress/incomplete deletion from `RunDeletionRecord`; no production availability SLO claimed. [2026-12-17T15:29:45Z, **Mode:** chat]

## Q3. [architect] What scalability envelope and limits apply to U1?

Context: MVP is a single-owner research desk with one active run globally, persistent history retained until owner deletion, and no throughput/availability SLO. U1 needs explicit bounded-resource/scaling assumptions.

A. No throughput or horizontal-scaling SLO beyond demo; enforce one active run globally (including submitted/deletion-pending); keep memory bounded per active run (no whole-history loading; SSE replay streams durable events); support sequential terminal-run history retained until owner deletion; no hard event/evidence count cap is introduced for the MVP other than bounded external response sizes. (Recommended)
B. Add fixed caps: 100 historical runs, 1,000 RunEvents per run, 200 evidence records per run; reject beyond caps.
C. Design for multi-tenant thousands of concurrent users and horizontal autoscaling now.
D. Require Redis/S3/cluster queue for parallel runs now.
X. Other (please specify)

[Answer]: A. No throughput or horizontal-scaling SLO beyond demo; enforce one active run globally (including submitted/deletion-pending); keep memory bounded per active run (no whole-history loading; SSE replay streams durable events); support sequential terminal-run history retained until owner deletion; no fixed event/evidence count cap beyond bounded external response sizes. [2026-12-17T15:29:45Z, **Mode:** chat]

## Q4. [security] What concrete security verification and secret-handling constraints should U1 NFRs pin?

Context: NFR1 requires credentials only from environment/secret storage, never committed/logged/returned/browser-stored, rotatable; server-side validation, authorization-by-run-ID, and safe tool permissions covered by negative tests; contract also pins run-bound HMAC SSE cursor (SBDC_CURSOR_SECRET) and internal PDF secret later with U5.

A. Server-side credentials only from environment/protected secret store; never committed/logged/returned/browser-stored; rotated via server restart/config reload; run capability 256-bit base64url treated as bearer secret; negative tests cover all run-scoped endpoints for missing/malformed/unknown/foreign/deleted capability (401), run/resource isolation, prompt-injection/untrusted content handling, unsafe URL schemes/private-local/redirect targets blocked, no external write actions, and log/error secret scrubbing; cursor HMAC secret required at startup with no default; PDF internal secret integration handed to U5 with same constraints. (Recommended)
B. Only input validation negative tests; skip authorization/tool-permission/log-scrubbing tests.
C. Store provider credentials in browser local storage or commit defaults for demo convenience.
D. Add full enterprise IAM/OAuth/multi-user RBAC and compliance certification now.
X. Other (please specify)

[Answer]: A. Server-side credentials only from environment/protected secret store; never committed/logged/returned/browser-stored; rotated via server restart/config reload; run capability 256-bit base64url treated as bearer secret; negative tests on every run-scoped endpoint for missing/malformed/unknown/foreign/deleted capability (401), run/resource isolation, prompt-injection/untrusted content handling, unsafe URL schemes/private-local/redirect targets blocked, no external write actions, and log/error secret scrubbing; cursor HMAC secret `SBDC_CURSOR_SECRET` required at startup with no default; PDF internal secret integration handed to U5 with same constraints. [2026-12-17T15:29:45Z, **Mode:** chat]

## Q5. [architect] Which concrete Python runtime/test/lint stack and U1 quality gates should be selected?

Context: requirements fix Python/LangGraph/FastAPI/PostgreSQL plus pytest and Ruff/Black; team practice requires BDD scenario-first, 80% per-package line coverage, typecheck/tests/coverage/lint in CI, and existing TypeScript stack (Next.js 15/React 18/Vitest/Zod/Prettier/ESLint) preserved for frontend/PDF.

A. Python 3.12+; FastAPI + Uvicorn; LangGraph (Python); Pydantic v2; psycopg 3 (direct repository adapters, no heavy ORM needed); PostgreSQL; pytest + pytest-asyncio + pytest-cov with BDD Given/When/Then scenario tests and 80% line coverage floor for the Python package; Ruff + Black; mypy typecheck; keep existing Next.js 15/React 18/TypeScript/Zod/Vitest/Prettier/ESLint and React PDF renderer; no Redis/S3/AWS; CI runs typecheck, tests with coverage floor, and lint for changed packages; 150 KB gzip bundle budget stays enforced for u1-shell (U1 adds no frontend bundle code). (Recommended)
B. Same Python runtime but no Python static typecheck and no coverage floor for Python.
C. Add SQLAlchemy + Alembic + Redis + S3-compatible storage + Celery now.
D. Build the research runtime in TypeScript inside the existing Next.js app instead of Python.
X. Other (please specify)

[Answer]: A. Python 3.12+; FastAPI + Uvicorn; LangGraph (Python); Pydantic v2; psycopg 3 direct repository adapters; PostgreSQL; pytest + pytest-asyncio + pytest-cov with BDD Given/When/Then scenario tests and 80% line coverage floor for the Python package; Ruff + Black; mypy typecheck; keep existing Next.js 15/React 18/TypeScript/Zod/Vitest/Prettier/ESLint and React PDF renderer; no Redis/S3/AWS; CI runs typecheck, tests with coverage floor, and lint for changed packages; 150 KB gzip bundle budget stays enforced for u1-shell though U1 adds no frontend bundle code. Record the deliberate U1 simplification (no SQLAlchemy/Alembic/Redis/S3/pgvector/OpenTelemetry/LangSmith/Celery for U1) with clean adapter boundaries for later extension. [2026-12-17T15:29:45Z, **Mode:** chat]

## Q6. [operations] What structured logging/observability rules should U1 NFRs require?

Context: NFR7 requires structured allowlisted fields for run transitions, timings, errors, and event counts, while excluding secrets, credentials, and raw personal/business input; NFR4 requires duration/streaming observability; no paid telemetry vendor budget.

A. Structured JSON logs with allowlisted fields only: timestamp, level, event name, keyed/hashed run reference (never raw full run ID), stage/step, state transition from→to, error_code, duration_ms, event_count, tool_invocation_id (non-secret), method, route template, status; never log request/response bodies, idea/objectives/constraints/place text, prompts/completions, evidence excerpts/raw content, Authorization headers, SSE cursors, provider credentials, or stack traces; user-facing errors are plain-language safe with recovery action; in-process metrics/event counters for duration/event counts and explicit failures; no third-party telemetry SaaS required. (Recommended)
B. Log full request/response bodies with only provider keys masked; include full run IDs for debugging.
C. No application logs or metrics; rely on process exit codes only.
D. Send all prompt/provider payloads to a third-party observability vendor by default.
X. Other (please specify)

[Answer]: A. Structured JSON logs with allowlisted fields only: timestamp, level, event name, keyed/hashed run reference (never raw full run ID), stage/step, state transition from→to, error_code, duration_ms, event_count, non-secret tool_invocation_id, method, route template, status; never log request/response bodies, idea/objectives/constraints/place text, prompts/completions, evidence excerpts/raw content, Authorization headers, SSE cursors, provider credentials, or stack traces; user-facing errors are plain-language safe with recovery action; in-process metrics/event counters; no third-party telemetry SaaS required; verify log/error scrubbing in tests. [2026-12-17T15:29:45Z, **Mode:** chat]

## Q7. [product] How should accessibility/responsive NFR6 apply to the backend-only U1 Unit?

Context: NFR6 (WCAG 2.1 AA keyboard/focus/contrast/themes/responsive/reduced motion) is a UI requirement; `u1-research-skeleton` has no UI, while `u6-research-desk-ui` owns all screens S1–S17/S2A.

A. Mark NFR6 N/A for U1 because it has no user-facing UI; hand NFR6 to U6 (already on relevant story rows); U1 still preserves semantic, safe, screen-reader-friendly event/state text fields and never leaks raw IDs/secrets. (Recommended)
B. Assign full NFR6 accessibility/theme responsibility to U1 in addition to U6.
C. Add a minimal accessible web page to U1 to demonstrate the API.
D. Omit NFR6 from traceability entirely.
X. Other (please specify)

[Answer]: A. Mark NFR6 N/A for U1 because it has no user-facing UI; hand NFR6 to U6 with traceability preserved; U1 still preserves semantic, safe, screen-reader-friendly event/state text fields and never leaks raw IDs/secrets. [2026-12-17T15:29:45Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
