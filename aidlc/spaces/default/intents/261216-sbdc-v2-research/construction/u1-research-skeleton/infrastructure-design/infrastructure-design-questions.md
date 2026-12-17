# Infrastructure Design Questions — u1-research-skeleton

## Context and Scope

- **Unit:** `u1-research-skeleton` (U1 walking-skeleton Python runtime).
- **Inputs:** U1 `nfr-design/` (performance, security, scalability, reliability, observability, logical components), `functional-design/functional-spec.md`, `entities.md`, `rules.md`, `inception/domain-design/components.md`, `inception/contract-design/contract-summary.md`, `nfr-requirements/tech-stack-decisions.md`, and codekb `technology-stack.md`.
- **Purpose:** choose concrete U1 infrastructure for a local/free-tier, zero-paid-budget, no-AWS demo while preserving the existing Next.js/Vercel frontend and React PDF renderer. Already settled: one Python 3.12+ Uvicorn process + one PostgreSQL database; no Redis/S3/queue/vector search/OpenTelemetry/LangSmith; single owner and one active run; TLS at deployment proxy; no production SLO or guaranteed RTO; strict BDD/80% coverage/CI gates; U5 owns the Vercel PDF endpoint later; Operation phases are skipped in this workflow, so environment provisioning is not executed here.

## Q1. [architect] Which deployment topology and compute model should U1 use?

Context: NFR design fixes one Uvicorn process, one PostgreSQL, no microservices/queue/cache, no AWS dependency, no paid infrastructure, and local/free-tier viability. The repo currently has no Python runtime, Dockerfile, or cloud IaC.

A. Single-host process deployment: one Python 3.12+ virtualenv/Uvicorn process (one worker) on the project machine or a single free-tier/local host, plus PostgreSQL on localhost; bind app to loopback behind an optional TLS reverse proxy only when exposed; no Docker/Terraform/CDK required for U1; repository carries the runtime package under `services/research-runtime/`, SQL migration files, `.env.example`, start instructions, and CI workflow. (Recommended)
B. Require Docker Compose (app + PostgreSQL containers) as the only supported U1 deployment and add Dockerfiles now.
C. Deploy the Python runtime as serverless functions inside the existing Vercel Next.js project.
D. Provision AWS ECS/RDS/Lambda with CDK multi-AZ now.
X. Other (please specify)

[Answer]: A. Single-host process deployment: one Python 3.12+ venv/Uvicorn process (one worker) on the project machine or a single free-tier/local host, plus PostgreSQL on localhost; bind app to loopback behind an optional TLS reverse proxy only when exposed; no Docker/Terraform/CDK/AWS required for U1; repository carries the runtime package under `services/research-runtime/`, SQL migration files, `.env.example`, start instructions, and CI workflow. [2026-12-17T17:25:23Z, **Mode:** chat]

## Q2. [architect] How should networking, API addressing, TLS, and CORS be designed?

Context: The V2 runtime is a separate origin from the existing Vercel frontend and exposes `/api/v2` HTTP/SSE; contract open question C-01 asks for the runtime base URL and CORS origin configuration. PostgreSQL must not be publicly exposed.

A. Runtime binds loopback `127.0.0.1:8000` for local/demo; PostgreSQL binds localhost/private host only. Exposed deployments terminate TLS at the platform/reverse-proxy (HTTPS 443 to loopback app); outbound egress uses HTTPS 443 to the approved LLM provider and public web targets only. API base URL is configured through `SBDC_RUNTIME_BASE_URL` (for example `https://<runtime-host>/api/v2`; loopback `http://127.0.0.1:8000/api/v2` for local demo) and cross-origin access through one explicit `SBDC_ALLOWED_ORIGIN` for the existing Vercel frontend (no wildcard, no credentials/cookies). No load balancer, DNS zone, CDN, or WAF is provisioned for U1; a free-tier/local host may provide its own DNS/TLS. (Recommended)
B. Bind the runtime and PostgreSQL to `0.0.0.0` on public ports with no TLS or reverse proxy.
C. Use a wildcard CORS origin and embed the runtime base URL in frontend source code.
D. Add an API gateway, WAF, CDN, and public load balancer now.
X. Other (please specify)

