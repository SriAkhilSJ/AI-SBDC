# Performance Requirements — u5-reporting-pdf

Grounded in U5 `functional-spec.md` (WF-1–WF-4), `rules.md` (BR1.1–BR5.2), `requirements.md` (NFR3, NFR4, NFR8), `contract-summary.md` (C-09/C-10 120s PDF timeout, timeouts/retries, 2 MiB body limit), and `tech-stack-decisions.md`. Targets are demo-grade acceptance criteria, not production SLOs.

## Performance Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.27 | Local report composition handling latency | For up to 12 collected sources/claims and a deterministic event sink, server-side `compose_report` from audit result/evidence read through durable four-section + events commit is p95 ≤ 500 ms in local/demo PostgreSQL (excluding external provider/PDF latency); idempotent recomposition returns existing report with no new rows/events. | Instrument `compose_report`/harness timing over ≥20 iterations in pytest against local PostgreSQL; assert p95 and no duplicate rows/events; log only allowlisted timing fields. |
| NFR4.28 | PDF export local adapter latency and renderer bound | U5 `export_pdf` validation + payload build + `PdfExport` persistence completes locally with p95 ≤ 500 ms excluding renderer time; renderer call is bounded by a 120 s timeout (one call, no nested retries); an unresponsive/unconfigured renderer fails explicitly within the bound rather than waiting unbounded. | Unit/BDD tests use deterministic renderer double recording `timeout_s == 120.0`; assert no second renderer call on failure; HttpPdfRenderer passes timeout to httpx client; no unbounded wait. |
| NFR4.29 | V2 endpoint validation and renderer reuse | V2 PDF endpoint checks auth, 2 MiB body limit, strict schema, and mapping before invoking the existing `@react-pdf/renderer` V2 branch; invalid/oversized requests reject before rendering; no second renderer/library is loaded; response returns PDF bytes directly. | Vitest route tests assert 401/400/413/422/503 paths never render; mapper test pure transform; render test measures real PDF bytes within test timeout; static review confirms single renderer library. |
| NFR4.30 | Measurement discipline and bounded payloads | Use monotonic durations for logs; allowlisted fields only (`request_id`, `route`, `status`, `duration_ms`, `outcome`, `code`), never raw run IDs, secrets, report content, URLs, or stack traces; report payload bounded by four sections and the run's citations; PDF V2 body ≤ 2 MiB; no uptime/availability/throughput SLO claims. | Sentinel tests assert V2 endpoint logs omit secret and raw run ID; static schema/body-cap tests; docs contain no SLO promise; `payload_count`/citation count bounded by run evidence. |
| NFR4.31 | Report/export scale envelope | At most one Report per run, exactly four ReportSections, one active run envelope inherited from U1; PDF exports per run bounded by explicit user exports and removed with run deletion; reads are indexed by `report.run_id`/`report_id`; no global report cache or history materialization. | PostgreSQL constraints/unique report run_id and repository tests; delete tests confirm rows removed; code review confirms no cross-run/global cache; no throughput scaling SLO claimed. |

## Measurement Method

- Timing is monotonic wall-clock in tests/harness; external LLM/web/PDF renderer latency is excluded from local handling targets and bounded separately by ProviderGateway/ResearchTooling/C-10 timeout.
- Renderer latency is not promised; the contract bound is the 120 s server-side timeout within the existing 150 s client abort.
