# CI/CD Pipeline — u2-director-approval

Grounded in `nfr-design/reliability-design.md`, `nfr-design/security-design.md`, `nfr-design/scalability-design.md`, `nfr-design/logical-components.md`, `nfr-requirements/tech-stack-decisions.md`, `functional-design/functional-spec.md`, `infrastructure-design-questions.md` (Q1 = A), and the U1 pipeline baseline (`construction/u1-research-skeleton/infrastructure-design/cicd-pipeline.md`).

## Scope and Inheritance

U2 introduces no new deployment pipeline, environment, workflow file, container, registry, or infrastructure. It reuses U1's existing `.github/workflows/ci.yml` (`python-runtime`, `typescript-checks`, `shell-bundle-budget` jobs) and manual single-host staging-then-production promotion/rollback procedure. Existing `.github/workflows/live-smoke.yml` and `.github/workflows/live-proof.yml` remain untouched/optional; existing Vercel frontend/PDF deployment remains unchanged. Operation phases are skipped; no automatic deployment job is added.

## CI Pipeline (`ci.yml`) — U2 Integration

| Stage / Job | Trigger | U2 Steps (inside existing job) | Pass Gate |
|---|---|---|---|
| `python-runtime` | Every PR targeting `main` and every push to `main` (always runs; no path filter; existing U1 job extended with U2 tests) | Checkout; Python 3.12 setup with dependency cache; create/use `services/research-runtime` virtualenv and pinned dependencies; start ephemeral PostgreSQL 16+ service container with test DB; run forward-only SQL migrations (including U2 additive indexes/constraints); run `ruff check` and `black --check` on changed Python modules (U2 `app/adapters/u2_*.py`, U2 use cases, migrations/tests); run `mypy` with existing pinned strict config; run `pytest` U2 BDD/unit/integration tests with `pytest-asyncio`/`pytest-cov`; enforce ≥80% line coverage for U2 Python modules/package; run deterministic provider-double planning/approval/retry/restart/partial-deletion tests; run schema/migration idempotence and startup readiness smoke checks | All commands exit 0; U2 coverage report ≥80% lines (no lowered thresholds/skips); migrations apply cleanly on fresh PostgreSQL and are idempotent/forward-only; deterministic U2 tests pass with no external API keys/network; startup readiness fails closed safely with existing U1 settings and no new U2 env vars required |
| `typescript-checks` | Existing trigger/path behavior unchanged | U2 touches no TypeScript/frontend files; existing changed-package checks (`typecheck`, `test:coverage`, `format:check`, `lint`) remain required for any changed TS packages and unchanged packages still report status | Existing TS gate unchanged/passing; U2 does not weaken/modify it |
| `shell-bundle-budget` | Every PR/push to `main` (always runs) | U2 adds no frontend bundle code; existing `u1-shell` build + `assert-bundle-budget.mjs` 150 KB gzip check remains enforced | Build succeeds; total gzip JS/CSS output ≤150 KB; gate never weakened/removed |

### U2 Test Automation Details

- **BDD scenario-first:** U2 Given/When/Then scenarios for planning, approval, rejection, planning failure/retry, restart/resume, and plan deletion are written before implementation and mapped to rules BR1.1–BR3.3/NFR IDs. The pre-existing U1 ordering deviation is not repeated for U2.
- **Deterministic doubles:** only `ProviderGateway` (external LLM boundary) is doubled; planning/approval logic, PostgreSQL repository adapters, and U1 orchestration are real. Doubles cover valid plan, malformed/non-JSON output, wrong bounds/missing capability/P1 capability, timeout/429/5xx/auth errors, restart/concurrency/duplicate keys/partial deletion. No provider keys/network calls in CI; optional live smoke remains separate/skipped.
- **Coverage:** `pytest-cov` ≥80% line coverage for U2 modules/package; branch/error/partial-deletion paths included; no threshold reduction/gaming. Build and Test stage independently reruns on Python 3.12+ and reproduces coverage.
- **Migration/restart checks:** CI applies all SQL migrations to a fresh ephemeral PostgreSQL, asserts idempotent re-run/no destructive change, and runs restart-recovery tests proving committed plans/awaiting approvals/decisions resume without duplicate plans/decisions/executions; U1 E2E recorded verification command (from U1 checkpoint) remains runnable and green.
- **No secrets:** CI uses an ephemeral test PostgreSQL credential and a generated test-only `SBDC_CURSOR_SECRET` (≥32 random bytes) scoped to the job; no production/provider/Vercel secrets; `.env` remains gitignored (`git check-ignore services/research-runtime/.env` verified) and `.env.example` holds names only.

## Build and Test Integration

