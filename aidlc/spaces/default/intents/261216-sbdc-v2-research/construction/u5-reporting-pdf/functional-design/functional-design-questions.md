# Functional Design Questions — u5-reporting-pdf

## Design Plan

- **Unit:** `u5-reporting-pdf` (U5, embedded module in the Python runtime service + Vercel-side V2 PDF endpoint/schema adapter; depends on U3, U4).
- **Inputs:** `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md` (US3.4, US3.5, US3.6 and cross-cutting U5 rows), `requirements.md` (FR10, FR11, FR15, FR20, FR22, NFR1–NFR8), `components.md`, `contract-summary.md` (C-06, C-09, C-10, C-17, C-21), plus U1/U2 design baselines.
- **Outputs:** `entities.md`, `rules.md`, `functional-spec.md`, `traceability.json`.
- **Carried from approved requirements/contracts (not open questions):** four fixed sections in order; >=10 distinct traceable sources; no unsupported claim verified; prominent limitations notice for `COMPLETED_WITH_LIMITATIONS`; PDF export eligible only for completed outcomes with report ownership; C-10 V2 endpoint internal-only with shared secret, 2 MiB cap, strict validation, existing React PDF renderer V2 branch, V1 `/api/report/pdf` untouched; U5 deletes only its own entities through its port.

## Q1. [product] When must ReportComposer refuse to compose a report rather than producing an empty/partial one?

Context: FR10/FR11 require at least 10 distinct traceable sources, no unsupported verified claims, no fabricated/template/empty report fallback, and U4 supplies the outcome recommendation. The exact refusal boundary for U5 needs pinning.

A. Compose only for `COMPLETED`/`COMPLETED_WITH_LIMITATIONS` recommendations from a matching run, with at least 10 distinct provenance-valid source dedup keys, at least one claim, no critical failure, and for `COMPLETED` no unresolved findings or unsupported verified-classified claim; otherwise raise 409 `invalid_state` and persist/emit nothing. Explicitly classified estimates/assumptions/unknowns remain allowed in completed outcomes and are disclosed in their sections. (Recommended)
B. Compose a report for any outcome using placeholder text when evidence or sections are missing.
C. Allow fewer than 10 sources and omit the limitations notice when unclassified gaps exist.
D. Let U5 silently downgrade `STOPPED_WITH_LIMITATIONS` runs into reports.

[Answer]: A. Compose only for COMPLETED/COMPLETED_WITH_LIMITATIONS from a matching run with >=10 distinct provenance-valid sources, at least one claim, no critical failure, and for COMPLETED no unresolved findings or unsupported verified-classified claim; otherwise 409 invalid_state with no rows/events. Estimates/assumptions/unknowns explicitly classified with basis remain allowed and disclosed in their sections. [2026-12-17T23:50:00Z, **Mode:** chat]

## Q2. [architect] How should PDF export failures and ownership/eligibility checks be represented?

Context: C-09/C-10 require explicit errors and no false success, persisted `PdfExport` status, and report ownership validation; the renderer is an external Vercel endpoint that can be unavailable, return non-PDF bytes, or return an unsafe filename.

A. Re-validate lifecycle/report ownership/outcome/four ordered non-empty sections/notice consistency/citation existence in U5; missing or foreign report -> 404 `not_found`, ineligible lifecycle/outcome -> 409 `invalid_state`, corrupted persisted report -> 500 `internal_error`. Persist `pending -> in_progress -> succeeded/failed`; any renderer/HTTP/output/unsafe-filename failure persists `failed` and raises 503 `pdf_unavailable` (retryable true, recovery_action retry) with no bytes or false success. (Recommended)
B. Treat renderer errors as best-effort and return an empty 200 PDF.
C. Skip ownership validation and trust any report_id.
D. Return renderer exception text and the adapter secret in the error envelope for debugging.

[Answer]: A. Re-validate eligibility, ownership, four ordered non-empty sections, notice consistency and citation existence in U5 (404 missing/foreign, 409 ineligible, 500 corrupted); persist pending -> in_progress -> succeeded/failed; any renderer/HTTP/output/unsafe-filename failure persists failed and raises 503 pdf_unavailable retryable retry with no bytes or false success. [2026-12-17T23:50:00Z, **Mode:** chat]

## Q3. [architect] Where and how should the Vercel-side V2 renderer endpoint live?

Context: C-10 pins `POST /api/v2/report/pdf` as stateless, internal-only, authenticated with `X-SBDC-Internal-Token` from `SBDC_PDF_ADAPTER_SECRET`, max 2 MiB, strict schema, using the existing React PDF renderer without a second library, and leaving V1 `/api/report/pdf` untouched.

A. Add the V2 route dispatch to the existing `u2-research-api` Next.js catch-all API route (`app/api/[[...path]]/route.ts`) and handler in `src/http/handlers.ts`; add strict Zod schema/mapper in `src/report/v2Pdf.ts`; add a V2 document branch (`buildV2PdfDocument`/`renderV2Pdf`) inside the existing `src/report/pdf.ts` using the same `@react-pdf/renderer` dependency and styles; enforce 2 MiB cap, constant-time secret comparison, 401/400/413/422/503 V2 envelopes, fixed titles, limitations notice above Verified findings, evidence references, and allowlisted logs with no secret/raw run id. (Recommended)
B. Create a separate microservice and install a second PDF library for V2.
C. Modify V1 `/api/report/pdf` to accept V2 payloads and V1 payloads together.
D. Build V2 PDFs in Python without the Vercel React PDF renderer.

[Answer]: A. Add dispatch in the existing `u2-research-api` catch-all route and `src/http/handlers.ts`, strict Zod schema/mapper in `src/report/v2Pdf.ts`, V2 document branch in existing `src/report/pdf.ts` reusing `@react-pdf/renderer`/styles, with 2 MiB cap, constant-time secret auth, safe V2 envelopes, fixed titles, limitations notice, evidence references, allowlisted logs, and V1 `/api/report/pdf` unchanged. [2026-12-17T23:50:00Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
