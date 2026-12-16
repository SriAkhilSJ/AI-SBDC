## Developer Code Scan Results

### Scan Coverage
- **Analyzed deeply**:
  - `./`
  - `u1-shell/` (app shell source, components, state, lib, styles, tests, vite/ts configs, bundle-budget script, README, package.json)
  - `u2-research-api/` (Next.js route handlers, HTTP handlers, pipeline, model gateway, feed connectors, report builder/templates, PDF renderer, rate limit, logger, schemas wrapper, tests, vitest/next/vercel configs, shell-sync script, package.json)
  - `u3-contracts/` (Zod contract schemas, exports, tests, vitest/ts configs, README, package.json)
  - `.github/workflows/` (`live-smoke.yml`, `live-proof.yml`)
  - `docs/` (`nfr-budget-report.md`)
  - `blueprint.html` (interactive V2 UI blueprint demo, all markup/CSS/JS read)
  - `primary-validation-pack.md`
  - `README.md`, `V2-ARCHITECTURE.md`, `V2-AGENT-SPECIFICATIONS.md`, `V2-EVIDENCE-STANDARDS.md`, `V2-RESEARCH-METHODOLOGY.md`, `V2-ACCEPTANCE-TESTS.md`, `V2-IMPLEMENTATION-ROADMAP.md`
  - Root config/tooling: `.gitignore`, `.gitattributes`, `opencode.json`, `fix-aidlc-console-flash.ps1`; `AGENTS.md` (AI-DLC marked sections excluded from project analysis)
- **Skimmed only**: none
- **Left out**:
  - `u1-shell/node_modules/` (dependency folder, gitignored, not opened)
  - `u1-shell/dist/` (build output, gitignored, not opened)
  - `u2-research-api/node_modules/` (dependency folder, not opened)
  - `u2-research-api/.next/` (build output / IDE-tool cache, gitignored, not opened)
  - `u2-research-api/coverage/` (generated coverage report, gitignored, not opened)
  - `u2-research-api/dist/` (generated `tsconfig.tsbuildinfo` build cache, not opened)
  - `u2-research-api/public/shell/` (prebuild-synced copy of `u1-shell/dist`, gitignored, not opened)
  - `u3-contracts/node_modules/` (dependency folder, not opened)
  - `*.pdf` root report artifacts (`AI-SBDC_Project_Report.pdf`, `sbdc-case-file-whitefield.pdf`, `sbdc-professional-report-whitefield.pdf`) — generated/binary deliverables, not opened
  - `charts/*.png`, `report_assets/*.png` — binary image/report assets, not opened
  - `.aidlc/`, `aidlc/`, `.claude/`, `.opencode/` — AI-DLC harness/workspace install, excluded per brief (not project code)
  - `.git/` — VCS internals

### Packages Found
- `@sbdc/shell` (`u1-shell`) — frontend application package (private) — TypeScript / React 18 — browser shell: ChatGPT-style history sidebar, streaming research chat, result case file, localStorage history, PDF download client
- `@sbdc/research-api` (`u2-research-api`) — backend/application package (private) — TypeScript / Next.js 15 (Node runtime) — single Vercel function exposing run-start, SSE stream, events replay, PDF endpoints, plus static shell hosting; implements the V1 research pipeline and PDF rendering
- `@sbdc/contracts` (`u3-contracts`) — shared library package (private, no runtime) — TypeScript / Zod — single integration contract consumed in place by `u1-shell` and `u2-research-api` (request/response, SSE run events, report payload, error envelope, PDF request)

### Build System
- **Type**: npm (per package, no root `package.json` or workspaces file); `u1-shell` uses Vite 8; `u2-research-api` uses Next.js 15 with a `prebuild` shell-sync script; `u3-contracts` is source-exported (no build step); `u1-shell`/`u2-research-api` reference contracts via `file:../u3-contracts`
- **Config Files**: `u1-shell/package.json`, `u1-shell/tsconfig.json`, `u1-shell/vite.config.ts`, `u1-shell/scripts/assert-bundle-budget.mjs`; `u2-research-api/package.json`, `u2-research-api/tsconfig.json`, `u2-research-api/next.config.mjs`, `u2-research-api/vercel.json`, `u2-research-api/vitest.config.ts`, `u2-research-api/scripts/sync-shell.mjs`; `u3-contracts/package.json`, `u3-contracts/tsconfig.json`, `u3-contracts/vitest.config.ts`; per-package `package-lock.json`
- **Build Dependencies**: `@sbdc/shell` → `@sbdc/contracts` (file dependency); `@sbdc/research-api` → `@sbdc/contracts` (file dependency) and consumes `u1-shell/dist` via `prebuild` `sync-shell.mjs`; `u3-contracts` → `zod` only

