# Infrastructure Specification - u7-security-qualification

Grounded in U7 NFR Design (`performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`), `functional-spec.md`, `inception/contract-design/contract-summary.md` (C-22), `inception/domain-design/components.md`, `nfr-requirements/tech-stack-decisions.md`, U1/U2 infrastructure baselines, and answered `infrastructure-design-questions.md` (Q1 = A).

## Deployment

| Facet | Choice | Rationale |
|---|---|---|
| Compute model | Inherit U1/U2 single-host process: one Python 3.12+ virtualenv/Uvicorn process with one worker for runtime; U7 adds no service/container/process. Existing Next.js/Vercel frontend/PDF unchanged. | U7 is packaging/qualification; it adds no runtime deployable or product feature. |
| Networking topology | Unchanged: app loopback `127.0.0.1:8000` (or TLS proxy) with PostgreSQL localhost/private; existing Vercel frontend separate. U7 adds no listener, port, domain, CDN, LB, or egress path. | No new trust boundary; qualification runs in-process ASGI tests vs local PostgreSQL. |
| Storage strategy | Existing PostgreSQL 16+ database `sbdc_v2`/test database only; checked-in forward-only migrations applied by existing runner. U7 adds no migration/table/index/object store/cache. | Qualification uses the real database schema/checkpointer fixture in an isolated test schema; no new storage resource. |
| Address base | Unchanged: `SBDC_RUNTIME_BASE_URL`, `SBDC_ALLOWED_ORIGIN`; test harness uses `http://testserver` ASGI transport only. | Existing C-01 contract and U6 integration configuration remain unchanged. |
| Environments | `local/dev-demo` with local/free-tier PostgreSQL + ephemeral CI (`ubuntu-latest` + `postgres:17-alpine` service container); U7 CI added in `.github/workflows/ci.yml`. Staging/production runtime deployment remains documented manual single-host/free-tier procedure; no auto-deploy. | Matches U1/U2 baseline and team staging-then-manual-production rule without adding paid infrastructure. |
| IaC approach | Repo-carried `.github/workflows/ci.yml`, U7 qualification tests under `services/research-runtime/tests/qualification/`, `services/research-runtime/QUALIFICATION.md`, non-secret `.env.example`/`.gitignore` verification. No CDK/Terraform/CloudFormation/Dockerfile, no Vercel config change, no live workflow change. | Quality gates and qualification evidence are versioned as code; no cloud resources exist. |
| Resource sizing | No additional sizing beyond U1/U2: one Uvicorn worker/shared PostgreSQL pool; CI job one ubuntu-latest runner + one ephemeral PostgreSQL service container; deterministic suite uses bounded data (12 evidence records/run, at most two runs per isolation test). | U7 adds only test/CI execution; no autoscaling/replica/throughput claim. |
| Cost control | Zero paid infrastructure budget; free GitHub-hosted `ubuntu-latest` runners only; no paid observability/security/CI services, no AWS dependency, no provider API keys in CI. | Constraints: no paid budget, no AWS dependency, 12-hour demo window. |

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---|---|---|---|
| Ephemeral CI PostgreSQL 17 (`postgres:17-alpine`) | CI test database | Service container on `5432:5432`; env `POSTGRES_USER=sbdc_runtime`, `POSTGRES_PASSWORD=sbdc_test`, `POSTGRES_DB=sbdc_v2_test` (ephemeral test-only credential); healthcheck `pg_isready` 5s interval/timeout, 12 retries; `SBDC_TEST_DATABASE_URL`/`SBDC_DATABASE_URL` point to it; migrations run before pytest. | Mirrors local shared PostgreSQL 17 test instance; no production DB/storage; no provider secrets. |
| Local/free-tier PostgreSQL 16+ | Local dev/demo + qualification persistence | `SBDC_DATABASE_URL` from env/secret store; runtime role `sbdc_runtime`; forward-only SQL migrations + PostgresSaver setup; tests create/drop an isolated unique schema per session and truncate per test. | Only external dependency of qualification; real durability/checkpoint/restart/deletion exercised; no PITR/multi-AZ claim. |
| GitHub Actions runners | CI quality gates | Free `ubuntu-latest`, `timeout-minutes` 20 (python/ts) and 15 (bundle), `permissions: contents: read`; Python 3.12 + Node 22 setup actions. | Three always-run jobs with no path filters; existing live workflows remain separate/manual. |
| Cache | none | No Redis/Memcached/app cache | U7 adds no cache tier. |
| Queue / worker | none | No Celery/Redis/Kafka/SQS/worker fleet | CI runs jobs directly; no queue infrastructure. |
| Search | none | No Elasticsearch/OpenSearch/pgvector/full-text cluster | Existing PostgreSQL only. |
| CDN / DNS / LB / WAF | none provisioned for U7 | Existing Vercel frontend/static CDN untouched; no runtime CDN/DNS/LB/WAF | U7 adds no UI or network infrastructure. |

## Shared Infrastructure

