# Code Generation Plan — u5-reporting-pdf

## Summary

- Builds: U5 report composition (four ordered sections, citations/evidence references, limitations notice, >=10 distinct traceable source criteria, no unsupported verified/template/empty completion), PDF export eligibility/ownership/lifecycle, C-10 Vercel-side V2 PDF endpoint/schema mapper/React PDF renderer V2 branch, explicit failure handling, and U5-only partial/retry deletion.
- Touches: `services/research-runtime/app/adapters/u5_skeleton.py`, U5 Python tests (`test_report_composer.py`, `test_pdf_adapter_boundary.py`, new BDD `test_u5_reporting_pdf.py`), and `u2-research-api` (`src/report/v2Pdf.ts`, `src/report/pdf.ts`, `src/http/handlers.ts`, `app/api/[[...path]]/route.ts`, `.env.example`, Vitest `v2-pdf-route.spec.ts`, `v2-pdf-render.spec.ts`), plus U5 stage records.
- Tests: 30 U5 Python unit/BDD tests (after deepening) + 12 U5 TypeScript route/mapper/render tests, plus affected U1/U2 report/PDF/deletion regressions green; no threshold/config weakened, no new dependency/renderer, V1 `/api/report/pdf` preserved.

## Grounding and Approach

- **Functional source of truth:** `functional-design/functional-spec.md`, `rules.md` (BR1.1–BR5.2), `entities.md`, `traceability.json`; stories US3.4, US3.5, US3.6 and U5 contributions to US2.1, US3.1, US4.1, US4.4, US4.6.
- **Contracts:** `inception/contract-design/contract-summary.md` C-06/C-09/C-10/C-17/C-21, C-01/S-02 report events, V2 error envelopes, PDF eligibility/payload/renderer boundary, deletion port.
- **NFR/design:** U5 `nfr-requirements/` (NFR1.20–1.24, NFR2.19–2.22, NFR3.12–3.13, NFR4.27–4.31, NFR5.13–5.15, NFR7.16–7.19, NFR8.21–8.25), `nfr-design/`, `infrastructure-design/`.
- **Testing Contract:** BDD scenario-first, Standard strategy, MVP >=80% line coverage per package, deterministic/network-free tests with real PostgreSQL and external boundary doubles only (provider/web/renderer), Python pytest and TypeScript Vitest.
- **Baseline:** U1 created skeleton `u5_skeleton.py`, `ReportRepository`, report/PDF tables and baseline tests; U5 deepens real behavior and adds the Vercel V2 endpoint/renderer mapper. No migration/new dependencies needed; `migrations/0001_initial.sql` already defines report/report_section/pdf_export.

## Story-to-Plan-Step Traceability

| Story / rule / NFR | Primary plan steps | Main code/test files |
|---|---|---|
| US3.4, US3.5; FR10, FR11; BR1.1–BR1.4, BR2.1–BR2.2; NFR1.20, NFR2.19, NFR4.27, NFR7.18 | Steps 1–5 | `services/research-runtime/app/adapters/u5_skeleton.py`, `tests/unit/test_report_composer.py`, `tests/bdd/test_u5_reporting_pdf.py` |
| US3.6; FR15; BR3.1–BR3.3, BR4.1; NFR1.21–NFR1.23, NFR2.21, NFR3.12–NFR3.13, NFR4.28–NFR4.29 | Steps 1, 3–6 | `u2-research-api/src/report/v2Pdf.ts`, `src/report/pdf.ts`, `src/http/handlers.ts`, `app/api/[[...path]]/route.ts`, `tests/v2-pdf-route.spec.ts`, `tests/v2-pdf-render.spec.ts` |
| US4.4 (U5 deletion contribution); FR20; BR5.2; NFR2.20, NFR1.24 | Steps 2–5 | `u5_skeleton.py` `delete_by_run`, `test_pdf_adapter_boundary.py` partial/retry test, existing U1 deletion tests |
| US4.1/4.6, NFR4.30–4.31, NFR5.13–5.15, NFR7.16–7.19, NFR8.21–8.25 | Steps 6–8 | scoped lint/format/typecheck/coverage runs, `code-summary.md`, `source-manifest.json`, `traceability.json` |

