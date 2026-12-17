# CI/CD Pipeline — u1-research-skeleton

Grounded in `infrastructure-design-questions.md` (Q5–Q7), `nfr-design/reliability-design.md`, `nfr-design/security-design.md`, `nfr-design/scalability-design.md`, `nfr-requirements/tech-stack-decisions.md`, `functional-design/functional-spec.md`, and `contract-summary.md`. Operation phases are skipped in this workflow; the pipeline and manual deployment procedure below are design deliverables, with the new `ci.yml` workflow and supporting repo files to be implemented/verified under the U1 Code Generation and CI Pipeline stages.

## CI Pipeline (`ci.yml`)

A new GitHub Actions workflow `.github/workflows/ci.yml` runs on free `ubuntu-latest` runners. Existing V1 workflows `.github/workflows/live-smoke.yml` and `.github/workflows/live-proof.yml` are left untouched; no existing Vercel deployment configuration is changed.

**Triggers and required checks:** `on.pull_request` for `branches: [main]` (`types: [opened, synchronize, reopened]`) and `on.push` for `branches: [main]`. There are **no path filters on the workflow or jobs**. All three jobs (`python-runtime`, `typescript-checks`, `shell-bundle-budget`) always start and always report a pass/fail status on every run; package-specific TypeScript steps are conditional inside `typescript-checks`, so branch protection can require the exact three job names without a skipped/pending check problem.

| Stage / Job | Trigger | Steps | Pass Gate |
|---|---|---|---|
| `python-runtime` | Every `pull_request` targeting `main` and every `push` to `main` (always runs; no path filter) | Checkout; set up Python 3.12 with dependency cache; create a `services/research-runtime` virtualenv and install pinned runtime/dev dependencies; start an ephemeral PostgreSQL 16+ service container with a test database; run migrations into the ephemeral DB with a test-only non-secret credential; run `ruff check` and `black --check`; run `mypy` with the pinned strict configuration; run `pytest` deterministic BDD suite with `pytest-asyncio` and `pytest-cov` and coverage threshold >=80% (lines) for `services/research-runtime`; run migration/startup readiness smoke checks (required-secret fail-closed with a test-only `SBDC_CURSOR_SECRET`, DB connectivity, safe diagnostics); run `contract-security-deterministic` tests (below) | All commands exit 0; coverage report exists with >=80% line coverage for `services/research-runtime`; no network/provider key required; thresholds may not be lowered or skipped |
| `typescript-checks` | Every `pull_request` targeting `main` and every `push` to `main` (always runs and reports; no path filter) | Checkout with history sufficient for base/head diff. Compute changed files (`git diff --name-only <base>...<head>` for PR; for push, compare `HEAD~1..HEAD` or empty-tree/merge-base on first push) and set outputs for `u1-shell/`, `u2-research-api/`, `u3-contracts/`. For each changed package: set up Node; `npm ci`; `npm run typecheck`; **`npm run test:coverage`** (exact coverage command; never bare `vitest run` for the coverage gate); `npm run format:check`; `npm run lint`. If no TypeScript package changed, emit a safe note and let the job report success without running package steps. If a changed package is missing a required script/config/tool, the command fails non-zero; the job never silently skips a changed package's gate. | Touched packages exit 0 for typecheck, coverage, format, and lint; coverage thresholds are actually executed (Vitest configured >=80% line coverage per package); unchanged packages do not run package steps but required check still reports; missing tooling/script is a failure, not a skip |
| `shell-bundle-budget` | Every `pull_request` targeting `main` and every `push` to `main` (always runs; no path filter) | Checkout; set up Node; `npm ci` in `u1-shell`; run `u1-shell` build and existing `assert-bundle-budget.mjs` 150 KB gzip budget script | Build succeeds and total gzip JS/CSS output <= 150 KB; gate is never removed or weakened (U1 adds no frontend bundle code) |

### Exact TypeScript Coverage Commands

