# Unit Test Instructions — u5-reporting-pdf

## Testing Contract and Scope

- **Methodology / ordering:** BDD scenario-first (`Methodology: bdd`; `Ordering: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite`). Tests use Given/When/Then names/docstrings and carry AC/FR/NFR/BR IDs they exercise.
- **Strategy:** Standard — unit tests per logical component plus key-boundary integration/BDD scenarios and security/redaction, failure, deletion, idempotency coverage.
- **Scope floor:** MVP >=80% line coverage per package via pytest-cov (`services/research-runtime/app`) and Vitest v8 lines (`u2-research-api/src`); CI/Build and Test enforces thresholds; never lower thresholds or skip tests.
- **Determinism:** network-free, no API keys. External boundaries only are doubled: LLM/web provider doubles in existing Harness, deterministic PDF renderer double in Python; Vitest mocks renderer for endpoint glue tests and separately runs the real local React PDF renderer for V2 bytes. PostgreSQL is real (ephemeral test schema/database). No live Vercel/network calls.
- **U5 scope:** Python runtime module `services/research-runtime/app/adapters/u5_skeleton.py` (+ U5 tests) and Vercel-side `u2-research-api` V2 endpoint/schema mapper/renderer branch (+ Vitest tests). V1 `/api/report/pdf` behavior preserved.

## Prerequisites

- Python 3.12+ theoretically per `pyproject.toml`; verified on host Python 3.11.9 with installed pinned packages (`pytest`, `pytest-asyncio`, `pytest-cov`, `httpx`, `psycopg`).
- PostgreSQL 16+ reachable at `SBDC_TEST_DATABASE_URL` (shared temp PostgreSQL 17 at `postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test` in this environment; do not stop shared instance).
- Node.js + existing `u2-research-api/node_modules` installed; no new packages needed.
- Test-only sentinel secret for V2 endpoint (`process.env.SBDC_PDF_ADAPTER_SECRET`) set inside Vitest tests; no committed secrets.

## Exact Run Commands (run as written from workspace root unless noted)

- **Python test runner readiness / U5 baseline:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_report_composer.py services/research-runtime/tests/unit/test_pdf_adapter_boundary.py -q`
- **U5 BDD scenarios:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_u5_reporting_pdf.py -q`
- **U5 unit tests:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_report_composer.py services/research-runtime/tests/unit/test_pdf_adapter_boundary.py -q`
- **U5 unit-scoped combined suite (Build and Test executes as recorded):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_report_composer.py services/research-runtime/tests/unit/test_pdf_adapter_boundary.py services/research-runtime/tests/bdd/test_u5_reporting_pdf.py -q`
- **Affected existing U1/U2 report/PDF/auditor/deletion regression checks:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_auditor_outcomes_report.py services/research-runtime/tests/unit/test_auditor.py services/research-runtime/tests/e2e/test_u1_walking_skeleton_e2e.py services/research-runtime/tests/unit/test_deletion.py -q`
- **U5 scoped Python lint/format/typecheck (changed U5 Python files only):**
  - `python -m ruff check services/research-runtime/app/adapters/u5_skeleton.py services/research-runtime/tests/unit/test_report_composer.py services/research-runtime/tests/unit/test_pdf_adapter_boundary.py services/research-runtime/tests/bdd/test_u5_reporting_pdf.py`
  - `python -m black --check --fast services/research-runtime/app/adapters/u5_skeleton.py services/research-runtime/tests/unit/test_report_composer.py services/research-runtime/tests/unit/test_pdf_adapter_boundary.py services/research-runtime/tests/bdd/test_u5_reporting_pdf.py`
  - `python -m mypy --config-file services/research-runtime/pyproject.toml services/research-runtime/app/adapters/u5_skeleton.py`
- **TypeScript U5 + V1 PDF tests (from workspace root):**
  `cd u2-research-api; npx vitest run tests/v2-pdf-route.spec.ts tests/v2-pdf-render.spec.ts tests/pdf-route.spec.ts tests/pdf-safe.spec.ts`
- **TypeScript typecheck and full coverage gate:**
  `cd u2-research-api; npm run typecheck`
  `cd u2-research-api; npm run test:coverage`
- **Full Python suite coverage floor (Build and Test, not U5 unit-scoped judgment):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests --cov=services/research-runtime/app --cov-report=term-missing --cov-fail-under=80 -q`