## Implementation Steps (execute sequentially; marked completed)

- [x] **Step 1 — Verify existing test runner/configuration and record exact unit-scoped commands.**
  Confirmed `services/research-runtime/pyproject.toml` pytest/asyncio/coverage and `u2-research-api` Vitest/tsconfig; ran baseline U5 Python tests (20 passed) and V1 PDF Vitest tests (10 passed) before changes; recorded exact commands in `unit-test-instructions.md`.

- [x] **Step 2 — Deepen U5 behavior scenarios/tests first for report composition.**
  Deepened `tests/unit/test_report_composer.py`: seeded >=10 distinct sources for completed/CWL cases; added tests for <10 traceable sources/empty claims refusal, unresolved finding/unsupported verified/critical failure/run mismatch refusal, unsupported verified claim disclosure under Unknowns & limitations, all collected sources referenced (>=10 distinct), and exact C-01/S-02 report event payloads/order. Added BDD `tests/bdd/test_u5_reporting_pdf.py` with real Harness/PostgreSQL full-flow Given/When/Then scenarios for completed-with-limitations report/PDF export and explicit renderer failure.

- [x] **Step 3 — Deepen ReportComposer and PdfExportAdapter in `u5_skeleton.py`.**
  Added eligibility/criteria validation (>=10 distinct provenance-valid dedup keys, non-empty claims, matching run, critical failure refusal, COMPLETED unresolved-finding/unsupported-verified refusal), independent-support check for verified claims, disclosure of unverified claims and source references, citation/reference completeness guard, limitations notice integrity; tightened PDF export report ownership/outcome/exact ordered four non-empty sections/notice/citation existence validation, `get_pdf_export`, safe constants/timeout, explicit failed/succeeded persistence; preserved U5-only `delete_by_run` category order/partial failure/retry/idempotency.

- [x] **Step 4 — Add U5 Vercel-side V2 PDF endpoint/schema mapper and existing renderer V2 branch.**
  Created `u2-research-api/src/report/v2Pdf.ts` (strict Zod `V2PdfRenderRequestSchema`, four unique sections/citation references/CWL notice checks, pure `mapV2ReportToPdfInput` fixed titles/markers/limitations notice/references); added `buildV2PdfDocument`/`renderV2Pdf` to existing `src/report/pdf.ts` reusing `@react-pdf/renderer`, `h`, `pdfSafe`, styles/fonts/x; added `v2ReportPdf` to `src/http/handlers.ts` (constant-time `SBDC_PDF_ADAPTER_SECRET` auth, 2 MiB cap, 400/401/413/422/503 safe envelopes, allowlisted logs, `application/pdf` bytes/Content-Disposition) and dispatch in existing `app/api/[[...path]]/route.ts`; documented secret name in `.env.example`; V1 `/api/report/pdf` unchanged.

- [x] **Step 5 — Add focused deterministic U5 tests (Python unit/BDD and TypeScript Vitest).**
  Added/extended `tests/unit/test_pdf_adapter_boundary.py` (10-source helper, >=10 citations payload assertion, unsafe filename failed, corrupted notice 500, delete partial/retry/idempotent) and `tests/bdd/test_u5_reporting_pdf.py`; added `tests/v2-pdf-route.spec.ts` (8 tests: auth, valid render/log redaction, depth default, malformed/oversized, schema violations, renderer failure/non-PDF, mapper/no-V1 fields, route dispatch + V1 wired) and `tests/v2-pdf-render.spec.ts` (2 tests actual React PDF renderer V2 bytes for CWL/COMPLETED).