- `u2-research-api` and `u3-contracts` already have `test:coverage: vitest run --coverage`; CI invokes `npm run test:coverage` in each touched package.
- `u1-shell` currently has no `test:coverage` script; its existing coverage dependency `@vitest/coverage-v8` and configured coverage settings are present. The **U1 CI Pipeline stage** adds `"test:coverage": "vitest run --coverage"` to `u1-shell/package.json` (and updates the lockfile if needed) before enabling the required gate.
- CI pass criteria require the coverage command itself to exit 0 (Vitest enforces configured line thresholds) and the configured coverage report to be produced; replacing it with `npm test` or bare `vitest run` is a failure.

### Prettier/ESLint Introduction (Currently Absent)

The existing `u1-shell`, `u2-research-api`, and `u3-contracts` packages have **no Prettier or ESLint config, script, devDependency, or lockfile entry**; their current scripts are limited to dev/build/test/test:coverage/typecheck. The **U1 CI Pipeline stage** (same Unit, before the required checks are enabled) adds to each of `u1-shell`, `u2-research-api`, and `u3-contracts`:

- pinned devDependencies for `prettier` and `eslint` (plus `@eslint/js`/`typescript-eslint` and required parser/plugin packages as needed for TypeScript linting) with updated package-lock files;
- default-config files `.prettierrc.json` (no custom style overrides) and `eslint.config.mjs` (flat default TypeScript config);
- package scripts `"format:check": "prettier --check ."` and `"lint": "eslint ."`.

The U1 CI Pipeline stage must resolve any baseline violations before enabling these as required checks (or record a reviewed exception path); it may not silently pass when tools/configs/scripts are absent. `typescript-checks` runs the exact `npm run format:check` and `npm run lint` commands, which fail closed if the tooling is missing. Existing package test/typecheck/build scripts remain unchanged.

### Contract Security Deterministic Tests (Within `python-runtime`)

The `contract-security-deterministic` step/test group runs deterministic, network-free tests with no provider/API keys and covers:

- **Boundary validation:** strict Pydantic v2 `extra=forbid`, trimming/length limits (idea/objectives/constraints/place), malformed JSON/unknown field rejection, safe `422` `place_required` field error, request-size/safe-error behavior.
- **Bearer authorization and isolation:** missing/malformed/unknown/foreign/deleted run capability returns uniform `401 unauthorized_run` on every run-scoped endpoint/SSE; repository-port tests seed multiple runs and assert run/resource isolation and capability scoping without relying on the HTTP one-active-run guard.
- **Cursor/SSE integrity:** valid/tampered/foreign/malformed/ahead cursor behavior (400/409 before stream), constant-time HMAC check, `Last-Event-ID` precedence, reconnect replay/no duplicate work.
- **Safe tooling and redaction:** unsafe scheme/private-local/metadata targets, redirect-to-private/over-5 redirects, prompt-injection/untrusted content, no external write actions; seeded sentinel scans of logs/errors/events for raw run IDs, capabilities, cursors, credentials, raw input, prompts, evidence excerpts, and stack traces.
- **State/outcome/evidence/deletion/idempotency/restart:** legal/illegal transitions, terminal immutability, four outcomes, evidence provenance/dedup/independence/claim links/>=10 sources/max 2 Auditor cycles, duplicate create/approve/retry/export/reconnect, crash/restart resume, partial/deletion recovery, and the negative cases listed above.

Optional live checks are excluded/not run in CI. All deterministic security/evidence/restart/deletion tests pass with no external calls; optional live checks skip cleanly and require no committed credentials.

### CI Secrets, `.env` Hygiene, and Configuration

