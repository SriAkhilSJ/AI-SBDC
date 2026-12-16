# Architecture

## Architecture Analysis

### System Overview

AI-SBDC V1 is a single-origin web application deployed as one Vercel/Next.js project serving both the compiled React shell and its API:

- **`u1-shell`** (`@sbdc/shell`) — React 18 + TypeScript + Vite SPA. A client-side reducer-driven chat/stream UI, browser-local history, markdown sanitization, and PDF download via relative `/api/...` calls (`u1-shell/README.md`, `u1-shell/src/App.tsx`, `u1-shell/src/lib/PdfClient.ts`).
- **`u2-research-api`** (`@sbdc/research-api`) — Next.js 15 Node-runtime app whose `/api` surface is ONE catch-all function (`app/api/[[...path]]/route.ts`) containing run start, SSE stream, JSON event replay, and PDF endpoints. It also hosts the prebuilt shell at the root via a catch-all route (`app/[[...path]]/route.ts`) and syncs `u1-shell/dist` into `public/shell` at prebuild (`scripts/sync-shell.mjs`, `next.config.mjs`).
- **`u3-contracts`** (`@sbdc/contracts`) — source-exported Zod schema package consumed in place via `file:../u3-contracts` by both consumers; contract version `1.0.0` (`u3-contracts/src/index.ts`, `u3-contracts/package.json`).
- **V2 baseline docs + `blueprint.html`** — architecture direction and an interactive UI prototype only; no Python/FastAPI/LangGraph/PostgreSQL code is present (`V2-*.md`, `blueprint.html`).

### Architectural Style

**Hybrid client-server monolith on serverless, with per-instance in-memory run state.**

Evidence:
- One backend function handles the whole API and shares an in-process run store so stream/pdf/events land on the same memory (`u2-research-api/app/api/[[...path]]/route.ts:1-19`, `src/http/handlers.ts:1-10`, `src/pipeline/run-store.ts:43-45`).
- Serverless statelessness is worked around by encoding the start request into the `runId` (`r1.` + base64url JSON of text/place/depth/nonce) so any instance can reconstruct a run on a store miss (`src/pipeline/run-id.ts:1-41`, `src/http/handlers.ts:100-111`), combined with SSE replay, reconnect polling, heartbeat stall detection and generation-token restarts (`src/http/handlers.ts:43-59,163-187`, `src/pipeline/orchestrator.ts:60-91`).
- Client is a static SPA served by its own catch-all route rather than Next.js pages (`app/[[...path]]/route.ts:1-101`, `next.config.mjs:4-27`).
- The backend internally is a layered TypeScript service: HTTP handlers → pipeline orchestrator → planner/feed/model/report modules → contracts (`src/http/`, `src/pipeline/`, `src/feeds/`, `src/model/`, `src/report/`, `src/lib/`).

V2 direction (not yet implemented) is a **modular monolith**: existing Next.js frontend + a separate Python FastAPI runtime with LangGraph orchestration and PostgreSQL persistence, plus Redis workers and S3-compatible object storage (`V2-ARCHITECTURE.md:52-90,156-202`).

### Component Relationships

