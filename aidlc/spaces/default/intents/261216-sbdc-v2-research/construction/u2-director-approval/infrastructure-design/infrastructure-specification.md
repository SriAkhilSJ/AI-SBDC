# Infrastructure Specification — u2-director-approval

Grounded in U2 `nfr-design/` (`performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`), `functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md` (C-02/C-03/C-13/C-14/C-18), `inception/domain-design/components.md`, `nfr-requirements/tech-stack-decisions.md`, the U1 infrastructure baseline (`construction/u1-research-skeleton/infrastructure-design/`), and the answered `infrastructure-design-questions.md` (Q1 = A).

## Deployment

| Facet | Choice | Rationale |
|---|---|---|
| Compute model | Inherit U1 single-host process: one Python 3.12+ virtualenv/Uvicorn process with one worker on the project machine or a single local/free-tier host. U2 is an embedded module in the U1 runtime with no separate container, service, process, or serverless function. | U2 planning/approval logic runs in-process behind U1's RunGateway; no new compute is justified for a single-owner MVP with no paid budget. |
| Networking topology | Unchanged from U1: app binds `127.0.0.1:8000` (or behind a single-host TLS reverse proxy with SSE buffering disabled); PostgreSQL binds localhost/private interface only; outbound egress only through ProviderGateway and U1's ResearchTooling policy. U2 adds no network listener, port, route, DNS name, or egress path. | U2's endpoints are U1 RunGateway routes (`/api/v2/runs/plan/approve`, `/reject`, `/retry`, state read); no new trust boundary or network resource is introduced. |
| Storage strategy | Shared PostgreSQL 16+ database `sbdc_v2` (same local/private host) already used by U1. U2 uses existing `research_plan` and `plan_task` tables with additive, forward-only SQL indexes/constraints only: unique `research_plan(run_id)`, unique `plan_task(plan_id, sequence)`, and indexed `run_id` lookups where needed; no destructive DDL, no table ownership change, no new database. No Redis/S3/object store/search index/read replica. | U2 owns `ResearchPlan`/`PlanTask` tables; shared transaction/unit-of-work (Q1=A) commits into the same PostgreSQL instance; persistence/backup/RPO characteristics inherit U1. |
| Address base | Unchanged from U1: runtime base URL supplied by `SBDC_RUNTIME_BASE_URL` (`http://127.0.0.1:8000/api/v2` local or `https://<runtime-host>/api/v2`); CORS allows only the single existing Vercel frontend origin in `SBDC_ALLOWED_ORIGIN`. | U2 exposes no new base URL or origin configuration; U6 uses existing U1 RunGateway endpoints. |
| Environments | `local/dev-demo` (active) and ephemeral CI (`ubuntu-latest` + ephemeral PostgreSQL service container); existing Vercel Next.js frontend/PDF renderer unchanged. Staging/production runtime deployment remains a documented manual single-host/free-tier procedure not provisioned or auto-run in U2. | Matches U1 environment layout and team rule: test/staging tier first, production only after manual approval and healthy check. |
| IaC approach | Repo-carried runtime package under `services/research-runtime/`, checked-in forward-only SQL migration files (U2's additive indexes/constraints via the existing migration runner), `.env.example` names only, `.gitignore` env/venv/cache/coverage rules, and existing GitHub Actions `.github/workflows/ci.yml`; no cloud IaC (CDK/Terraform/CloudFormation), no console-created resources, no new workflow file. | U2 adds no cloud resources; additive SQL migrations travel with the repo and CI validates them against fresh ephemeral PostgreSQL. |
| Resource sizing | No additional sizing beyond U1: one Uvicorn worker, shared PostgreSQL node with U1 pool max 5 (min 1), bounded plan payload ≤12 tasks with title ≤200/description ≤2,000, process memory headroom for one active run plus bounded SSE/event payloads (demo guidance 512 MB–1 GB RAM, 1 vCPU-class local/free-tier host). No autoscaling/replicas/fixed history caps. | U2 has no independent compute/storage; plan/task bounds and short transactions keep its incremental footprint negligible within U1 sizing. |
| Cost control | Zero paid infrastructure budget; inherit U1 local/free-tier resources only; do not enable paid autoscaling, backups, observability SaaS, or new vendors; document demo limitations when local/free-tier resources end. | Matches constraints: no paid budget, no AWS dependency, 12-hour demo window, no production SLO claim. |

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---|---|---|---|
| PostgreSQL 16+ (`sbdc_v2`) | database | Shared U1 instance, local/private network only; existing least-privilege runtime role `sbdc_runtime` with DML on runtime tables/sequences; migration role/owner used only by migration command/operator; password/connection string via `SBDC_DATABASE_URL` from env/protected store; forward-only checked-in SQL migrations applied before serving. U2 additive DDL: ensure unique `research_plan(run_id)`, unique `plan_task(plan_id, sequence)`, and supporting indexes for `run_id`-scoped reads/deletes; no destructive DDL or cross-Unit table changes. | U2 persists only `research_plan`/`plan_task` through `PlanRepository`; `ApprovalDecision`/`ResearchRun`/`WorkflowCheckpoint`/`RunEvent` remain U1 tables; `ApprovalDecision` writes only through U1's single port inside U1's transaction. Shared PostgreSQL ACID transactions/RPO 0/row locks support U2 atomic plan/approval writes (Q1=A); retention until owner deletion/coordinated deletion; optional manual `pg_dump` before risky local changes only; no PITR/multi-AZ/automated backups. |
| Cache | none | No Redis/Memcached/application cache | U2 uses indexed PostgreSQL reads; no plan cache; no new cache tier. |
| Queue / worker | none | No Celery/Redis/Kafka/SQS/worker fleet | Planning runs as an in-process U1 orchestrator step with durable checkpoints; retry creates a new run scheduled by U1; no queue infrastructure. |
| Search | none | No Elasticsearch/OpenSearch/pgvector/full-text cluster | Plan/task reads use bounded SQL lookups by indexed keys. |
| CDN | none for runtime | Existing Vercel frontend/static CDN untouched; no CDN for Python runtime | U2 adds no UI/bundle; `u1-shell` 150 KB gzip budget enforced by existing CI gate unchanged. |
| DNS | none provisioned | Loopback/local host; optional free-tier host provides its own hostname | No new DNS record or domain for U2. |
| Load balancer / WAF / API gateway | none | No LB/reverse-proxy fleet/WAF/API gateway provisioned; optional single-host TLS reverse proxy only when exposed | U2 has no new public listener; U1's single process handles all `/api/v2` traffic. |

## Shared Infrastructure

| Shared Resource | Owner Unit | Consumer Units | Access Boundary |
|---|---|---|---|
| Python runtime host/process (`services/research-runtime`) | U1 platform baseline | U1, U2 (embedded module), U3–U5 future modules in same process | Single-host loopback/private process; external traffic only `/api/v2` through U1 auth; U2 uses in-process repository/use-case boundaries; no network call between U1/U2. |
| PostgreSQL database `sbdc_v2` | U1 platform baseline (database/migrations); each entity owner holds its tables (U2: `research_plan`, `plan_task`) | U1–U5 | `sbdc_runtime` least-privilege DML role; private/local DB listener; U2 SQL confined to `PlanRepository`; shared connection context for U1-coordinated transaction (Q1=A); forward-only SQL migrations. |
| Runtime configuration/secrets contract | U1 infrastructure/deployment | U1–U5 | Host env/protected secret store only; `.env.example` names only; `.env` gitignored; U2 adds no new variables/secrets; test jobs use ephemeral PostgreSQL credential + generated test-only `SBDC_CURSOR_SECRET`, never production/provider secrets. |
| GitHub Actions CI workflow (`.github/workflows/ci.yml`) | U1 pipeline baseline | U1 now; U2 adds U2 test modules/tests to the existing `python-runtime` job; U3–U7 later | Free `ubuntu-latest` runners, ephemeral PostgreSQL service container; deterministic keyless/network-free tests; no `live-smoke.yml`/`live-proof.yml` changes. |
| Existing Vercel Next.js frontend and React PDF renderer | Existing V1 deployment / U6 / U5 later | U6 frontend calls U1 RunGateway; U5 later exposes V2 PDF endpoint | Separate origin; U2 deploys/modifies nothing on Vercel; `SBDC_ALLOWED_ORIGIN` unchanged. |
| Existing U1 `ProviderGateway` provider config/credentials | U1/U3 provider boundary | U2 ResearchPlanner via ProviderGateway | Credentials only in server-side env/secret store (`SBDC_PROVIDER_API_KEY`, base URL/model config); U2 never reads/logs/exposes keys; 30 s/3-attempt timeout/retry config remains ProviderGateway-owned. |
| U1 SafeLogger / MetricsRegistry / error-envelope helpers / EventSink / checkpoints / ApprovalDecisionRepository | U1 runtime | U2 modules | In-process shared libraries/ports only; U2 uses allowlisted logging, in-process counters/durations, safe errors, contract-shaped events, single decision port. No new telemetry endpoint. |

## Environment and Configuration Contract

| Variable | Required | Source / Handling | Consumer | Notes |
|---|---|---|---|---|
| `SBDC_DATABASE_URL` | yes, no default | U1 host env or protected secret store; never committed/logged | U1 pool + U2 `PlanRepository` via shared transaction context | Points to local/private `sbdc_v2`; password never printed; runtime role `sbdc_runtime`. |
| `SBDC_CURSOR_SECRET` | yes, no default | U1 host env or protected secret store; >=32 random bytes | U1 runtime (cursor HMAC etc.) | Required for U1 startup/App; U2 adds no new secret; safe diagnostics name key only. |
| ProviderGateway config (`SBDC_PROVIDER_API_KEY`, base URL, model) | required only when an approved provider is configured (no default) | U1/U3 host env or protected secret store; injected inside ProviderGateway | ProviderGateway boundary | U2 planning sends only four inputs to ProviderGateway; no silent fallback, no credential exposure. |
| `SBDC_RUNTIME_BASE_URL` / `SBDC_ALLOWED_ORIGIN` | yes for frontend integration | U1/U6 host env/config, not secrets | U1 RunGateway / U6 config | U2 adds no new CORS origin or base URL; U6 continues using U1 API contract. |
| U2-specific env variable/secrets | none | — | — | U2 adds no required configuration; startup fails closed only on U1's existing required settings. `.env` remains gitignored; `.env.example` names only. |

## Operational Notes and Limitations

- Startup readiness gate is U1-owned: validates existing required secrets, database connectivity, and applied schema/migrations; fails closed non-zero with safe key/database diagnostic (names only, never values). U2 adds no startup secret or health endpoint; its additive migration indexes/constraints must be applied by U1's migration runner before serving.
- Process supervision is the local terminal/host service manager/free-tier supervisor; restart recovery resumes non-terminal runs and in-progress/incomplete deletions from PostgreSQL; U2 resumes committed plans/awaiting approvals/decisions via U1 checkpoints without duplicate plans/decisions/executions. No HA, multi-region, automated backups, or uptime guarantee.
- Deletion/retention cleanup is atomic in PostgreSQL via U1 coordinator + U2 `deleteByRun`; no S3/object storage cleanup applies. No metrics/logging vendor is provisioned; logs are local/stdout structured JSON consumed by the host/CI only.
- Staging/production deployment and rollback are defined in `cicd-pipeline.md`; Operation phases remain skipped and no paid hosting is provisioned by this design.

## Traceability

- Deployment, database, shared resources, configuration, and operational notes support NFR1.5/NFR1.8–1.12, NFR2.6–2.10, NFR3.6–3.7, NFR4.8–4.14, NFR5.5–5.7, NFR7.5–7.8, and NFR8.7–8.11 as mapped in `traceability.json` (many U2 NFRs require no new infrastructure and reuse U1 runtime/PostgreSQL/observability/CI).
