# Code Structure

## Repository Layout

```
AI-SBDC/
├── u1-shell/                 React 18 + TypeScript + Vite browser shell (@sbdc/shell)
│   ├── src/
│   │   ├── App.tsx, main.tsx
│   │   ├── components/       AppShell, Composer, StreamView, ResultView, HistoryPanel,
│   │   │                     Blocks, MarkdownSection, LiveRegion, PrivacyNoticeModal
│   │   ├── state/            ShellReducer, StreamConsumer
│   │   ├── lib/              contracts re-export, HistoryStore, PlaceResolver,
│   │   │                     PdfClient, DegradationRouter, PerfMarks
│   │   └── styles/app.css
│   ├── tests/                12 Vitest/Testing-Library suites + setup
│   ├── scripts/assert-bundle-budget.mjs
│   └── index.html, package.json, tsconfig.json, vite.config.ts, README.md
├── u2-research-api/          Next.js 15 API + shell host (@sbdc/research-api)
│   ├── app/
│   │   ├── api/[[...path]]/route.ts   one API Vercel function (GET/POST dispatch)
│   │   └── [[...path]]/route.ts       static shell host catch-all
│   ├── src/
│   │   ├── http/handlers.ts           startRun, streamRun, eventsRun, pdfRun, reportPdf
│   │   ├── pipeline/                  orchestrator, planner, run-id, run-store
│   │   ├── feeds/                     catalogue, client (RSS), osm (Overpass)
│   │   ├── model/gateway.ts           OpenAI-compatible streaming client + fallback
│   │   ├── report/                    builder, templates, pdf
│   │   ├── lib/                       envelope, schemas re-export + utf8Bytes
│   │   ├── ratelimit/bucket.ts        in-memory per-IP buckets
│   │   ├── log/logger.ts              allowlisted JSON stdout logs
│   │   └── pdfkit-shim.d.ts
│   ├── scripts/sync-shell.mjs         copies u1-shell/dist -> public/shell
│   ├── tests/                         19 suites (17 unit/BDD scenarios + integration) + setup + fixtures,
│   │   └── integration/               pdf.int.spec.ts, stream.int.spec.ts
│   └── package.json, tsconfig.json, next.config.mjs, vercel.json, vitest.config.ts, .env.example
├── u3-contracts/             shared Zod contract package (@sbdc/contracts)
│   ├── src/index.ts, schemas/{index,start-run,events,report,pdf,problem}.ts
│   ├── tests/                7 Vitest suites
│   └── package.json, tsconfig.json, vitest.config.ts, README.md
├── .github/workflows/        live-smoke.yml, live-proof.yml (deployment live checks)
├── docs/nfr-budget-report.md
├── V2-ARCHITECTURE.md, V2-AGENT-SPECIFICATIONS.md, V2-EVIDENCE-STANDARDS.md,
│   V2-RESEARCH-METHODOLOGY.md, V2-ACCEPTANCE-TESTS.md, V2-IMPLEMENTATION-ROADMAP.md
├── blueprint.html            interactive V2 UI blueprint demo (mock events, review-only)
├── primary-validation-pack.md
├── charts/*.png, report_assets/*.png, *.pdf (sample/generated artifacts)
└── root config: .gitignore, .gitattributes, opencode.json, AGENTS.md, fix-aidlc-console-flash.ps1
```

No root `package.json` or workspace manifest exists; each package installs and builds independently. `@sbdc/contracts` is consumed in place via `file:../u3-contracts` (`u1-shell/package.json:14`, `u2-research-api/package.json:18`).

## File Classification

