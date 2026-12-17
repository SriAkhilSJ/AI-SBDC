# Logical Components — u1-research-skeleton

Grounded in `nfr-requirements/performance-requirements.md`, `nfr-requirements/security-requirements.md`, `nfr-requirements/scalability-requirements.md`, `nfr-requirements/reliability-requirements.md`, `nfr-requirements/observability-requirements.md`, `nfr-requirements/tech-stack-decisions.md`, `functional-design/functional-spec.md`, `functional-design/entities.md`, `functional-design/rules.md`, `inception/domain-design/components.md`, `contract-summary.md`, and answered NFR Design Q7.

## Purpose and Boundary

This inventory bridges NFR design decisions to Infrastructure Design. U1 is **one deployable Python modular-monolith runtime** (one Uvicorn process) plus PostgreSQL. The 12 logical components from `components.md` remain internal modules/ports inside that process; U1 supplies minimal real skeleton behavior for U2–U5-owned capabilities behind their declared contracts, while U6 owns the separate Next.js/Vercel Research Desk UI and U5 later owns the separate Vercel-side PDF endpoint. No new deployment unit, microservice, message broker, queue, cache, or object store is introduced for U1.

## Logical Component Inventory

| Logical component/module | Responsibility in U1 | Contract boundary | External dependencies | Durable data owned/accessed |
|---|---|---|---|---|
| `api-edge` (`RunGateway`) | `/api/v2` HTTP routes, bearer capability authorization dependency, strict request validation, safe error envelope, SSE endpoint/replay framing, uniform 401/400/409 mapping | C-01/S-01, C-01/S-02; U6 consumer | PostgreSQL via orchestrator/repository ports | None directly; delegates to orchestrator and repository adapters |
| `orchestrator` (`ResearchOrchestrator` + LangGraph checkpointer adapter) | Lifecycle state machine, run lifecycle, approvals, durable checkpoints/events, background run driver, outcome gating, idempotency coordination, deletion coordinator | C-02, C-03, C-07, C-09, C-13, C-18–C-21 | PostgreSQL; in-process U2–U5 skeleton modules; ProviderGateway/ResearchTooling through skeleton wiring | `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, `RunEvent`; technical `IdempotencyRecord`, `RunDeletionRecord` |
| `u2-skeleton-adapter` (`ResearchPlanner` + plan/approval projections) | Minimal dynamic plan/plan-task persistence and plan/rejection projections used by the U1 walking skeleton; final owner U2 | C-03, C-14, C-18 | PostgreSQL via isolated U1 skeleton adapter implementing U2 repository interfaces | `ResearchPlan`, `PlanTask` projections |
| `u3-skeleton-adapter` (workers, `ResearchTooling`, `EvidenceRegistry`, `ProviderGateway`) | Minimal mandatory market/competitor execution, safe read-only tool lifecycle, evidence/claim persistence, provider gateway retry/timeout/no-fallback boundary, deterministic-double ports | C-04, C-05, C-06, C-11, C-12, C-15, C-19 | PostgreSQL via isolated skeleton adapters; external LLM provider and public web through ports (doubles in tests) | `MarketIntelligenceExecution`, `CompetitorIntelligenceExecution`, `ToolInvocation`, `EvidenceRecord`, `Claim`, `ClaimEvidenceLink` projections; no external writes |
| `u4-skeleton-adapter` (`EvidenceAuditor`) | Minimal claim audit, findings, bounded rework cycles (max 2), outcome recommendation/classifications used by U1 outcome gate; final owner U4 | C-07, C-08, C-16, C-20 | EvidenceRegistry port; ProviderGateway port | `AuditFinding`, `ReworkCycle` projections |
| `u5-skeleton-adapter` (`ReportComposer` + `PdfExportAdapter` boundary) | Minimal four-section report composition/citations/limitations and PDF export eligibility/ownership boundary; final owner U5 | C-09, C-10, C-17, C-21 | PostgreSQL via isolated skeleton adapter; PDF external boundary (U5 Vercel endpoint later) | `Report`, `ReportSection`, `PdfExport` projections |
| `persistence` (`PostgreSQL repositories`) | Single shared PostgreSQL connection pool, SQL migrations, isolated repository adapters, run-scoped queries, transactional unit-of-work helper, capability-digest/one-active-run/idempotency constraints | C-13–C-17, C-18–C-21 | PostgreSQL | All U1-owned and skeleton projection tables; one schema/connection pool shared |
| `observability` | Typed allowlisted JSON logging facade, redaction filter, safe error mapping, in-process metrics registry, startup diagnostics | NFR7; crosses C-01/C-02 | Process stdout/structured log sink | No durable data; never a source of truth |
| `secrets-config` | Startup environment/secret loading, required-secret fail-closed validation, domain-separated HMAC subkeys, provider credential injection only into ProviderGateway | NFR1.1, NFR1.6; C-11, C-12 | Environment/protected secret store | No durable credentials; raw secrets never persisted |

## Service Boundaries and Component Isolation Strategy

- **Single deployable runtime:** one FastAPI/Uvicorn process hosts all modules. Logical component boundaries are enforced by Python packages/modules, typed interfaces, and repository ownership rather than network hops or separate databases.
- **Ports and ownership:** every domain entity has one logical owner; cross-unit access occurs only through declared in-process interfaces/repository ports (C-02–C-09, C-18–C-21). U1 skeleton adapter modules are the only U1 code writing U2–U5 projection tables, and later Units replace/deepen those adapters while preserving the contracts.
- **Run isolation:** every port call accepts and filters by `run_id`; HTTP bearer authorization resolves one run capability. The HTTP one-active-run guard is backed by the PostgreSQL partial unique index and row locks, not by module-local state. No shared mutable table or cross-run in-memory registry is authoritative.
- **External boundary isolation:** `ProviderGateway` is the only component holding provider credentials and making LLM calls; `ResearchTooling` is the only component performing public-web search/fetch/extraction and enforces safe URL/tool policy; `PdfExportAdapter` is the only boundary to PDF rendering and never exposes its internal secret. External failures are converted to safe domain errors/limitations inside these adapters.
- **No cross-unit coupling:** U6/U5 boundaries stay separate over C-01/C-10; U1 does not import frontend code or call the Vercel PDF endpoint directly except through `PdfExportAdapter` when later integrated. The `api-edge` is not a second orchestration authority.

## Failure Domains and Blast Radius

| Failure domain | Contained in | Blast radius | Recovery/isolation behavior |
|---|---|---|---|
| Process/runtime crash or restart | Single Uvicorn process (all modules) | The one active run and its in-flight HTTP/SSE streams; terminal runs remain in PostgreSQL. No second run can be active because of the global guard | Startup recovery resumes the active run from latest `WorkflowCheckpoint`; SSE clients reconnect/replay from cursor; no completed durable step is repeated; terminal history remains queryable until owner deletion |
| PostgreSQL unavailable or connection pool exhausted | Shared persistence dependency | All command/read/SSE requests and active orchestration; existing process state is not authoritative | Fail closed with safe `internal_error` (no partial acknowledged state); startup readiness fails; after DB recovers, recovery scanner resumes active/deletion work; RPO 0 for previously committed writes |
| External LLM provider outage/timeout | `ProviderGateway` boundary | Only the single active run's planning/research/audit/report step; no cross-run state and no other active runs | Bounded transient retry then explicit limitation/error; permanent outage with missing mandatory evidence stops the run with limitations; technical failure fails; partial evidence persists read-only |
| Public web source blocked/unavailable | `ResearchTooling` boundary | Only the current run's affected source/tool invocation | Blocked URL is not retried; explicit limitation recorded; other sources/partial evidence preserved; no fabricated evidence |
| PDF renderer/U5 endpoint unavailable | `PdfExportAdapter` boundary | Only the current authorized PDF export request; report/evidence remain intact | Explicit `503 pdf_unavailable`/contract error with no false success; no retry inside U1; no impact on run state/report; U5 later owns endpoint |
| One skeleton projection/port failure | Owning module/repository adapter within process | Current active run step; deletion cleanup may become `incomplete` if a delete port fails | Transaction rollback for step; deletion records `remaining_categories` and returns `503 deletion_incomplete`; retry/restart resumes only remaining categories |
| Deletion tombstone/cleanup failure | `orchestrator` + persistence | The run being deleted and new-run admission (because deletion-pending counts as active), not unrelated terminal history | Revocation persists before cleanup; crash/retry resumes via `RunDeletionRecord`/capability digest; incomplete cleanup blocks new runs and non-delete operations safely |

## Shared Resource Identification

- **Shared database:** one PostgreSQL database/schema and one small bounded psycopg 3 pool shared by all repositories; failure affects all modules. Transactions are short; external calls and SSE idle waits do not hold connections.
- **Shared process/event loop:** one Uvicorn process, one asyncio event loop, and one in-process per-run SSE wakeup registry. The event loop is a shared availability dependency; CPU-bound or blocking work must be avoided or offloaded so one request cannot starve others. SSE notification is an optimization; durable PostgreSQL events are always the truth.
- **Shared configuration/secrets:** one startup config load and derived HMAC subkeys (`K_digest`, `K_runref`) plus cursor secret; never persisted in DB/logs. Rotation requires process restart/config reload, causing a brief process restart whose impact is the active run recovering from checkpoint.
- **Shared global invariants:** the active-lifecycle partial unique index, the short global admission lock and its deletion-pending check (used by create/retry admission and deletion revocation), and the idempotency/deletion tables are shared across requests; they are the intentional coordination mechanism, not isolated per component. Terminal-run deletion while another run is active is allowed because the partial index covers only active lifecycle states; new admission is still blocked while any deletion record is `in_progress`/`incomplete`.
- **No other shared infrastructure:** no Redis, S3-compatible blob store, message queue, Celery worker, search index, or external observability service in U1.

## Infrastructure Design Handoff

- Deployment must provision one Python 3.12+ runtime process with a single Uvicorn worker and one PostgreSQL database available on localhost or a local/free-tier host; no paid hosting, AWS dependency, Redis, S3, queue, or VPN is required for U1.
- Required runtime configuration includes `SBDC_CURSOR_SECRET` (no default), database connection settings, and provider credentials when an approved provider is configured; secrets come from environment/protected secret storage and are never baked into images or repo files.
- Deployed client traffic must terminate TLS at the hosting/reverse proxy; only local loopback HTTP is acceptable for local tests. The service should expose a startup readiness check (secrets + PostgreSQL connectivity/schema) and graceful shutdown so restart recovery can run; no new public health route is added under the current contract.
- Infrastructure Design should keep the runtime separate from the existing Next.js/Vercel frontend and later U5 Vercel PDF endpoint, and preserve the U6/U5 contract boundaries recorded in C-01/C-10.

## Traceability

- NFR1.1, NFR1.6 -> `secrets-config` module; Shared Resource Identification
- NFR1.3, NFR4.6 -> `api-edge`/`orchestrator` boundaries; Failure Domains and Blast Radius
- NFR2.1, NFR2.4, NFR3.4, NFR3.5 -> `persistence`/`orchestrator`; Failure Domains and Blast Radius
- NFR4.1, NFR4.2, NFR4.3, NFR4.4, NFR4.5, NFR4.6, NFR4.7 -> `api-edge`, `orchestrator`, `persistence`; Shared Resource Identification
- NFR7.1, NFR7.2, NFR7.3, NFR7.4 -> `observability` module
- NFR8.1, NFR8.2, NFR8.3, NFR8.4, NFR8.5, NFR8.6 -> modular test/CI boundaries described in `reliability-design.md`
