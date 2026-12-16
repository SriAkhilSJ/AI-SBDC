# API Documentation

## Surface Overview

V1 exposes one JSON/SSE/PDF HTTP API implemented as a single Next.js catch-all function (`runtime = "nodejs"`, `dynamic = "force-dynamic"`, `maxDuration = 300`): `u2-research-api/app/api/[[...path]]/route.ts` delegates to `u2-research-api/src/http/handlers.ts`. Types are the Zod schemas in `u3-contracts` (contract version `1.0.0`), re-exported by `u2-research-api/src/lib/schemas.ts`. A separate root catch-all serves the static SPA shell (`u2-research-api/app/[[...path]]/route.ts`).

**Authentication / authorization**: there is no end-user login, session, token, or CORS configuration. The only credential is the server-side `VELONA_API_KEY` used by `Model Gateway` for outbound model calls; it is never accepted from or returned to clients (`u2-research-api/src/model/gateway.ts:1-6,56-69`, `u2-research-api/.env.example`). Privacy relies on client acknowledgment + no server persistence (`u1-shell/src/components/PrivacyNoticeModal.tsx`).

## Common Conventions

- **Content type**: JSON request/response unless noted; PDF responses are raw `application/pdf`.
- **Error envelope** (every non-2xx REST response and every SSE `error` event): `{ "error": { "code": "...", "message": "...", "retryable": boolean } }` (`wrapProblem`, `u3-contracts/src/schemas/problem.ts:26-44`, `u2-research-api/src/lib/envelope.ts`).
  - Codes: `validation` (400, REST only, `retryable:false`), `unavailable` (503, `retryable:false`), `retryable` (503/429, `retryable:true`), `interrupted` (SSE only in practice, `retryable:true`).
  - `message` is fixed safe copy (≤500 chars) and is rejected by schema refine if it matches key-like `sk-...`, `ModelGateway`, `*_API_KEY*`, or stack-frame patterns.
- **Rate limits** (in-memory, per instance, keyed by first `x-forwarded-for` IP or `"local"`): 30 requests/minute and 3 runs/minute; exceeding either returns `429` with `{"error":{"code":"retryable","message":"Research hit a temporary snag. Please retry.","retryable":true}}` (`u2-research-api/src/ratelimit/bucket.ts:10-13`, `src/http/handlers.ts:87-92`).
- **Security headers**: route responses set `x-content-type-options: nosniff`, `x-frame-options: DENY`, `referrer-policy: strict-origin-when-cross-origin`; shell host adds HSTS; `vercel.json` repeats these globally plus asset/HTML caching (`u2-research-api/app/[[...path]]/route.ts:49-54`, `vercel.json:15-37`).

## Endpoints

### 1. `POST /api/runs` — Start a research run

- **Handler**: `startRun` (`src/http/handlers.ts:65-98`)
- **Request body** (`StartRunRequestSchema`, `u3-contracts/src/schemas/start-run.ts:13-20`):
  ```json
  { "text": "Protein-preserved healthy snacks in Whitefield", "place": "Whitefield", "depth": "deep" }
  ```
  - `text`: string, max 4000 chars, must contain non-whitespace; emoji/unicode preserved.
  - `place`: string min 1; server additionally rejects whitespace-only (`parsed.data.place.trim().length === 0`); never defaulted.
  - `depth`: `"short" | "deep"` required.
- **Responses**:
  - `202 Accepted` — `{ "runId": "r1.<base64url>" }` (`AcceptedRunSchema`). V1 `runId` encodes `{t,p,d,n}` (text, place, depth, random UUID) base64url with prefix `r1.`.
  - `400 Bad Request` — malformed JSON or whole-request validation failure → `validation` envelope (no run created).
  - `429 Too Many Requests` — rate cap exceeded → `retryable` envelope (`retryable:true`).
- **Notes**: returns before the pipeline runs; pipeline ownership is the stream/events request (`handlers.ts:27-34`).

### 2. `GET /api/runs/{runId}/stream` — SSE research stream

- **Handler**: `streamRun` (`src/http/handlers.ts:122-212`)
- **Request**: path `runId`; opens an SSE connection. No query params. Response `text/event-stream; charset=utf-8`, `cache-control: no-cache, no-transform`, `connection: keep-alive`, `x-accel-buffering: no`.
- **Behavior**:
  - Hydrates existing in-memory record, else decodes `runId` into a request and creates a record seeded with `selectShortlist(place)` (the fixed catalogue); undecodable id → `404` `{error:{code:"validation",message:"That research run is no longer available. Start a new research to continue.",retryable:false}}`.
  - Replays buffered events first, then forwards new events; closes after terminal `complete` or `error`.
  - Starts/restarts the pipeline when record is `created` or stalled (`STALL_MS = 25_000` without heartbeat); a 5 s interval revives stalled pipelines; generation token prevents interleaved runners.
