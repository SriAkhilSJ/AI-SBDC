# Test Results — AI-SBDC V2

Date: 2026-12-18. Environment: host Python 3.11.9 (project target Python 3.12+), Node.js/npm, shared temporary PostgreSQL 17 at `127.0.0.1:55432` (`sbdc_v2_test`, user `sbdc_runtime`). No provider keys or live network used.

## Python runtime (`services/research-runtime`)
- Full assembled suite: `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests --cov=services/research-runtime/app --cov-report=term-missing --cov-fail-under=80 -q`
  - Result: **328 passed**, 0 failed, total line coverage **91.81%** (>=80% floor).
  - U2 `u2-director-approval`: 19 tests (7 BDD + 12 unit) pass.
  - U3 `u3-research-workers-evidence`: 93 tests (6 BDD + 13 unit + 74 existing) pass.
  - U4 `u4-evidence-auditor`: 12 tests (7 BDD + 5 unit) pass; `u4_skeleton.py` 99% lines.
  - U5 `u5-reporting-pdf`: 30 tests (2 BDD + 18 unit + 10 parametrized) pass; `u5_skeleton.py` 95% lines.
  - U7 qualification: 29 tests pass when run with `SBDC_TEST_DATABASE_URL=postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test` (default port 5432 has a separate cluster with different credentials).
- Scoped quality:
  - Ruff: all checks passed.
  - Black: clean (`--fast` on host Python 3.11 due py312 target AST-safety limitation).
  - mypy strict: success on changed adapter files and qualification tests.
- Python 3.12+ execution, migration/restart recovery, and CI execution remain to be independently verified in GitHub Actions (Python 3.12 runner).

## TypeScript API (`u2-research-api`)
- `npm --prefix u2-research-api run typecheck`: exit 0.
- U5 V2 PDF tests: `npx vitest run tests/v2-pdf-route.spec.ts tests/v2-pdf-render.spec.ts tests/pdf-route.spec.ts tests/pdf-safe.spec.ts` -> 20 passed.
- Full suite: `npm --prefix u2-research-api run test:coverage` -> 105 passed, 90.81% lines.
- Prettier/ESLint are not configured in this package; strict `tsc` + Vitest coverage are the available gates (recorded caveat, no weakening).

## Frontend (`u1-shell`)
- `npm --prefix u1-shell run typecheck`: exit 0.
- `npm --prefix u1-shell test`: 18 files / 158 tests passed (legacy V1 11 files / 81 tests intact + U6 7 files / 77 tests).
- `npm --prefix u1-shell run build`: success; bundle budget OK at 84,414 bytes gzip (budget 153,600).
- Coverage tooling (`@vitest/coverage-v8`) is not installed in this checkout and no `test:coverage` script exists; threshold in `vite.config.ts` is unchanged and not weakened. Coverage caveat recorded honestly.

## Qualification / CI
- `.github/workflows/ci.yml` YAML parses; jobs `python-runtime`, `typescript-checks`, `shell-bundle-budget`; no path filters; no provider/application secrets.
- U7 static/security suite: 29 tests pass with the shared 55432 PostgreSQL instance and env set.
- Remote GitHub Actions execution was not performed (no push/commit by agents); workflow validated statically.