- **Artifacts:** source under `services/research-runtime/` (U2 planner/approval use cases, `PlanRepository` adapter/migration support, deterministic tests), checked-in forward-only SQL migration file(s) for additive `research_plan`/`plan_task` indexes/constraints, `.env.example` (no new U2 variables), `.gitignore` env/venv/cache/coverage; no container image registry, published package, or cloud artifact store.
- **Independent Build and Test verification:** the Build and Test stage independently runs the full suite on Python 3.12+ against PostgreSQL, verifies migrations and restart recovery, and reproduces ≥80% line coverage as required by U2 NFR8.10; no reliance on U1's earlier reported results alone.
- **Migration command:** U1's migration runner applies checked-in forward-only SQL files before app startup; U2's additive indexes/constraints must not alter/drop existing columns/data or table ownership. Failed migration blocks startup/CI.

## Deployment / Environment Promotion

Operation phases are skipped; no automatic staging/production deploy job exists in `ci.yml`. U2 inherits U1's documented manual single-host procedure and adds no new steps or infrastructure:

| Step | Environment | Action | Gate |
|---|---|---|---|
| 1. Build/verify | CI | Run `ci.yml` on exact green `main` commit SHA; U2 tests/coverage/lint/format/mypy strict + migration/restart checks must be part of green checks; lockfiles/migrations versioned with commit | All required CI checks green; U1 E2E recorded command passes; no secret leakage |
| 2. Stage deploy (manual) | Staging/local free-tier single host | Stop current Uvicorn process; checkout exact green commit; refresh Python 3.12+ venv/pinned deps; set/reuse U1 host env/secrets from protected store (no new U2 vars); optional manual `pg_dump` before risky migration; apply forward-only SQL migrations; start single Uvicorn worker bound loopback/TLS proxy | Startup readiness passes (existing required secrets present, PostgreSQL reachable, schema/migrations applied); no secret values in logs |
| 3. Stage health check | Staging | Run recorded U1 E2E verification command + U2 deterministic checks (create run -> dynamic plan awaiting approval -> approve/reject/retry paths) using staged runtime; optional live-provider smoke only if explicitly approved, not in CI | E2E passes; healthy staging check required before production; plan/approval/retry behavior verified |
| 4. Production approval/promotion | Production single host | Deploy same exact green commit/lockfiles/migrations; repeat startup readiness + health check; production only after manual human approval + healthy staging check per team rule | Manual approval recorded outside CI; staging healthy; production startup readiness/health passes; no auto-deploy on push |
| 5. Existing Vercel frontend/PDF | Existing Vercel project | Unchanged by U2; U6 remains existing frontend; U5 later owns V2 PDF endpoint/adapter; U2 adds no Vercel config/secret | Existing frontend/PDF unaffected; `SBDC_ALLOWED_ORIGIN`/runtime base URL unchanged |

## Rollback Procedure

1. **Application rollback:** stop Uvicorn/free-tier service; restore previous green git commit SHA and matching Python 3.12+ venv/lockfile; restore previous env values from secret store if changed; start single worker and verify startup readiness + recorded E2E command. No container/blue-green/canary/feature-flag infrastructure required.
2. **Database/migration rollback:** U2 migrations are additive forward-only indexes/constraints; do not drop/rewrite tables automatically. If an additive migration fails, stop and fix forward with a new additive migration (or restore from the optional manual `pg_dump` taken immediately before risky local changes when safe); no automated point-in-time recovery/multi-region failover exists in MVP. Plan/task data remains durable in PostgreSQL.
3. **Partial deletion/planning failure recovery:** rollback does not delete durable rows; U1's deletion record/revocation and U2 plan/task rows remain; restart recovery resumes incomplete deletion/planning safely; do not manually edit U2 rows or U1 state. If a planning failure occurred, the run stays terminal `failed`/`plan_failed`/`retry_allowed=true` and retry creates a new linked run after rollback.
4. **Failed health check:** abort promotion, keep previous process/version or restore previous green commit, investigate allowlisted logs only, and do not claim success until startup readiness/E2E health check passes.

## Rollback and Failure Guarantees (Scope Notes)

- U2 does not auto-deploy on push and provisions no staging/production host; promotion/rollback remain operator procedures. No paid/multi-AZ infrastructure: rollback is single-host commit/venv restoration plus optional manual dump restore/additive forward migration, not a zero-downtime or zero-data-loss guarantee.
- CI failures block merge; no silent bypass/threshold reduction; a failed staging health check blocks production promotion; production requires manual approval and a healthy staging check.
- Existing U1 `live-smoke.yml`/`live-proof.yml` remain manual/optional/unchanged; U2 adds no live-provider CI step.

## Traceability

- Supports NFR5.5/NFR5.6/NFR5.7 (deterministic keyless/network-free tests/doubles/assertions in CI), NFR8.7 (BDD scenario-first), NFR8.8 (≥80% coverage), NFR8.9 (Ruff/Black/mypy strict; TS unchanged), NFR8.10 (CI + Build and Test independent Python 3.12+/migration/restart/coverage verification), NFR8.11 (no quality-target weakening; u1-shell budget retained), NFR2.9/NFR2.10 (migration/deletion/restart checks), NFR4.8–NFR4.11 (local benchmark/measurement), NFR7.5–NFR7.8 (in-process logs/metrics/no telemetry/no new config).
