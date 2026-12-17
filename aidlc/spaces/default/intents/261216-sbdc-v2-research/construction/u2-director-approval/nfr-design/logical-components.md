# Logical Components — u2-director-approval

Grounded in `functional-spec.md`, `entities.md`, `nfr-requirements/security-requirements.md`, `nfr-requirements/reliability-requirements.md`, `nfr-requirements/observability-requirements.md`, `nfr-design-questions.md` (Q1 = A), `contract-summary.md` (C-02/C-03/C-13/C-14/C-18), `components.md` (ResearchPlanner, ResearchOrchestrator, ProviderGateway), and `tech-stack-decisions.md`.

## Purpose and Boundary

U2 is an embedded module inside the single U1 Python FastAPI/LangGraph runtime process, not a separate service, container, or deployment. It owns the Director planning function and the plan/approval/rejection/retry use cases and their PostgreSQL repository port (`ResearchPlan`, `PlanTask`), while U1 remains the sole owner of `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, and `RunEvent` and the sole lifecycle/transaction coordinator. No new network endpoints, processes, queues, caches, secrets, or third-party services are introduced by U2.

## Logical Component Inventory

| Logical component | Type / module role | Owns / access | Depends on | Key NFR patterns applied |
|---|---|---|---|---|
| `ResearchPlanner` (Director) | U2 use-case module in U1 runtime | Generates context-specific plan from idea/objectives/constraints/place; builds prompt; parses/validates plan shape; returns `ResearchPlan` + `PlanTask` candidates | `ProviderGateway` (provider boundary), `PlanRepository`, U1 `EventSink`/orchestration | Strict plan validation (NFR1.8); prompt minimization/credential isolation (NFR1.10); provider timeout/retry owned by ProviderGateway (NFR3.6/NFR4.10); deterministic provider doubles (NFR5.5) |
| `PlanApprovalUseCases` | U2 use-case module in U1-owned `ResearchOrchestrator` module files (C-03) | Approve/reject/readPlan/createRetryRun logic; idempotency and state/version checks; composes U1 single `ApprovalDecisionRepository` port and U2 `PlanRepository` | U1 `RunGateway`, `ResearchRun` repository, `ApprovalDecisionRepository` (single port), `WorkflowCheckpoint`/`EventSink`, idempotency service, `PlanRepository`, U1 admission lock | Run-capability authorization (NFR1.9); shared U1 transaction (Q1=A/NFR2.6–2.8); decision uniqueness/idempotency (NFR2.8); duplicate/concurrency rules (BR2.1–2.5); safe envelope (NFR7.6) |
| `PlanRepository` adapter | U2-owned persistence module (psycopg 3) | `research_plan` and `plan_task` tables only; createPlan/getPlanByRun/getCurrentPlanVersion/updatePlanStatus/listTasks; additive shared-connection/transaction context for U1-coordinated transactions | U1 PostgreSQL database/transaction context | Atomic plan/task writes (NFR2.6–2.7); indexed bounded reads (NFR4.9, NFR4.13); scoped by `run_id` (NFR1.9); rollback safety |
| `PlanDeletionPort` | U2 `deleteByRun(run_id)` implementation on `PlanRepository` (C-18) | Deletes only U2-owned `PlanTask` then `ResearchPlan` rows idempotently; returns shared `DeletionResult` | U1 deletion coordinator transaction/savepoint; `PlanRepository` | Partial failure honesty/retry (NFR2.9); no cross-Unit deletes (BR3.1) |
| U2 observability helpers | Shared use of U1 `SafeLogger`, `MetricsRegistry`, error-envelope helpers | Emits allowlisted U2 logs/counters/durations; maps exceptions to safe allowlisted errors; no external telemetry | U1 observability modules | Allowlisted logging/redaction (NFR7.5, NFR1.11); safe errors (NFR7.6); in-process metrics (NFR7.7); no new config (NFR7.8) |

External/shared boundaries consumed (not owned by U2): `ProviderGateway` external LLM port (credential isolation/timeout/retry owner), U1 `RunGateway` HTTP/SSE contract (`/api/v2`), U1 `EventSink`, U1 `ApprovalDecisionRepository` (single port), U1 admission/run locks, U1 workflow checkpointer, shared PostgreSQL database. U2 owns no HTTP route outside U1's RunGateway and no UI/browser component.

## Service Boundaries and Component Isolation Strategy

- **Single-process module boundary:** U2 components are Python modules inside the U1 runtime; no RPC/serialization boundary between U1 and U2. Boundaries are enforced by repository ports, use-case interfaces (C-03/C-14/C-18), and the U2-owned database tables.
- **Ownership isolation:** U1/U2/U3/U4/U5 each own separate tables. U2 SQL exists only in `PlanRepository` against `research_plan`/`plan_task`; U2 writes `ApprovalDecision` only via U1's single repository port and never directly updates `ResearchRun`, `WorkflowCheckpoint`, or `RunEvent`. U1's transaction coordinator passes a shared connection context to U2 methods without transferring ownership.
- **Contract isolation:** U2's inputs/outputs follow C-03 (`PlanApprovalUseCases` methods), C-14 (`PlanRepository` methods/constraints), C-18 (`deleteByRun`/`DeletionResult`), and C-01 endpoints; additive optional fields only, no breaking contract change.
- **Failure isolation:** provider planning failure is per-run and recorded through BR2.3 without killing the process; plan validation failure writes nothing; approval/rejection/retry failures return safe envelopes and leave durable prior state under transaction rollback; plan deletion partial failure is scoped to the run's deletion record and remains retryable.

## Failure Domains and Blast Radius

- **Primary failure domain:** the single U1 Python runtime process and its PostgreSQL dependency are a shared failure domain for all Units (U1–U5). A process/DB outage affects all active work; on restart U1 recovers runs/checkpoints and U2 resumes idempotently (no duplicate plans/decisions/executions). This shared-process topology is the approved MVP deployment; no new process/worker increases blast radius.
- **Per-run blast radius:** a planning provider failure/outage, invalid provider output, plan persistence error, approval conflict, or retry refusal affects only the targeted run (or failed attempt); it produces terminal `plan_failed` or deterministic 409/401 responses and never corrupts another run's plan/approval/events. A retry creates a new run without mutating the failed one.
- **Deletion blast radius:** U2 `deleteByRun` failure leaves only its own remaining `plan` category for retry; U1's durable revocation record blocks further work on that run, while other runs are unaffected. U2 cannot delete other Units' data.
- **No cascading memory/cache state:** U2 holds no global plan caches or shared mutable state across runs; only U1's bounded in-process locks/metrics exist. Provider calls are bounded by ProviderGateway timeout/retry, so a slow provider cannot hang the runtime indefinitely or grow request backlog unbounded (single active run).

## Shared Resource Identification

| Shared resource | Owner/manager | U2 usage rule |
|---|---|---|
| PostgreSQL database & connection pool | U1 runtime | U2 `PlanRepository` uses U1's psycopg 3 pool/transaction context; SHORT transactions with parameterized SQL; no connection leaks; writes only `research_plan`/`plan_task`; `run_id`-scoped queries with indexes. |
| Run-capability authentication & run serialization locks | U1 RunGateway/Orchestrator | U2 use cases are invoked only after U1 auth (401), under U1's per-run scope lock/row lock and idempotency service; retry checks U1 global admission lock. |
| `ApprovalDecision` single repository port | U1 | U2 writes/reads decisions only through this port inside U1's transaction; no U2-owned decision table. |
| `EventSink` / durable `RunEvent` store | U1 | U2 emits contract-shaped payloads (`plan_ready` PlanPayload, `plan_approved`/`run_rejected` ApprovalPayload, `plan_failed` PlanningFailedPayload, new-run `run_created` StatusPayload) only via EventSink; no direct RunEvent SQL. |
| Workflow thread/checkpoint store | U1 | U2 uses U1 checkpoints (`plan_ready_awaiting_approval`, `approval_recorded`, `terminal`) and resume; no U2 thread storage. |
| `ProviderGateway` provider credentials/connections | U1/U3 provider boundary | U2 sends only data-minimized planning messages through ProviderGateway; no direct credential/env access or provider HTTP calls. |
| U1 SafeLogger, error helpers, MetricsRegistry | U1 observability modules | U2 uses shared allowlisted logging/metrics/error envelope with no new telemetry/config. |
| Frontend/browser storage | U6 | U2 has no UI/browser storage code; U6 owns the approved actual-capability local history index exception with CSP/XSS tests. |

## Infrastructure Design Handoff

- **No new infrastructure/components:** U2 requires only the existing U1 Python 3.12+ runtime, Uvicorn/FastAPI (existing routes), LangGraph, Pydantic v2, psycopg 3, and PostgreSQL; no additional compute, queue, cache, object store, secret, network endpoint, or hosting.
- **PostgreSQL migrations:** additive DDL for `research_plan`/`plan_task` (already present in U1 foundation; U2 confirms uniqueness/indexes `research_plan(run_id)` unique and `plan_task(plan_id, sequence)` unique) through the same migration runner; no destructive schema/ownership change.
- **Infrastructure NFR patterns to preserve:** shared PostgreSQL durability/backup/RTO assumptions from U1 Infrastructure Design; single-process local/free-tier runtime with best-effort demo RTO; CI runs Python 3.12+ tests/coverage/lint/typecheck; Build and Test independently verifies migrations and restart recovery. No new environment variables or secrets are required for U2; provider credentials remain under U1/U3 ProviderGateway configuration.
- **Observability/monitoring:** existing U1 logs/metrics/health checks cover the single runtime; U2 adds only bounded log events/counters within the in-process registry; no new dashboards/alerts/vendor integrations.

## Traceability

- Logical components and shared resources implement NFR1.8–NFR1.12, NFR2.6–NFR2.10, NFR3.6–NFR3.7, NFR4.8–NFR4.14, NFR5.5–NFR5.7, NFR7.5–NFR7.8, and NFR8.7–NFR8.11 across `performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, and `observability-design.md`.
