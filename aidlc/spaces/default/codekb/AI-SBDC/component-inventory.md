# Component Inventory

## Web Shell (u1-shell)

- **Type / Location**: React 18 + TypeScript + Vite SPA package; `u1-shell/`
- **Responsibilities**:
  - Idea intake with place resolution and depth selection (`src/components/Composer.tsx`, `src/lib/PlaceResolver.ts`).
  - First-run privacy acknowledgment (`src/components/PrivacyNoticeModal.tsx`).
  - Run orchestration effect: POST `/api/runs`, consume SSE, resume by polling, save-on-complete (`src/App.tsx`).
  - Client state machine: phases `idle|submitting|streaming|result|history|error|degradation`, single-flight submit, continuation merge, terminal-event gate (`src/state/ShellReducer.ts`).
  - SSE consumption with schema validation, unknown type ignore, seq dedupe/restart handling, 45 s silence resume poll (`src/state/StreamConsumer.ts`).
  - Rendering: chat feed, streamed notes/cards, case-file result view, charts, citations, error/degradation blocks, live region, responsive sidebar/drawer (`src/components/*`, `src/styles/app.css`).
  - Safe markdown render via `marked` + DOMPurify allowlist single `dangerouslySetInnerHTML` (`src/components/MarkdownSection.tsx`).
  - localStorage history store (versioned, cap 50, quota eviction, validate-on-read) (`src/lib/HistoryStore.ts`).
  - Stateless PDF download client + print fallback (`src/lib/PdfClient.ts`).
  - Dev-only Performance marks (`src/lib/PerfMarks.ts`) and bundle-budget gate (`scripts/assert-bundle-budget.mjs`).
- **Dependencies**: `@sbdc/contracts`, `react`, `react-dom`, `marked`, `dompurify`, `zod`; dev: Vite, Vitest, Testing Library, jsdom, TypeScript. Calls `u2-research-api` HTTP endpoints via relative URLs.

## Research API (u2-research-api)

- **Type / Location**: Next.js 15 Node-runtime package; `u2-research-api/`
- **Responsibilities**:
  - Single catch-all `/api/[[...path]]` route dispatch to HTTP handlers for run start, SSE stream, events replay, PDF endpoints (`app/api/[[...path]]/route.ts`, `src/http/handlers.ts`).
  - Request validation, per-IP in-memory rate limiting, safe error envelopes, allowlisted JSON logs (`src/ratelimit/bucket.ts`, `src/lib/envelope.ts`, `src/log/logger.ts`).
  - Hosts the prebuilt `u1-shell` static bundle at the root origin via `app/[[...path]]/route.ts` and `scripts/sync-shell.mjs` prebuild sync; Next config tracing/external package rules for shell and PDF stack (`next.config.mjs`).
  - Composes internal components below; entry points are the two Next.js route files.
- **Dependencies**: `@sbdc/contracts`, `next`, `react`, `react-dom`, `@react-pdf/renderer` (with transitive `pdfkit`), `zod`; consumes `u1-shell/dist` at prebuild.

## Shared Contracts (u3-contracts)

- **Type / Location**: source-exported TypeScript/Zod library package; `u3-contracts/`
- **Responsibilities**:
  - Defines the single wire contract: `StartRunRequestSchema`/`AcceptedRunSchema`, `RunEventSchema`/`SectionSchema`/`SSE_EVENT_TYPES`, `ReportPayloadSchema` + report sub-schemas, `ProblemEnvelopeSchema`/`wrapProblem`/error codes, `PdfRequestSchema`/`PDF_CONTENT_TYPE`, `CONTRACT_VERSION = "1.0.0"` (`src/index.ts`, `src/schemas/*.ts`).
  - No runtime of its own; consumed in place by both `Web Shell (u1-shell)` and `Research API (u2-research-api)`.
- **Dependencies**: `zod` only.

## Research Pipeline

- **Type / Location**: server-side orchestration modules inside `u2-research-api`; `src/pipeline/`, `src/http/handlers.ts` helper logic
- **Responsibilities**:
  - Run record lifecycle and in-memory store (`src/pipeline/run-store.ts`: `RunRecord`, `createRun`, `getRun`, `appendEvent`, `setState`, `isTerminal`).
  - Self-describing run ID encode/decode (`src/pipeline/run-id.ts`).
  - Sector planning via model with sanitized parse and fixed catalogue fallback (`src/pipeline/planner.ts`).
  - Pipeline phases: progress narration, parallel source collection, per-sector model synthesis with keepalive/delta streaming, section chunking, recommendation assembly, template fallback, terminal `complete`/`error` (`src/pipeline/orchestrator.ts`).
  - Stall/idle watchdog (15 s keepalive, 25 s heartbeat stall restart in handlers, configurable `IDLE_WINDOW_MS` default 60 s), generation token, retry/replay/failure degradation.
