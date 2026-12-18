# CI/CD Pipeline — u5-reporting-pdf

Grounded in U5 `nfr-requirements/tech-stack-decisions.md`, `nfr-design/reliability-design.md`, U1/U2 infrastructure/CI baseline, and team practices (BDD, >=80% per-package coverage, Ruff/Black/mypy strict, strict TS, Vitest, `u1-shell` 150 KB gzip budget).

## Pipeline Stages / Gates

| Stage | Checks for U5 | Notes |
|---|---|---|
| Python runtime quality | `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/... --cov=services/research-runtime/app --cov-fail-under=80` (full suite Build/Test; U5 unit/BDD scoped command recorded in `code-generation/unit-test-instructions.md`); `python -m ruff check` + `black --check` + `mypy --config-file services/research-runtime/pyproject.toml` on changed U5 files (`app/adapters/u5_skeleton.py` + U5 test files). | Existing configs/thresholds unchanged; ephemeral PostgreSQL service; deterministic provider/web/PDF doubles; no live keys/network. |
| TypeScript/API quality | `cd u2-research-api && npm run typecheck` (`tsc --noEmit`) and `npm run test:coverage` (`vitest run --coverage`, lines >=80 threshold existing); existing V1 PDF tests (`pdf-route.spec.ts`, `pdf-safe.spec.ts`, `pdf.scenarios.spec.ts`, `integration/pdf.int.spec.ts`) remain green. | Existing `@react-pdf/renderer` dependency reused; no new package/config. Prettier/ESLint not present in this checkout's `u2-research-api` package; the shared `.github/workflows/ci.yml` `typescript-checks` job currently fails closed for `u2-research-api` because `format:check`/`lint` scripts are missing, so the package/workflow owner must add those scripts or reconcile the CI job before a U5-touching PR can merge; record caveat rather than weaken gates. |
| Frontend shell budget | Existing `u1-shell` 150 KB gzip budget check unchanged (U5 modifies no `u1-shell` files). | Retained as release gate. |
| Build/package | Existing Python package build/requirements unchanged; Next.js route build/config untouched except dispatch branch (`app/api/[[...path]]/route.ts`); no new env secret required in CI tests (test-only sentinel for `SBDC_PDF_ADAPTER_SECRET`). | No new migration added; existing `0001_initial.sql` tables sufficient. |
| Manual staging → production | Deploy runtime commit/venv and Vercel deployment to staging/test tier first; run smoke checks (report composition, PDF export 200/401/503, V1 `/api/report/pdf` untouched); production only after manual approval + healthy check; rollback by redeploying previous green runtime/Vercel deployment, optional manual `pg_dump` before risky changes (no destructive DDL). | Per team deployment rule; no auto-deploy/paid HA claims. |

## Expected U5 Test Commands (workspace root)

- U5 Python unit/BDD: `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_report_composer.py services/research-runtime/tests/unit/test_pdf_adapter_boundary.py services/research-runtime/tests/bdd/test_u5_reporting_pdf.py -q`
- Affected U1/U2 regression: `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_auditor_outcomes_report.py services/research-runtime/tests/unit/test_auditor.py services/research-runtime/tests/e2e/test_u1_walking_skeleton_e2e.py services/research-runtime/tests/unit/test_deletion.py -q`
- TypeScript U5 + V1 PDF: `cd u2-research-api && npx vitest run tests/v2-pdf-route.spec.ts tests/v2-pdf-render.spec.ts tests/pdf-route.spec.ts tests/pdf-safe.spec.ts`
- Typecheck/coverage: `cd u2-research-api && npm run typecheck && npm run test:coverage`

## Rollback / Safety

- No schema migration added; rollback of Python/Vercel code restores prior behavior; desktop/V1 PDF route unaffected.
- `SBDC_PDF_ADAPTER_SECRET` is configured for both runtime and Vercel; mismatched/missing secret fails closed 401 on Vercel and 503 explicit failure in Python (never false PDF success).