```mermaid
flowchart TB
  subgraph Browser["Browser - u1-shell SPA"]
    App["App.tsx orchestration"]
    Reducer["ShellReducer"]
    Consumer["StreamConsumer SSE + poll fallback"]
    Views["StreamView / ResultView / Composer / HistoryPanel"]
    History["HistoryStore localStorage"]
    PdfClient["PdfClient"]
  end

  subgraph NextApp["u2-research-api Next.js app"]
    ShellHost["Catch-all shell host route"]
    ApiRoute["Catch-all /api route"]
    Handlers["HTTP handlers: startRun, streamRun, eventsRun, pdfRun, reportPdf"]
    Store["In-memory RunStore"]
    Pipeline["Pipeline orchestrator"]
    Planner["Sector planner"]
    Feeds["Feed connectors: News RSS + OSM Overpass + catalogue"]
    Gateway["Model Gateway"]
    Builder["Report builder + curated templates"]
    PdfRender["PDF renderer @react-pdf/renderer"]
    Limits["RateLimiter + logger"]
  end

  Contracts["u3-contracts Zod schemas"]

  subgraph External["External services"]
    LLM["OpenAI-compatible model endpoint"]
    Poll["Keyless Pollinations fallback"]
    News["Google News RSS"]
    OSM["OpenStreetMap Overpass API"]
  end

  Views --> App
  App --> Reducer
  App --> Consumer
  App --> History
  App --> PdfClient
  App -->|"POST /api/runs, GET /stream, GET /events"| ApiRoute
  PdfClient -->|"POST /api/report/pdf"| ApiRoute
  ShellHost -->|"serves public/shell built from u1-shell/dist"| Browser

  ApiRoute --> Handlers
  Handlers --> Limits
  Handlers --> Store
  Handlers --> Pipeline
  Handlers --> PdfRender
  Pipeline --> Planner
  Pipeline --> Feeds
  Pipeline --> Gateway
  Pipeline --> Builder
  Pipeline --> Store
  Builder --> Feeds
  Builder --> Planner
  Gateway --> LLM
  Gateway --> Poll
  Feeds --> News
  Feeds --> OSM
  Browser -.-> Contracts
  ApiRoute -.-> Contracts
  Handlers -.-> Contracts
  Builder -.-> Contracts
  PdfRender -.-> Contracts
```

<!-- Text fallback: Browser SPA (App/ShellReducer/StreamConsumer/Views/HistoryStore/PdfClient) calls the Next.js catch-all API route (startRun, streamRun, eventsRun, pdfRun, reportPdf); handlers use in-memory RunStore, RateLimiter/logger, the Pipeline orchestrator, and PDF renderer. Pipeline calls Planner, Feed connectors (News RSS, OSM Overpass), Model Gateway (primary OpenAI-compatible endpoint with keyless Pollinations fallback), and Report builder/templates. Next.js catch-all shell host serves the shell built from u1-shell/dist. Both browser and API import the shared u3-contracts Zod schemas. -->

### Data Flow

1. **Submit**: `App.doSubmit` resolves place (regex or ask field) and dispatches `SUBMIT`; `App` effect POSTs `StartRunRequest` to `/api/runs`. Server validates whole request (400 validation), applies per-IP rate buckets (429 retryable), encodes request into a self-describing `runId`, returns `202 { runId }` (`u1-shell/src/App.tsx:48-115,139-151`, `u2-research-api/src/http/handlers.ts:65-98`).
2. **Stream open**: client opens `EventSource('/api/runs/{runId}/stream')`. Handler hydrates/creates a `RunRecord` (decode runId, `selectShortlist` fixed catalogue seed), replays buffered events, registers listener, starts/restarts `runPipeline` when needed, and streams SSE frames `event: <type>\nid: <seq>\ndata: <json>` (`u2-research-api/src/http/handlers.ts:105-212`, `src/pipeline/run-store.ts:47-89`).
3. **Research pipeline**:
   - Planner: `planSectors(idea, place)` asks the model for 4–5 sector framings (sanitized JSON; ≥3 required); failure falls back to the fixed `SECTOR_CATALOGUE` (`src/pipeline/planner.ts:77-95`, `src/feeds/catalogue.ts:15-60,93-107`).
   - Feeds: for every sector in parallel, fetch Google News RSS titles (regex parse) + OSM Overpass count/sample with 5 s hard timeout each; failures degrade to `partial` (`src/feeds/client.ts:13-104`, `src/feeds/osm.ts:9-80`). If every source in every sector fails, run emits `error retryable`.
   - Synthesis: per sector, call model with sector prompt + untrusted snippets; forward streamed `delta` events throttled ~150 ms; chunk final text at 32 KB (`SECTION_CONTENT_MAX_BYTES`) with `continuation: "more"`; emit `section` or `partial`, with up to 8 citations (`src/pipeline/orchestrator.ts:129-214`, `src/report/builder.ts:30-106`).
   - Assembly: model call for JSON recommendation; `parseRecommendation` consumes only whitelisted fields and attaches curated `economics`, `regulation`, `charts`, `tamSamSom`, `financialProjection`, `roadmap`, `nextSteps` from templates, then `ReportPayloadSchema.parse`. On model/parse failure, `fallbackRecommendation` still produces a valid payload labelled as a template report, and `complete` is emitted (`src/pipeline/orchestrator.ts:216-289`, `src/report/builder.ts:149-345`).
