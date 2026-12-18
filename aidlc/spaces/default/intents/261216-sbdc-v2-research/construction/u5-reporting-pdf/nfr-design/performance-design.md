# Performance Design — u5-reporting-pdf

Grounded in `nfr-requirements/performance-requirements.md` (NFR4.27–NFR4.31), `functional-spec.md`, `rules.md`, `contract-summary.md` (C-09/C-10), and `nfr-design-questions.md` (Q1 = A).

## Report Composition Request Path (NFR4.27)

- `compose_report` performs bounded in-memory grouping of claims/evidence/links returned by U3 `EvidenceReadPort` (one read per collection, no N+1 DB queries); validates >=10 distinct traceable source keys and builds four sections/citations in one pass over claims and links.
- Writes `Report` + four `ReportSection` rows via `ReportRepository.create_report` inside the caller's existing U1 transaction/savepoint (no extra round trips beyond inserts + four event appends); `ReportRepository` orders sections in memory after one `SELECT` by `report_id`, not per-section queries.
- Idempotent recompose checks `get_report_by_run` first and returns existing report with zero writes/events.
- Target: p95 ≤ 500 ms local PostgreSQL over ≥20 iterations; no report cache/global materialization.

## PDF Export Request Path and Renderer Bound (NFR4.28, NFR4.29)

- `export_pdf` validates lifecycle/ownership/outcome/sections/notice/citations with bounded reads (`get_report_by_id` + `get_report_evidence`) and builds the V2 payload once; persists `PdfExport` pending/in_progress/succeeded/failed with short status updates.
- `HttpPdfRenderer.render(payload, timeout_s=120.0)` creates one `httpx.AsyncClient(timeout=120.0)` and one POST; no retry/backoff loop in U5. Missing URL/secret fails immediately before network I/O.
- Target: local adapter overhead p95 ≤ 500 ms excluding renderer; total PDF request bounded by 120 s server-side timeout inside existing 150 s client abort.
- Vercel V2 endpoint does constant-time secret comparison, byte-length body check (≤2 MiB) before JSON parse, strict Zod parse/mapping, then calls existing `renderV2Pdf` once; invalid/oversized requests do not invoke renderer.

## Measurement Discipline (NFR4.30, NFR4.31)

- V2 endpoint logs per-request fields only: `request_id`, `route` (`/api/v2/report/pdf`), `status`, `duration_ms` (monotonic wall-clock difference), `outcome`, optional `code`; no `run_id` field, no report content, no secret.
- Python U5 relies on existing U1 in-process timings/metrics; no new telemetry vendor/config; no SLA/SLO claims.
- Report/PDF payload bounded: one report/run, four sections, citations bounded by run evidence, V2 body cap 2 MiB; PDF renderer uses `pdfSafe` to keep text WinAnsi-safe and avoid hostile glyph crashes.
