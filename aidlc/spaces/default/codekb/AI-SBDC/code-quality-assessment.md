# Code Quality Assessment

## Test Presence

| Package | Test files | Test calls (`it`/`test` occurrences) | Frameworks / environment | Coverage config |
|---|---|---|---|---|
| `u1-shell` | 12 files in `tests/` | 72 | Vitest 5.1.2, jsdom, Testing Library, jest-dom | `vite.config.ts` v8 provider, `include: ["src/**"]`, `lines: 80`, `reportsDirectory: "test"` |
| `u2-research-api` | 19 spec files (incl. 2 under `tests/integration/`) + setup + 2 fixtures | 95 | Vitest 3.2.7, node env; fetch stubbed, no network | `vitest.config.ts` `include: ["src/**"]`, `lines: 80` |
| `u3-contracts` | 7 files in `tests/` | 49 | Vitest 3.2.7, node env | `vitest.config.ts` v8 provider, `include: ["src/**"]`, `lines: 80` |

Test breadth observed:
- `u1-shell`: reducer state-machine tests, SSE consumer (named listeners, unknown types, malformed frames, seq dedupe/restart, silence polling resume), HistoryStore migration/cap/quota/corrupt blob, XSS corpus for `MarkdownSection` (script/img/iframe/svg/javascript links), PDF client, place resolver, degradation routing, focus management, depth blocks, full App flow (privacy modal, submit→stream→result, ReMVP notes persist below case file, single-flight, 503 retry, interruption, history read-only, ask-place).
- `u2-research-api`: BDD-style scenario files (`run-start`, `streaming`, `errors`, `pdf`, `shell-host`), contract envelope fixed-copy/key-scrub tests, gateway retries/key custody/Pollinations fallback test, planner sanitization/fallback, catalogue SSRF template encoding, feed timeout/parse/http failures, OSM query injection, report builder chunking/prompts/parsing/nextSteps, PDF content assertions (research-paper structure, ≥2 SVG figures, economics not model-sourced, real signal-count charts), PDF safe text/element factory, rate limiter windows, route glue, shell host path/caching, integration stubs for stream and PDF bytes.
- `u3-contracts`: schema acceptance/rejection across start-run, events (32 KB byte cap, discriminated union, seq), report + depth blocks, problem envelope forbidden patterns, PDF request, contract fixtures (`CONTRACT_VERSION`).
- Historical result documented in `docs/nfr-budget-report.md:10-22`: 70/70 (`u1-shell`, coverage 83.04%), 79/79 (`u2-research-api` incl. 6 PDF regression tests), 44/44 (`u3-contracts`, coverage 100%), 193/193 local total; 16/16 live smoke checks. Not re-run during this read-only scan (per brief, no tests/builds executed).

## Linting & Formatting

- **Lint config**: absent — no `.eslintrc*`, `eslint.config.*`, `.prettierrc*`, ruff/other config in repo. Only one `// eslint-disable-next-line no-control-regex` comment in `u2-research-api/src/pipeline/planner.ts:31` (orphaned, no ESLint installed).
- **Static checks**: `typecheck` script (`tsc --noEmit`) in all three packages; strict compiler flags (see `technology-stack.md`). No formatting or lint script in CI.
- **Bundle budget**: `u1-shell` build runs `scripts/assert-bundle-budget.mjs` enforcing ≤150 KB gzip initial JS/CSS.

## CI/CD

- `.github/workflows/live-smoke.yml` — `workflow_dispatch` or push touching the workflow file; targets a default Vercel preview URL; waits for deployment, probes `velona.in/v1`, checks shell root doctype/cache/security headers, hashed asset immutable cache, 400 validation envelope + latency, streams a real run, checks events counts/complete payload/place/key scrub, downloads PDF and checks `%PDF` magic.
- `.github/workflows/live-proof.yml` — `workflow_dispatch` or push touching itself; nonce-stamped live run, decodes base64 runId, asserts place/charts/economics/regulation/nextSteps/nonce-nonleak/section place-scoping, writes proof into an AI-DLC audit file and commits/pushes it.
- **No CI for unit tests, typecheck, lint, build, or coverage thresholds**; those are local-only scripts. `vercel.json` provides headers/function duration config (partially stale route keys, see below).

