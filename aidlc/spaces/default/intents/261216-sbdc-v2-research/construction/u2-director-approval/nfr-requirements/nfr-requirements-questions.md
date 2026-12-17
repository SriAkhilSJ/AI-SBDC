# NFR Requirements Questions — u2-director-approval

## Context and Scope

- **Unit:** `u2-director-approval` (U2, embedded module in the U1-owned Python runtime service; depends on U1).
- **Inputs:** `functional-spec.md`, `rules.md`, `entities.md`, `requirements.md` (NFR1–NFR8), `contract-summary.md` (C-01/C-03/C-14/C-18, timeout/retry/idempotency/error rules), `codekb/AI-SBDC/technology-stack.md`, and the U1 NFR baseline (`construction/u1-research-skeleton/nfr-requirements/`).
- **Purpose:** turn the inception NFRs into U2-specific measurable `NFRx.y` requirements for performance, security, scalability, reliability, observability, tech stack, and quality gates. Already settled and not re-asked: Python 3.12+ FastAPI/LangGraph/PostgreSQL stack from U1; BDD scenario-first; 80% per-package Python coverage; Ruff/Black and mypy strict; existing Next.js/Vercel frontend and React PDF renderer preserved; ProviderGateway owns 30s/3-attempt LLM timeout/retry policy; deterministic tests with no keys/network; no production SLO claims; place required at creation; Q1–Q4 functional-design answers A/A/A/A.

## Q1. [architect] What measurable demo-grade performance and reliability targets should U2 commit to for planning, approval, retry, and plan persistence?

Context: NFR4 rejects uptime/availability/throughput SLO claims, while NFR2 requires durable PostgreSQL state and restart-safe resume. U2's local operations (plan validation, plan/task persistence, approve/reject/retry handling, plan reads) need explicit local/demo targets, and the planning provider call is bounded by ProviderGateway's existing timeout/retry policy.

A. Demo-grade targets (not SLO claims): local approve/reject/retry/readPlan server-side handling p95 ≤ 500 ms (excluding external provider latency); plan validation + atomic plan/task persistence p95 ≤ 200 ms after the provider response; provider planning call bounded by ProviderGateway's 30 s per-attempt timeout and maximum 3 total attempts (no nested U2 retries, no unbounded wait); RPO 0 for acknowledged plan/task/approval writes (durable commit before acknowledgment); restart resumes from the latest persisted checkpoint/plan without duplicate plans, decisions, or executions; demo RTO best-effort ≤ 30 s for local/free-tier runtime restart; no uptime or throughput SLO promised. (Recommended)
B. No latency targets for U2 local operations; only the ProviderGateway timeout bound applies.
C. Production-style SLOs (99.9% availability, p95 ≤ 100 ms for all endpoints) claimed by the MVP.
D. Let U2 add nested planning retries up to 5 extra attempts on top of ProviderGateway's retries.

[Answer]: A. Demo-grade acceptance targets (not production SLOs): local approve/reject/retry/readPlan handling p95 ≤500 ms excluding provider latency; plan validation + atomic plan/task persistence p95 ≤200 ms after provider response; provider planning call bounded by ProviderGateway's 30s/3-attempt policy with no nested U2 retries; RPO 0 for acknowledged plan, task, and approval writes; restart resumes from latest checkpoint without duplicate plans/decisions/executions; demo RTO best-effort ≤30s local/free-tier; no uptime/throughput SLO claimed. [2026-12-17T22:31:20Z, **Mode:** chat, confirmed via ChatGPT architecture session]

## Q2. [architect] What security, observability, scalability, quality-gate, and NFR6 scope should U2 NFRs pin?

Context: U2 owns planning/approval/retry logic inside the U1 Python runtime and has no user-facing UI. It must inherit U1's security/redaction/quality constraints while defining its own boundary tests, logs/metrics, and quality gates; NFR6 accessibility belongs to U6.

A. Security: validate plan output at the provider boundary (1–12 tasks, both mandatory capabilities, trimmed non-empty title ≤ 200 / description ≤ 2,000, contiguous sequence 1..N, no P1, no template/repair fallback); authorize approve/reject/retry by the run capability with negative tests for missing/malformed/foreign capability (401), stale plan_version (409 plan_version_conflict), invalid state/conflict (409), and deletion-in-progress blocking; planning prompt carries only the four run inputs and never the capability/cursors/credentials/secrets; provider credentials stay server-side only; logs/events/errors use allowlisted fields and redact full run IDs, raw input, raw provider output, prompts/completions, and stack traces; U2 never writes browser storage. Observability: structured allowlisted logs + in-process counters/durations for planning/approval/rejection/retry outcomes and errors; no paid/third-party telemetry. Scalability: single-owner/single-active-run envelope; plans/tasks bounded at 12 tasks per run; history retained until owner deletion; no throughput/horizontal-scaling SLO. Tech/quality: reuse U1 Python 3.12+ FastAPI/LangGraph/PostgreSQL stack with no new infrastructure; U2 modules under ≥80% Python line coverage; BDD scenario-first deterministic tests with provider doubles and no keys/network; Ruff/Black; mypy strict; CI typecheck/tests/lint gates; `u1-shell` 150 KB gzip budget unchanged; NFR6 marked N/A for U2 and owned by U6. (Recommended)
B. Only positive-path plan validation tests; skip negative authorization/redaction tests; allow raw prompts and run IDs in U2 logs for debugging.
C. Add per-Unit SQLAlchemy/Celery/Redis/OpenTelemetry SaaS infrastructure for U2 observability and scaling.
D. Assign full NFR6 accessibility/theme responsibility to U2 in addition to U6.

[Answer]: A. Inherit U1 security/persistence/recovery/quality constraints; plan-shape validation and run-capability authorization negative tests (401/409/plan_version_conflict); prompt carries only four run inputs and no capability/cursors/credentials; allowlisted logs/events/errors with redaction and no browser storage by U2; structured allowlisted logs + in-process counters/durations, no paid/third-party telemetry; single-owner/single-active-run envelope, bounded 12 tasks/run, history retained until deletion, no throughput/horizontal-scaling SLO; reuse U1 Python 3.12+ FastAPI/LangGraph/PostgreSQL stack with no new infrastructure; U2 modules ≥80% Python line coverage, BDD scenario-first deterministic provider-double tests no keys/network, Ruff/Black, mypy strict, CI typecheck/tests/lint gates, u1-shell 150 KB gzip budget unchanged; NFR6 N/A for U2 and owned by U6. [2026-12-17T22:31:20Z, **Mode:** chat, confirmed via ChatGPT architecture session]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct

## Requested Changes Feedback

What should change?

[Answer]: RPO 0 applies to all acknowledged plan, task, and approval writes—not just plan/approval writes.