| File | Category | Purpose / notes |
|---|---|---|
| `u3-contracts/src/index.ts` | Model/Entity | Re-exports schemas; `CONTRACT_VERSION = "1.0.0"` |
| `u3-contracts/src/schemas/start-run.ts` | Model/Entity | `StartRunRequestSchema` (text ≤4000 non-blank, place, depth short/deep), `AcceptedRunSchema` |
| `u3-contracts/src/schemas/events.ts` | Model/Entity | `SectionSchema` (32 KB UTF-8 cap, citations ≤12), discriminated `RunEventSchema` (progress/delta/section/partial/complete/error), `SSE_EVENT_TYPES` |
| `u3-contracts/src/schemas/report.ts` | Model/Entity | `ReportPayloadSchema` + contact/economics/regulation/chart/TAM/SAM/SOM/segment/SWOT/projection/roadmap schemas |
| `u3-contracts/src/schemas/pdf.ts` | Model/Entity | `PdfRequestSchema {depth}`, `PDF_CONTENT_TYPE` |
| `u3-contracts/src/schemas/problem.ts` | Model/Entity | `ProblemEnvelopeSchema` codes `validation|unavailable|retryable|interrupted`, forbidden-message refine, `wrapProblem` |
| `u2-research-api/app/api/[[...path]]/route.ts` | Controller/Handler | Pathname regex dispatch for GET/POST under `/api`; `runtime="nodejs"`, `maxDuration=300` |
| `u2-research-api/app/[[...path]]/route.ts` | Controller/Handler / Static host | Finds `public/shell`, streams files with content types, cache and security headers, SPA fallback, fallback notice |
| `u2-research-api/src/http/handlers.ts` | Controller/Handler | Request validation, rate limiting, SSE construction/replay, events polling, PDF endpoints |
| `u2-research-api/src/pipeline/orchestrator.ts` | Service/UseCase | Pipeline: planner → feeds → section synthesis → assembly; keepalive, watchdog, generation token, error mapping |
| `u2-research-api/src/pipeline/planner.ts` | Service/UseCase | Model-driven sector framing with sanitize/parse and fixed-catalogue fallback |
| `u2-research-api/src/pipeline/run-id.ts` | Model/Entity / Utility | Base64url self-describing runId encode/decode (`r1.` prefix) |
| `u2-research-api/src/pipeline/run-store.ts` | Repository/DAO (in-memory) | `RunRecord` type, globalThis-backed `Map`, `createRun/getRun/appendEvent/setState/isTerminal/resetStore` |
| `u2-research-api/src/feeds/catalogue.ts` | Service/UseCase / Static data | Fixed 5-sector `SECTOR_CATALOGUE`, `selectShortlist`, `localize`, OSM category tags, `buildSectorSpec` |
| `u2-research-api/src/feeds/client.ts` | Service/UseCase / Repository | Google News RSS fetch with 5 s timeout, regex title parse, parallel sector collection, OSM merge |
| `u2-research-api/src/feeds/osm.ts` | Service/UseCase / Repository | Overpass QL builder with place sanitization, count + sample names, FeedResult degradation |
| `u2-research-api/src/model/gateway.ts` | Service/UseCase | Primary OpenAI-compatible streaming client, model probe, retries, keyless Pollinations fallback, `ModelError` |
| `u2-research-api/src/report/builder.ts` | Service/UseCase | Prompts, 32 KB chunking, recommendation parsing/sanitization, report extras, template fallback text/payload, `ReportValidationError` |
| `u2-research-api/src/report/templates.ts` | Static data | Curated India MSME economics/regulation/TAM/projections/roadmap/advisor steps + cost chart |
| `u2-research-api/src/report/pdf.ts` | Service/UseCase / Renderer | `@react-pdf/renderer` research-paper PDF document, SVG bar charts, font registration, `pdfSafe`, `h()` factory |
| `u2-research-api/src/lib/schemas.ts` | Utility / Model | Contract re-exports + `utf8Bytes` helper |
| `u2-research-api/src/lib/envelope.ts` | Utility / Middleware-like | Fixed safe-copy table, `problem/problemBody/unexpectedProblem/unknownRunProblem`, `ProblemError` |
| `u2-research-api/src/ratelimit/bucket.ts` | Middleware/Utility | In-memory per-instance sliding window caps (30 request/min, 3 run/min per IP) |
| `u2-research-api/src/log/logger.ts` | Utility / Middleware | JSON stdout allowlisted log fields; hashes run_id |
| `u2-research-api/scripts/sync-shell.mjs` | Configuration/Build | Copies `../u1-shell/dist` to `public/shell`; errors in CI when missing |
| `u1-shell/src/App.tsx` | Controller/Handler (UI orchestration) | Reducer wiring, run-start fetch, stream consumption, save-on-complete, privacy gate, perf marks |
| `u1-shell/src/main.tsx` | Configuration | React root mount |
| `u1-shell/src/state/ShellReducer.ts` | Service/UseCase (state machine) | Phases, actions, single-flight submit, section upsert/continuation, terminal event gate, error mapping |
| `u1-shell/src/state/StreamConsumer.ts` | Service/UseCase | EventSource subscription for all SSE names, schema validation, seq dedupe/restart handling, silence polling resume |
| `u1-shell/src/components/AppShell.tsx` | Static/UI component | Sidebar + main layout, phone drawer with focus management/Esc |
| `u1-shell/src/components/Composer.tsx` | Static/UI component | Idea textarea, place chip/ask form, depth selector, submit |
| `u1-shell/src/components/StreamView.tsx` | Static/UI component | Progress lines, section cards, partial badges, citations, live delta drafts |
| `u1-shell/src/components/ResultView.tsx` | Static/UI component | Case-file rendering, charts, economics/regulation/contacts, PDF/print/new actions |
| `u1-shell/src/components/HistoryPanel.tsx` | Static/UI component | History list, empty CTA, unavailable state, save notice |
| `u1-shell/src/components/Blocks.tsx` | Static/UI component | `ErrorBlock` (role=alert, focuses retry) |
| `u1-shell/src/components/MarkdownSection.tsx` | Utility/UI | `marked` render + DOMPurify allowlist, link hardening, single `dangerouslySetInnerHTML` |
| `u1-shell/src/components/PrivacyNoticeModal.tsx` | Static/UI component | First-run acknowledgment modal |
| `u1-shell/src/components/LiveRegion.tsx` | Static/UI component | Polite screen-reader status region |
| `u1-shell/src/lib/contracts.ts` | Utility | Re-export of `@sbdc/contracts` only |
| `u1-shell/src/lib/HistoryStore.ts` | Repository/DAO (localStorage) | Versioned records, v0→v1 migration, validate-on-read, cap 50, quota eviction |
| `u1-shell/src/lib/PlaceResolver.ts` | Utility | Regex place extraction + stop words; returns `{kind:"place"}` or `{kind:"ask"}` |
| `u1-shell/src/lib/PdfClient.ts` | Repository/Client | Stateless POST `/api/report/pdf`, blob download, 150 s abort, print fallback |
| `u1-shell/src/lib/DegradationRouter.ts` | Utility | Problem code → fixed block copy; HTTP status → code |
| `u1-shell/src/lib/PerfMarks.ts` | Utility | Dev-only User Timing marks |
| `u1-shell/src/styles/app.css` | Static/Asset | Hand-rolled design tokens, responsive drawer, chat feed, print stylesheet |
| `u1-shell/scripts/assert-bundle-budget.mjs` | Configuration/Build | 150 KB gzip budget check on built entry assets |
| `u1-shell/tests/*`, `u2-research-api/tests/*`, `u3-contracts/tests/*` | Test | Vitest suites: unit, BDD-style scenario specs, PDF/stream integration stubs, fixtures |
| `.github/workflows/live-smoke.yml`, `live-proof.yml` | Configuration/CI | Manual/path-triggered live HTTP/SSE/PDF checks against deployed URL |
| `blueprint.html` | Static/Asset (design prototype) | Self-contained V2 chat-first UI blueprint with simulated streaming events |
| `V2-*.md`, `docs/nfr-budget-report.md`, `primary-validation-pack.md` | Configuration/Docs | Architecture baseline, test/NFR report, example primary-research pack |