4. **Client state**: `StreamConsumer` validates each frame with `RunEventSchema`, ignores unknown types, dedupes by `seq` (accepts `seq` reset to 1 after restart), buffers deltas, upserts sections, and closes on terminal events; on 45 s silence it polls `/events?after=<seq>` for up to 180 s (`u1-shell/src/state/StreamConsumer.ts:22-31,96-202`). `ShellReducer` maps events to phases (`idle → submitting → streaming → result|error|degradation`) and only reaches `result` with a `complete` report (`u1-shell/src/state/ShellReducer.ts:126-288`). On `result`, `App` saves to `HistoryStore` (localStorage, cap 50) (`u1-shell/src/App.tsx:117-132`).
5. **PDF**: the browser posts its held `{ report, sections, depth }` to stateless `POST /api/report/pdf`; server validates, renders with `@react-pdf/renderer` (custom font registration, JSX-free `h()` factory, `pdfSafe` text filter), returns `application/pdf` attachment; failures map to `retryable` Problem and UI falls back to `window.print()` (`u1-shell/src/lib/PdfClient.ts`, `u2-research-api/src/http/handlers.ts:248-363`, `src/report/pdf.ts:66-154,515-522`).
6. **Shell hosting**: at build (`prebuild`) `sync-shell.mjs` copies `u1-shell/dist` into `u2-research-api/public/shell`; the root catch-all streams files with immutable cache for hashed assets / no-cache for HTML, security headers, path containment, and SPA fallback to `index.html` (`scripts/sync-shell.mjs`, `app/[[...path]]/route.ts`).

### Key Design Decisions

- **Single integration contract package**: strict Zod schemas in `u3-contracts`, imported in place (no prebuilt artifact); both consumers updated atomically; `CONTRACT_VERSION = "1.0.0"` (`u3-contracts/README.md:1-10`, `u3-contracts/src/index.ts`).
- **One Vercel function for the whole API**: avoids cross-instance store misses (`src/http/handlers.ts:1-10`, `app/api/[[...path]]/route.ts`).
- **Self-describing run IDs instead of a database**: runId encodes request + nonce so a cold instance can hydrate; logs hash runId with SHA-256 prefix to avoid logging the raw idea (`src/pipeline/run-id.ts`, `src/log/logger.ts:40-49`). This is explicitly rejected by V2 evidence/privacy standards (`V2-EVIDENCE-STANDARDS.md:99-104`, `V2-ARCHITECTURE.md:33`).
- **Fixed safe-copy error envelopes**: all errors are built from a static copy table and validated by `ProblemEnvelopeSchema` whose refine rejects key-shaped/env-var/stack-frame text; logger allowlists scalar fields only (`src/lib/envelope.ts`, `src/log/logger.ts`, `u3-contracts/src/schemas/problem.ts:11-37`).
- **Fixed URL templates for feeds + OSM sanitization**: only `{query}`/`{place}` slots are URL-encoded; OSM place is stripped of query-breaking characters — SSRF/query-injection mitigation (`src/feeds/catalogue.ts:1-12`, `src/feeds/client.ts:24-27`, `src/feeds/osm.ts:13-28`).
- **V1 "always deliver a report" resilience**: template sections/reports on model failure, keyless Pollinations fallback, in-run retries (up to 3 with jitter), model-name re-probe on 400/404/422 (`src/report/builder.ts:310-356`, `src/model/gateway.ts:1-33,94-258`). V2 explicitly reverses this decision (no artificial completion; no silent fallback) (`V2-ARCHITECTURE.md:7-19,210-223`, `V2-ACCEPTANCE-TESTS.md:26,31`).
- **Stateless PDF ReMVP**: client posts report+sections so downloads work across serverless instances/restarts; server-memory `/api/runs/{id}/pdf` only serves an already-finished live draft and never re-runs the pipeline (`src/http/handlers.ts:267-306,308-363`, `u1-shell/src/lib/PdfClient.ts:1-6`).
- **PDF hardening**: JSX-free React-18 element factory, static AFM imports + `registerStdFonts`, `Font.load` warming, WinAnsi `pdfSafe` filter, `serverExternalPackages` + `outputFileTracingIncludes` (`src/report/pdf.ts`, `next.config.mjs:10-27`, `docs/nfr-budget-report.md:37-63`).
- **Frontend security & accessibility**: DOMPurify allowlist (single `dangerouslySetInnerHTML`), focus management in drawer/modal/error blocks, polite live region, reduced-motion CSS, 150 KB gzip bundle-budget assertion (`src/components/MarkdownSection.tsx`, `src/styles/app.css`, `scripts/assert-bundle-budget.mjs`).