[Answer]: A. Runtime binds loopback `127.0.0.1:8000` for local/demo; PostgreSQL binds localhost/private host only. Exposed deployments terminate TLS at the platform/reverse-proxy; outbound egress uses HTTPS 443 to the approved LLM provider and public web targets only. API base URL is configured through `SBDC_RUNTIME_BASE_URL` (for example `https://<runtime-host>/api/v2`; local `http://127.0.0.1:8000/api/v2`) and cross-origin access through one explicit `SBDC_ALLOWED_ORIGIN` for the existing Vercel frontend (no wildcard, no credentials/cookies). No load balancer, DNS zone, CDN, or WAF is provisioned for U1; a free-tier/local host may provide its own DNS/TLS. [2026-12-17T17:25:23Z, **Mode:** chat]

## Q3. [architect] Which database, storage, retention, and backup design should U1 use?

Context: PostgreSQL is the sole source of truth; U1 has one active run, 24-hour idempotency/tombstone retention, no S3/vector/cache, no production backup SLA, and local/free-tier persistence only.

A. One single-node PostgreSQL (16+ compatible) database `sbdc_v2` on the same host/loopback with a dedicated least-privilege runtime role; schema managed by checked-in forward-only SQL migration files applied before startup/served by a migration command; data retained until owner deletion plus atomic cleanup of 24-hour tombstones/idempotency records. No Redis, S3/object store, search index, read replica, PITR, or multi-AZ backup service in U1; optional manual `pg_dump` before risky local changes is documented as an operational precaution, not a backup guarantee, and data loss on host loss is a documented demo limitation. (Recommended)
B. Use SQLite as the only U1 database instead of PostgreSQL.
C. Provision managed multi-AZ PostgreSQL with automated backups and read replicas now.
D. Add Redis, S3-compatible storage, and pgvector search services for U1.
X. Other (please specify)

[Answer]: A. One single-node PostgreSQL (16+ compatible) database `sbdc_v2` on the same host/loopback with a dedicated least-privilege runtime role; schema managed by checked-in forward-only SQL migration files applied before startup/served by a migration command; data retained until owner deletion plus atomic cleanup of 24-hour tombstones/idempotency records. No Redis, S3/object store, search index, read replica, PITR, or multi-AZ backup service in U1; optional manual `pg_dump` before risky local changes is documented as an operational precaution, not a backup guarantee, and data loss on host loss is a documented demo limitation. [2026-12-17T17:25:23Z, **Mode:** chat]

## Q4. [operations] What monitoring and log-collection infrastructure should U1 provide?

Context: NFR Design specifies allowlisted JSON logs, safe errors, in-process counters/duration histograms, no third-party telemetry, no new public metrics/health endpoint, and local/demo targets that are not production SLOs. Operation phases are skipped.

A. Application emits allowlisted JSON logs to stdout/stderr only (no app log files, no remote log aggregation, no tracing backend); local terminal/host service manager captures console output, and deterministic tests capture/verify logs and in-process metrics. No dashboards, paging, alerting service, or paid observability vendor in U1; the only pass/fail "alert" is the local/CI verification harness failing on NFR target, log-redaction, or startup readiness failures. Existing Vercel frontend/PDF monitoring remains unchanged, and the operational gap is documented as a demo limitation. (Recommended)
B. Add a paid hosted logging/metrics/tracing SaaS plus PagerDuty dashboards and alerts now.
C. Write unbounded plaintext log files on the host with no rotation/redaction and no test capture.
D. Collect no process logs or metrics; rely only on the durable RunEvent table.
X. Other (please specify)