## Code Patterns

- **Schema-first contract boundary**: every wire shape is defined once in `u3-contracts` (Zod) and re-exported through `src/lib/schemas.ts` / `src/lib/contracts.ts`; server and client parse at boundaries (`StartRunRequestSchema.safeParse`, `RunEventSchema.safeParse`, `ReportPayloadSchema.parse`, `ProblemEnvelopeSchema.parse`).
- **Discriminated unions** for `RunEvent` (`type` field) and exhaustive handling in `ShellReducer`; unknown types ignored for forward compatibility.
- **Fixed copy/allowlist security pattern**: error envelopes come from a static table, never exception text; logs accept only allowlisted scalar fields and hash the raw run id; markdown passes through DOMPurify allowlist.
- **Injected seams for testability**: `planSectors(..., call = callModel)`, handler exports testable functions, `consumeStream(..., ctor, resume)`, `fetch` stubbed via `vi.stubGlobal`.
- **In-process global singleton pattern** for HMR-safe per-instance state: `globalThis.__sbdcRunStore`, `globalThis.__sbdcLimiter` (`run-store.ts:44-45`, `bucket.ts:38-39`).
- **SSE framing**: named events `event: <type>\nid: <seq>\ndata: JSON\n\n`; client registers one listener per `SSE_EVENT_TYPES` name (not `onmessage`) and dedupes by `seq`.
- **Degradation-first pipeline**: feed timeouts and failures are captured as typed `FeedResult`/`SectorFeedOutcome` with `error: "timeout" | "http" | "parse" | "none"` and `allFailed`; per-section failures produce `partial` events; model failures produce template sections/reports.
- **Keepalive + watchdog + generation token**: 15 s presence tick during model calls; 25 s heartbeat stall restart; 60 s idle watchdog; generation token makes stale runners inert after restarts (`orchestrator.ts:29-91`, `handlers.ts:43-59`).
- **Defensive model-output parsing**: strip markdown fences, JSON.parse in try/catch, sanitize control chars/markup/URLs, cap lengths/counts, whitelist sector names/categories (`planner.ts:28-71`, `builder.ts:172-303`).
- **Hand-built PDF element tree** (`h()` returning plain React-18 element objects) because of React 19 JSX-symbol mismatch with `@react-pdf/renderer`'s reconciler (`pdf.ts:6-20,109-129`).

