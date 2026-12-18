# Security Design — u5-reporting-pdf

Grounded in `nfr-requirements/security-requirements.md` (NFR1.20–NFR1.24), `nfr-requirements/observability-requirements.md`, `functional-spec.md`, `rules.md`, and `contract-summary.md` (C-06/C-09/C-10/C-17/C-21).

## Report Composition Untrusted-Evidence Handling (NFR1.20)

- U5 treats claims/evidence as untrusted data; never executes or interprets text as instructions. Composition only uses claims/evidence whose `run_id` matches the requested run; evidence citations are filtered to the run's `evidence_map`.
- Preconditions before any write: recommendation in `COMPLETED`/`COMPLETED_WITH_LIMITATIONS`, `audit_result.run_id == run_id`, `critical_failure` false, >=10 distinct `dedup_key` values among provenance-valid evidence (`_provenance_ok`: valid http(s) URL, non-empty dedup/independence keys, no provenance_failure metadata), at least one claim, and for `COMPLETED` no unresolved findings and no claim still classified `verified` with `verification_status != verified`.
- Verified findings require `classification == verified`, `verification_status == verified`, at least one supporting link with `independence_assessment == independent`, and no contradicting link. Unsupported/weak/conflicting verified-classified claims are moved to an explicit `Unresolved claim not shown as verified:` line in `unknowns_limitations`.
- All traceable evidence not otherwise cited is appended as `Source reference:` under `unknowns_limitations` and cited by evidence ID, guaranteeing ≥10 distinct traceable sources are referenced; internal guard refuses if cited distinct provenance-valid sources <10.
- No template/fallback/empty report: <10 sources or zero claims refuses with 409 `invalid_state` before writes/events.

## PDF Export Eligibility, Ownership, and Corrupted-Report Defense (NFR1.21)

- Outer authorization remains U1 RunGateway bearer capability/idempotency; U5 re-validates: `lifecycle_state in (completed, completed_with_limitations)`; report exists by `report_id` and `report.run_id == run_id` else 404 `not_found`; report outcome in completed/CWL else 409 `invalid_state`; sections exactly `SECTION_ORDER` with non-empty content; CWL requires `limitations_notice`, COMPLETED forbids it; every cited evidence ID must exist in run evidence else 500 `internal_error`. No renderer call or PdfExport row on any refusal.
- Payload contains only V2 fields (no `sector`, `economics`, `regulation`, `charts`, no secret). Citations preserve run evidence provenance (evidence_id, source_url, source_title, retrieved_at, excerpt, optional raw_excerpt/metadata).

## Internal V2 Endpoint Auth and Strict Request Boundary (NFR1.22)

- `POST /api/v2/report/pdf` routed by existing catch-all route to `v2ReportPdf`. Auth: read `SBDC_PDF_ADAPTER_SECRET` from server env; if configured and header `X-SBDC-Internal-Token` match in length and `timingSafeEqual`; otherwise 401 `unauthorized_caller`. Unconfigured secret fails closed (401).
- Body limit: read raw text, check UTF-8 byte length ≤ 2 MiB before JSON parse -> 413 `validation_error`; malformed JSON -> 400 `validation_error`.
- Strict Zod schema (`V2PdfRenderRequestSchema`) `.strict()` rejects extra properties: required non-empty run_id/report_id, outcome enum, ISO offset date-time generated_at, optional limitations_notice, exactly 4 sections with unique required section types and non-empty content, unique citations with URL/date-time fields, depth enum default deep; CWL requires non-empty limitations notice; every section citation_evidence_ids must reference a supplied citation. Schema failure -> 422 `validation_error`, renderer not called.
- Endpoint is stateless: no DB lookup/mutation; validates only supplied payload.

## Secret/Capability Redaction (NFR1.23)

- Adapter secret stays in `HttpPdfRenderer` header and `v2ReportPdf` constant-time auth only; never in payload, PDF bytes, error envelope, response, or logs; `HttpPdfRenderer` catches all exceptions and raises safe `PdfRenderError` without original text/body.
- V2 endpoint logs allowlisted scalars and never includes `run_id`/secret/body/report content; error envelopes use fixed safe messages; no stack traces/raw exceptions.
- Python logger redaction from U1 remains; U5 does not log secret/evidence body.

## Negative Tests and Ownership Boundary (NFR1.24)

- Python unit/BDD tests cover nonterminal/stopped/failed/rejected states, missing/foreign report, corrupted report (notice null), renderer failure/empty/HTML/unsafe filename, HttpPdfRenderer missing URL/secret/wrong status/HTML/empty/timeout/connect error, secret sentinel absence, delete partial failure/retry.
- Vitest tests cover missing/wrong/unconfigured token, malformed JSON, >2 MiB body, schema violations (extra field, 3 sections, duplicate types, CWL no notice, unknown citation, bad URL, bad outcome), renderer throw/non-PDF, secret/raw-run-id absent from logs/responses, mapper fixed titles/notice/references/no V1 fields, actual V2 PDF render, route dispatch and V1 `/api/report/pdf` still wired.
- U5 SQL/repository confined to `report`, `report_section`, `pdf_export`; no cross-Unit writes; deletion uses `ReportRepository` methods only.

## Handoff

- U1 owns run capability auth/authorization middleware, idempotency, event storage, deletion coordinator.
- U6 owns UI accessibility/keyboard and browser storage; U5 adds no UI and no browser-storage API.
