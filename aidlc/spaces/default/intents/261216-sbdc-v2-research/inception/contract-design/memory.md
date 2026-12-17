<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-17T09:20:02Z — Interpreted "run-agnostic action-specific routes" as `/api/v2/runs/state`, `/api/v2/runs/events`, `/api/v2/runs/plan/approve`, etc., with the opaque run capability only in `Authorization: Bearer`; no `/runs/current` path because one client can hold multiple run capabilities. The creation response returns the capability once and event envelopes include `run_id` only on the authenticated stream.
- 2026-12-17T09:20:02Z — Treated the V2 PDF adapter as a V2 input branch through the existing React PDF rendering capability, not as fabricated V1 template fields; the legacy `/api/report/pdf` contract stays untouched and the new Vercel endpoint is stateless render-only.
- 2026-12-17T09:38:45Z — Revised Contract Design after advisory review NOT-READY: added persisted ResearchPlan.plan_version (stale approval 409 plan_version_conflict), canonical in-process types (CreateRunResult, WorkerExecutionSummary, AuditResult, PdfExportResult, ClaimClassification, shared DeletionResult), run-bound HMAC SSE cursor replacing bare integer after_sequence, non-cached partial-delete results with resumable same-key cleanup, quoted C-12 blocked targets, C-22 consumer-only ownership, AuditorView rework state, PartialDeletionError 503 + mutating 400 responses, authenticated internal-only V2 PDF endpoint with shared secret header and required report_id, and canonical payload_summary serialization returned unchanged.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-17T09:20:02Z — Split the contract set into 22 boundary rows and 7 spec blocks (OpenAPI API, AsyncAPI stream, in-process interfaces/deletion, repository ports, provider port, public-web port, V2 PDF OpenAPI) rather than one block per row, to keep each owning Unit's spec single-sourced and readable.

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-17T09:20:02Z — Chose bearer-header-only run capability transport with fetch streaming instead of path/query/native EventSource; trades ease of native EventSource for avoiding capability leakage into URLs, browser history, referrers, and access logs.
- 2026-12-17T09:20:02Z — Kept retry ownership only at ProviderGateway and ResearchTooling (no nested retries) and pinned defaults (30s/3 attempts LLM, 15s/3 attempts web, 120s PDF render) to avoid multiplying timeouts.

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-17T09:20:02Z — Runtime HTTPS base URL/CORS origin, available LLM credentials and smoke check, exact "place needed" condition for S2A/planning, and Vercel routing/body-size behavior for `POST /api/v2/report/pdf` remain for Environment Provisioning/Infrastructure Design or Functional Design.
