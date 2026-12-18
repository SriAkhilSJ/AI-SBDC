# CI/CD Pipeline - u7-security-qualification

Grounded in `nfr-design/reliability-design.md`, `nfr-design/security-design.md`, `nfr-design/observability-design.md`, `nfr-requirements/tech-stack-decisions.md`, `functional-spec.md`, `infrastructure-design-questions.md` (Q1 = A), and the U1/U2 CI/CD baselines (`construction/u1-research-skeleton/infrastructure-design/cicd-pipeline.md`, `construction/u2-director-approval/infrastructure-design/cicd-pipeline.md`).

## Scope and Inheritance

U7 implements the approved U1/U2 pipeline design in `.github/workflows/ci.yml`. It adds no new deployment pipeline, environment, container image registry, CDK/Terraform, Vercel config, or infrastructure. Existing `.github/workflows/live-smoke.yml` and `.github/workflows/live-proof.yml` remain untouched and optional/manual; no automatic staging/production deploy job exists in `ci.yml`. Operation phases remain skipped; manual single-host staging-then-production promotion/rollback follows the U1/U2 documented procedure unchanged.

## CI Pipeline (`ci.yml`)

**Triggers:** `on.pull_request` (`branches: [main]`, `types: [opened, synchronize, reopened]`) and `on.push` (`branches: [main]`). There are **no path filters** on the workflow or any job. All three jobs always start and report a pass/fail status on every run; `permissions: contents: read`.

| Job / Stage | Trigger | Steps | Pass Gate |
|---|---|---|---|
| `python-runtime` | Every PR to `main` and push to `main` (always runs; no path filter) | Checkout; set up Python 3.12 with pip cache on `requirements*.txt`; create/use `services/research-runtime` working dir; install pinned `requirements-dev.txt`; verify `.env` ignored/untracked via git; start ephemeral `postgres:17-alpine` service with `sbdc_runtime`/`sbdc_test`/`sbdc_v2_test` and `pg_isready` healthcheck; apply forward-only migrations (`python -m app.persistence.migrations`) to fresh DB; run `python -m ruff check .`; `python -m black --check .`; `python -m mypy --config-file pyproject.toml app` (strict); run full `pytest tests --cov=app --cov-report=term-missing --cov-fail-under=80 -q` (includes U7 `tests/qualification`) with in-process generated ephemeral test-only `SBDC_CURSOR_SECRET`. | All commands exit 0; migrations apply cleanly to fresh PostgreSQL; strict lint/format/typecheck pass; coverage report produced with >=80% line coverage for `services/research-runtime/app`; all deterministic tests incl. qualification pass with no skips required; no provider/application secrets or network keys; thresholds may not be lowered/skipped. |
| `typescript-checks` | Every PR/push to `main` (always runs and reports; no path filter) | Checkout with `fetch-depth: 0`; compute changed files for PR (`base.sha` to `head.sha`) or push (`before` to `sha`, empty-tree diff on new-branch/all-zero before); write `changed-files.txt` and set outputs for `u1-shell/`, `u2-research-api/`, `u3-contracts/`; set up Node 22; if no TS package changed, emit a step-summary note and succeed; for each changed package run Node check on `<pkg>/package.json` requiring `typecheck`, `test:coverage`, `format:check`, `lint` (exit 1 listing missing scripts if any absent), then `npm ci`, `npm run typecheck`, `npm run test:coverage`, `npm run format:check`, `npm run lint` inside the package directory. | Changed packages exit 0 for all four gates; coverage command is the exact `npm run test:coverage` (never bare `vitest run`); missing script/config/tooling is a failure, not a skip; unchanged packages do not run steps but the required check still reports success. |
| `shell-bundle-budget` | Every PR/push to `main` (always runs; no path filter) | Checkout; set up Node 22; `npm ci` in `u1-shell`; `npm run build` (Vite build + budget script); independent `node scripts/assert-bundle-budget.mjs` step. | Build succeeds and total JS/CSS gzip <=150 * 1024 bytes; independent script re-asserts the 150 KB gzip gate so it cannot be silently removed from package scripts; gate never weakened/removed. |

### Exact TypeScript Gate Commands

For each changed package (`u1-shell`, `u2-research-api`, `u3-contracts`) CI runs:

```bash
npm ci
npm run typecheck
npm run test:coverage
npm run format:check
npm run lint
```

Current state and honest prerequisite: `u2-research-api` and `u3-contracts` provide `test:coverage`/`typecheck`; `u1-shell` currently lacks `test:coverage`, and none of the three provides Prettier/ESLint configs or `format:check`/`lint` scripts in this checkout. CI is intentionally fail-closed: changing any of these packages before the owning Unit adds the real tooling/scripts/configs fails `typescript-checks` with a clear missing-script error. U7 does not add dummy scripts/configs or weaken the gate; this prerequisite is also recorded in `QUALIFICATION.md` and `code-summary.md`. U7's own change set touches no TS package, so on a U7-only change `typescript-checks` reports success with the no-changed-package note.

### CI Secrets, `.env` Hygiene, and Configuration

- Test jobs use **no provider/application secrets**: no `SBDC_PROVIDER_API_KEY`, no production `SBDC_CURSOR_SECRET`, no `SBDC_PDF_ADAPTER_SECRET`, no Vercel tokens, no GitHub `secrets.*` expressions. `python-runtime` uses ephemeral PostgreSQL service credentials and a generated test-only `SBDC_CURSOR_SECRET` (via `secrets.token_urlsafe(48)`) scoped to the pytest step and never printed/persisted.
- `.env.example` files list variable names/empty placeholders only (plus reserved literal `SBDC_WEB_TRANSPORT=unavailable`); `.gitignore` under `services/research-runtime` ignores `.env`, `.env.*` except `.env.example`, `.venv/`, `__pycache__/`, `coverage/`, `.coverage`; CI and static tests verify with `git check-ignore -q services/research-runtime/.env` and tracked-file scan.
- Static qualification checks also scan runtime `app/**/*.py` for hardcoded `sk-`/`AKIA` secret patterns and verify no public `/health`/`/metrics` route or run-ID route path.
- Existing `live-smoke.yml` and `live-proof.yml` remain optional/manual and untouched; U7/CI adds no scheduled or automatic live-provider run.