- **Dependencies**: `Model Gateway`, `Feed Connectors`, `Report Builder`, `Shared Contracts (u3-contracts)` (via `src/lib/schemas.ts`), `src/log/logger.ts`.

## Model Gateway

- **Type / Location**: outbound LLM client module; `u2-research-api/src/model/gateway.ts`
- **Responsibilities**:
  - Sole custodian of `VELONA_API_KEY`; attaches bearer token only to outbound provider requests; never logs/returns key or content.
  - OpenAI-compatible `/chat/completions` streaming consumption (`onDelta` hook, usage accumulation), up to 3 jittered retries for 429/5xx/network, `ModelError("unavailable"|"retryable")` mapping.
  - Stale-model recovery: on 400/404/422 probes `/models` once and retries with a chat-hinted model.
  - Keyless fallback provider (Pollinations default), disabled under `VITEST`; configurable via `MODEL_FALLBACK_URL/NAME/KEY`.
- **Dependencies**: global `fetch`, environment variables; no internal module imports.

## Feed Connectors

- **Type / Location**: source-fetch and catalogue modules; `u2-research-api/src/feeds/{catalogue,client,osm}.ts`
- **Responsibilities**:
  - Fixed 5-sector India catalogue with query/contact/OsmTag specs, `{place}` localization, OSM category tag map, `buildSectorSpec` for planner framings (`catalogue.ts`).
  - Feed client: build URLs from fixed hint templates (URL-encoded), fetch RSS with 5 s abort timeout, regex-extract up to 8 item titles, parallel per-sector collection with `allFailed` flag, merge OSM results (`client.ts`).
  - OSM Overpass adapter: sanitized Overpass QL, count + sample names, 4 s QL timeout/5 s abort, failure degrades to `FeedResult` (`osm.ts`).
  - Returns labelled untrusted content consumed only as model prompt snippets and citation URLs.
- **Dependencies**: global `fetch`, `catalogue.ts`, `osm.ts`; types from `pipeline/run-store.ts`.

## Report Builder

- **Type / Location**: synthesis/prompt/assembly modules; `u2-research-api/src/report/builder.ts`, `src/report/templates.ts`
- **Responsibilities**:
  - Per-sector section prompts (short/deep variants), recommendation JSON prompt (`builder.ts`).
  - Section chunking at 32 KB UTF-8 bytes with `continuation: "more"` (`chunkSection`).
  - Defensive recommendation parsing/sanitization (fences, whitelisted fields, contacts/nextSteps/professional fields sanitized and capped; sector coerced to allowed list; `ReportPayloadSchema.parse`).
  - Curated India MSME static data: economics bands, regulation checklists, TAM/SAM/SOM, financial projections, 90-day roadmap, advisor steps, cost chart (`templates.ts`).
  - Template fallbacks: `fallbackRecommendation` (complete labelled template report), `fallbackSectionText` (`builder.ts`).
- **Dependencies**: `Shared Contracts (u3-contracts)` via `src/lib/schemas.ts`, `Feed Connectors` (`catalogue`, `client` types), `pipeline/run-store` types.

## PDF Renderer

- **Type / Location**: PDF document module; `u2-research-api/src/report/pdf.ts` (+ `src/pdfkit-shim.d.ts`)
- **Responsibilities**:
  - `buildPdfDocument(payload, sections, depth)` builds a research-paper layout: title block, abstract, numbered sections (Introduction, Data and Methodology, Sector Analysis, Findings, Unit Economics, Regulatory Compliance, Local Contacts, References; deep-only sections 9–16 for executive summary, industry analysis, TAM/SAM/SOM, customer segmentation, SWOT, business model, 3-year projections, 90-day roadmap), SVG bar charts, captions/tables, numbered citations, page footer.
  - `renderPdf` ensures standard fonts (static AFM imports + `registerStdFonts` on CJS/ESM pdfkit instances + `Font.load` warm-up) then `renderToBuffer`.
  - Hardening: custom `h()` React-18 element factory (avoids Next React-19 JSX symbol mismatch), `pdfSafe` WinAnsi filter mapping typographic glyphs/dropping emoji/CJK.
- **Dependencies**: `@react-pdf/renderer`, `pdfkit` standard-font modules, `src/lib/schemas.ts` types, `src/report/templates.ts` (`BENCHMARK_NOTE`).

## Shell Host Route

- **Type / Location**: Next.js catch-all route; `u2-research-api/app/[[...path]]/route.ts` + `scripts/sync-shell.mjs` + `next.config.mjs`
- **Responsibilities**:
  - Locates synced shell (`<cwd>/public/shell` then module-relative fallback), serves files with content types, cache rules, security headers, path containment, SPA fallback, or plain-text notice when shell absent.
  - Build-time sync of `u1-shell/dist` → `public/shell`; Next config tracing includes for shell assets and PDF node_modules, `serverExternalPackages` for react-pdf/pdfkit.
- **Dependencies**: Node `fs`/`path`/`url`, Next.js; consumes build output of `Web Shell (u1-shell)`.