### APIs Discovered
- **HTTP API (Next.js single catch-all `/api/[[...path]]`)** — `u2-research-api/app/api/[[...path]]/route.ts` + `u2-research-api/src/http/handlers.ts` — 6 methods/routes:
  - `POST /api/runs` (start run; 202 `{ runId }`)
  - `GET /api/runs/{runId}/stream` (SSE stream)
  - `GET /api/runs/{runId}/events?after=<seq>` (JSON event replay/resume)
  - `POST /api/runs/{runId}/pdf` (in-memory draft PDF)
  - `POST /api/report/pdf` (stateless PDF from posted report + sections)
  - catch-all 404 `validation` Problem
- **Static shell host (Next.js catch-all)** — `u2-research-api/app/[[...path]]/route.ts` — serves synced SPA shell at root origin with SPA fallback (1 catch-all GET)
- **Shared contract schemas (Zod)** — `u3-contracts/src/schemas/` — `StartRunRequestSchema`, `AcceptedRunSchema`, `RunEventSchema` (6 variants), `SectionSchema`, `ReportPayloadSchema`, `ProblemEnvelopeSchema`, `PdfRequestSchema`, plus report helper schemas (`ContactSchema`, `EconomicsBandSchema`, `RegulationItemSchema`, `ChartSeriesSchema`, `TamSamSomSchema`, `CustomerSegmentSchema`, `SwotSchema`, `YearProjectionSchema`, `RoadmapItemSchema`)
- **Internal TypeScript module APIs** — `u1-shell`: `ShellReducer`, `consumeStream`, `HistoryStore`, `resolvePlace`, `downloadReportPdf`, `routeProblem`, `sanitizeMarkdown`; `u2-research-api`: `runPipeline`, `planSectors`, `callModel`, `collectSectorFeeds`, `collectOsmSignals`, `buildReportExtras`, `parseRecommendation`, `chunkSection`, `renderPdf`, `buildPdfDocument`
- **External integrations called outbound** — OpenAI-compatible chat completions endpoint (`MODEL_BASE_URL`, default `https://api.openai.com/v1`; `MODEL_NAME`, default `gpt-4o-mini`), keyless Pollinations fallback (`https://text.pollinations.ai/openai`), Google News RSS search, OpenStreetMap Overpass API (`https://overpass-api.de/api/interpreter`), Google Fonts stylesheet in `u1-shell/index.html`

### Frameworks & Libraries
- `react` — 18.3.1 (declared `^18.3.1`) — UI runtime in `u1-shell` and `u2-research-api`
- `react-dom` — 18.3.1 — React DOM renderer
- `next` — `^15.1.0` (lock 15.5.29) — API route runtime + static host in `u2-research-api`
- `vite` — `^8.4.1` (lock 8.4.1) — build/dev server for `u1-shell`
- `typescript` — `^7.0.2` (lock 7.0.2) in `u1-shell`; `5.9.3` pinned in `u2-research-api` and `u3-contracts`
- `zod` — `3.25.76` — contract/schema validation in all three packages
- `@react-pdf/renderer` — `^4.0.0` (lock 4.9.2) — PDF document rendering in `u2-research-api`
- `pdfkit` — 0.21.0 (transitive) — standard-font AFM data/registration for react-pdf
- `marked` — `^18.4.0` (lock 18.4.0) — markdown rendering in `u1-shell`
- `dompurify` — `^3.5.1` (lock 3.5.1) — HTML sanitization for `MarkdownSection`
- `vitest` — `^5.1.2` (lock 5.1.2) in `u1-shell`; `3.2.7` in `u2-research-api` and `u3-contracts`
- `@testing-library/react` `^16.3.3`, `@testing-library/jest-dom` `^8.0.0`, `@testing-library/user-event` `^14.6.14`, `jsdom` `^31.0.1` — frontend test stack in `u1-shell`
- `@vitest/coverage-v8` — `^5.1.2` (`u1-shell`), `3.2.7` (`u2-research-api`, `u3-contracts`)
- `@vitejs/plugin-react` — `^6.3.1` — Vite React plugin
- `types/node` — `22.20.7` (`u2`, `u3`), `^26.6.11` (`u1`)

