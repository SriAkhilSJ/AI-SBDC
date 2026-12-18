# Build Instructions — AI-SBDC V2

Workspace: `C:\Users\Administrator\Downloads\AI-SBDC` (brownfield; integration branch `main`; current V2 working branch `v2-architecture-baseline`).

## Runtime packages

### Python runtime (`services/research-runtime`)
- Python target: 3.12+ (verified locally on 3.11.9 with pinned packages; CI uses 3.12).
- PostgreSQL 16+ database `sbdc_v2` (local/private); tests use ephemeral `sbdc_v2_test` schema/database.
- Environment:
  - `SBDC_DATABASE_URL=postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test` for local test DB.
  - `SBDC_CURSOR_SECRET` (test-only generated secret in CI).
  - Optional PDF: `SBDC_PDF_ADAPTER_SECRET`, `SBDC_PDF_RENDERER_URL`.
- Install: `python -m pip install -e services/research-runtime` (pinned deps in `pyproject.toml`).
- Migrations: `services/research-runtime/migrations/0001_initial.sql` applied by test harness / startup.
- Lint/type/format: `ruff check`, `black --check`, `mypy --config-file services/research-runtime/pyproject.toml`.
- Tests: `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests --cov=services/research-runtime/app --cov-report=term-missing --cov-fail-under=80`.

### TypeScript API (`u2-research-api`)
- Node.js + existing `node_modules`.
- `npm --prefix u2-research-api run typecheck` (`tsc --noEmit`).
- `npm --prefix u2-research-api run test:coverage` (Vitest v8, lines >=80 aggregate).
- V2 PDF endpoint: `POST /api/v2/report/pdf` internal shared-secret auth; V1 `/api/report/pdf` preserved.

### Frontend (`u1-shell`)
- `npm --prefix u1-shell run typecheck`.
- `npm --prefix u1-shell test` (Vitest jsdom, 158 tests).
- `npm --prefix u1-shell run build` (Vite + `scripts/assert-bundle-budget.mjs`, 150 KB gzip budget).

### CI
- `.github/workflows/ci.yml` (U7): `python-runtime`, `typescript-checks`, `shell-bundle-budget`; always-run, no path filters; no provider/application secrets.
- Existing live-smoke/live-proof workflows remain unchanged.
