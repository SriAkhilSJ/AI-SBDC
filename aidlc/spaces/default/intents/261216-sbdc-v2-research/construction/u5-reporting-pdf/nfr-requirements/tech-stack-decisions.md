# Technology Stack Decisions — u5-reporting-pdf

Grounded in U5 `functional-spec.md`, `rules.md`, `requirements.md`, `contract-summary.md` (C-10), and U1/U2 tech baselines.

| Layer | Selection | Version / Constraint | Rationale |
|---|---|---|---|
| Python runtime | Existing U1 FastAPI/LangGraph modular monolith Python 3.12+ | Existing pinned dependencies; no new library | U5 `ReportComposer`/`PdfExportAdapter` live inside `services/research-runtime/app/adapters/u5_skeleton.py`; no separate service. |
| Persistence | Existing PostgreSQL + psycopg 3 `ReportRepository` | Existing migrations `report`, `report_section`, `pdf_export` tables | U5 owns only its three entity tables; no new migration/table/index needed (unique constraints already present). |
| HTTP client (Python) | Existing `httpx` AsyncClient | Existing pinned `httpx==0.28.1` | C-10 HTTPS JSON call with 120 s timeout and shared-secret header; no new HTTP library. |
| Report events | Existing U1 `EventSink`/`RunEvent` | Existing C-01/S-02 payload builders | Emit `report_section_delta`/`report_completed` only through U1 sink; no direct RunEvent SQL. |
| Python tests | Existing pytest/pytest-asyncio/pytest-cov | Existing pinned versions | BDD/unit tests against real PostgreSQL harness; deterministic renderer double only at external renderer boundary. |
| Lint/format/type | Existing Ruff, Black, pinned strict mypy | Existing `pyproject.toml` unchanged | Scoped checks on changed U5 Python paths. |
| Vercel/Next.js | Existing `u2-research-api` Next.js 15 API route + TypeScript strict | Existing dependencies (`next`, `zod`, `@react-pdf/renderer`, `vitest`) | U5 adds `src/report/v2Pdf.ts` (Zod schema/mapper), V2 branch in existing `src/report/pdf.ts`, handler in `src/http/handlers.ts`, dispatch in `app/api/[[...path]]/route.ts`; no new package/dependency. |
| PDF renderer | Existing `@react-pdf/renderer` React PDF renderer | Existing dependency; V2 input branch in `src/report/pdf.ts` | No second renderer/library; V1 `renderPdf`/`buildPdfDocument` and `/api/report/pdf` unchanged; V2 branch reuses `h`, `pdfSafe`, styles, standard fonts. |
| TypeScript tests | Vitest 3.2.7 + v8 coverage | Existing config (lines >=80) | Route/mapper/render tests; no config weakening. |
| Frontend UI | Existing `u1-shell` untouched | Existing 150 KB gzip budget gate | U5 does not modify UI source; U6 owns UI. |
| CI | Existing GitHub Actions workflows | Existing/free runners | Run Python pytest/coverage/Ruff/Black/mypy and TypeScript typecheck/Vitest coverage for changed packages; no new workflow file. |

## Deliberate Simplifications

- No new dependencies, PDF library, queue, cache, object store, telemetry vendor, or secrets beyond existing `SBDC_PDF_ADAPTER_SECRET`/`SBDC_PDF_RENDERER_URL` configuration names.
- The V2 endpoint is stateless and internal-only; Python runtime validates ownership/eligibility before calling.
- Prettier/ESLint are not configured in `u2-research-api` in this checkout; strict `tsc --noEmit` and Vitest coverage are the available TypeScript gates and were run; this caveat does not weaken existing config.

## Quality Gate Mapping

- NFR8.21–NFR8.25 (defined in `quality-requirements.md`) — coverage floors, strict checks, existing CI gates, no new renderer/library, V1 regression kept.
- NFR5.13–NFR5.15 (defined in `testability-requirements.md`) — deterministic keyless/network-free Python and TS tests; BDD scenarios + unit/route/mapper/render tests.