### Test Coverage
- **Test Directories**: `u1-shell/tests/` (12 files), `u2-research-api/tests/` (19 spec files including 2 under `tests/integration/`, plus `setup.ts` and 2 fixtures), `u3-contracts/tests/` (7 files)
- **Test Frameworks**: Vitest in all packages; `u1-shell` uses jsdom + Testing Library + jest-dom; `u2`/`u3` use node environment. `u2-research-api` tests stub fetch and never hit the network (`tests/setup.ts` sets a fake `VELONA_API_KEY`, `MODEL_BASE_URL`, `MODEL_NAME`)
- **Coverage Config**: present in all three `vitest.config.ts` with 80% line threshold on `src/**`; `docs/nfr-budget-report.md` records prior run 70/70 (`u1-shell`, coverage 83.04%), 79/79 (`u2`), 44/44 (`u3`, coverage 100%), 193/193 total, plus 16/16 live smoke checks (not re-run in this read-only scan)

### Code Quality Indicators
- **Linting**: no ESLint/Prettier config files found; only typecheck scripts (`tsc --noEmit`) and one orphan `// eslint-disable-next-line no-control-regex` comment at `u2-research-api/src/pipeline/planner.ts:31`
- **CI/CD**: `.github/workflows/live-smoke.yml` and `.github/workflows/live-proof.yml` — manual (`workflow_dispatch`) or push-to-workflow-file live checks against a deployed Vercel URL; no CI workflow that installs, builds, lints, typechecks, or runs unit tests; deployment config `u2-research-api/vercel.json` sets security headers and function durations (some entries point to route files that no longer exist)
- **Documentation**: root `README.md` is only `# AI-SBDC`; extensive V2 baseline docs (`V2-*.md`), a detailed `docs/nfr-budget-report.md`, `u1-shell/README.md`, `u3-contracts/README.md`, `primary-validation-pack.md`, and rich file-header comments throughout source; no README for `u2-research-api` (its `package.json` description serves that role); source files carry design-rationale comments referencing prior workflow artifacts (e.g., BR1, US1.2, NFR4.2, "ReMVP", "re-baseline R2")

### Technical Debt Signals
- V1 research core encodes template/fallback behaviour explicitly called out as disqualifying in `V2-ARCHITECTURE.md` §2: fixed 5-sector `SECTOR_CATALOGUE` fallback in `u2-research-api/src/feeds/catalogue.ts:15-60` and `src/pipeline/planner.ts:94`; curated economics/TAM/SAM/SOM/projections/roadmap in `src/report/templates.ts`; template report `fallbackRecommendation` and `fallbackSectionText` in `src/report/builder.ts:316-356`; model-unavailable runs still complete via template in `src/pipeline/orchestrator.ts:242-274` and `tests/errors.scenarios.spec.ts`
- Silent keyless fallback to Pollinations (`u2-research-api/src/model/gateway.ts:76-81`, `249-255`) — user idea text may be sent to an unstated third party; V2 requires explicit data policy and no silent fallback
- Self-describing base64url run IDs encode idea text, place, depth (`u2-research-api/src/pipeline/run-id.ts:16-26`); exposed in URLs and only mitigated in logs by hashing (`src/log/logger.ts:45-47`); V2 requires opaque IDs with server-side request storage
- In-memory per-instance run store (`u2-research-api/src/pipeline/run-store.ts:43-45`, `globalThis.__sbdcRunStore`) plus best-effort per-instance rate limiter (`src/ratelimit/bucket.ts`) — state lost on cold start; relies on hydrate/replay/restart heuristics (`STALL_MS=25s`, generation counter, 5s revive interval in `src/http/handlers.ts:43-59,178-185`)
- Stale `vercel.json` `functions` keys (`app/api/runs/route.ts`, `app/api/runs/[runId]/stream/route.ts`, `app/api/runs/[runId]/pdf/route.ts`) reference files that do not exist; actual API is the catch-all `app/api/[[...path]]/route.ts` with `maxDuration = 300`
- Uniform test-fixture duplication: the full `ReportPayload` literal is repeated across many test suites (e.g., `u1-shell/tests/App.flow.test.tsx:8-52`, `u1-shell/tests/ShellReducer.test.ts:10-54`, `u2-research-api/tests/*.spec.ts`)
- PDF renderer fragility: JSX-free custom `h()` React-18 element factory, dual CJS/ESM pdfkit font registration via `new Function("u", "return import(u)")`, `Font.load` warming, `as never` casts, and `any` callbacks in `u2-research-api/src/report/pdf.ts:66-154, 400-500`
- `V2-*.md` describe target architecture (LangGraph/Python/FastAPI/PostgreSQL) but no Python, FastAPI, LangGraph, SQLAlchemy, Redis, or migrations exist in the repo — V2 is documentation-only so far; `blueprint.html` proposes a different streaming event envelope (`assistant.message.delta`, `tool.*`, `evidence.discovered`, `auditor.*`) than the implemented `u3-contracts` SSE contract (`progress|delta|section|partial|complete|error`)
- Orphan/no-op code: `vi.doMock;` and always-true local flag in `u2-research-api/tests/run-start.scenarios.spec.ts:68-75`; unused `allRuns` export in `run-store.ts:73-75` (test helper only); `ROADMAP_BY_SECTOR` empty map fallback in `templates.ts:243`
- Toolchain version split: `u1-shell` on TypeScript 7.0.2 / Vite 8 / Vitest 5 vs `u2`/`u3` on TypeScript 5.9.3 / Vitest 3.2.7
- `.env.example` documents `VELONA_API_KEY` as fixed deployment env name; no secret values committed (tests use a clearly fake key in `tests/setup.ts`)