## Dependency Adjacency Highlights

Internal module edges (runtime):

- `u2-research-api/app/api/[[...path]]/route.ts` → `src/http/handlers.ts`
- `src/http/handlers.ts` → `src/lib/{schemas,envelope}`, `src/ratelimit/bucket`, `src/pipeline/{run-store,run-id,orchestrator}`, `src/feeds/catalogue`, `src/report/pdf`, `src/log/logger`
- `src/pipeline/orchestrator.ts` → `src/pipeline/{run-store,planner}`, `src/feeds/{client,catalogue}`, `src/model/gateway`, `src/report/builder`, `src/log/logger`, `src/lib/{envelope,schemas}`
- `src/pipeline/planner.ts` → `src/model/gateway`, `src/feeds/catalogue`, type `src/pipeline/run-store`
- `src/feeds/client.ts` → `src/feeds/{catalogue,osm}`, type `src/pipeline/run-store`
- `src/feeds/osm.ts` → type-only `src/feeds/client` (`FeedResult`; erased at runtime — no runtime cycle)
- `src/report/builder.ts` → `src/lib/schemas`, `src/feeds/{catalogue,client}`, `src/report/templates`, type `src/pipeline/run-store`
- `src/report/pdf.ts` → `src/lib/schemas`, `src/report/templates`
- `src/report/templates.ts` → `src/lib/schemas` (types)
- `src/lib/envelope.ts` → `@sbdc/contracts`; `src/lib/schemas.ts` → `@sbdc/contracts`
- `u1-shell/src/App.tsx` → `components/*`, `state/{ShellReducer,StreamConsumer}`, `lib/{HistoryStore,PlaceResolver,DegradationRouter,PerfMarks,contracts}`
- `u1-shell/src/components/AppShell.tsx` → `HistoryPanel` → `lib/HistoryStore`
- `u1-shell/src/components/StreamView.tsx` → `lib/contracts`, `components/MarkdownSection`; `ResultView.tsx` → `MarkdownSection`, `lib/PdfClient`
- `u3-contracts/src/schemas/index.ts` → each schema module; `events.ts` → `problem.ts`, `report.ts`

No circular runtime imports were identified. The only near-cycle is type-only `osm.ts` ↔ `client.ts`.

Cross-package edges: `u1-shell` → `u3-contracts` (`file:`), `u2-research-api` → `u3-contracts` (`file:`), `u2-research-api` prebuild consumes `u1-shell/dist` on disk. No dependency from `u3-contracts` to either consumer.
