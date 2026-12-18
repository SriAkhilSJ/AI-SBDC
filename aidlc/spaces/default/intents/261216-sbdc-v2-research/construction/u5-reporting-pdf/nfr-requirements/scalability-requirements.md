# Scalability Requirements — u5-reporting-pdf

Grounded in U5 `functional-spec.md`, `rules.md`, `requirements.md` (NFR4, FR16, FR20), and `contract-summary.md` (C-10 2 MiB payload limit, single-owner MVP, retention until deletion).

## Scalability Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.32 | Single-report-per-run and bounded report/PDF envelope | Exactly one Report per run and four ReportSection rows per Report (PostgreSQL unique constraints and repository validation); reports read by indexed `run_id`/`report_id`; citations bounded to run evidence; PDF payload strictly bounded by 2 MiB V2 endpoint cap and four sections; no global report/PDF cache, no cross-run materialization; exports retained until run deletion, no automatic expiry in MVP. | Repository/migration tests assert unique report run_id and four sections; delete tests assert U5 rows removed with run; Vitest 413 body-cap test; code review confirms no cache/global store; no claim of horizontal scaling or throughput SLO. |
| NFR4.33 | Bounded logging/metrics and payload size discipline | Logs are per-request allowlisted JSON scalars with bounded duration/status/outcome fields; report/PDF endpoints never log full report content, citation lists, raw run IDs, or secrets; citation/source text in PDFs is bounded/passed through pdfSafe to avoid renderer crashes from hostile glyphs or large payloads. | Sentinel/log-capture tests, 2 MiB limit test, hostile-glyph V2 render test; static review of log calls in `v2ReportPdf`/`HttpPdfRenderer`; no metrics labels containing user content. |
