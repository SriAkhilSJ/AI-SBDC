# Logical Components — u5-reporting-pdf

Grounded in `functional-spec.md`, `entities.md`, `nfr-requirements/*`, `nfr-design-questions.md` (Q1 = A), `contract-summary.md` (C-06, C-09, C-10, C-17, C-21), and `components.md`.

## Purpose and Boundary

U5 is an embedded module in the single U1 Python runtime (`services/research-runtime/app/adapters/u5_skeleton.py` + existing `ReportRepository` in `persistence/repositories.py`) and the U5-owned Vercel-side V2 PDF endpoint/schema mapper in existing `u2-research-api`. It owns `Report`/`ReportSection`/`PdfExport` and PDF composition/export; it reads U3 evidence/claims through `EvidenceReadPort`, consumes U4 `AuditResult`, and calls the existing React PDF renderer through `u2-research-api`. No new service, database, queue, cache, PDF library, or frontend UI is introduced.

## Logical Component Inventory

| Logical component | Type / module role | Owns / access | Depends on | Key NFR patterns |
|---|---|---|---|---|
| `ReportComposer` (`U5ReportService.compose_report`) | U5 use-case in U1 Python runtime | Validates criteria; groups run claims/evidence into four ordered sections; builds citations/limitations notice/references; persists Report+sections via `ReportRepository`; emits `report_section_delta`/`report_completed` via U1 EventSink | U3 `EvidenceReadPort`/`get_evidence_summary`, U4 `AuditResult`, `ReportRepository`, U1 EventSink, U1 transaction context | NFR1.20 untrusted/evidence correctness; NFR4.27 bounded local handling; NFR2.19 atomic durable writes/idempotency |
| `PdfExportAdapter` (`U5ReportService.export_pdf`, `PdfRenderer` protocol, `HttpPdfRenderer`, `UnavailablePdfRenderer`) | U5 adapter/service in Python runtime | Re-validates lifecycle/ownership/outcome/sections/notice/citations; builds V2 payload without V1 fields; persists `PdfExport` lifecycle; calls C-10 endpoint with secret header/120s timeout; maps failures to safe `pdf_unavailable`; exposes list/get exports | U3 evidence read, `ReportRepository`, `SBDC_PDF_RENDERER_URL`/`SBDC_PDF_ADAPTER_SECRET` (existing config), httpx, U1 gateway | NFR1.21/1.23 ownership/auth/redaction; NFR3.12/3.13 bounded explicit failures; NFR2.21 no false success |
| `ReportRepository` (existing U1 skeleton adapter, U5-owned tables) | Persistence adapter | Tables `report`, `report_section`, `pdf_export` only; create_report (exact four types), get_report_by_run/by_id (canonical order), create/update/get/list PdfExport, run-scoped delete methods | U1 PostgreSQL pool/transaction context | NFR2.19 durable constraints; NFR2.20 deletion; NFR4.31 one-report-per-run; NFR4.32 bounded envelope |
| `U5 delete_by_run` | U5 deletion port (C-21) | Deletes only U5 `pdf_exports`, `report_sections`, `report` rows in FK-safe order; returns shared `DeletionResult` with partial failure/error; retry/idempotent | `ReportRepository`, U1 deletion coordinator | NFR2.20/NFR1.24 partial honesty, no cross-Unit deletes |
| V2 PDF endpoint handler (`u2-research-api/src/http/handlers.ts#v2ReportPdf`) | Vercel-side HTTP boundary (C-10) | Constant-time `X-SBDC-Internal-Token` auth; 2 MiB cap; strict Zod validation; stateless; calls `renderV2Pdf`; returns `application/pdf` bytes or safe V2 error envelope; allowlisted logs | `src/report/v2Pdf.ts` schema/mapper, `src/report/pdf.ts` `renderV2Pdf`, existing logger/envelope | NFR1.22 endpoint auth/strict boundary; NFR7.16/7.17 safe logs/errors; NFR4.29 renderer reuse |
| V2 schema/mapper (`u2-research-api/src/report/v2Pdf.ts`) | Pure validation/mapping module | `V2PdfRenderRequestSchema` strict Zod schema (four unique sections, citations uniqueness/reference checks, CWL notice requirement, non-empty content); `mapV2ReportToPdfInput` maps to fixed titles, citation markers, limitations notice, evidence references; no V1 fields | zod | NFR1.22 strict validation; NFR4.29 bounded mapping; NFR1.23 no V1/secret leakage |
| React PDF renderer V2 branch (`u2-research-api/src/report/pdf.ts#buildV2PdfDocument/renderV2Pdf`) | Preserved renderer extension | Reuses existing `@react-pdf/renderer`, `h`, `pdfSafe`, styles, `ensureStdFonts`, `renderToBuffer`; renders title/outcome/depth, limitations notice box above sections, four section titles/content/markers, Evidence references appendix; V1 `renderPdf`/`buildPdfDocument` unchanged | Existing `@react-pdf/renderer` and V1 PDF module | NFR8.25 no second renderer/V1 dependency; NFR4.29/7.19 PDF output, hostile glyph safety |
| Route dispatch (`u2-research-api/app/api/[[...path]]/route.ts`) | Existing Next.js catch-all API route | Routes `POST /api/v2/report/pdf` to `v2ReportPdf`; leaves `/api/report/pdf` and `/api/runs/:runId/pdf` V1 handlers intact | `src/http/handlers.ts` | NFR8.25 V1 preserved; NFR1.22 internal route |

## External/Shared Boundaries Consumed (Not Owned)

U3 `EvidenceReadPort` (claims/evidence/links/summary), U4 `AuditResult`, U1 RunGateway/EventSink/transaction/deletion coordinator, existing `SBDC_PDF_ADAPTER_SECRET`/`SBDC_PDF_RENDERER_URL` config, Vercel Next.js app + existing React PDF renderer, PostgreSQL `report`/`report_section`/`pdf_export` tables. U6 owns UI rendering/Export PDF button/keyboard; U7 owns AT harness/CI.

## Failure Domains and Blast Radius

- Per-run report/PDF failures affect only the targeted run: invalid criteria -> 409 no rows; renderer failure -> failed export row + 503 retryable, run remains completed; deletion partial failure -> U5 remaining categories reported to U1 coordinator and retryable. No global caches/queues; secret never exposed; endpoint stateless failure returns safe envelope and isolated per request.

## Infrastructure Handoff

- No new infrastructure: existing Python runtime/PostgreSQL, existing Vercel Next.js deployment, existing `SBDC_PDF_ADAPTER_SECRET`/`SBDC_PDF_RENDERER_URL` documented env names, existing `/api/v2/report/pdf` route dispatch and V1 endpoints preserved. No migration added (`migrations/0001_initial.sql` already defines `report`, `report_section`, `pdf_export`).
