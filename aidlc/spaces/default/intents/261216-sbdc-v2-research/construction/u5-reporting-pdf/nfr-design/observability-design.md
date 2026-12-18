# Observability Design — u5-reporting-pdf

Grounded in `nfr-requirements/observability-requirements.md` (NFR7.16–NFR7.19), `functional-spec.md`, `rules.md`, `contract-summary.md` (C-01/S-02, V2 error envelope), and U1/U2 observability designs.

## Structured Logging Design (NFR7.16, NFR7.19)

- V2 endpoint `v2ReportPdf` logs JSON via existing `logLine`:
  - request family on 200: `request_id`, `route="/api/v2/report/pdf"`, `status=200`, `duration_ms`, `outcome="pdf_rendered_v2"`.
  - request family on 401/400/413/422: same fields with status and outcome (`unauthorized_caller`/`validation`).
  - error family on 503: `request_id`, `route`, `code="pdf_unavailable"`, `status=503`, `duration_ms`, `outcome="pdf_render_failed_v2"`.
- Never logged: `X-SBDC-Internal-Token`, `SBDC_PDF_ADAPTER_SECRET`, raw `run_id`, report/section content, citations, request body, renderer response body, stack traces. Existing logger hashes `run_id` if ever passed; U5 V2 handler does not pass it.
- Python `HttpPdfRenderer` performs no logging of secret/body; U1 SafeLogger handles runtime logs. V1 route handlers/log behavior unchanged.

## Safe Error Handling and Recovery Guidance (NFR7.17)

- V2 endpoint envelopes: `unauthorized_caller` 401 (`retryable:false`), `validation_error` 400/413/422 (`retryable:false`), `pdf_unavailable` 503 (`retryable:true`, `recovery_action:"retry"`), fixed plain-language messages; never echo payload/exception/secret.
- Python U5 errors use existing `AppError`/helpers: `invalid_state` 409, `not_found` 404, `internal_error` 500, `pdf_unavailable` 503 (`retryable:true`, `recovery_action:"retry"`); safe messages only.

## Events, Status, and In-Process Observability (NFR7.18)

- Report composition emits `report_section_delta` ×4 in order `verified_findings`, `estimates`, `assumptions`, `unknowns_limitations` then `report_completed`. Payload fields exactly match `report_section_payload`/`report_completed_payload` builders (C-01/S-02); `limitations_notice` included in `report_completed` only when non-null.
- PdfExport lifecycle persisted `pending -> in_progress -> succeeded|failed`; `list_pdf_exports` and `get_pdf_export` read persisted rows for tests/UI; failed export retained with failed status.
- PdfExport rendering uses `pdfSafe` (WinAnsi mapping/drop) for hostile glyph safety; no new telemetry vendor/env config.

## Verification Design

- Vitest route tests capture `console.log` and assert secret/raw run id absent; response bodies/envelopes scanned for secret; Python tests assert secret absent from `to_envelope`, payload, and output dict; stored RunEvent payloads parsed and order/fields asserted; export list/get statuses asserted for success/failure.
