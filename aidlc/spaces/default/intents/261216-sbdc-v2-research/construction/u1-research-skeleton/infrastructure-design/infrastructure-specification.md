# Infrastructure Specification — u1-research-skeleton

Grounded in U1 NFR Design (`performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`), `functional-design/functional-spec.md`, `inception/domain-design/components.md`, `inception/contract-design/contract-summary.md` (C-01, C-13–C-17), `nfr-requirements/tech-stack-decisions.md`, and the answered `infrastructure-design-questions.md` (all A).

## Deployment

| Facet | Choice | Rationale |
|---|---|---|
| Compute model | Single-host process deployment: one Python 3.12+ virtualenv/Uvicorn process with one worker on the project machine or a single local/free-tier host; no Docker Compose, serverless rewrite, container registry, CDK, Terraform, or AWS dependency for U1 | Matches NFR Design's single-process modular monolith, single-owner demo, zero paid budget, and no-AWS constraint; keeps the walking skeleton simple to run and verify |
| Networking topology | App binds `127.0.0.1:8000`; PostgreSQL binds localhost/private host only; local E2E uses loopback `http://127.0.0.1:8000/api/v2`; exposed deployments terminate TLS at a platform/reverse proxy (HTTPS 443 to loopback app). Outbound egress is HTTPS 443 only to the approved LLM provider and public web targets. If placed behind a reverse proxy, response buffering is disabled for SSE and the proxy timeout allows long-lived streams. No load balancer, DNS zone, CDN, or WAF is provisioned for U1 | Keeps database and app off public interfaces, preserves contract HTTPS/SSE while requiring zero network infrastructure; a free-tier/local host may supply its own DNS/TLS |
| Addressing and CORS | Public API base URL is supplied by `SBDC_RUNTIME_BASE_URL` (for example `https://<runtime-host>/api/v2`; local `http://127.0.0.1:8000/api/v2`); cross-origin browser access is allowed only from the single explicit existing Vercel frontend origin in `SBDC_ALLOWED_ORIGIN` (no wildcard, no credentials/cookies). No runtime URL or capability is placed in frontend source or URLs beyond the API base path | Resolves C-01 open question through configuration without hardcoding a host; preserves menu of local and later free-tier deployment while preventing wildcard CORS |
| Storage strategy | One PostgreSQL 16+ database `sbdc_v2` on the same host/loopback or a local/free-tier PostgreSQL instance reachable only privately; no Redis, S3-compatible storage, pgvector/search index, queue, or read replica | PostgreSQL is the sole durable source of truth for U1 entities, technical idempotency/deletion records, and skeleton projections; no unapproved storage services |
| Environments | `local/dev-demo` (active for U1) and ephemeral CI (`ubuntu-latest` with ephemeral PostgreSQL service container). Existing Vercel Next.js frontend and React PDF renderer remain separate and unchanged. Staging/production runtime deployment is a documented manual single-host/free-tier procedure that is not provisioned or auto-run in U1 because Operation phases are skipped | Matches team staging-then-manual-production rule without provisioning paid infrastructure or altering the Vercel frontend/PDF |
| IaC approach | Repo-carried runtime package under `services/research-runtime/`, checked-in forward-only SQL migration files, `.env.example` (names only), start/run documentation, and GitHub Actions `ci.yml` workflow; no cloud IaC (CDK/Terraform/CloudFormation) and no console-created application infrastructure for U1 | No cloud resources exist for U1; schema, configuration names, and CI are versioned as code; host provisioning remains an operator/local/free-tier manual step |
| Resource sizing | One Uvicorn worker; one PostgreSQL node/database; psycopg 3 connection pool max 5 (min 1 per NFR Design); process memory budget enough for one active run and bounded SSE page buffers (demo guidance: 512 MB–1 GB RAM, 1 vCPU-class local/free-tier host); no autoscaling, replicas, or fixed history-size caps | Matches one active run globally, bounded memory, free-tier/local capacity, and no production throughput/availability SLO |
| Cost control | Zero paid infrastructure budget; use local host and free-tier services only; do not enable paid autoscaling/backups/vendors silently; document limitations when free/local resources end | Constraints: no paid budget, no AWS dependency, 12-hour demo window |

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---|---|---|---|
| PostgreSQL 16+ (`sbdc_v2`) | database | Single node, local/private network only; database `sbdc_v2`; least-privilege runtime role `sbdc_runtime` with DML on runtime tables/sequences (no DDL/role management); migration role/owner used only by the migration command/operator; UTC server timestamps; password/connection string supplied via `SBDC_DATABASE_URL` from env/protected secret store; checked-in forward-only SQL migrations applied before serving | Sole durable store for U1's `ResearchRun`, `ApprovalDecision`, `WorkflowCheckpoint`, `RunEvent`, `IdempotencyRecord`, `RunDeletionRecord`, and U1 skeleton projection tables; retention until owner deletion plus atomic 24h tombstone/idempotency cleanup; one active run guard via partial unique index/row locks; no PITR/multi-AZ/automated backups — optional manual `pg_dump` before risky local changes is a precaution only; host loss is a documented demo limitation |
| Cache | none | No Redis/Memcached or application cache service | NFR Design serves direct indexed PostgreSQL reads; no cache tier is provisioned |
| Queue / worker | none | No Celery/Redis/Kafka/SQS/worker fleet; orchestration is one in-process background task with durable PostgreSQL checkpoints and startup recovery | One active run globally; no queue infrastructure is added |
| Search | none | No Elasticsearch/OpenSearch/pgvector/full-text search cluster | Structured PostgreSQL queries cover MVP evidence/report reads |
| CDN | none for runtime | Existing Vercel frontend/static CDN remains untouched; no CDN in front of the Python runtime API | Runtime is loopback/local or proxied at a single host; SSE must not be buffered by a CDN |
| DNS | none provisioned for U1 | Local loopback uses `127.0.0.1`; an optional free-tier/local host may provide its own hostname | Runtime base URL is injected via `SBDC_RUNTIME_BASE_URL`; no DNS zone is created by U1 |
| Load balancer / WAF / API gateway | none | No LB, reverse-proxy fleet, WAF, or API gateway provisioned by U1; optional single-host TLS reverse proxy only when exposed | Single Uvicorn process and one active run; gateway-level protections are deferred |

