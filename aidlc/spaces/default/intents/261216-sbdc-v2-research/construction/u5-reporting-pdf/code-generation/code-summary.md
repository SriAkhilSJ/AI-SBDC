# Code Generation Summary — u5-reporting-pdf

## What Was Built

U5 reporting and PDF export inside the existing Python runtime plus the U5-owned Vercel-side V2 PDF endpoint/schema adapter in the existing `u2-research-api` Next.js app:

- **Report composition deepening** (`services/research-runtime/app/adapters/u5_skeleton.py`):
  - Eligibility/criteria guards before any write: matching `run_id`, completed recommendations only, no critical failure, >=10 distinct provenance-valid evidence source `dedup_key`s (`_provenance_ok`), at least one claim, and for `COMPLETED` no unresolved findings and no claim still classified verified with `verification_status != verified`. Refusals raise safe 409 `invalid_state` and create no rows/events (no fabricated/template/empty/truncated completion).
  - Verified findings require classification `verified`, verification_status `verified`, at least one independent supporting link, and no contradicting link. Unsupported/weak/conflicting verified-classified claims are excluded from `verified_findings` and disclosed in `unknowns_limitations` as `Unresolved claim not shown as verified: ...`.
  - Exactly four ordered sections (`verified_findings`, `estimates`, `assumptions`, `unknowns_limitations`) with fixed titles map, compact `[Citations: ...]`/`[Evidence: ...]` markers, conflict/worker limitations, unresolved findings, and `Source reference: <title> (<url>) [Evidence: <id>]` entries for all traceable collected sources not otherwise cited; internal guard refuses if <10 distinct traceable sources are referenced.
  - `COMPLETED_WITH_LIMITATIONS` sets/promotes fixed `LIMITATIONS_NOTICE_COMPLETED_WITH_LIMITATIONS`; `COMPLETED` has no notice. Idempotent existing report returns without duplicate rows/events; atomic report+4 sections+4 `report_section_delta`+`report_completed` payloads (C-01/S-02) inside transaction with rollback on failure.
  - `export_pdf` re-validates lifecycle (`completed`/`completed_with_limitations`), report ownership (`report.run_id == run_id`; missing/foreign -> 404 `not_found`), eligible report outcome, exact ordered four non-empty sections, notice consistency (CWL requires notice; COMPLETED forbids), and every cited evidence ID exists in run evidence (corruption -> 500 `internal_error`); builds V2-only payload (no `sector`/`economics`/`regulation`/`charts`), calls renderer once with `timeout_s=120.0`, persists `PdfExport` `pending -> in_progress -> succeeded|failed`, validates non-empty `application/pdf` bytes + safe filename, maps failures/unsafe output to failed + 503 `pdf_unavailable` retryable retry (no false success). Added `get_pdf_export`.
  - `delete_by_run` keeps U5-only FK-safe categories `pdf_exports` -> `report_sections` -> `report` via `ReportRepository`, explicit `DeletionResult` partial/remaining/safe error and idempotent retry.