## Documentation Quality

- **Strengths**: extensive design-rationale headers and inline comments in nearly every source file referencing requirement IDs (BR/US/NFR/AC) and prior loop-back fixes; detailed V2 baseline documents (architecture, agents, evidence standards, methodology, acceptance tests, roadmap); `docs/nfr-budget-report.md` with metrics and PDF debug history; `primary-validation-pack.md` example primary-research templates; package READMEs for `u1-shell` and `u3-contracts`; `u2-research-api/package.json` description; `blueprint.html` annotated prototype notes.
- **Gaps**: root `README.md` is one line (`# AI-SBDC`); no README for `u2-research-api`; no developer onboarding/setup guide for running all three packages together; some comments/doc references cite external intent artifacts and re-baseline labels (R2/R6/ReMVP) that mean little without prior workflow context; `docs/nfr-budget-report.md` references a "bounded 3-pass rebuild retry" for PDF cross-instance rebuild (`:57-59`) that is not present in current `pdfRun` (which returns 404 when no live draft exists, `handlers.ts:267-277`) — documentation drift after the stateless PDF ReMVP.

## Code Quality Ratings

| Dimension | Rating | Rationale |
|---|---|---|
| Naming clarity | good | Descriptive modules/functions/types (`hydrateRun`, `collectSectorFeeds`, `fallbackRecommendation`, `parseRecommendation`, `ShellReducer`, `HistoryStore`); consistent layering names. |
| Function size | fair | Most modules 40–300 lines, but several large orchestration/render functions exist (`runPipeline` ~250 lines in `orchestrator.ts`, `parseRecommendation` ~130 lines in `builder.ts`, `buildPdfDocument` ~300 lines in `pdf.ts`, `handlers.ts` 365 lines across five handlers). |
| Error handling | good | Boundary validation with Zod, fixed safe-copy envelopes with forbidden-marker refine, typed `ModelError`/`ReportValidationError`, timeouts with `AbortController`, watchdog + retry + degradation paths, key-scrub tests. Minor: several intentional silent catches (`gateway.ts:109-111`, `orchestrator.ts:238`, `handlers.ts:143-147,262`), and V1 template fallback masks model failure by design (V2-flagged). |
| Test presence | good | 39 test files (including setup/fixtures) / 216 test calls across three packages, BDD scenario suites, XSS corpus, PDF content assertions, coverage thresholds 80%; documented 193/193 pass and 83%/100% coverage for two packages; gap: no CI execution and coverage not strictly measured for `u2` in the report. |
| Duplication | fair | Production logic is well factored (templates centralized, contract shared), but the full `ReportPayload` test fixture is copy-pasted across many `u1-shell` and `u2-research-api` test files (e.g., `App.flow.test.tsx:8-52`, `ShellReducer.test.ts:10-54`, `pdf.scenarios.spec.ts:19-63`, `errors.scenarios.spec.ts` etc.), and PDF route/section rendering repeats table-row builders. |
| Dead code | fair | No obvious unused production modules; but `vercel.json` function entries reference non-existent route files; `allRuns()` in `run-store.ts` used only by tests/convenience; `vi.doMock;` no-op and tautological flag in `run-start.scenarios.spec.ts:68-75`; orphan eslint-disable comment; `ROADMAP_BY_SECTOR` empty map (intentional extension point). |

## Technical Debt Signals