## Shared Infrastructure

| Shared Resource | Owner Unit | Consumer Units | Access Boundary |
|---|---|---|---|
| Python runtime host/process (`services/research-runtime`) | U1 (`u1-research-skeleton`) platform baseline | U1 now; future U2–U5 modules are internal modules in the same modular-monolith runtime, not separate deployments | Single-host loopback/private process; external traffic only `/api/v2` through auth dependency; no cross-unit network call; U2–U5 repository ports remain in-process |
| PostgreSQL database `sbdc_v2` | U1 platform baseline for database/migrations; each entity's writes remain owned by its repository-port owner (U1 for U1 entities; U2–U5 for their projections later) | U1–U5 (same database, owner-only repository ports) | `sbdc_runtime` least-privilege DML role; private/local DB listener; no cross-unit table access; schema changes via forward-only SQL migration files |
| Runtime configuration/secrets contract | U1 infrastructure/deployment | U1–U5 modules in runtime; later U5 PDF/vercel boundary consumes its own `SBDC_PDF_ADAPTER_SECRET` separately | Host env/protected secret store only; `.env.example` names only; no secrets in repo, frontend/public vars, logs, or CI test jobs |
| GitHub Actions CI workflow (`ci.yml`) | U1 pipeline baseline (repo) | U1 now; U2–U7 contribute tests/checks in their own Units | Free `ubuntu-latest` runners, ephemeral PostgreSQL service container; no provider/application secrets in test jobs; existing `live-smoke.yml`/`live-proof.yml` untouched |
| Existing Vercel Next.js frontend and React PDF renderer | Existing V1 deployment/U6/U5 later | U6 frontend calls runtime C-01; U5 later exposes V2 PDF endpoint C-10 | Separate deployment origin; U1 does not deploy or modify Vercel; explicit `SBDC_ALLOWED_ORIGIN`; U5 owns `SBDC_PDF_ADAPTER_SECRET`/`X-SBDC-Internal-Token` later |

## Environment and Configuration Contract

| Variable | Required | Source / Handling | Consumer | Notes |
|---|---|---|---|---|
| `SBDC_CURSOR_SECRET` | yes, no default | Host env or protected secret store; never committed/logged; at least 32 random bytes | U1 runtime (cursor HMAC and derived subkeys) | Startup fails closed if missing/weak; rotation via restart/config reload |
| `SBDC_DATABASE_URL` | yes, no default | Host env or protected secret store | U1 persistence pool / migration command | Points to local/private `sbdc_v2`; password never printed; runtime role `sbdc_runtime` |
| `SBDC_PROVIDER_API_KEY` | required when an approved provider is configured (no default) | Host env or protected secret store | `ProviderGateway` only | No silent fallback; never sent to frontend/logs; rotation via restart |
| `SBDC_PROVIDER_BASE_URL` | configured provider config | Host env/config | `ProviderGateway` | Base URL for approved OpenAI-compatible provider; no default unapproved endpoint fallback |
| `SBDC_PROVIDER_MODEL` | configured provider config | Host env/config | `ProviderGateway` | Approved model identifier |
| `SBDC_RUNTIME_BASE_URL` | yes for frontend integration | Host env/config; not a secret | U6 configuration/documentation | Local `http://127.0.0.1:8000/api/v2` or `https://<runtime-host>/api/v2` |
| `SBDC_ALLOWED_ORIGIN` | yes when cross-origin frontend calls runtime | Host env/config | U1 CORS configuration | Single explicit existing Vercel frontend origin; no wildcard/credentials |
| `SBDC_PDF_ADAPTER_SECRET` (later U5) | U5 scope | Server-side secret on Python runtime and Vercel project; never client/logged | U5 `PdfExportAdapter` + Vercel V2 PDF endpoint (`X-SBDC-Internal-Token`) | U1 only records handoff; no Vercel deployment/wiring in U1 |
| `.env.example` | repo file | Names/placeholders only, no real secrets | Developers/CI docs | `.env` with values remains gitignored and uncommitted |

## Operational Notes and Limitations

- Startup readiness gate checks required secrets, database connectivity, and applied schema; failure exits non-zero with a safe diagnostic naming the missing/invalid key or DB setting but never printing values. No public health endpoint is added under C-01.
- Process supervision is the local terminal, host service manager, or free-tier supervisor; restart recovery resumes non-terminal runs and in-progress/incomplete deletions from PostgreSQL. There is no high-availability, multi-region, automated backup, or uptime guarantee for U1.
- Deletion/retention cleanup is atomic in the runtime database; no external storage bucket cleanup applies because S3 is not provisioned.
- Staging/production deployment procedure and rollback are defined in `cicd-pipeline.md`; Operation phases remain skipped and no paid hosting is provisioned by this design.
