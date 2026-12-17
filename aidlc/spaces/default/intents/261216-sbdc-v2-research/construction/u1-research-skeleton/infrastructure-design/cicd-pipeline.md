# CI/CD Pipeline — u1-research-skeleton

Grounded in `infrastructure-design-questions.md` (Q5–Q7), `nfr-design/reliability-design.md`, `nfr-design/security-design.md`, `nfr-design/scalability-design.md`, `nfr-requirements/tech-stack-decisions.md`, `functional-design/functional-spec.md`, and `contract-summary.md`. Operation phases are skipped in this workflow; the pipeline and manual deployment procedure below are design deliverables, with the new `ci.yml` workflow to be implemented/verified under the U1 CI Pipeline and Code Generation stages.

## CI Pipeline (`ci.yml`)

A new GitHub Actions workflow `.github/workflows/ci.yml` runs on pull requests and pushes to `main` using free `ubuntu-latest` runners. Existing V1 workflows `.github/workflows/live-smoke.yml` and `.github/workflows/live-proof.yml` are left untouched; no existing Vercel deployment configuration is changed.

| Stage / Job | Trigger | Steps | Pass Gate |
|---|---|---|---|
| `python-runtime` | Every PR / push to `main` (and change detection for path-scoped packages) | Checkout; set up Python 3.12 with dependency cache; create a `services/research-runtime` virtualenv and install pinned runtime/dev dependencies; start an ephemeral PostgreSQL 16+ service container with a test database; run migrations into the ephemeral DB with a test-only non-secret credential; run `ruff check` and `black --check`; run `mypy` with the pinned strict configuration; run `pytest` deterministic BDD suite with `pytest-asyncio` and `pytest-cov` and coverage threshold >=80% (lines) for the Python package; run migration/startup readiness smoke checks (required-secret fail-closed with a test-only `SBDC_CURSOR_SECRET`, DB connectivity, safe diagnostics) | All commands exit 0; coverage report >=80% line coverage for `services/research-runtime`; no network/provider key required; thresholds may not be lowered or skipped |
| `typescript-changed` | PR / push to `main` when `u1-shell`, `u2-research-api`, or `u3-contracts` changes (or path-filtered job; runs when touched) | Checkout; set up Node; `npm ci` in each touched package; run `npm run typecheck` (`tsc --noEmit`) and `vitest run` with configured >=80% per-package line coverage; run Prettier check and ESLint for touched packages | All touched TypeScript package gates exit 0; no coverage floor reductions; unchanged packages do not block U1 unnecessarily |
| `shell-bundle-budget` | Every PR / push to `main` | Checkout; set up Node; `npm ci` in `u1-shell`; run `u1-shell` build and existing `assert-bundle-budget.mjs` 150 KB gzip budget script; run `u1-shell` tests/typecheck/lint as configured | Build succeeds and total gzip JS/CSS output <= 150 KB; gate is never removed or weakened (U1 adds no frontend bundle code) |
| `contract-security-deterministic` (within `python-runtime`) | Every PR / push to `main` | Run deterministic suite with network disabled/blocked-by-double and no provider/API keys: bearer negative tests on every run-scoped endpoint, cursor HMAC tampering/ahead/foreign tests, log/error sentinel redaction tests, unsafe URL/private-target/redirect tests, deletion/idempotency/restart tests, evidence-integrity/outcome tests; optional live checks are excluded/not run | All deterministic security/evidence/restart/deletion tests pass with no external calls; optional live checks skipped cleanly and require no committed credentials |

### CI Secrets and Configuration

- Test jobs use **no provider/application secrets**: no `SBDC_PROVIDER_API_KEY`, no production `SBDC_CURSOR_SECRET`, no Vercel tokens. The Python job uses only an ephemeral test PostgreSQL service credential and a generated test-only `SBDC_CURSOR_SECRET` (>=32 random bytes) scoped to that job for startup/redaction tests.
- Secrets are never echoed, printed in logs, committed, or sent to pull requests from forks; workflows follow GitHub secret masking. `.env.example` lists names only; `.env` files with values are gitignored.
- Noise/duplicate live workflows: `live-smoke.yml` and `live-proof.yml` remain optional/manual as today; U1 does not add scheduled live provider runs.

### Branch Protection / Merge Gate

- Required checks for merge to `main`: `python-runtime`, `typescript-changed` when applicable, and `shell-bundle-budget`; the exact GitHub branch-protection setting is configured manually in repo settings (documented, no IaC for repo settings).
- A PR cannot merge if Python typecheck/lint/format/tests/coverage (<80%), touched TS checks, bundle budget (>150 KB), deterministic security/redaction/restart/deletion tests, or U1 E2E verification fail. U1 must not lower thresholds or bypass gates to make a stage pass.

## Build and Test Integration