## Handoff Summary
- **Intent-relevant finding**: The repository holds a complete, well-tested V1 three-package TypeScript application (`u1-shell`, `u2-research-api`, `u3-contracts`) plus six V2 baseline design documents and a V2 UI blueprint (`blueprint.html`), with no V2 runtime code yet. The reusable pieces named in `V2-ARCHITECTURE.md` §14 exist in evidence: the React/Vite shell (`u1-shell/src/App.tsx`, components, state, `HistoryStore`, `MarkdownSection` sanitizer) and the research-paper PDF renderer (`u2-research-api/src/report/pdf.ts`); the contract package (`u3-contracts/src/schemas/*.ts`) defines the current wire contract that any Python/FastAPI replacement must either match or version. The V2-disqualifying V1 mechanics are concrete and localized: fixed-catalogue fallback (`src/feeds/catalogue.ts:15-60`), curated templates (`src/report/templates.ts`), template-complete fallback (`src/report/builder.ts:316-356`, `src/pipeline/orchestrator.ts:242-274`), keyless Pollinations fallback (`src/model/gateway.ts:76-81`), base64url self-describing run IDs (`src/pipeline/run-id.ts`), and in-memory run store (`src/pipeline/run-store.ts`). `blueprint.html` already sketches the V2 chat-first UI with plan approval, tool cards, citations, Auditor outcomes, and a proposed richer SSE event envelope.
- **Risks / follow-up**: (1) The approved V2 direction (LangGraph Python + FastAPI + PostgreSQL + Redis + object storage) is unimplemented — downstream stages should treat it as forward design, not existing code. (2) Preserving the PDF renderer is feasible but tightly coupled: `renderPdf(payload: ReportPayload, sections: Section[], depth)` depends on `@sbdc/contracts` TypeScript types and curated-template fields (`economics`, `regulation`, `charts`, `tamSamSom`, `financialProjection`, `roadmap`), and the font-registration workarounds in `pdf.ts` are fragile under Vercel Next.js bundling; moving to a separate Python/FastAPI service will require deciding how PDF rendering is hosted/called (Node renderer service vs port). (3) The current `u3-contracts` SSE contract (`progress`, `delta`, `section`, `partial`, `complete`, `error`) and `ReportPayload` schema encode V1 template/fallback semantics (required curated `economics`/`regulation`/`charts`, `ReportPayload` optional professional fields); V2 evidence-backed deliverables need a new content model while frontend/PDF reuse needs a compatibility shim or versioned contract. (4) `u2-research-api` serves the built shell from `public/shell` via its catch-all route and `sync-shell.mjs`; separating the V2 runtime API from Vercel functions affects this one-origin hosting arrangement (`u1-shell/src/App.tsx`/`PdfClient.ts` use relative `/api/...` URLs, `next.config.mjs` tracing rules, `vercel.json` headers/durations). (5) No CI runs unit tests — tests are local-only gates, and `docs/nfr-budget-report.md` numbers are a historical snapshot not re-verified here. (6) `vercel.json` function keys are stale relative to the catch-all route implementation. (7) Privacy: current code sends idea text to a keyless third-party fallback and embeds it in run IDs; V2 acceptance test A13 (`V2-ACCEPTANCE-TESTS.md`) will fail against V1 behaviour. (8) Test edits are needed for any contract change: V1 tests intentionally assert template fallbacks and fixed-catalogue behaviour (`streaming.scenarios.spec.ts`, `errors.scenarios.spec.ts`, `feeds.spec.ts`, `planner.spec.ts`), so they must be rewritten alongside the research-engine replacement rather than preserved verbatim.