- **Vercel-side V2 PDF endpoint/schema adapter** (`u2-research-api`):
  - `src/report/v2Pdf.ts`: strict Zod `V2PdfRenderRequestSchema` (`.strict()` additionalProperties false, required run_id/report_id/outcome/generated_at/sections/citations, exactly four unique section types, non-empty content, unique citations + all section citation IDs known, CWL requires non-empty limitations notice, ISO offset date-times/URLs, depth default deep) and pure `mapV2ReportToPdfInput` mapping to fixed titles (`Verified findings`, `Estimates`, `Assumptions`, `Unknowns & limitations`), citation markers/numbers, limitations notice, evidence references; no V1 template fields.
  - `src/report/pdf.ts`: added `buildV2PdfDocument`/`renderV2Pdf` V2 branch reusing existing `@react-pdf/renderer`, `h`, `pdfSafe`, styles, `ensureStdFonts`, `renderToBuffer`; renders title/outcome/depth, prominent limitations notice box above Verified findings, four sections, Evidence references appendix (title/URL/retrieved_at/excerpt/optional raw_excerpt/metadata), footer. V1 `buildPdfDocument`/`renderPdf` and `/api/report/pdf` unchanged; no second renderer/library.
  - `src/http/handlers.ts` + `app/api/[[...path]]/route.ts`: added internal `POST /api/v2/report/pdf` (`v2ReportPdf`) dispatched by existing catch-all route; constant-time `X-SBDC-Internal-Token` vs server-side `SBDC_PDF_ADAPTER_SECRET` (401 `unauthorized_caller`, fail-closed when unconfigured), 2 MiB body cap (413 `validation_error`), malformed JSON (400), schema validation (422), single renderer call, verifies `%PDF-` bytes, success `application/pdf` + `Content-Disposition: attachment; filename="sbdc-research-report.pdf"` + no-store, renderer throw/non-PDF -> 503 `pdf_unavailable` retryable retry; allowlisted logs omit secret/raw run ID/body/content; stateless no DB access; `.env.example` documents `SBDC_PDF_ADAPTER_SECRET`. V1 routes/handlers/tests unchanged.
- **Tests:** deepened/added deterministic Python unit/BDD and TypeScript Vitest tests (see below); `u1-shell` UI source untouched.

## Files Changed

Application/test paths (exactly those in `source-manifest.json`):
- `services/research-runtime/app/adapters/u5_skeleton.py` (modified)
- `services/research-runtime/tests/unit/test_report_composer.py` (modified — 9 tests)
- `services/research-runtime/tests/unit/test_pdf_adapter_boundary.py` (modified — expanded coverage)
- `services/research-runtime/tests/bdd/test_u5_reporting_pdf.py` (created — 2 BDD scenarios)
- `u2-research-api/src/report/v2Pdf.ts` (created)
- `u2-research-api/src/report/pdf.ts` (modified — V2 renderer branch)
- `u2-research-api/src/http/handlers.ts` (modified — `v2ReportPdf`)
- `u2-research-api/app/api/[[...path]]/route.ts` (modified — V2 route dispatch)
- `u2-research-api/.env.example` (modified — secret name documentation)
- `u2-research-api/tests/v2-pdf-route.spec.ts` (created — 8 tests)
- `u2-research-api/tests/v2-pdf-render.spec.ts` (created — 2 tests)

Stage record files under this `code-generation/` directory: `code-generation-plan.md`, `unit-test-instructions.md`, `code-summary.md`, `source-manifest.json`, `traceability.json`. No pre-existing user files, U1-shell source, migrations, requirements files, package.json dependencies, TypeScript/Vitest/CI configs, or unrelated Units' files were modified. (`u2-research-api/dist/tsconfig.tsbuildinfo` was already dirty before this work and is a generated build-info file, not a source change.)

## Key Decisions

- Q1:A — reports composed atomically via U1 ambient transaction/`ReportRepository`; criteria refuse invalid completions; explicit estimates/assumptions/unknowns with basis allowed in COMPLETED (matches AT-08/FR11) while unsupported verified-classified claims block COMPLETED and are disclosed under Unknowns & limitations; all traceable evidence referenced to guarantee >=10 distinct traceable sources.
- Q2:A — PDF export re-validates lifecycle/ownership/outcome/sections/notice/citations in U5; persisted `PdfExport` lifecycle; any failure/unsafe output maps to failed + 503 `pdf_unavailable`; never false success.
- Q3:A — keep single existing Vercel Next.js API route/deployment and existing `@react-pdf/renderer`; add V2 schema/mapper module and renderer V2 branch only; strict internal auth/body/schema/stateless endpoint; V1 `/api/report/pdf` and V1 renderer preserved; no second PDF library/renderer.

## Tests and Verification

Environment: host Python 3.11.9 (metadata target remains 3.12; Python 3.12 not installed), shared temp PostgreSQL 17 at `postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test` (not stopped), Node v24.18.0, Vitest 3.2.7. Commands from workspace root unless noted:

