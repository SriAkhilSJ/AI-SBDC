# Functional Specification — u5-reporting-pdf

Grounded in `requirements.md` (FR9–FR11, FR13, FR15, FR16, FR17, FR20, FR22), `stories.md` (US3.4, US3.5, US3.6, plus U5 contributions to US2.1, US3.1, US4.1, US4.4, US4.6), `components.md` (ReportComposer, PdfExportAdapter), `contract-summary.md` (C-06, C-09, C-10, C-17, C-21, errors, Contract Completeness item 6), `unit-of-work.md`, and answered `functional-design-questions.md` (Q1–Q3 = A).

U5 is an embedded module in the U1 Python runtime (`services/research-runtime`) plus the U5-owned V2 PDF endpoint/schema mapper in the existing Vercel Next.js app (`u2-research-api`). It owns `Report`, `ReportSection`, `PdfExport` (PostgreSQL via `ReportRepository`) and the V2 renderer endpoint, and reuses the existing React PDF renderer through its V2 input branch; no second renderer/library is introduced and V1 `/api/report/pdf` is unchanged.

## 1. End-to-End Workflows

### WF-1 Report composition (C-06, C-09, C-17; FR10, FR11)
1. U1 `ResearchOrchestrator` finalizes a run with an Auditor recommendation of `COMPLETED` or `COMPLETED_WITH_LIMITATIONS` and calls `compose_report(run_id, audit_result, event_sink)`.
2. If a report already exists for the run, return it unchanged (idempotent; no duplicate rows/events).
3. Reject with 409 `invalid_state`: mismatched run, other outcome recommendations, critical failure, fewer than 10 distinct traceable source dedup keys (provenance-valid), no claims, or `COMPLETED` with unresolved findings/unsupported verified-classified claims.
4. Read run claims/evidence/links through U3 `EvidenceReadPort` and the evidence summary. Build:
   - `verified_findings`: verified claims with an independent supporting link and no contradiction, with compact `[Citations: <evidence_id>...]` markers.
   - `estimates`, `assumptions`, `unknowns_limitations` for classified non-verified claims with `[Evidence: ...]` markers where linked.
   - `unknowns_limitations` also discloses unverified claims (never promoted to verified), conflicts, worker limitations, unresolved findings, and `Source reference: <title> (<url>) [Evidence: <id>]` for every traceable collected source not already cited.
5. Set `limitations_notice` to the fixed prominent notice for `COMPLETED_WITH_LIMITATIONS`; omit/null for `COMPLETED`.
6. In one transaction persist `Report` + exactly four ordered `ReportSection` rows, emit four `report_section_delta` payloads in order then one `report_completed` payload, and return the persisted Report. Any error rolls back all rows/events.
7. `GET /api/v2/runs/report` (U1) exposes report_id/outcome/generated_at/sections/citations/optional limitations_notice only for completed lifecycle states.

### WF-2 PDF export through C-10 (C-09, C-10, C-17; FR15)
1. U6 calls `POST /api/v2/runs/pdf-export` through U1 `RunGateway` with bearer run capability, `Idempotency-Key`, `{report_id, depth?}`. U1 validates authorization/idempotency/lifecycle eligibility before invoking U5.
2. U5 `export_pdf(run_id, report_id, depth, lifecycle_state=...)` re-validates eligible lifecycle (`completed`, `completed_with_limitations`), report existence/ownership (`report.run_id == run_id`; missing/foreign -> 404 `not_found`), eligible report outcome, exact ordered four non-empty sections, notice consistency (`COMPLETED_WITH_LIMITATIONS` requires notice; `COMPLETED` forbids notice), and that every cited evidence ID exists in run evidence (corruption -> 500 `internal_error`).
3. Build the strict V2 payload: `run_id`, `report_id`, `outcome`, `generated_at`, four `sections` (`section_id`, `section_type`, `content`, `citation_evidence_ids`), `citations` (`evidence_id`, `source_url`, `source_title`, `retrieved_at`, `excerpt`, optional `raw_excerpt`, optional `metadata`), `depth` (`short`/`deep`), optional `limitations_notice`. Never include V1 fields (`sector`, `economics`, `regulation`, `charts`) or the adapter secret.
4. Persist `PdfExport` `pending` -> `in_progress`; call `PdfRenderer.render(payload, timeout_s=120.0)` (production `HttpPdfRenderer` posts to `SBDC_PDF_RENDERER_URL` with `X-SBDC-Internal-Token: SBDC_PDF_ADAPTER_SECRET`; deterministic renderer double in tests).
5. On valid non-empty `application/pdf` output with safe filename, persist `succeeded` and return bytes/filename/content_type. On any renderer/HTTP/output failure or unsafe filename, persist `failed` and raise 503 `pdf_unavailable` (retryable true, recovery_action retry); never return bytes or false success.
6. U1 stores idempotent PDF response for same key; U5 `list_pdf_exports`/`get_pdf_export` expose persisted lifecycle records.