- **Wire format**:
  ```
  event: <type>
  id: <seq>
  data: <JSON RunEvent>
  ```
- **`RunEvent` variants** (`u3-contracts/src/schemas/events.ts:37-75`):
  | `type` | Payload | Notes |
  |---|---|---|
  | `progress` | `seq`, `text` (≤500) | Safe-copy narration lines |
  | `delta` | `seq`, `key`, `title` (≤200), `text` (≤2000) | Live model text increments; throttled ~150 ms |
  | `section` | `seq`, `section: Section` | Settled section; `partial:false/undefined` |
  | `partial` | `seq`, `section: Section` | Section with failed sources (`partial:true`) |
  | `complete` | `seq`, `report: ReportPayload` | Terminal; validated payload |
  | `error` | `seq`, `error: ProblemEnvelope` | Terminal; stream codes only (`unavailable|retryable|interrupted`) |
  - `Section`: `{ key (string min 1), title (≤200), content (≤32768 UTF-8 bytes), partial?: boolean, continuation?: "none"|"more", citations?: string[] (urls ≤500, max 12) }` (`events.ts:14-27`).
  - `seq` is assigned monotonically from 1 by `appendEvent` (`run-store.ts:80-89`); after a freshly hydrated instance restart it resets to 1, which the client detects and accepts.

### 3. `GET /api/runs/{runId}/events?after=<seq>` — JSON event replay / resume

- **Handler**: `eventsRun` (`src/http/handlers.ts:227-246`)
- **Request**: path `runId`; query `after` (number, default 0; non-numeric → 0).
- **Response**: `200 application/json`
  ```json
  { "state": "created | streaming | complete | interrupted | failed", "events": [ /* RunEvent[] with seq > after */ ] }
  ```
  - If the record is not terminal, the handler waits for the pipeline up to 90 s before returning the buffered events.
  - Unknown/undecodable run id → `404` `validation` envelope.
- **Purpose**: client reconnect fallback on mobile/proxy SSE drops (`u1-shell/src/state/StreamConsumer.ts:149-175`).

### 4. `POST /api/runs/{runId}/pdf` — Server-memory PDF render

