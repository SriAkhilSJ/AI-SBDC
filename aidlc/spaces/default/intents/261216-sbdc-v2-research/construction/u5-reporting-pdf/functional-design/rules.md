# Business Rules — u5-reporting-pdf

Grounded in `requirements.md` (FR10, FR11, FR15, FR20, FR22), `stories.md` (US3.4, US3.5, US3.6 and U5 contributions to US2.1, US3.1, US4.1, US4.4, US4.6), `contract-summary.md` (C-06, C-09, C-10, C-17, C-21, Contract Completeness item 6), `unit-of-work.md`, and answered `functional-design-questions.md` (Q1–Q3 = A).

```yaml
rules:
  - id: BR1.1
    statement: A report may be composed only for COMPLETED or COMPLETED_WITH_LIMITATIONS with at least 10 distinct traceable evidence sources and non-empty claims.
    category: validation
    applies_to: ReportComposer.compose_report, Report, ReportSection
    trigger: U1 invokes compose_report(run_id, audit_result, event_sink) after the Auditor recommends a completed outcome.
    logic: >-
      Refuse composition with 409 invalid_state for stopped/failed/other recommendations, a mismatched run_id, critical_failure, fewer
      than 10 distinct provenance-valid source dedup_keys, or no claims. Never fabricate a template/empty/fallback report.
    violation_behavior: Raise safe invalid_state; persist no Report/ReportSection rows and emit no report events.
    source: [FR10, FR11]

  - id: BR1.2
    statement: Stopped, failed, rejected, and nonterminal runs never receive a report or PDF.
    category: constraint
    applies_to: compose_report, export_pdf, PdfExport
    trigger: A report composition or PDF export is requested for an ineligible run/report outcome.
    logic: >-
      compose_report accepts only completed recommendations. export_pdf accepts only lifecycle_state completed/completed_with_limitations and
      report outcome COMPLETED/COMPLETED_WITH_LIMITATIONS; any other state/outcome raises 409 invalid_state before renderer call or PdfExport row.
    violation_behavior: 409 invalid_state; no rows created; renderer never called.
    source: [FR10, FR15, FR22]

  - id: BR1.3
    statement: Report integrity never hides unresolved material gaps; COMPLETED cannot contain unresolved findings or unsupported verified claims, and COMPLETED_WITH_LIMITATIONS must carry its limitations notice.
    category: policy
    applies_to: ReportComposition, limitations_notice
    trigger: Composition validates audit_result, claims, findings, and outcome.
    logic: >-
      Refuse COMPLETED when unresolved findings exist or a claim still classified verified has verification_status != verified. For
      COMPLETED_WITH_LIMITATIONS set the fixed prominent limitations_notice; refuse composition/export when the notice is missing.
      Estimates/assumptions/unknowns explicitly classified with basis remain disclosed in their sections in either completed outcome.
    violation_behavior: Refuse composition (invalid_state) or treat corrupted report export as internal_error 500; never mislabel or hide gaps.
    source: [FR10, FR11, FR22]

  - id: BR1.4
    statement: Only verified claims with supporting run evidence appear under Verified findings; unsupported claims are never promoted to verified and are disclosed under Unknowns & limitations.
    category: policy
    applies_to: verified_findings, estimates, assumptions, unknowns_limitations
    trigger: ReportComposer groups run claims into the four fixed sections.
    logic: >-
      A claim belongs in verified_findings only when classification == verified, verification_status == verified, at least one
      supports link to run evidence exists with an independent assessment, and no contradicts link exists. Unsupported/weak/conflicting
      verified-classified claims are excluded from verified_findings and listed under unknowns_limitations as unresolved claims not shown as
      verified; findings/gaps/conflicts/worker limitations are disclosed there too.
    violation_behavior: Never include unsupported claim text in verified_findings; disclose it in unknowns_limitations.
    source: [FR9, FR11]

  - id: BR2.1
    statement: Reports contain exactly four ordered sections with citations tied to run evidence and reference all collected traceable sources (>=10 distinct sources).
    category: format
    applies_to: Report, ReportSection, report events, V2 PDF payload
    trigger: ReportComposer builds section content and citations.
    logic: >-
      Persist exactly four sections in fixed order verified_findings, estimates, assumptions, unknowns_limitations with fixed display
      titles (Verified findings, Estimates, Assumptions, Unknowns & limitations). Citations reference only authorized run evidence IDs;
      compact [Citations: ...]/[Evidence: ...] markers tie claims to evidence; traceable evidence not cited by a claim is appended as
      Source reference entries under unknowns_limitations with its evidence ID. Refuse composition if fewer than 10 distinct traceable
      sources are referenced.
    violation_behavior: Refuse composition or roll back transaction; never create a partial/empty/template report.
    source: [FR11]

  - id: BR2.2
    statement: Report composition is idempotent and atomically persists Report + four sections + exact C-01/S-02 report events.
    category: concurrency
    applies_to: compose_report, ReportRepository, EventSink
    trigger: Report is composed for a run (first time or retry/recomposition).
    logic: >-
      If a Report already exists for run_id, return it without new rows/events. Otherwise in one transaction persist Report and four
      sections, emit exactly four report_section_delta payloads (report_id, section_id, section_type, content_delta, citation_evidence_ids)
      in section order, then one report_completed payload (report_id, outcome, generated_at, sections, optional limitations_notice).
      Any failure rolls back the whole write/event batch.
    violation_behavior: Roll back; no duplicate rows/events; never emit report_completed before sections.
    source: [FR13, FR16, FR17]

  - id: BR3.1
    statement: The Python PdfExportAdapter exports only eligible reports by calling the internal Vercel-side V2 PDF endpoint with the shared secret and a V2-only payload.
    category: integration
    applies_to: export_pdf, HttpPdfRenderer, C-10 endpoint
    trigger: U1 RunGateway invokes U5 export_pdf for a completed run/report.
    logic: >-
      Re-validate lifecycle_state and report ownership (report exists and report.run_id == run_id; otherwise 404 not_found), report
      outcome and exact four-section content; build payload {run_id, report_id, outcome, generated_at, sections, citations, depth,
      optional limitations_notice} with citations (evidence_id, source_url, source_title, retrieved_at, excerpt, optional raw_excerpt,
      metadata) and no V1 fields (sector, economics, regulation, charts); POST with X-SBDC-Internal-Token from
      SBDC_PDF_ADAPTER_SECRET and 120s timeout; no nested retries.
    violation_behavior: 404/409/500/503 explicit safe error; no renderer call or false success bytes/false success status.
    source: [FR15]

  - id: BR3.2
    statement: The Vercel-side V2 endpoint maps the V2 payload through the existing React PDF renderer V2 branch with fixed section titles, prominent limitations notice, and evidence references, without V1 template dependency.
    category: integration
    applies_to: u2-research-api v2ReportPdf, renderV2Pdf, buildV2PdfDocument
    trigger: Internal POST /api/v2/report/pdf with valid token and V2 payload.
    logic: >-
      Require shared secret header (401 unauthorized_caller otherwise), enforce 2 MiB JSON body limit (413), strict zod schema
      (400 malformed JSON / 422 validation errors, additionalProperties false, exactly four unique section types, CWL notice required),
      map verified_findings/estimates/assumptions/unknowns_limitations to fixed titles, render limitations_notice prominently above
      Verified findings, append compact markers + Evidence references appendix (title, URL, retrieved_at, excerpt, optional raw excerpt/
      metadata), and use existing @react-pdf/renderer module (no second library/renderer). V1 /api/report/pdf behavior is unchanged.
    violation_behavior: Safe V2 error envelope; never HTML/share link/fabricated fields/false success.
    source: [FR15]

  - id: BR3.3
    statement: PDF export eligibility and ownership are enforced twice; renderer failures are explicit and never report false success.
    category: validation
    applies_to: export_pdf, PdfExport lifecycle, endpoints
    trigger: Export request or renderer failure/invalid output occurs.
    logic: >-
      Only completed/completed_with_limitations lifecycle and COMPLETED/COMPLETED_WITH_LIMITATIONS report outcomes are eligible; missing/
      foreign report returns 404 not_found; corrupted report (wrong section order/count/content, missing/extra limitations notice, unknown
      citation) returns 500 internal_error. Persist PdfExport pending -> in_progress -> succeeded only for valid non-empty application/pdf
      output with safe filename; any renderer/HTTP/output failure or unsafe filename persists failed and raises 503 pdf_unavailable
      retryable true recovery_action retry.
    violation_behavior: Never return PDF bytes or succeeded status on failure; no PdfExport created for ineligible requests.
    source: [FR10, FR15, FR22]

  - id: BR4.1
    statement: The internal V2 endpoint is authenticated by the shared server-side secret only and never logs or returns that secret or raw run capability.
    category: security
    applies_to: v2ReportPdf, HttpPdfRenderer, logs, error envelopes
    trigger: Any call to the Python HTTP renderer boundary or Vercel V2 endpoint.
    logic: >-
      Compare X-SBDC-Internal-Token with SBDC_PDF_ADAPTER_SECRET in constant time; missing/unconfigured/mismatched secret returns 401
      unauthorized_caller. Endpoint is stateless (no DB lookup). Logs use allowlisted fields without secret, raw run_id, report content,
      or citations; error envelopes contain fixed safe copy and only allowlisted code/message/retryable/recovery_action. The Python
      adapter never includes the secret in payloads or returned errors.
    violation_behavior: Reject 401; redact logs/errors/response bodies; never leak secret.
    source: [FR19, NFR1, NFR7]

  - id: BR5.1
    statement: Report, ReportSection, and PdfExport entities persist durably in PostgreSQL through U5's repository with exact four-section and PDF-eligibility constraints.
    category: persistence
    applies_to: ReportRepository, Report, ReportSection, PdfExport
    trigger: Report composition, PDF export lifecycle update, or read.
    logic: >-
      ReportRepository.create_report accepts exactly four required section types and writes report + rows; report.run_id is unique;
      get_report_by_run/by_id return sections in fixed canonical order; PdfExport create/update status persist lifecycle timestamps;
      list_pdf_exports_by_run joins only the run's reports. Writes are durable before acknowledgment.
    violation_behavior: Roll back/raise safe error; never write partial sections or cross-run rows.
    source: [FR16, NFR2]

  - id: BR5.2
    statement: U5 delete_by_run removes only its own run-scoped PdfExport, ReportSection, and Report rows via its repository port, reports partial failure honestly, and is retryable/idempotent.
    category: deletion
    applies_to: U5ReportService.delete_by_run, ReportRepository
    trigger: U1 deletion coordinator invokes U5 deleteByRun for owner-requested deletion or retention cleanup.
    logic: >-
      Attempt categories in FK-safe order pdf_exports, report_sections, report, each in its transaction; delete only rows belonging to
      run_id through ReportRepository; return DeletionResult(unit="U5-ReportComposer", deleted_categories, remaining_categories,
      complete=not remaining, safe error when remaining). Missing rows are idempotent success; retry finishes remaining categories;
      never delete/report other Units' categories.
    violation_behavior: Never claim complete while rows remain; safe error and remain retryable.
    source: [FR20, NFR2]
```