### Qualification Test Execution

The U7 `tests/qualification` suite is part of the full `pytest tests` run inside `python-runtime` (so it runs on every PR/push with no separate path filter) and covers AT-01..AT-10, isolation, security negative, restart/deletion, and static CI/env/config checks. It uses real runtime/PostgreSQL and deterministic provider/web/PDF/clock doubles only; no live provider/web/PDF calls or keys. The full local qualification run executed 29 tests green (see `code-summary.md`).

### Build and Test Integration

- **Python runtime artifacts:** services/research-runtime source unchanged by U7; pinned dependencies/pyproject/migrations verified; migration command applied to fresh ephemeral PostgreSQL in CI before tests; no container image, published package, or cloud artifact store.
- **Existing TypeScript packages:** unchanged manifests/configs; CI enforces fail-closed changed-package gates and `u1-shell` bundle budget; U7 does not modify Vercel deployment config or add frontend bundle code.
- **Deterministic verification:** full suite incl. qualification is keyless/network-free with deterministic doubles; ephemeral PostgreSQL is local to the CI job; existing U1/U2 E2E verification commands remain runnable (not replaced by U7).

## Deployment / Environment Promotion

Operation phases are skipped; no automatic staging/production deploy job is added in `ci.yml`. U7 inherits the U1/U2 manual single-host staging-then-production procedure unchanged:

| Step | Environment | Action | Gate |
|---|---|---|---|
| 1. Build/verify | CI | Run `ci.yml` on exact green commit SHA; lockfiles/migrations/CI workflow versioned with commit; no artifact registry needed | All three required checks green; full Python suite incl. qualification/coverage/lint/format/mypy and bundle budget pass |
| 2. Stage deploy (manual, not U7-automated) | Staging/local free-tier single host | Stop current process if any; update checkout to exact green commit; refresh Python 3.12+ venv/pinned deps; set/reuse runtime env/secrets from host env or protected store (verify `.env` ignored/untracked); optional manual `pg_dump` before risky changes; apply forward-only migrations; start single Uvicorn worker bound loopback/TLS proxy | Startup readiness passes (required secrets present, PostgreSQL reachable, migrations applied, safe diagnostic); no secret values in logs |
| 3. Stage health check | Staging | Run recorded U1/U2 E2E verification commands and deterministic checks against staging; optional live-provider smoke only if explicitly approved, not run in CI | E2E/health checks pass; healthy staging required before production |
| 4. Production approval/promotion | Production single host | Deploy same exact green commit/lockfiles/migrations; repeat startup readiness/health checks; production only after manual human approval + healthy staging check per team rule | Manual approval recorded outside CI; staging healthy; production readiness passes; no auto-deploy on push |
| 5. Existing Vercel frontend/PDF | Existing Vercel project | Unchanged by U7; U5/U6 own V2 PDF endpoint and UI integration under their contracts/manual deploy; existing `/api/report/pdf` and live workflows untouched | Existing frontend/PDF unaffected; live V2 endpoint verification remains U5-owned |

## Rollback Procedure

1. **Application rollback:** stop Uvicorn/free-tier service; restore previous green git commit SHA and matching Python 3.12+ venv/lockfile; restore previous env values from secret store if changed; start single worker and verify startup readiness + recorded E2E commands. No container/blue-green/canary/feature-flag infrastructure required.
2. **CI/qualification artifact rollback:** revert `.github/workflows/ci.yml`, `tests/qualification/`, `QUALIFICATION.md`, and U7 records to prior green commit via normal change control; existing runtime source/migrations unaffected because U7 adds none. Do not weaken gates to work around failures.
3. **Database/migration rollback:** U7 adds no migration; existing forward-only additive migrations remain. If a prior migration fails, stop and restore only from optional manual `pg_dump` taken immediately before change (or repair forward with new additive migration when safe); no automated PITR/multi-region failover exists.
4. **Failed health check:** abort promotion, keep previous process/version or restore previous green commit, investigate safe allowlisted logs only, and do not claim success until readiness/E2E health checks pass.

## Rollback and Failure Guarantees (Scope Notes)

- U7 does not auto-deploy on push and provisions no staging/production host; promotion/rollback remain operator procedures. No paid/multi-AZ infrastructure: rollback is single-host commit/venv restoration plus optional manual dump restore/additive forward migration, not a zero-downtime or zero-data-loss guarantee.
- CI failures block merge; no silent bypass/threshold reduction; a failed staging health check blocks production promotion; production requires manual approval and a healthy staging check.
- Existing `live-smoke.yml`/`live-proof.yml` remain manual/optional and unchanged; U7 adds no live-provider CI step, provider key, or Vercel deployment change.

## Traceability

- Supports NFR8.30 (always-run jobs/fail-closed TS checks), NFR8.31 (Python 3.12/migrations/coverage>=80%/lint/format/mypy/TS gates/150 KB gzip), NFR8.32 (packaging reproducibility/no weakening), NFR5.30 (keyless network-free qualification in CI), NFR1.30 (no secrets/env hygiene), NFR1.31/NFR1.32/NFR7.30 (security/redaction tests in CI), NFR2.30/NFR3.30 (restart/deletion/failure deterministic tests), NFR4.30 (bounded qualification run).