- **Handler**: `pdfRun` (`src/http/handlers.ts:248-306`)
- **Request body** (`PdfRequestSchema`): `{ "depth": "short" | "deep" }` (request's own depth, independent of run depth).
- **Responses**:
  - `200 application/pdf` with `content-disposition: attachment; filename="sbdc-research-<runId first 8 chars>.pdf"`.
  - `400` malformed JSON / invalid depth → `validation`.
  - `404` unknown run or no finished in-memory draft → `unknownRunProblem()` `validation` envelope (deliberately never re-runs pipeline for hydrated/forged ids).
  - `503` renderer crash → `retryable` envelope.
- **Note**: The current shell does not call this endpoint; it uses stateless `/api/report/pdf` (`u1-shell/src/lib/PdfClient.ts`). Kept for run-map path/tests.

### 5. `POST /api/report/pdf` — Stateless PDF render

- **Handler**: `reportPdf` (`src/http/handlers.ts:315-363`)
- **Request body**:
  ```json
  { "report": { /* ReportPayload */ }, "sections": [ /* Section[] max 8 */ ], "depth": "short|deep" }
  ```
  - `report` parsed with `ReportPayloadSchema`; `sections` kept only when each passes `SectionSchema`, capped at 8; `depth` must be `short` or `deep`.
- **Responses**: `200 application/pdf` attachment `sbdc-research-<runId first 8 chars>.pdf`; `400 validation`; `503 retryable` on render failure. Nothing is looked up in server memory.

### 6. Any other `/api/...`

- `404` with `{"error":{"code":"validation","message":"Some details in your request are missing or invalid. Please check and try again.","retryable":false}}` (`Validation` body from `problemBody("validation")`), for both GET and POST.

### 7. `GET /` and `GET /{...path}` — Static shell host

- **Handler**: `u2-research-api/app/[[...path]]/route.ts`
- **Behavior**: serves files from `<cwd>/public/shell` (or module-relative fallback) with content-type map; unknown paths fall back to `index.html` (SPA); if no shell built/synced, returns `200 text/plain` notice "AI-SBDC research API is running. The shell is served here once u1-shell is built and synced (prebuild)."
- **Caching**: hashed assets (`-<8+ char hash>.(js|css|woff2|png|jpg|svg)`) `public, max-age=31536000, immutable`; HTML/other `no-cache`.
- **Headers**: HSTS, nosniff, frame DENY, referrer-policy. Path traversal is blocked by `filePath.startsWith(shellRoot)` containment check.

## Request / Response Contract Reference (`u3-contracts`)

- `ReportPayloadSchema` (`u3-contracts/src/schemas/report.ts:114-141`) requires:
  - `runId`, `sector`, `trending`, `problemStatement` (≤4000), `contacts: Contact[]`, `place`, `savedAt` (ISO datetime), `economics` (`capex`, `monthlyCost`, `margin`, `breakEven`, `note`, `costStructure` ≥2 buckets with `pct` 0–100), `regulation` (≥3 items `{name, authority, note?}`), `charts` (≥2 bar charts with ≥2 non-negative bars).
  - Optional: `nextSteps` (≤6 strings ≤200), `executiveSummary` (≤2000), `industryAnalysis` (≤4000), `customerSegments` (≤6 of `{segment, profile, need, channel, wtp}`), `swot` (each quadrant 1–6 strings ≤200), `businessModel` (≤2000), `tamSamSom` (`tam`, `sam`, `som` ≤120, `note` ≤400), `financialProjection` (≤5 years of units/revenue/cogs/grossProfit/expenses/netProfit/netMargin), `roadmap` (≤10 `{weeks, milestone, deliverable}`), `executiveSummaryNote` (≤400).
- `EconomicsBandSchema` / `TamSamSomSchema` / `YearProjectionSchema` comments state values are curated benchmark ranges, never model-invented (`report.ts:12-16,52-58,83-93`).

## External Integrations (Outbound)

| Integration | Endpoint / env | Contract notes |
|---|---|---|
| Model provider (primary) | `${MODEL_BASE_URL ?? "https://api.openai.com/v1"}/chat/completions`, `${MODEL_BASE_URL}/models`, model `MODEL_NAME ?? gpt-4o-mini`, bearer `VELONA_API_KEY` | OpenAI-compatible SSE streaming; 401/403→`unavailable`, 400/404/422→probe `/models` once then `retryable`, 429/5xx→up to 3 retries with jitter; usage logged as token counters only (`src/model/gateway.ts:61-69,119-225`) |
| Keyless fallback | `MODEL_FALLBACK_URL ?? https://text.pollinations.ai/openai`, `MODEL_FALLBACK_NAME ?? openai`, optional `MODEL_FALLBACK_KEY` | Used when primary fails/has no key, except under `VITEST`; **silent third-party fallback flagged by V2** (`gateway.ts:76-81,249-255`) |
| Google News RSS | `https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en` | Only `{query}` interpolated URL-encoded; 5 s timeout; titles only (`src/feeds/catalogue.ts:11-12`, `client.ts:24-66`) |
| OpenStreetMap Overpass | `https://overpass-api.de/api/interpreter?data=<encoded QL>` | 4 s QL timeout + 5 s abort; sanitized place; returns count + up to 4 names; 0 results treated as failed parse (`src/feeds/osm.ts`) |
| Google Fonts | `https://fonts.googleapis.com/css2?family=Inter...` in `u1-shell/index.html` | Browser-loaded Inter font stylesheet |

## Frontend ↔ API Usage Map

- `u1-shell/src/App.tsx` → `POST /api/runs`, then `consumeStream(runId, ..., resumeFn)` → `GET /api/runs/{runId}/stream` and `GET /api/runs/{runId}/events?after=<seq>`.
- `u1-shell/src/lib/PdfClient.ts` → `POST /api/report/pdf`.
- No calls to `POST /api/runs/{runId}/pdf` from current UI.

## V2 Contract Notes (Planned, Not Implemented)

- `blueprint.html:461-469` proposes a V2 event envelope `{ event_id, run_id, type, invocation_id, tool, status, message, timestamp }` with event types `assistant.message.*`, `research.activity`, `tool.*`, `evidence.discovered`, `auditor.*`, `report.section.delta`, `report.completed`, `run.completed`, `run.failed`; this is a blueprint suggestion and differs from the implemented `RunEvent` schema.
- `V2-ARCHITECTURE.md:58,160-173` names a FastAPI application API with run management/contracts/authz and Pydantic schemas; `V2-EVIDENCE-STANDARDS.md:7-23,99-109` defines the `EvidenceRecord` shape and audit-event requirements. No FastAPI routes or database schema migrations exist in the repository.