- [x] **Step 6 — Run U5 and affected regressions until green; scoped quality checks.**
  Ran U5 Python 30 passed; affected U1/U2 report/PDF/auditor/e2e/deletion regression 55 passed; qualification AT-08 passed; TypeScript U5+V1 PDF 20 passed and full u2-research-api 105 passed with 90.81% line coverage; `npm run typecheck` clean; Python Ruff/Black (`--fast` due host Python 3.11 vs py312 target safety check)/mypy strict clean on changed U5 paths.

- [x] **Step 7 — Environment/build configuration verification.**
  No new dependency, migration, env var name beyond existing `SBDC_PDF_ADAPTER_SECRET`/`SBDC_PDF_RENDERER_URL` documentation, CI workflow, or `u1-shell` UI change. Existing `report`/`report_section`/`pdf_export` schema in `0001_initial.sql` supports U5 constraints; existing V1 PDF routes/tests retained. Prettier/ESLint absent in `u2-research-api` package/config (recorded caveat; strict tsc + Vitest coverage run; configs not weakened).

- [x] **Step 8 — Documentation, summary, manifest, traceability.**
  Wrote `code-summary.md`, `source-manifest.json` listing all U5 application/test paths changed, `traceability.json` mapping all upstream AC/NFR/BR IDs to existing workspace-relative implementation/test files, and this plan/unit-test instructions.

## Verification and Quality Gate Expectations

- **Python U5 scoped suite:** `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_report_composer.py services/research-runtime/tests/unit/test_pdf_adapter_boundary.py services/research-runtime/tests/bdd/test_u5_reporting_pdf.py -q` -> 30 passed.
- **Affected regressions:** `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_auditor_outcomes_report.py services/research-runtime/tests/unit/test_auditor.py services/research-runtime/tests/e2e/test_u1_walking_skeleton_e2e.py services/research-runtime/tests/unit/test_deletion.py -q` -> 55 passed.
- **TypeScript:** `cd u2-research-api && npm run typecheck` clean; `npx vitest run tests/v2-pdf-route.spec.ts tests/v2-pdf-render.spec.ts tests/pdf-route.spec.ts tests/pdf-safe.spec.ts` -> 20 passed; `npm run test:coverage` -> 105 passed, 90.81% lines.
- **Quality:** scoped Ruff/Black/mypy strict on `u5_skeleton.py` and U5 tests; coverage floors/configs unchanged; no new renderer/dependency; V1 `/api/report/pdf` tests remain green.

## Testing Contract

```json
{
  "version": 1,
  "methodology": "bdd",
  "source": "team",
  "ordering": "Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.",
  "scope": "mvp",
  "test_strategy": "standard",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "- **Methodology**: bdd\n- **Methodology evidence**: Behavior-driven development is the affirmed practice: write behavior scenarios first, then the code those scenarios describe.\n- **Ordering**: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.\n- Scope floor: MVP targets 80% line coverage per package, run before merge. The 80 percent MVP floor is the team practice; enforcing it per package is the chosen V2 implementation approach.\n- Tooling for V2: pytest for the Python runtime and Vitest for TypeScript.\n- CI enforcement for V2: CI runs typecheck, tests with the 80 percent line-coverage floor, and lint for changed packages before merge.\n- Tests stay deterministic and network-free, using test doubles instead of external API calls, so the workflow can be tested without external API keys (AT-09)."
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "bdd",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Verify the existing test runner/configuration and record the exact unit-scoped command.",
      "Behavior scenarios - define executable examples for the observable feature slice before implementation.",
      "Feature slice - implement the required data, repository, business, API, and frontend layers.",
      "Behavior scenarios - run the scenarios until they pass.",
      "Feature slice - refactor while the scenarios stay green.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:cc5669516df341649a58284b07fb6a351f98a57bed0bde0b5ed030dd5b0a220c",
  "contract_sha256": "sha256:a97121f7415a80cfdd0660260074d0f71ad4a41e87579aa1d17a86f6735878b5"
}
```