| Shared Resource | Owner Unit | Consumer Units | Access Boundary |
|---|---|---|---|
| Python runtime/test harness (`services/research-runtime`, `tests/support/*`, `tests/conftest.py`) | U1 test/runtime platform | U1-U5 modules; U7 qualification tests import/use unchanged | Tests run real app/PostgreSQL in-process; U7 adds no runtime source changes, routes, tables, or env vars. |
| PostgreSQL test database + migrations/PostgresSaver schema | U1 platform baseline | U1-U5 repositories, U7 qualification | Isolated test schema per pytest session; forward-only migrations; `sbdc_runtime` test role; no production data/secrets. |
| `.github/workflows/ci.yml` | U7 packaging/qualification | U1-U6 code/tests; release review | Versioned required checks `python-runtime`, `typescript-checks`, `shell-bundle-budget`; free runners; no provider/app secrets; no path filters. |
| `.env.example` and `.gitignore` hygiene | U1 runtime baseline verified by U7 | Developers/CI/operators | Names/placeholders only; `.env`/`.env.*` ignored except `.env.example`; real secrets server-side env/secret store only. |
| `u1-shell` build + `assert-bundle-budget.mjs` | U6/frontend baseline | U7 bundle-budget CI job | Build and independent script enforce total JS/CSS gzip <=150 KB; gate never removed/weakened. |
| Existing Vercel frontend/PDF renderer + existing `live-smoke.yml`/`live-proof.yml` | Existing V1 deployment/U5/U6 | Manual/optional checks only | Untouched by U7; `ci.yml` never invokes live endpoints or reads live secrets; U5 live V2 PDF endpoint/U6 UI remain owned/verified by those Units. |

## Environment and Configuration Contract

| Variable | Required | Source / Handling | Consumer | Notes |
|---|---|---|---|---|
| `SBDC_CURSOR_SECRET` | yes for runtime, no default | Host env/protected secret store; never committed/logged; >=32 random bytes. CI pytest generates an ephemeral test-only value in-process. | U1 runtime | Startup fails closed if missing/weak; static env template keeps empty placeholder. |
| `SBDC_DATABASE_URL` | yes, no default | Host env/secret store (runtime) or ephemeral CI service/test URL | U1 persistence + migrations | CI uses only ephemeral `sbdc_runtime`/`sbdc_test` test credential; never production. |
| `SBDC_DATABASE_SCHEMA` | optional (default `public`) | Env config; CI sets `public`; pytest fixture creates an isolated unique schema | Migration/readiness/tests | No new schema variable added by U7. |
| `SBDC_PROVIDER_API_KEY`, `SBDC_PROVIDER_BASE_URL`, `SBDC_PROVIDER_MODEL` | required only when approved provider configured | Host env/secret store; never in CI, repo, logs, browser storage | ProviderGateway | Qualification uses deterministic provider double; no provider key in CI/tests. |
| `SBDC_RUNTIME_BASE_URL`, `SBDC_ALLOWED_ORIGIN` | yes for frontend integration | Host env/config non-secret | U1 RunGateway/U6 | U7 does not change them; templates remain names/placeholders. |
| `SBDC_WEB_TRANSPORT` | reserved | Only literal `unavailable` accepted in U1 baseline; template documents it | U1/U3 tooling baseline | Deterministic web double used in qualification; live public web transport remains owning Unit scope. |
| `SBDC_PDF_ADAPTER_SECRET`, `SBDC_PDF_RENDERER_URL` | U5 scope | Server-side secret on Python runtime and Vercel project; never committed/logged/returned; template placeholder empty | U5 PdfExportAdapter / C-10 endpoint | Deterministic PDF double used in qualification; live Vercel route remains U5-owned. |
| `.env.example` / `.gitignore` verification | repo-carried | Names only; `.gitignore` ignores `.env`, `.env.*` except `.env.example`, `.venv/`, `__pycache__/`, `coverage/`, `.coverage`; CI + static tests verify `git check-ignore` and no tracked `.env`. | Developers/CI | No real values committed; U7 adds no secret. |
| U7-specific env variables/secrets | none | - | - | U7 adds no new required configuration; only existing CI service/test credentials and generated test secret. |

## Operational Notes and Limitations

- CI applies forward-only SQL migrations to a fresh ephemeral PostgreSQL database before tests; readiness/startup behavior is exercised by existing integration fixtures/tests. No new migration is added by U7.
- Existing startup fail-closed behavior/diagnostics remain U1-owned and verified by existing tests; U7 adds no public health/metrics route or startup env.
- Existing live provider/web/PDF checks stay manual/optional in `live-smoke.yml`/`live-proof.yml` and are untouched; deterministic CI uses no live keys or network.
- U6 UI accessibility/responsive tests and live U5 Vercel PDF endpoint provisioning remain owned by U6/U5; U7 documents these caveats in `QUALIFICATION.md` and `code-summary.md`. Changing a TS package without required scripts/configs currently fails the fail-closed gate until the owning Unit adds the real tooling.
- Local verification host runs Python 3.11.9 against shared PostgreSQL 17 on port 55432; CI targets Python 3.12+ and `pyproject.toml` requires >=3.12.

## Traceability

- Deployment, database, shared resources, configuration, and operational notes support all U7 NFR rows NFR1.30-NFR1.32, NFR2.30, NFR3.30, NFR4.30, NFR5.30, NFR7.30, NFR8.30-NFR8.32 as mapped in `traceability.json`.
