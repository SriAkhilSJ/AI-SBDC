# Scalability Design — u5-reporting-pdf

Grounded in `nfr-requirements/scalability-requirements.md` (NFR4.32, NFR4.33), `functional-spec.md`, `rules.md`, and U1/U2 single-owner MVP envelope.

## Single-Owner, One-Report-Per-Run Envelope (NFR4.32)

- PostgreSQL `report.run_id UNIQUE` guarantees at most one Report per run; `report_section UNIQUE(report_id, section_type)` plus `ReportRepository.create_report` four-type validation guarantee exactly four sections; `report_section.report_id` is covered by its `UNIQUE (report_id, section_type)` leading index, while `pdf_export.report_id` is unindexed and acceptable only under the bounded single-owner MVP envelope; reads remain bounded to one run.
- No global report/PDF cache, no cross-run history materialization, no background export queue; one active run is already enforced by U1. `compose_report` uses existing run's evidence/claims and returns existing report on repeats; `export_pdf` creates only one `PdfExport` row per explicit user export request (idempotent replay handled by U1 gateway).
- Exports accumulate only within a run until deletion; U5 `delete_by_run` removes all U5 rows for that run; no automatic expiry in MVP as required by FR20.
- Payload growth is bounded: four sections; citations limited to run evidence (dedup by evidence_id); V2 endpoint JSON body capped at 2 MiB; `pdfSafe` bounds glyph handling.

## Bounded Logging and Payload Discipline (NFR4.33)

- `v2ReportPdf` logs fixed scalar fields per request; no report content/citations/URLs/raw run id/secret. Error branches log codes/status only. No new metrics vendor; Python U5 uses existing in-process registry indirectly through U1 runtime.
- PDF renderer document includes at most four section blocks plus evidence reference list bounded by citations; raw_excerpt/metadata rendered only when present in payload.
