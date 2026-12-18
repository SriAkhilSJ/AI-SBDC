# Reliability Design — u5-reporting-pdf

Grounded in `nfr-requirements/reliability-requirements.md` (NFR2.19–NFR2.22, NFR3.12–NFR3.13), `functional-spec.md`, `rules.md`, and `contract-summary.md` (C-09/C-10/C-17/C-21).

## Atomic Report Persistence and Idempotency (NFR2.19, NFR2.22)

- `compose_report` first checks `ReportRepository.get_report_by_run`; if present returns persisted Report (no duplicate rows/events). New composition opens `db.transaction()` (nested savepoint when called inside U1's finalize transaction), inserts Report via `create_report` (validates exactly four required section types), inserts four sections, appends four `report_section_delta` payloads in fixed order and one `report_completed` payload; any exception rolls back rows and events. Report/PDF state is only in PostgreSQL through U5's repository; no in-memory production state.
- `PdfExport` lifecycle persists `pending` at row creation, `in_progress` before renderer call, `succeeded` only after output validation, `failed` on any error/invalid output/unsafe filename. `update_pdf_export_status` failures propagate as safe errors rather than false success.
- Existing U1 gateway idempotency caches successful PDF response bytes/filename per `(exportReportPdf, run, Idempotency-Key)`; U5 does not cache bytes. Restart loads report/export rows from PostgreSQL.

## Partial Deletion Honesty and Retry (NFR2.20)

- `U5ReportService.delete_by_run` iterates categories `pdf_exports`, `report_sections`, `report`; each runs `ReportRepository.delete_*` inside `db.transaction()` (savepoint semantics via ambient connection), catches exceptions per category, appends category to `remaining_categories` on failure, and returns `DeletionResult(unit="U5-ReportComposer", deleted_categories, remaining_categories, complete=not remaining, error=...)`. Missing rows are idempotent success. Partial failure leaves remaining rows for retry; coordinator (U1) blocks run work and returns 503 `deletion_incomplete`.

## Renderer Failure and Protocol Mapping (NFR2.21, NFR3.12, NFR3.13)

- `PdfRenderer` protocol accepts payload + timeout_s default 120.0. `HttpPdfRenderer`: missing url/secret -> immediate `PdfRenderError`; one `httpx.AsyncClient(timeout=timeout_s)` POST with `X-SBDC-Internal-Token` and JSON payload; any exception -> safe `PdfRenderError`; non-200, non-`application/pdf`, or empty content -> safe `PdfRenderError`; filename parsed from Content-Disposition only when safe (no `/` or `\`), else default.
- `export_pdf` catches any renderer exception -> persists failed -> raises AppError `pdf_unavailable` 503 retryable true recovery_action retry; validates output is non-empty bytes, content_type `application/pdf`, safe filename else same failure path. No nested retries in U5.
- V2 endpoint: auth -> body cap -> JSON parse -> schema parse -> one `renderV2Pdf` call -> verify bytes start `%PDF-` -> 200 bytes with safe headers; renderer throw/non-PDF -> 503 `pdf_unavailable` retryable true recovery_action retry, never HTML/false success. V1 `/api/report/pdf` path unchanged.

## Deterministic/Test-Observable Failure Paths

- Tests inject failing/empty/unsafe renderer doubles at the external renderer boundary, fake httpx client for HttpPdfRenderer, monkeypatch one repository delete for partial failure, and Vitest mock/actual renderer for endpoint/route/mapper; all keyless and network-free.