[Answer]: A. Application emits allowlisted JSON logs to stdout/stderr only (no app log files, no remote log aggregation, no tracing backend); local terminal/host service manager captures console output, and deterministic tests capture/verify logs and in-process metrics. No dashboards, paging, alerting service, or paid observability vendor in U1; the only pass/fail "alert" is the local/CI verification harness failing on NFR target, log-redaction, or startup readiness failures. Existing Vercel frontend/PDF monitoring remains unchanged, and the operational gap is documented as a demo limitation. [2026-12-17T17:25:23Z, **Mode:** chat]

## Q5. [pipeline-deploy] What should the U1 CI pipeline and quality gates be?

Context: Team practice requires typecheck, tests with 80% per-package line coverage, and lint for changed packages before merge; Python uses pytest/pytest-asyncio/pytest-cov, Ruff/Black, mypy and strict config; existing TypeScript uses tsc --noEmit, Vitest, Prettier, ESLint; u1-shell retains its 150 KB gzip budget; deterministic tests need no provider keys/network.

A. Add a new GitHub Actions `ci.yml` workflow (free `ubuntu-latest` runners) while leaving existing V1 `live-smoke.yml`/`live-proof.yml` untouched. Jobs: (1) Python runtime job on Python 3.12 with an ephemeral PostgreSQL service container, install pinned deps, Ruff check/format, strict mypy, pytest network-free deterministic suite with >=80% line coverage and migration/startup checks; (2) TypeScript changed-package job with npm ci, `tsc --noEmit`, Vitest with >=80% line coverage, Prettier/ESLint for touched packages; (3) always run the existing `u1-shell` build plus `assert-bundle-budget.mjs` 150 KB gzip gate (and include `u1-shell`/`u2`/`u3` checks when touched) so the budget is never weakened. No provider credentials in CI test jobs; deterministic tests run without network/API keys; thresholds cannot be lowered or skipped. (Recommended)
B. Run only a single Python syntax check in CI; skip tests/coverage/lint/typecheck and the bundle gate for speed.
C. Run all tests against live external LLM/web providers with committed API keys in CI.
D. Add a paid build farm and custom CI platform integration instead of GitHub Actions.
X. Other (please specify)

[Answer]: A. Add a new GitHub Actions `ci.yml` workflow (free `ubuntu-latest` runners) while leaving existing V1 `live-smoke.yml`/`live-proof.yml` untouched. Jobs: Python runtime job on Python 3.12 with ephemeral PostgreSQL service container, pinned deps, Ruff check/format, strict mypy, network-free pytest with >=80% line coverage and migration/startup checks; TypeScript changed-package job with npm ci, `tsc --noEmit`, Vitest >=80% line coverage, Prettier/ESLint for touched packages; always run existing `u1-shell` build plus `assert-bundle-budget.mjs` 150 KB gzip gate and touched `u1-shell`/`u2`/`u3` checks. No provider credentials in CI test jobs; deterministic tests run without network/API keys; thresholds cannot be lowered or skipped. [2026-12-17T17:25:23Z, **Mode:** chat]

## Q6. [pipeline-deploy] Which deployment, promotion, rollback, and environment strategy should U1 document?

Context: Team rules say stage first and promote to production only after manual approval and a healthy check. Operation phases (deployment pipeline/execution) are skipped in this workflow; U1 must not invent paid hosting while still defining a safe deployment/rollback procedure for a single free-tier/local host.

A. Environments: local/dev-demo (active for U1) and ephemeral CI; existing Vercel frontend/PDF stays separate and unchanged. Staging/production runtime deployment is a documented manual/free-tier single-host procedure, not provisioned or auto-run in U1. Promotion: deploy the exact green `main` commit + lockfiles + migrations to staging first, run startup readiness (required secrets/DB/schema) and the recorded U1 E2E verification command/health check; production promotion requires manual approval plus healthy staging check. Rollback: stop the process, restore the previous green commit/venv, and restart; SQL migrations are forward-only additive, and a failed destructive migration is recovered only from the documented manual `pg_dump` taken before the change (no automated DB rollback/multi-region failover promise). No feature flags, container registry, blue-green, or canary infrastructure is added for U1; artifacts are git commit SHA + lockfiles + migration set. (Recommended)
B. Auto-deploy every push directly to production with no staging, approval, health check, or rollback procedure.
C. Design multi-region blue-green/canary rollout with container registry and automated rollback now.
D. Treat rollback as deleting the PostgreSQL database and recreating it from scratch on failure.
X. Other (please specify)

