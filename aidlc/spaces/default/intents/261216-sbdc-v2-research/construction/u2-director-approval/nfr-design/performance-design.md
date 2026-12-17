# Performance Design — u2-director-approval

Grounded in `nfr-requirements/performance-requirements.md` (NFR4.8–NFR4.11), `nfr-requirements/security-requirements.md` (NFR3.6), `nfr-requirements/tech-stack-decisions.md`, `functional-spec.md` (WF-1–WF-5), `rules.md`, `contract-summary.md` (C-01/C-03/C-14 idempotency/error rules), and `nfr-design-questions.md` (Q1 = A).

## Design Summary

U2 is an embedded module in the U1 Python runtime with no new network service, cache tier, or queue. Performance is achieved by keeping the external LLM call outside database transactions, validating plan output strictly before persistence, committing plan/task/approval state in one short U1-managed PostgreSQL transaction, reading plans with indexed run-scoped queries, and reusing U1's psycopg 3 connection pool. Targets are demo-grade local acceptance targets, not production SLOs.

## Local Plan/Approval/Retry Request Path (NFR4.8)

- All U2 commands (`POST /runs/plan/approve`, `POST /runs/plan/reject`, `POST /runs/retry`, plan read via `GET /runs/state`) share U1's RunGateway HTTP layer, bearer auth dependency, idempotency service, and PostgreSQL connection pool.
- **Approve/reject path:** single authenticated request → scope lock/idempotency lookup → load run/plan through owning repositories → validate state/version → one short U1-managed database transaction (ApprovalDecision via U1 port + plan status via U2 PlanRepository + run transition/checkpoint/event) → commit → respond 200/409. No provider call or heavy serialization occurs inside the transaction; response bodies are small JSON objects.
- **Retry path:** authenticated request → validate failed planning eligibility and global one-active-run admission under U1's admission lock → one transaction creates the new run (U1 repository), copies inputs, stores server-side `retry_of_run_id`, writes `run_created` checkpoint/event, saves retry idempotency mapping → commit → schedule planning asynchronously and return 201 without waiting for the LLM provider. Planning starts only after the HTTP response/durable commit.
- **Read path:** `readPlan(run_id)` performs a unique-key lookup on `research_plan.run_id` and ordered `plan_task` rows by `(plan_id, sequence)` (≤12 rows), returning a bounded view; no whole-history scan or plan read cache is used.
- Pooling: reuse U1's existing psycopg 3 pool/connection settings; no per-request pool creation or external cache. Lock ordering follows U1's scope/admission/run locks; transactions stay short to keep p95 ≤ 500 ms local/demo.

## Plan Validation and Atomic Persistence Path (NFR4.9)

- **Validation before transaction:** strict Pydantic v2 parsing of the provider response and a U2 shape validator (1–12 tasks; trimmed title ≤200; trimmed description ≤2,000; capability in `{market_intelligence, competitor_intelligence}`; both capabilities present; contiguous sequence 1..N). Validation runs entirely in memory and writes nothing on failure. Target: p95 ≤ 200 ms after provider response for up to 12 tasks.
- **Atomic write:** after validation, U1 opens the planning unit-of-work transaction and passes the shared transaction/connection context to U2 `PlanRepository` (Q1 = A). U2 creates `ResearchPlan(plan_version=1, status=awaiting_approval)` plus all `PlanTask` rows in batched parameterized inserts; U1 updates `ResearchRun` to `awaiting_approval`, writes the `plan_ready_awaiting_approval` checkpoint, and appends `plan_ready` in the same transaction. Commit is durable before acknowledgment/event delivery.
- **Optimization:** deterministic server-generated IDs; explicit column lists; single round-trip transaction; avoid per-task queries (one bulk insert for tasks); indexes `research_plan(run_id)` unique, `plan_task(plan_id, sequence)` unique; no large raw model output is stored or logged. The bounded 12-task cap limits payload size and validation time.
- **Failure:** validation failure, provider-bound exhaustion, or any database error triggers rollback and the BR2.3 planning-failure path; no partial rows. A measured local latency above the benchmark target is a test/build acceptance failure to investigate and optimize, not a runtime failure condition that marks a valid plan `plan_failed`; no long retry loop exists inside the transaction.

## Director Planning Provider-Call Bound (NFR4.10, NFR3.6)

- `ResearchPlanner` builds the context-minimized planning request and calls `ProviderGateway` once per planning step; `ProviderGateway` exclusively owns timeout/retry: 30 s per attempt, maximum 3 attempts only for transient failures with bounded backoff plus jitter; no nested U2 retries and no additional provider attempts.
- The provider call happens outside long-running database transactions; once the provider response is received, the plan validation + persistence transaction begins. If the provider call exhausts its bound or fails, the planning step records terminal `plan_failed` (BR2.3) without waiting further. Retry is user-triggered via `POST /runs/retry` as a new linked run, not an unbounded loop in U2.
- No batching/async trick changes semantics: exactly one planning provider operation per planning step; no fallback provider call; no cache of provider responses.

## Measurement Discipline, Logging, and SLO Position (NFR4.11)

- Use monotonic clock for handler/persistence timing; log only allowlisted fields (`duration_ms`, `plan_version`, `task_count`, route template, status, error_code, keyed run reference). Never log raw inputs, prompts/completions, raw provider output, full run IDs, or secrets.
- Targets are local/demo acceptance measurements in deterministic tests with local PostgreSQL; external provider latency is excluded and bounded separately. No uptime, availability, or throughput SLO is claimed; `completion_duration_ms` remains U1-owned and is not redefined by U2.
- Verification: handler benchmarks ≥20 requests per path; 12-task and >12-task validation/persist tests; provider-double attempt-bound tests; allowlist log scan with seeded sentinels.

## Traceability

- NFR4.8 → local plan/approval/retry request path.
- NFR4.9 → plan validation and atomic persistence path.
- NFR4.10, NFR3.6 → Director planning provider-call bound with ProviderGateway ownership.
- NFR4.11 → measurement discipline/logging/no SLO claims.