## Expected Coverage Targets

- `services/research-runtime/app` >=80% lines via pytest-cov; U5 `u5_skeleton.py` measured 95% lines / 95% statements in full-suite run; U5 tests cover criteria refusals, verified/disclosure/references, event payload/order, ownership/eligibility/corruption, renderer failures/unsafe outputs, HttpPdfRenderer errors/secret redaction, partial/retry deletion.
- `u2-research-api/src` >=80% lines via Vitest coverage; measured full package 90.81% lines (handlers 84.35%, pdf 92.26%, v2Pdf 93.52%). New V2 files covered by route/mapper/render tests. Never lower thresholds.

## Test Organization and Volume

- **Python unit (`tests/unit/test_report_composer.py`):** 9 tests (4 original deepened + 5 new) covering four ordered sections/citations/limitations, completed honest empty categories, idempotency, stopped/failed refusal, run-evidence citation filtering/worker limitations, <10 sources/empty refusal, unresolved/critical/mismatch refusal, unsupported claim disclosure + all sources referenced, exact C-01/S-02 event payload/order.
- **Python unit (`tests/unit/test_pdf_adapter_boundary.py`):** 10 original+added tests (success V2 payload/no V1 fields/>=10 citations/get export, CWL notice, ineligible lifecycle matrix 9 params, missing/foreign 404, renderer failure 503 failed status, invalid output, unsafe filename, corrupted notice 500, delete partial/retry/idempotent, unavailable/HttpPdfRenderer secret/error cases).
- **Python BDD (`tests/bdd/test_u5_reporting_pdf.py`):** 2 real Harness/PostgreSQL Given/When/Then scenarios — completed-with-limitations full flow report/events/PDF export; renderer down -> explicit 503/failed status/no false success/ineligible export refusal.
- **TypeScript (`tests/v2-pdf-route.spec.ts`):** 8 tests — auth 401 variants/unconfigured/no render, valid 200 PDF/log redaction, depth default deep, 400 malformed + 413 >2MiB, 422 schema violations matrix, 503 throw/non-PDF envelope, mapper fixed titles/markers/notice/refs/no V1 fields, catch-all route dispatch + V1 route wired.
- **TypeScript (`tests/v2-pdf-render.spec.ts`):** 2 tests — real `renderV2Pdf` produces `%PDF-` bytes for CWL (notice) and COMPLETED (no notice) with hostile glyph content.
- **Existing V1 PDF tests retain:** `pdf-route.spec.ts`, `pdf-safe.spec.ts`, `pdf.scenarios.spec.ts`, `integration/pdf.int.spec.ts` remain green.
- **Volume:** Standard satisfied by 21 Python U5 unit/BDD tests (incl. parametrized) + 10 TypeScript V2 tests plus existing V1/regression coverage.

## Mocking / Stubbing Guidance

- Python: replace only external renderer boundary in U5 tests (`DeterministicPdfRenderer`, custom Empty/Unsafe renderer) and fake `httpx.AsyncClient` for HttpPdfRenderer; use real PostgreSQL/U3/U4/U5/ReportRepository/EventSink. Monkeypatch only a repository delete method to inject partial deletion failure.
- TypeScript: mock `@/report/pdf` (`renderV2Pdf`) for route validation/log/failure tests; separately exercise real `renderV2Pdf` locally. Seed sentinel `SBDC_PDF_ADAPTER_SECRET`, raw run id, and console capture for redaction tests; never call live Vercel/network.
- Existing U1/U2 harness doubles (ScriptedProvider/ScriptedWebTransport/DeterministicPdfRenderer/FakeClock) remain unchanged.

## Test Data Management

- Each test uses existing fixture ephemeral PostgreSQL schema and clean truncate between tests; unique run tokens via `create_run_token`; no reliance on leftover data. For U5 unit tests seed 10 distinct provenance-valid evidence records via U3 registry (and claims as needed); for completion refusal tests seed 9 or empty. No randomized/unseeded data or live credentials.

## Failure Diagnostics and Guardrails

- Assert safe V2 envelopes/status/codes/recovery_action and absence of secrets/raw run IDs/stack traces/body echoes; assert persisted rows/statuses and stored event payload JSON; never mark tests skipped/xfail or weaken thresholds. If environment lacks PostgreSQL, record explicit failure rather than false success.
