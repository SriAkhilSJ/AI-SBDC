# Infrastructure Specification — u4-evidence-auditor

Grounded in U4 `nfr-design/` (`performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`), `functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md` (C-05/C-07/C-08/C-16/C-20), `inception/domain-design/components.md`, `nfr-requirements/tech-stack-decisions.md`, the U1 infrastructure baseline (`construction/u1-research-skeleton/infrastructure-design/`), and answered `infrastructure-design-questions.md` (Q1 = A).

## Deployment

| Facet | Choice | Rationale |
|---|---|---|
| Compute model | Inherit U1 single-host process: one Python 3.12+ virtualenv/Uvicorn process with one worker on the project machine or a single local/free-tier host. U4 is an embedded module in the U1 runtime with no separate container, service, process, or serverless function. | U4 auditing/outcome logic runs in-process behind U1 orchestration; no new compute is justified for a single-owner MVP with no paid budget. |
| Networking topology | Unchanged from U1: app binds `127.0.0.1:8000` (or single-host TLS reverse proxy with SSE buffering disabled); PostgreSQL localhost/private only; U4 adds no network listener, port, route, DNS name, or egress path. | U4 exposes no HTTP route; all reads are in-process ports and events flow through U1 EventSink. |
| Storage strategy | Shared PostgreSQL 16+ database `sbdc_v2` with existing `audit_finding`/`rework_cycle` tables (FKs to run/claim, cycle CHECK 0..2, cycle_number CHECK 1..2, unique `(run_id, cycle_number)`); no new table/column/index/migration, no Redis/S3/object store/read replica. | U4 owns `AuditFinding`/`ReworkCycle` tables; existing `migrations/0001_initial.sql` already enforces bounds and ownership; persistence/backup/RPO inherit U1. |
| Address base | Unchanged from U1: `SBDC_RUNTIME_BASE_URL` and CORS `SBDC_ALLOWED_ORIGIN`; U4 adds none. | No new endpoint/base URL. |
| Environments | `local/dev-demo` (active) and ephemeral CI (`ubuntu-latest` + PostgreSQL service container); existing Vercel Next.js frontend/PDF renderer untouched. Staging/production runtime deployment follows U1 manual approval/healthy-check procedure, not auto-run. | Matches U1 environment layout and team deployment rules. |
| IaC approach | Repo-carried runtime package under `services/research-runtime/` with checked-in forward-only migrations, `.env.example` names only, existing `.github/workflows/ci.yml`; no cloud IaC, no new workflow. | U4 adds no cloud resources; existing migration runner applies schema in dev/CI. |
| Resource sizing | No additional sizing beyond U1: one Uvicorn worker, shared PostgreSQL pool max 5 (min 1), bounded findings/cycles (max 2 cycles, at most 3 audit passes); demo guidance 512 MB–1 GB RAM, 1 vCPU-class local/free-tier host; no autoscaling/replicas/fixed history caps. | U4 has no independent compute/storage; bounded evaluation and short transactions add negligible footprint. |
| Cost control | Zero paid infrastructure budget; inherit U1 local/free-tier resources only; no paid autoscaling, backups, observability SaaS, or new vendors; document demo limitations. | Matches no-paid-budget/no-AWS constraint and 12-hour demo window. |

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---|---|---|---|
| PostgreSQL 16+ (`sbdc_v2`) | database | Shared U1 instance, local/private only; least-privilege runtime role `sbdc_runtime` with DML on runtime tables; migration role used only by migration command/operator; connection string via `SBDC_DATABASE_URL` from env/protected store; forward-only checked-in migrations applied before serving. U4 uses existing `audit_finding`/`rework_cycle` tables and constraints (no DDL change). | U4 persists only findings/cycles through `AuditRepository`; claims/evidence are U3 tables read-only via ports; U1 run/events/checkpoints remain U1 tables; shared ACID transactions/RPO 0; retention until owner deletion/coordinated deletion; no PITR/multi-AZ/automated backups. |
| Cache | none | No Redis/Memcached/application cache | U4 run-scoped PostgreSQL reads/deletes are bounded; `audit_finding.run_id` is unindexed and acceptable only within the single-owner MVP envelope; no finding/outcome cache. |
| Queue / worker | none | No Celery/Redis/Kafka/SQS/worker fleet | Audit/rework runs in-process orchestration steps with durable checkpoints; no queue infrastructure. |
| Search | none | No Elasticsearch/OpenSearch/pgvector/full-text cluster | Findings/cycles reads use bounded SQL lookups by run_id/primary key. |
| CDN | none for runtime | Existing Vercel frontend/static CDN untouched; no CDN for Python runtime | U4 adds no UI/bundle; `u1-shell` 150 KB gzip budget unchanged. |
| DNS | none provisioned | Loopback/local host; optional free-tier host provides its own hostname | No new DNS record/domain. |
| Load balancer / WAF / API gateway | none | No LB fleet/WAF/API gateway; optional single-host TLS reverse proxy only when exposed | U4 has no public listener; U1 single process handles `/api/v2`. |