- Test jobs use **no provider/application secrets**: no `SBDC_PROVIDER_API_KEY`, no production `SBDC_CURSOR_SECRET`, no Vercel tokens. The Python job uses only an ephemeral test PostgreSQL service credential and a generated test-only `SBDC_CURSOR_SECRET` (>=32 random bytes) scoped to that job for startup/redaction tests.
- Secrets are never echoed, printed in logs, committed, or sent to pull requests from forks; workflows follow GitHub secret masking. `.env.example` lists names only.
- **Repository currently has no `.env` ignore rule.** U1 Code Generation/CI Pipeline stage must add `services/research-runtime/.gitignore` (or update the root `.gitignore`) with at least:
  `.env`, `.env.*`, `!.env.example`, `.venv/`, `__pycache__/`, `coverage/`, `.coverage`
  and verify with `git check-ignore services/research-runtime/.env` and a secret scan that no `.env`/credential file is tracked. CI fails if `.env` is not ignored or a secret/env file is tracked. `.env.example` contains no real values.
- Existing `live-smoke.yml` and `live-proof.yml` remain optional/manual as today; U1 does not add scheduled live provider runs.

### Branch Protection / Merge Gate

- Required checks for merge to `main` are exactly: `python-runtime`, `typescript-checks`, `shell-bundle-budget`. All three jobs run on every PR/push and report a status, so branch protection can require them unconditionally (configured manually in repo settings; no IaC for repo settings).
- A PR cannot merge if Python typecheck/lint/format/tests/coverage (<80%), touched TS coverage/typecheck/format/lint (missing tools fail closed), bundle budget (>150 KB), deterministic security/redaction/restart/deletion tests, or U1 E2E verification fail. U1 must not lower thresholds or bypass gates to make a stage pass.

## Build and Test Integration

- **Python runtime artifacts:** source under `services/research-runtime/`, pinned dependency manifest/lockfile, checked-in forward-only SQL migration files applied by a migration command before app startup; `.gitignore` for env/venv/cache/coverage; no container image registry or published package in U1.
- **Existing TypeScript packages:** `u1-shell`, `u2-research-api`, `u3-contracts` retain their existing dev/build/test/test:coverage/typecheck scripts; U1 CI Pipeline stage adds default-config Prettier/ESLint and the `u1-shell` `test:coverage` script as specified above, and does not modify Vercel deployment config or add frontend bundle code.
- **Deterministic verification:** tests are network-free with provider/web doubles and no API keys; ephemeral PostgreSQL is local to the CI job; the recorded U1 E2E verification command (selected/recorded at the U1 Code Generation checkpoint per walking-skeleton deferral) must pass before U2 starts and is retained in U1 checkpoint evidence.
- **Migration checks:** CI runs the full SQL migration set against a fresh ephemeral PostgreSQL and asserts startup readiness; migration command is idempotent/forward-only and fails closed on error.

## Deployment / Environment Promotion

Operation phases are skipped in this workflow; there is no automatic deployment job to staging or production in `ci.yml`. The documented manual procedure for a future local/free-tier deployment is:

| Step | Environment | Action | Gate |
|---|---|---|---|
| 1. Build/verify | CI | Run `ci.yml` on the exact `main` commit SHA; lockfiles and SQL migrations are versioned with the commit; no artifact registry needed | All required CI checks green; U1 E2E verification command recorded/passing |
| 2. Stage deploy (manual, not executed by U1 autopipeline) | Staging/local free-tier single host | On the single host: stop current process if any, update checkout to the exact green commit SHA, create/refresh Python 3.12+ venv and install pinned deps, set runtime env/secrets from host env or protected secret store (verify `.env` is gitignored and not committed), take optional manual `pg_dump` before risky migration, apply forward-only SQL migrations, start Uvicorn with one worker bound to loopback behind TLS proxy if exposed | Process startup readiness passes: required secrets present, PostgreSQL reachable, schema/migrations applied, safe `startup_ready` diagnostic; no secret values in logs |
| 3. Stage health check | Staging | Run the recorded U1 E2E verification command and lightweight startup/API health checks against staging (deterministic checks; optional live-provider smoke only if approved, not in CI); verify authenticated state read/create flow and safe error envelope | E2E verification passes and no startup/health failures; healthy staging check required before production |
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