1. **V1 template/fallback core conflicts with V2 anti-goals** — `SECTOR_CATALOGUE` fallback (`src/feeds/catalogue.ts:15-60`, `planner.ts:94`), curated static economics/TAM/projections/roadmap (`src/report/templates.ts`), template report/section fallbacks (`src/report/builder.ts:310-356`), and completing on model failure (`orchestrator.ts:242-274`) are exactly the defects `V2-ARCHITECTURE.md:25-36` lists as disqualifying.
2. **Silent keyless third-party fallback** — Pollinations default (`src/model/gateway.ts:76-81`) sends founder idea/research prompts without explicit consent; V2 requires explicit data policy and no silent fallback (`V2-EVIDENCE-STANDARDS.md:104`).
3. **Self-describing run IDs encode idea/place/depth** — base64url `r1.` payload in URL (`src/pipeline/run-id.ts:16-26`); log mitigation hashes run_id (`logger.ts:45-47`) but URL/browser history/proxy logs still carry it; V2 A13 requires opaque IDs.
4. **In-memory state on serverless** — `globalThis.__sbdcRunStore` per instance (`run-store.ts:44-45`) and in-memory rate buckets (`bucket.ts:38-39`); recovery relies on replay + stall heuristics (`STALL_MS=25s`, 5 s revive interval, generation token). Lost runs on cold start, per-instance rate limits not global.
5. **Stale deployment config** — `u2-research-api/vercel.json:4-14` lists three per-route function entries (`app/api/runs/route.ts`, `app/api/runs/[runId]/stream/route.ts`, `app/api/runs/[runId]/pdf/route.ts`) that no longer exist under the single catch-all route.
6. **PDF renderer complexity and React-pdf coupling** — custom `h()` element factory, dual CJS/ESM pdfkit registration via `new Function`, `Font.load` warming, `as never` and `any` casts in deep sections (`src/report/pdf.ts:66-154,400-500`); history of four distinct PDF bugs (`docs/nfr-budget-report.md:37-63`); currently `renderPdf` signature is tied to `ReportPayload` and `Section` TypeScript types.
7. **Toolchain split** — `u1-shell` TS 7.0.2/Vite 8/Vitest 5 vs `u2`/`u3` TS 5.9.3/Vitest 3.2.7; no root workspace, three lockfiles, manual build order (`u1` then sync into `u2`).
8. **No automated CI quality gate** — live smoke/proof workflows require deployed URL and real provider key; unit tests/typecheck/lint/coverage run only locally; no lint config.
9. **Large helper file** — `u2-research-api/src/http/handlers.ts` (365 lines) hosts five handlers + SSE/hydration logic; could split when evolving the API surface.
10. **Contract / blueprint drift risk** — `blueprint.html:461-469` proposes a different event contract (`tool.*`, `evidence.discovered`, `auditor.*`, `assistant.message.delta`) than `u3-contracts` currently defines; implementing V2 UI without reconciling schemas will cause rework.
11. **Privacy notice copy is now narrower than reality** — modal says text is sent to generate report and "not stored on our servers — reports are saved only in this browser" (`PrivacyNoticeModal.tsx:34-38`); true for server persistence, but keyless Pollinations may forward text to an unstated third party and runId embeds text in URLs.
12. **Test fixture maintenance** — repeated full `ReportPayload` literals make schema evolution (required by V2 content model) touch many files.

## Improvement Opportunities

- Introduce a shared test-fixture builder per package before changing contracts.
- Add ESLint/Prettier (or project-standard linter/formatter) and a CI workflow running `npm ci`, `tsc --noEmit`, `vitest run --coverage` across all packages and `u1-shell` build budget.
- Clean `vercel.json` to match the catch-all architecture or move to route config; update `docs/nfr-budget-report.md` where drifted.
- When building V2, extract the PDF renderer behind a payload-agnostic document model and replace font-registration workarounds if the runtime separation changes bundling.
- Replace V1 fallback/template/keyless-fallback/encoded-id mechanics per V2 architecture rather than incrementally patching them.