### Improvement Opportunities

- Replace the V1 research core with the V2 runtime: opaque run IDs + server-side persistence, evidence records with provenance/verification, LangGraph subgraphs, human approval interrupts, deterministic finance engine, modular connectors (`V2-ARCHITECTURE.md` §4–§15, `V2-IMPLEMENTATION-ROADMAP.md`).
- Introduce a real database/queue/object-storage layer and move away from per-instance `Map` state + best-effort rate limiting (`src/pipeline/run-store.ts`, `src/ratelimit/bucket.ts`).
- Define V2 streaming event contract (tool/evidence/auditor/approval events) and reconcile it with `u3-contracts` SSE `RunEventSchema`; `blueprint.html` already sketches a suggested envelope and event types (lines 461-469).
- Separate the preserved Next.js/PDF frontend hosting from the replacement Python API; update `u1-shell` relative `/api` URLs, `sync-shell.mjs`, `next.config.mjs`, and `vercel.json` (which still lists non-existent per-route function keys).
- Remove Pollinations silent fallback and enforce an explicit provider/data-handling policy in the gateway (`src/model/gateway.ts:76-81,249-255`; `V2-EVIDENCE-STANDARDS.md:104`).
- Decouple the PDF renderer from `ReportPayload`/curated template fields so V2 evidence-backed deliverables can reuse the rendering engine (`src/report/pdf.ts:218-513`); consider a dedicated rendering service or shared render interface.
- Add CI for typecheck/unit tests/coverage/lint; add lint config; deduplicate repeated test report fixtures.
- Fix `vercel.json` stale function entries and reconcile `docs/nfr-budget-report.md` claims (e.g., cross-instance PDF rebuild retry) with current handler behaviour.

## Interaction Diagrams

### 1. Start Run, Stream Research, and Resume

```mermaid
sequenceDiagram
    participant U as Browser u1-shell
    participant R as Next.js API route
    participant H as HTTP handlers
    participant S as In-memory RunStore
    participant P as Pipeline orchestrator
    participant F as Feed connectors
    participant M as Model Gateway
    U->>R: POST /api/runs text place depth
    R->>H: startRun
    H->>H: validate schema and rate buckets
    H->>H: encodeRunId from request
    H-->>U: 202 runId
    U->>R: GET /api/runs/runId/stream
    R->>H: streamRun
    H->>S: hydrateRun or decodeRunId
    H->>P: runPipeline record
    P->>P: planSectors via Model Gateway
    P->>F: collectSectorFeeds parallel sectors
    F-->>P: snippets or failures
    P->>M: section prompt with snippets
    M-->>P: streamed text deltas
    P->>S: appendEvent progress delta section
    S-->>U: SSE frames with seq
    P->>M: recommendation JSON prompt
    M-->>P: recommendation or error
    P->>P: parseRecommendation or template fallback
    P->>S: appendEvent complete with ReportPayload
    S-->>U: complete event
    U->>U: reducer sets result and HistoryStore saves
    Note over U,R: On stream silence event source polls GET /api/runs/runId/events after seq
    U->>R: GET /api/runs/runId/events after seq
    R-->>U: JSON state and remaining events
```