### WF-3 Vercel-side V2 endpoint and renderer mapping (C-10)
1. `POST /api/v2/report/pdf` is dispatched by the existing single Vercel API route (`app/api/[[...path]]/route.ts`) to `v2ReportPdf` in `src/http/handlers.ts`.
2. Auth: constant-time comparison of `X-SBDC-Internal-Token` with server-side `SBDC_PDF_ADAPTER_SECRET`; missing/unconfigured/wrong -> 401 `unauthorized_caller`.
3. Enforce 2 MiB JSON body cap -> 413 `validation_error`; malformed JSON -> 400; strict Zod schema (`additionalProperties: false`, four unique required sections, CWL requires notice, citations unique and all section citation IDs known, ISO date-times, URLs) -> 422; stateless, no DB lookup/persistence.
4. Map via `src/report/v2Pdf.ts` to fixed section titles (`Verified findings`, `Estimates`, `Assumptions`, `Unknowns & limitations`), citation markers, limitations notice, and Evidence references appendix; render using existing `@react-pdf/renderer` module's V2 branch (`renderV2Pdf`/`buildV2PdfDocument` in `src/report/pdf.ts`).
5. Return 200 `application/pdf` bytes with `Content-Disposition: attachment; filename="sbdc-research-report.pdf"` and no-store; renderer failure/non-PDF bytes -> 503 `pdf_unavailable` retryable true recovery_action retry. Never HTML/share link. Logs include allowlisted request_id/route/status/duration/outcome only (no secret/raw run ID/report content). V1 `POST /api/report/pdf` behavior remains intact.

### WF-4 Coordinated deletion (C-21, C-17; FR20)
1. U1 deletion coordinator calls U5 `delete_by_run(run_id)`.
2. U5 deletes only its own rows through `ReportRepository` in FK-safe order: `pdf_exports`, `report_sections`, `report`; each category in its own transaction; failures are caught and reported in `DeletionResult(unit="U5-ReportComposer", deleted_categories, remaining_categories, complete, error)`.
3. Partial failure returns `complete=false` with remaining categories and safe error; retry resumes cleanup; repeated deletion with no rows succeeds idempotently; U5 never deletes or reports other Units' categories.

## 2. State Machines

### 2.1 Report outcome eligibility
```mermaid
stateDiagram-v2
  [*] --> no_report
  no_report --> COMPLETED: compose_report(COMPLETED, >=10 sources, no gaps, no unsupported verified)
  no_report --> COMPLETED_WITH_LIMITATIONS: compose_report(CWL, >=10 sources, non-critical, notice set)
  no_report --> no_report: stopped/failed/rejected/nonterminal/invalid criteria (409 invalid_state)
  COMPLETED --> COMPLETED: idempotent recomposition / PDF eligible
  COMPLETED_WITH_LIMITATIONS --> COMPLETED_WITH_LIMITATIONS: idempotent recomposition / PDF eligible
```

### 2.2 PdfExport lifecycle
```mermaid
stateDiagram-v2
  [*] --> pending: eligible export request persists row
  pending --> in_progress: renderer call begins
  in_progress --> succeeded: valid application/pdf bytes + safe filename
  in_progress --> failed: renderer/HTTP error, invalid/empty output, unsafe filename
  failed --> [*]: 503 pdf_unavailable; row retained for list/audit
  succeeded --> [*]: bytes returned
```

## 3. Rules Summary

| Rule | Summary |
|---|---|
| BR1.1 | Compose only for completed outcomes with >=10 distinct traceable sources and non-empty claims; no template/empty fallback |
| BR1.2 | No report/PDF for stopped, failed, rejected, or nonterminal runs |
| BR1.3 | Integrity: COMPLETED cannot hide unresolved findings/unsupported verified; CWL requires prominent limitations notice |
| BR1.4 | Verified findings only with independent supporting evidence and no contradiction; unsupported claims disclosed under Unknowns & limitations |
| BR2.1 | Exactly four ordered sections with fixed titles, run-evidence citations, and >=10 distinct traceable sources referenced |
| BR2.2 | Idempotent composition; atomic rows + four report_section_delta then report_completed |
| BR3.1 | Python adapter calls internal V2 endpoint with V2-only payload, shared secret header, 120s timeout, no V1 fields |
| BR3.2 | Vercel V2 endpoint strict auth/schema/2 MiB, fixed titles, notice above Verified findings, evidence references, existing React PDF renderer V2 branch |
| BR3.3 | Eligibility/ownership re-validated twice; failures explicit, status persisted, no false success |
| BR4.1 | Internal secret constant-time auth; never log/return secret or raw run capability |
| BR5.1 | Durable PostgreSQL persistence of Report/ReportSection/PdfExport via ReportRepository constraints |
| BR5.2 | U5 delete_by_run only own entities, partial failure explicit and retryable/idempotent |

## 4. Edge Cases

| Condition | Expected Behaviour |
|---|---|
| Audit recommendation STOPPED_WITH_LIMITATIONS/FAILED | 409 invalid_state; no report/PDF; renderer not called |
| <10 distinct provenance-valid sources or no claims | 409 invalid_state; no template/empty report |
| COMPLETED with unresolved finding or unsupported verified-classified claim | 409 invalid_state |
| CWL report missing limitations_notice on export | 500 internal_error; no renderer call |
| Missing/foreign report_id | 404 not_found; no PdfExport row |
| Renderer throws/timeouts/non-PDF/empty/unsafe filename | serialize export failed; 503 pdf_unavailable retryable retry; no bytes/false success |
| Secret header missing/wrong/unconfigured | 401 unauthorized_caller; no render; no secret echoed |
| Malformed JSON / schema invalid / >2 MiB body | 400 / 422 / 413 validation_error; no render |
| Render of CWL payload | Limitations notice box rendered above Verified findings; four sections + references |
| U5 delete partial failure | complete=false with remaining categories, safe error; retry completes |
| Recompose/duplicate export | Existing report returned no duplicate events; export idempotency handled by U1 gateway |

## 5. Traceability Handoffs

`traceability.json` covers all 38 acceptance criteria of stories mapped to U5. UI presentation/keyboard/raw-detail expansion criteria are handed to U6; U1 handles gateway auth/streaming/idempotency/deletion coordination; U3 evidence provenance/registry; U4 outcome/classification decisions; U7 AT harness. U5 owns report composition, citations/limitations, PDF adapter, Vercel V2 endpoint/mapper, and U5 report/PDF deletion.