[Answer]: A. Environments: local/dev-demo (active for U1) and ephemeral CI; existing Vercel frontend/PDF stays separate and unchanged. Staging/production runtime deployment is a documented manual/free-tier single-host procedure, not provisioned or auto-run in U1. Promotion: deploy exact green `main` commit + lockfiles + migrations to staging first, run startup readiness (required secrets/DB/schema) and the recorded U1 E2E verification command/health check; production requires manual approval plus healthy staging check. Rollback: stop process, restore previous green commit/venv, and restart; SQL migrations are forward-only additive, and failed destructive migration is recovered only from documented manual `pg_dump` taken before change (no automated DB rollback/multi-region promise). No feature flags, container registry, blue-green, or canary infrastructure added; artifacts are git commit SHA + lockfiles + migration set. [2026-12-17T17:25:23Z, **Mode:** chat]

## Q7. [devsecops] How should secrets, configuration, capacity, and cost controls be managed?

Context: NFR1 requires credentials only from server-side env/protected secret storage, required `SBDC_CURSOR_SECRET` with no default, never printed/logged/committed; U1 runs one Uvicorn worker, one bounded DB pool (max 5), one active run, no paid budget/AWS/autoscaling.

A. Runtime secrets come only from host environment or a protected secret store (never repo/`.env` committed/frontend/public vars): required `SBDC_CURSOR_SECRET` (no default, >=32 random bytes), database `SBDC_DATABASE_URL`, provider config `SBDC_PROVIDER_API_KEY`/`SBDC_PROVIDER_BASE_URL`/`SBDC_PROVIDER_MODEL`, runtime/CORS `SBDC_RUNTIME_BASE_URL`/`SBDC_ALLOWED_ORIGIN`; rotation is server restart/config reload. CI test jobs use no provider/application secrets; only deployment jobs later may use GitHub encrypted secrets/protected environments, never printed. `.env.example` documents names without real values. Capacity/cost: fixed single-process/free-tier envelope (one Uvicorn worker, PostgreSQL single node, pool max 5, one active run), no autoscaling, no paid services/AWS; stop serving rather than silently adding paid resources; scale-out deferred and documented. (Recommended)
B. Commit a populated `.env` with demo secrets to the repo, put provider keys in public frontend env vars, and allow auto-scaling to paid plans.
C. Use AWS Secrets Manager/SSM and ECS/Kubernetes autoscaling with paid budgets now.
D. Hardcode secrets in source defaults so local demo works without configuration, and disable startup fail-closed checks.
X. Other (please specify)

[Answer]: A. Runtime secrets come only from host environment or a protected secret store (never repo/`.env` committed/frontend/public vars): required `SBDC_CURSOR_SECRET` (no default, >=32 random bytes), database `SBDC_DATABASE_URL`, provider config `SBDC_PROVIDER_API_KEY`/`SBDC_PROVIDER_BASE_URL`/`SBDC_PROVIDER_MODEL`, runtime/CORS `SBDC_RUNTIME_BASE_URL`/`SBDC_ALLOWED_ORIGIN`; rotation is server restart/config reload. CI test jobs use no provider/application secrets; only later deployment jobs may use GitHub encrypted secrets/protected environments, never printed. `.env.example` documents names without real values. Capacity/cost: fixed single-process/free-tier envelope (one Uvicorn worker, PostgreSQL single node, pool max 5, one active run), no autoscaling, no paid services/AWS; stop serving rather than silently adding paid resources; scale-out deferred and documented. [2026-12-17T17:25:23Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifacts?

- Looks correct
- Request changes

[Answer]: Looks correct