<!-- Text fallback: Browser posts start request to the Next.js API route; startRun validates and rate-limits, encodes a self-describing runId, and returns 202. Browser opens the SSE stream; streamRun hydrates or reconstructs the run in the in-memory store and starts runPipeline. Pipeline calls planner/model, parallel feed connectors, per-section model streaming (deltas), and recommendation assembly (parsed or template fallback); events are appended to RunStore and forwarded as SSE. On silence, the browser polls the events endpoint with after=seq to fetch remaining events. -->

### 2. Pipeline Internal Flow (V1)

```mermaid
flowchart TD
  Start["runPipeline record"] --> Plan["planSectors: model framing 4-5 sectors"]
  Plan -->|"planned >= 3 framings"| Shortlist["Use planned sector specs"]
  Plan -->|"failure or < 3"| Fixed["Fallback fixed SECTOR_CATALOGUE of 5 sectors"]
  Shortlist --> Feeds["Collect feeds per sector in parallel: News RSS + OSM Overpass"]
  Fixed --> Feeds
  Feeds --> AllFail{"Every source failed?"}
  AllFail -->|"yes"| ErrorEvent["emit error retryable and stop"]
  AllFail -->|"no"| Loop["For each sector: model section call with keepalive and deltas"]
  Loop --> Chunk["chunkSection at 32 KB with continuation more"]
  Chunk --> EmitSection["Emit section or partial event with citations"]
  EmitSection --> Next{"More sectors?"}
  Next -->|"yes"| Loop
  Next -->|"no"| Recommend["Model JSON recommendation call"]
  Recommend --> Parse{"Parses to ReportPayload?"}
  Parse -->|"yes"| Extras["Attach curated economics regulation charts TAM projections roadmap"]
  Parse -->|"no or model failed"| Fallback["fallbackRecommendation template payload"]
  Extras --> Validate["ReportPayloadSchema.parse"]
  Fallback --> Validate
  Validate --> Complete["Emit complete event and set state complete"]
```

<!-- Text fallback: runPipeline plans sectors via the model (falling back to the fixed 5-sector catalogue), collects News RSS and OSM feeds in parallel per sector (failing the run if all sources fail), then for each sector calls the model with keepalive and streamed deltas, chunks content at 32 KB, and emits section/partial events with citations. After all sectors it requests a JSON recommendation; valid output is combined with curated template extras, invalid or failed output falls back to a template report, both validated by ReportPayloadSchema before the complete event. -->

### 3. Stateless PDF Download

```mermaid
sequenceDiagram
    participant U as Browser u1-shell
    participant R as Next.js API route
    participant H as HTTP handlers
    participant P as PDF Renderer
    U->>R: POST /api/report/pdf report sections depth
    R->>H: reportPdf
    H->>H: validate ReportPayloadSchema and SectionSchema
    H->>P: renderPdf report sections depth
    P->>P: ensureStdFonts and buildPdfDocument
    P-->>H: PDF bytes
    H-->>U: 200 application/pdf attachment
    U->>U: download blob or show retryable error and print fallback
```

<!-- Text fallback: Browser posts the report, streamed sections, and depth to /api/report/pdf. reportPdf validates the payload and sections, calls renderPdf (which ensures standard fonts and builds the @react-pdf document), returns raw application/pdf bytes with an attachment filename; errors return a retryable Problem and the client offers the browser print fallback. -->