- **Python runtime artifacts:** source under `services/research-runtime/`, pinned dependency manifest/lockfile, checked-in forward-only SQL migration files applied by a migration command before app startup; no container image registry or published package in U1.
- **Existing TypeScript packages:** `u1-shell`, `u2-research-api`, `u3-contracts` retain their existing scripts/tooling; U1 adds no frontend bundle code and does not modify Vercel deployment config. Existing tests/coverage/typecheck/lint/bundle-budget commands are invoked unchanged where applicable.
- **Deterministic verification:** tests are network-free with provider/web doubles and no API keys; ephemeral PostgreSQL is local to the CI job; the recorded U1 E2E verification command (selected/recorded at the U1 Code Generation checkpoint per walking-skeleton deferral) must pass before U2 starts and is retained in U1 checkpoint evidence.
- **Migration checks:** CI runs the full SQL migration set against a fresh ephemeral PostgreSQL and asserts startup readiness; migration command is idempotent/forward-only and fails closed on error.

## Deployment / Environment Promotion

Operation phases are skipped in this workflow; there is no automatic deployment job to staging or production in `ci.yml`. The documented manual procedure for a future local/free-tier deployment is:

| Step | Environment | Action | Gate |
|---|---|---|---|
| 1. Build/verify | CI | Run `ci.yml` on the exact `main` commit SHA; lockfiles and SQL migrations are versioned with the commit; no artifact registry needed | All required CI checks green; U1 E2E verification command recorded/passing |
| 2. Stage deploy (manual, not executed by U1 autopipeline) | Staging/local free-tier single host | On the single host: stop current process if any, update checkout to the exact green commit SHA, create/refresh Python 3.12+ venv and install pinned deps, set runtime env/secrets from host env or protected secret store, take optional manual `pg_dump` before risky migration, apply forward-only SQL migrations, start Uvicorn with one worker bound to loopback behind TLS proxy if exposed | Process startup readiness passes: required secrets present, PostgreSQL reachable, schema/migrations applied, safe `startup_ready` diagnostic; no secret values in logs |
| 3. Stage health check | Staging | Run the recorded U1 E2E verification command and lightweight startup/API health checks against staging (deterministic checks; optional live-provider smoke only if approved, not in CI); verify basic authenticated state read/create flow and safe error envelope | E2E verification passes and no startup/health failures; healthy staging check required before production |
| 4. Production approval/promotion | Production single host | Must follow team rule: stage first, promote only after **manual approval** + healthy staging check; deploy the same exact green commit + lockfiles + migrations and repeat startup readiness/health check | Manual human approval recorded outside CI; staging healthy; production startup readiness/health check passes; no auto-deploy on push |
| 5. Existing Vercel frontend/PDF | Existing Vercel project | Leave unchanged in U1; later U5 adds V2 PDF endpoint and U6 integrates runtime base URL/CORS under their own contracts and manual deploy process | U1 does not modify Vercel routing/secrets except documenting `SBDC_RUNTIME_BASE_URL` and `SBDC_ALLOWED_ORIGIN` |

## Rollback Procedure

1. **Application rollback:** stop the Uvicorn process/free-tier service; restore the previous green git commit SHA and matching Python venv/lockfile environment; restore previous environment variable values from the secret store if they changed; start the single Uvicorn worker and verify startup readiness + recorded E2E verification command. No container registry/blue-green/canary/feature flags are required.
2. **Database/migration rollback:** SQL migrations are forward-only additive to preserve existing run/evidence/tombstone data; do not run destructive down-migrations automatically. If a migration fails, stop and restore only from the optional manual `pg_dump` taken immediately before the change (or repair forward with a new additive migration when safe); no automated point-in-time recovery or multi-region failover exists in U1. Data loss/host loss is a documented demo limitation.
3. **Partial deletion/degraded state:** rollback does not delete durable PostgreSQL rows; pending `RunDeletionRecord` rows remain recoverable on restart and must not be manually edited. Re-running the prior green commit is safe because schema changes are additive and core run data remains in PostgreSQL.
4. **Staging/production failed health check:** abort promotion, keep previous process/version running or restore previous green commit, investigate safe allowlisted logs (no secrets), and do not claim success until startup readiness/E2E health check passes.

## Rollback and Failure Guarantees (Scope Notes)

- U1 does not auto-deploy on push and does not provision staging/production hosts; promotion/rollback are operator procedures documented for later use. Existing Vercel `live-smoke.yml`/`live-proof.yml` remain manual/optional and unchanged.
- CI failures block merge; there is no silent bypass or threshold reduction. A failed staging health check blocks production promotion; production requires manual approval and a healthy staging check.
- Because U1 has no paid/multi-AZ infrastructure, rollback is single-host commit/venv restoration plus optional manual database dump restore, not a zero-downtime or zero-data-loss guarantee.
