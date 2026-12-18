# CI Configuration — AI-SBDC V2

Grounded in upstream Build and Test artifacts: `construction/{unit}/code-generation/code-summary.md`, `construction/build-and-test/build-and-test-summary.md`, and `construction/build-and-test/test-results.md`, plus U1/U2/U7 infrastructure design and `.github/workflows/ci.yml`.

Source of truth: `.github/workflows/ci.yml` (U7, always-run, no path filters, no provider/application secrets).

## Jobs

1. `python-runtime` (ubuntu-latest, timeout 20m)
   - ephemeral `postgres:17-alpine` service container (`sbdc_runtime`/`sbdc_test`/`sbdc_v2_test`).
   - Python 3.12 setup with pip cache.
   - Install pinned runtime/dev dependencies from `services/research-runtime/requirements-dev.txt`.
   - Verify `.env` is ignored/untracked.
   - Apply `migrations/0001_initial.sql` to fresh PostgreSQL.
   - Ruff lint, Black format check, strict mypy (`--config-file pyproject.toml app`).
   - Full pytest suite with `--cov=app --cov-fail-under=80`, including U7 qualification tests.
   - Generated test-only `SBDC_CURSOR_SECRET`; no provider/application secrets.

2. `typescript-checks` (ubuntu-latest, timeout 20m)
   - Detects changed TS packages (`u1-shell`, `u2-research-api`, `u3-contracts`) without path filters.
   - If none changed, reports success with no package steps.
   - For each changed package, fail-closed check requires `typecheck`, `test:coverage`, `format:check`, and `lint` scripts; then runs `npm ci`, `npm run typecheck`, `npm run test:coverage`, `npm run format:check`, `npm run lint`.
   - Current caveat: `u1-shell` and `u2-research-api` lack some required scripts/configs, so TS-touching PRs fail closed until package owners reconcile scripts or workflow policy is updated. No gates are weakened.

3. `shell-bundle-budget` (ubuntu-latest, timeout 15m)
   - `npm ci` + `npm run build` in `u1-shell`, then independent `node scripts/assert-bundle-budget.mjs`.
   - Budget: 150 KB gzip total (measured 84,414 B).

## Triggers

- `pull_request` to `main` (opened/synchronize/reopened).
- `push` to `main`.
- `permissions: contents: read`.

## Environment and secrets

- No provider/application secrets.
- PostgreSQL credentials are ephemeral test-only values in workflow.
- Test-only cursor secret generated at runtime.
- `SBDC_PDF_ADAPTER_SECRET`/`SBDC_PDF_RENDERER_URL` are server-side configuration names only; not committed.

## Existing workflows

- Live-smoke and live-proof workflows remain unchanged and optional.
- No auto-deploy, environment provisioning, or production promotion in this workflow.