## Shared Infrastructure

| Shared Resource | Owner Unit | Consumer Units | Access Boundary |
|---|---|---|---|
| Python runtime host/process (`services/research-runtime`) | U1 platform baseline | U1, U2, U3, U4, U5 embedded modules | Single-host loopback/private process; external traffic only `/api/v2` through U1 auth; U4 uses in-process repository/port boundaries; no network call between Units. |
| PostgreSQL database `sbdc_v2` | U1 platform baseline (database/migrations); entity owners hold tables (U4: `audit_finding`, `rework_cycle`) | U1–U5 | `sbdc_runtime` least-privilege DML role; private/local DB listener; U4 SQL confined to `AuditRepository`; ambient/shared transaction context for U1-coordinated deletion; existing forward-only migrations. |
| Runtime configuration/secrets contract | U1 infrastructure/deployment | U1–U5 | Host env/protected secret store only; `.env.example` names only; `.env` ignored; U4 adds no new variables/secrets; test jobs use ephemeral PostgreSQL credential + generated test-only `SBDC_CURSOR_SECRET`, never production/provider secrets. |
| GitHub Actions CI workflow (`.github/workflows/ci.yml`) | U1 pipeline baseline | U1–U7 | Free `ubuntu-latest` runners, ephemeral PostgreSQL service container; deterministic keyless/network-free tests; U4 tests run in existing `python-runtime` job; no live-smoke/live-proof changes. |
| Existing Vercel Next.js frontend and React PDF renderer | Existing V1 deployment / U6 / U5 | U6; U5 exposes V2 PDF endpoint | Separate origin; U4 deploys/modifies nothing on Vercel; `SBDC_ALLOWED_ORIGIN` unchanged. |
| U1 ProviderGateway config via U3 workers | U1/U3 provider boundary | U3 rework uses ProviderGateway | Credentials only server-side env/secret store; U4 never reads/logs/exposes keys; 30 s/3-attempt policy remains ProviderGateway-owned. |
| U1 SafeLogger / error helpers / EventSink / checkpoints / deletion coordinator | U1 runtime | U4 modules | In-process shared libraries/ports only; U4 emits canonical auditor payloads via EventSink, returns honest DeletionResult, uses safe errors; no new telemetry endpoint. |

## Environment and Configuration Contract

| Variable | Required | Source / Handling | Consumer | Notes |
|---|---|---|---|---|
| `SBDC_DATABASE_URL` | yes, no default | U1 host env/protected store; never committed/logged | U1 pool + `AuditRepository` | Points to local/private `sbdc_v2`; password never printed; role `sbdc_runtime`. |
| `SBDC_CURSOR_SECRET` | yes, no default | U1 host env/protected store; >=32 random bytes | U1 runtime | Required for U1 startup/App; U4 adds no secret. |
| ProviderGateway config (`SBDC_PROVIDER_API_KEY`, base URL, model) | required only when an approved provider is configured (no default) | U1/U3 host env/protected store; injected inside ProviderGateway | U3 worker/rework boundary | U4 makes no provider call directly. |
| `SBDC_RUNTIME_BASE_URL` / `SBDC_ALLOWED_ORIGIN` | yes for frontend integration | U1/U6 host env/config, not secrets | U1 RunGateway / U6 config | U4 adds no CORS origin/base URL. |
| U4-specific env variable/secrets | none | — | — | U4 adds no required configuration; `.env` stays ignored; `.env.example` unchanged. |

## Operational Notes and Limitations

- Startup readiness gate is U1-owned (required secrets, DB connectivity, applied schema/migrations fail closed with safe key/database diagnostic). U4 adds no startup secret/health endpoint; existing migration runner already creates U4 tables.
- Process supervision is local terminal/host service manager/free-tier supervisor; restart recovery resumes non-terminal runs and pending deletions from PostgreSQL; U4 findings/cycles reload durably and deterministic IDs prevent duplicates on re-audit. No HA, multi-region, automated backups, or uptime guarantee.
- Deletion/retention cleanup is atomic in PostgreSQL via U1 coordinator + U4 `delete_by_run` port; partial failures return honest `DeletionResult` and remain retryable. No S3/object-store cleanup applies. Logs are local/stdout structured JSON consumed by host/CI only; no metrics/logging vendor.
- Staging/production deployment and rollback are defined in `cicd-pipeline.md`; Operation phases remain skipped and no paid hosting is provisioned by this design.

## Traceability

- Deployment, database, shared resources, configuration, and operational notes support NFR1.18–NFR1.19, NFR2.16–NFR2.18, NFR3.11, NFR4.24–NFR4.26, NFR5.11–NFR5.12, NFR7.14–NFR7.15, and NFR8.17–NFR8.20 as mapped in `traceability.json`.
