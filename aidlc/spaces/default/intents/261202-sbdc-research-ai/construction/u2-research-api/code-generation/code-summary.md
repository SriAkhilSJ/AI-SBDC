# Code Summary — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/code-generation/`
Date: 2026-12-03
Stage: Code Generation (stage 17 of 19), unit `u2-research-api`. Plan: `code-generation-plan.md` (18 steps, approved msg `d52889ca`).

## What was built

The one small backend (`u2-research-api/`, standalone npm package `@sbdc/research-api`), implementing `@sbdc/contracts` in place:

| Area | Files | Notes |
|---|---|---|
| API routes | `app/api/[[...path]]/route.ts` (one function, dispatch) + `src/http/handlers.ts` (start / stream / pdf / stateless report-pdf) | Contract paths exactly; Problem envelope on every non-2xx |
| Shell hosting | `app/[[...path]]/route.ts` + `scripts/sync-shell.mjs` | Q4 A one-project/one-origin: u1's built shell served at `/` with the infra-spec cache headers; copied into `public/shell` at prebuild |
| Pipeline | `src/pipeline/orchestrator.ts`, `src/pipeline/run-store.ts` | ResearchRun state machine, seq-ordered events, partial labels, idle-window watchdog (RES2 → `error interrupted`), zero persistence |
| Feeds | `src/feeds/catalogue.ts`, `src/feeds/client.ts`, `src/feeds/osm.ts` | Fixed 5-sector catalogue (BR3), `{query}` URL-encoded into fixed RSS templates (SSRF-impossible), 5 s hard timeout/feed (NFR1.2), plus the OpenStreetMap Overpass second source class (FR9) wired into `collectSectorFeeds`, labelled untrusted output |
| Model | `src/model/gateway.ts` | Sole `VELONA_API_KEY` reader (AUTHZ1), OpenAI-compatible streaming fetch, self-healing model selection on 400/404/422, keyless open fallback (Pollinations) when the primary fails, ≤ 3 jittered in-run retries (BR5.4), typed `ModelError` mapping, usage/duration logging only |
| Report & PDF | `src/report/builder.ts`, `src/report/templates.ts`, `src/report/pdf.ts` | Section chunking ≤ 32 KB (continuation:more), `ReportPayloadSchema` validation before `complete`, curated MSME templates for economics/regulation/TAM/financials/roadmap, `@react-pdf/renderer` bytes (no share link); PDF depth selector controls the extended section set |
| Shared | `src/lib/envelope.ts` (fixed safe-copy table), `src/lib/schemas.ts` (contract re-exports), `src/log/logger.ts` (allowlisted JSON log families; run ids logged as a hash), `src/ratelimit/bucket.ts` (30 req/min + 3 runs/min) | Envelope scrub is schema-belted (forbidden patterns) |
| Config | `package.json`, `tsconfig.json` (strict), `vitest.config.ts`, `next.config.mjs`, `vercel.json` (streaming/headers/maxDuration), `.env.example` | Zero secrets in the build graph |
| Tests | `tests/` — 18 files, **93 tests** (BDD scenario suites + unit suites + integration), fixtures | BDD per Testing Contract; `cd u2-research-api && npx vitest run` |

## Verification results (this stage)

- `cd u2-research-api && npx vitest run` → **93/93 passed** (18 files).
- `cd u2-research-api && npx tsc --noEmit -p tsconfig.json` → clean (strict, noUncheckedIndexedAccess).
- `cd u2-research-api && npx vitest run --coverage` → **91.62% lines / 94.25% functions** on `src/**` (floor 80 — met).
- `cd u2-research-api && npm run build` (`next build`) → clean; dynamic routes compiled.

## Decisions made inside the plan's steps (named, not invented data)

- **Unknown/expired runId** maps to HTTP 404 with the `validation` envelope ("That research run is no longer available…", retryable:false) — no `not_found` code exists in the contract, and the client's fix is a new run, not a retry (BR7.2).
- **Whitespace-only `place`** is rejected 400 at the server (BR1.1 non-empty-after-trim discipline; the contract's `min(1)` alone admits " ").
- **ModelCall shape**: `callModel({ messages })`; prompt arrays are wrapped by the orchestrator.
- **Idle-window watchdog** (`IDLE_WINDOW_MS`, default 60 s): a silent run surfaces `error interrupted` (RES2) — the SSE route's listener drop does NOT kill the run (BR1.3).
- **Static shell**: catch-all route serves `public/shell` (SPA fallback to `index.html`); missing shell (u1 not built) serves a plain text notice in dev, fails the CI build via `scripts/sync-shell.mjs` (cicd stage 5 builds u1 first).

## How to run

- Tests: `cd u2-research-api && npx vitest run` (unit-scoped; see `unit-test-instructions.md`).
- Dev server: `cd u2-research-api && npm run dev` (needs `VELONA_API_KEY` in `.env.local` for live runs; tests never need it).
- Build: `cd u2-research-api && npm run build` (prebuild syncs `u1-shell/dist` into `public/shell` when present).

## Loop-back 1 repair (Build-and-Test → code-generation replay)

- `app/[[...path]]/route.ts`: shell root now resolved by exported `findShellRoot(cwd)` — first existing candidate of `<cwd>/public/shell` (production-safe under `next start`), then the legacy module-relative path; the compiled-output resolution (`.next/public/shell`) was the SHELL-HOST failure Build-and-Test caught live.
- Serving extracted to exported `shellResponse(shellRoot, rel)` (containment + infra-spec cache rules + SPA fallback unchanged); `GET` composes the two plus the missing-shell notice.
- Regression scenario `tests/shell-host.scenarios.spec.ts` (4 tests): fixture-tree resolution, immutable/no-cache headers, SPA fallback, and a deterministic cwd-level `GET /` check (works on CI where `public/shell` is uncommitted and locally after sync).
- Suite: **73/73** green; `tsc --noEmit` clean.

## Known gaps / honest notes

- Live feed quality depends on the public RSS endpoint (by design: failures degrade to `partial`, DEGR1).
- The provider model name/base URL are env-overridable (`MODEL_NAME`, `MODEL_BASE_URL`) but not user-facing.
- `test:coverage` enforces the 80% floor on `src/**` per unit; the project-wide floor is Build and Test's judgment on the full suite.
