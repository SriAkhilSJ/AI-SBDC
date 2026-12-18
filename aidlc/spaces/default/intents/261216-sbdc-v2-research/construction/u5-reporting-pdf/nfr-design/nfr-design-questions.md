# NFR Design Questions — u5-reporting-pdf

## Context and Scope

- **Unit:** `u5-reporting-pdf` (embedded Python runtime module + Vercel-side V2 PDF endpoint/mapper; depends on U3/U4).
- **Inputs:** U5 `nfr-requirements/` (NFR1.20–1.24, NFR2.19–2.22, NFR3.12–3.13, NFR4.27–4.33, NFR5.13–5.15, NFR7.16–7.19, NFR8.21–8.25), `functional-design/`, `contract-summary.md` (C-06/C-09/C-10/C-17/C-21), and U1/U2 NFR design baselines.
- **Settled (not re-asked):** existing Python/PostgreSQL runtime, existing `@react-pdf/renderer` on Vercel, deterministic doubles at external boundaries, no new infrastructure, no SLO claims, no new dependency/config beyond existing `SBDC_PDF_ADAPTER_SECRET`/`SBDC_PDF_RENDERER_URL`.

## Q1. [architect] How should U5 compose report writes/events and PDF export persistence with U1, and how should the V2 endpoint map to the existing renderer?

Context: U1 owns the finalize transaction and deletion coordinator; U5 owns report/section/export tables and the Vercel V2 endpoint. U5 must guarantee atomic report+events, idempotent recompose, explicit export failure, and reuse the existing React PDF renderer without V1 template dependency.

A. Reuse U1's ambient transaction through `ReportRepository.create_report` for Report + four ordered sections + four `report_section_delta` + one `report_completed` (rollback on failure; existing report returns immediately without writes/events); persist PdfExport lifecycle in short repository updates before/after one 120s renderer HTTP call; `delete_by_run` deletes only `pdf_exports`->`report_sections`->`report` per category with `DeletionResult` partial/retry. On Vercel, add `v2ReportPdf` to existing handler/catch-all route, strict Zod schema/mapper in `src/report/v2Pdf.ts`, and a V2 branch (`buildV2PdfDocument`/`renderV2Pdf`) in existing `src/report/pdf.ts` reusing current `@react-pdf/renderer` primitives/styles/`pdfSafe`; V1 routes/renderer unchanged. (Recommended)
B. Write Report sections as separate autocommit statements and rely on client retries to repair partial reports.
C. Create a second Vercel route file/microservice and a new PDF library.
D. Have the Vercel endpoint perform DB lookups/ownership checks instead of the Python adapter.

[Answer]: A. Reuse U1 ambient transaction for atomic Report+four sections+events (idempotent existing report, rollback on failure), persist PdfExport lifecycle around one 120s renderer call, and delete only U5 rows in `pdf_exports`->`report_sections`->`report` order with partial/retry DeletionResult; add `v2ReportPdf` to existing handler/catch-all route with strict Zod schema/mapper in `src/report/v2Pdf.ts` and V2 rendering branch in existing `src/report/pdf.ts` reusing `@react-pdf/renderer`/styles/`pdfSafe`, leaving V1 routes unchanged and stateless. [2026-12-17T00:05:00Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