- **U5 Python scoped suite:** `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_report_composer.py services/research-runtime/tests/unit/test_pdf_adapter_boundary.py services/research-runtime/tests/bdd/test_u5_reporting_pdf.py -q` -> **30 passed** (includes parametrized lifecycle matrix).
- **Affected U1/U2 regressions:** `... tests/bdd/test_auditor_outcomes_report.py tests/unit/test_auditor.py tests/e2e/test_u1_walking_skeleton_e2e.py tests/unit/test_deletion.py` + U5 files -> **55 passed**.
- **Qualification AT-08 regression:** `... tests/qualification/test_at01_at10_qualification.py::test_at08_final_report_distinguishes_verified_estimates_assumptions_and_unknowns` -> passed with U5 suite (31 passed combined run).
- **TypeScript U5 + V1 PDF:** `cd u2-research-api && npx vitest run tests/v2-pdf-route.spec.ts tests/v2-pdf-render.spec.ts tests/pdf-route.spec.ts tests/pdf-safe.spec.ts` -> **20 passed**; full `npm run test:coverage` -> **105 passed, 21 files, 90.81% lines** (handlers 84.35%, report/pdf.ts 92.26%, report/v2Pdf.ts 93.52%), thresholds unchanged.
- **TypeScript typecheck:** `cd u2-research-api && npm run typecheck` -> clean (exit 0).
- **Python lint/format/typecheck:** `python -m ruff check` on 4 changed Python paths -> All checks passed; `python -m black --check --fast` -> 4 files unchanged (run `--fast` because host Python 3.11 cannot AST-safety-check py312 target; formatting applied with Black without config change); `python -m mypy --config-file services/research-runtime/pyproject.toml services/research-runtime/app/adapters/u5_skeleton.py` -> Success: no issues found.
- **Full assembled Python suite (observed mid-run):** `python -m pytest ... services/research-runtime/tests --cov=services/research-runtime/app --cov-report=term-missing --cov-fail-under=80 -q` -> **300 passed, 9 failed, total coverage 91.48%** (`u5_skeleton.py` 95%). Failure triage: 6 qualification/U4 failures passed on isolated rerun; AT-08 failure was caused by an overly strict U5 COMPLETED guard and was fixed (explicit non-verified classifications with basis now allowed in COMPLETED); remaining isolated failure `test_research_tools_evidence.py::test_given_redirect_blocked_source_during_worker_run...` expects `completed` while concurrent U4 work returns `completed_with_limitations` for source limitation (U4-owned, not U5), and `qualification/test_security_config_ci_static.py` expects CI `format:check`/lint scripts not present in this checkout (U7/U1-owned). U5 scoped/regression suites all green.

## Tests Written but Not Executed

- Python 3.12-specific runtime verification not executed (host Python 3.11.9; package metadata/Black target remain 3.12).
- Prettier/ESLint not configured/present in `u2-research-api` package/config in this checkout; not run; strict `tsc --noEmit` and Vitest coverage run; existing configs/gates not weakened. U7 may add format/lint gates during qualification.
- Live Vercel/HTTP renderer integration not executed (deterministic tests only: renderer double/fake httpx plus real local `@react-pdf/renderer` V2 render). No live provider/web/network calls.

## Deviations / Notes

- U5 BDD/unit tests are deterministic and keyless; Python Harness uses real PostgreSQL/U3/U4/U5 code; only external renderer boundary is doubled. TypeScript route tests mock `@/report/pdf` for glue/validation/log tests while `v2-pdf-render.spec.ts` runs the real existing renderer.
- No new migration: existing `migrations/0001_initial.sql` already has `report.run_id UNIQUE`, `report_section UNIQUE(report_id, section_type)`, and `pdf_export` table/FKs.
- Full-suite failures listed above are outside U5 scope; U5 did not weaken tests/configs or touch other Units' source. `test_report_composer.py` baseline empty-completed test was deepened to seed 10 verified sources per FR11; explicit all-classification COMPLETED behavior (AT-08) preserved.
