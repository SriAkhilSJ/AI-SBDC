# Code Generation Summary — u6-research-desk-ui

## What Was Built

Complete V2 `ResearchDeskUI` integration inside the preserved `u1-shell` React 18/Vite 8/TypeScript/Zod shell, covering all approved screens/states S1–S17 plus S2A:

- **V2 contracts (`src/v2/contracts.ts`)**: local Zod 3 schemas for C-01/S-01 requests/responses/errors/delete/PDF eligibility and C-01/S-02 RunEvent frames/payload variants (Status/Plan/Approval/PlanningFailed/ResearchActivity/Message/Tool/Evidence/Auditor/ReportSection/ReportCompleted/RunOutcome), exact lifecycle/history/outcome enums, four section types/titles, terminal/active helpers. V1 `@sbdc/contracts` untouched.
- **API client (`src/v2/RunGateway.ts`)**: runtime base URL from non-secret `VITE_SBDC_RUNTIME_BASE_URL` (default `/api/v2`); createRun (no auth, body `{idea, objectives?, constraints?, place}`, `Idempotency-Key`); reads state/report/evidence; approve with optional `plan_version`, reject, retry, delete; PDF export via runtime `POST /runs/pdf-export` returning bytes or explicit error; capability attached ONLY as `Authorization: Bearer` on run-scoped calls; safe status fallback errors; safe PDF filename sanitization (never leaks capability) and blob download.
- **Authenticated SSE (`src/v2/SseClient.ts`)**: fetch-based streaming with Bearer header (never capability in URL), SSE frame parser (CRLF/multiline/comments), opaque cursor query + `Last-Event-ID`, initial cursor sequence parsing, duplicate sequence ignore, gap-triggered reconnect from last accepted cursor, terminal close, bounded exponential auto-reconnect (max 5) + manual `resume()`, malformed/schema-invalid/foreign `run_id` rejection with safe error.
- **History index (`src/v2/HistoryIndex.ts`)**: same-origin `localStorage` key `sbdc.v2.history` implementing the contract capability-storage exception: Zod-validated `{version:2, entries:[{capability,label,status,createdAt,updatedAt,retryAllowed?}]}`, field-whitelisted writes (no headers/credentials/unexpected fields), corrupt/unknown-version degradation, newest-first sort, remove helper called only after HTTP 200 delete.
- **Theme/privacy/focus (`src/v2/theme.ts`, `privacy.ts`, `focus.ts`)**: saved `sbdc.theme` → system `prefers-color-scheme` → dark fallback; `data-theme` on document root + shell before paint; system change listener only without saved preference; exact labels `Switch to light theme`/`Switch to dark theme`; explicit privacy ack `sbdc.v2.privacy.ack`; focus trap helpers + http(s)-only `safeExternalUrl`.
- **Reducer (`src/v2/ResearchDeskReducer.ts`)**: pure client state machine for validation, place extraction/prompt (never default market), S1–S17 transitions, all event types with keyed tool/evidence/message/report-draft updates, Auditor cycle/findings, outcome truthfulness (Completed/Completed with limitations/Stopped with limitations/Failed/Rejected/plan_failed), history status upserts, command/pending/action errors, PDF/evidence/delete/reopen/new research, focus requests and meaningful-only live messages.
- **Components**: `V2Shell.tsx` (header/banner, skip link, theme toggle, sidebar/history rows/status pills/Delete/Try again, mobile drawer focus trap/Escape/focus return), `V2Composer.tsx` (visible labels, limits/helpers, field errors, S2A place prompt, disabled explanation, Send), `V2Conversation.tsx` (S3 planning, S4 plan failure, S5/S6 plan approval/rejection, S7 activity/messages/tool cards/evidence/citations, S8 reconnect/provider/blocked banners, S9 Auditor, S10/S11 four-section report/citations/evidence details/limitations notice/Export PDF, S12/S13 stopped/failed/read-only evidence), `V2Dialogs.tsx` (S15 delete confirmation, S16 first-run privacy notice), `ResearchDeskUI.tsx` (orchestration/effects/handlers/single-flight/stream lifecycle/history persist + reconcile/delete/PDF/focus). `data-testid` on interactive elements.
- **Styling/shell/CSP**: additive `src/styles/v2.css` (semantic light/dark tokens from design-system-mapping, left-aligned available-width conversation, two-range responsive `<768px` drawer/top strip and `>=768px` fixed 260px sidebar with 24/32px padding, focus outline, 44px targets, overflow prevention, reduced-motion media query); `src/main.tsx` mounts `ResearchDeskUI` importing existing `app.css` + `v2.css`; `index.html` strict CSP meta + removal of third-party Google Fonts links; `scripts/assert-bundle-budget.mjs` Windows path resolution fixed via `fileURLToPath` with budget/threshold/failure behavior unchanged.
- **Tests (`tests/v2/**`)**: 77 deterministic network-free Vitest/Testing Library tests across 7 files covering state rendering S1–S17/S2A, gateway/API auth/headers/errors/PDF, SSE reconnect/replay/dedupe/gap/terminal/malformed/foreign, theme precedence/persistence/listener, history capability exception/whitelist/corrupt/remove-only-on-200, reducer all states/events/commands, delete failure/success focus/retry, privacy, CSP/XSS/source scan/credential transmission negatives, focus trap utilities, PDF export eligibility/success/failure, one-active-run/single-flight, reduced-motion/responsive source contracts.

## Files Created/Modified

All application changes are under `u1-shell/` (complete list with deletions in `source-manifest.json`):

Created (21 application/test paths):
- `u1-shell/src/v2/contracts.ts`
- `u1-shell/src/v2/RunGateway.ts`
- `u1-shell/src/v2/SseClient.ts`
- `u1-shell/src/v2/HistoryIndex.ts`
- `u1-shell/src/v2/theme.ts`
- `u1-shell/src/v2/privacy.ts`
- `u1-shell/src/v2/focus.ts`
- `u1-shell/src/v2/ResearchDeskReducer.ts`
- `u1-shell/src/v2/V2Shell.tsx`
- `u1-shell/src/v2/V2Composer.tsx`
- `u1-shell/src/v2/V2Conversation.tsx`
- `u1-shell/src/v2/V2Dialogs.tsx`
- `u1-shell/src/v2/ResearchDeskUI.tsx`
- `u1-shell/src/styles/v2.css`
- `u1-shell/tests/v2/RunGateway.test.ts`
- `u1-shell/tests/v2/SseClient.test.ts`
- `u1-shell/tests/v2/theme.test.ts`
- `u1-shell/tests/v2/HistoryIndex.test.ts`
- `u1-shell/tests/v2/ResearchDeskReducer.test.ts`
- `u1-shell/tests/v2/ResearchDeskUI.test.tsx`
- `u1-shell/tests/v2/Security.test.ts`

Modified (3 application paths):
- `u1-shell/src/main.tsx` (mount V2 ResearchDeskUI; import app.css + v2.css)
- `u1-shell/index.html` (strict CSP meta; remove third-party Google Fonts links)
- `u1-shell/scripts/assert-bundle-budget.mjs` (Windows path fix via `fileURLToPath`; budget/threshold/failure unchanged)

Deleted: none. Legacy V1 `App.tsx`, legacy components/libs/tests, package.json/lockfile, `vite.config.ts`, `tsconfig.json`, `@sbdc/contracts`, runtime Python, `u2-research-api`, and other Units were not modified. Stage record files under `construction/u6-research-desk-ui/` written for functional-design, nfr-requirements, nfr-design, infrastructure-design, and code-generation.

## Key Decisions

- Preserved legacy V1 `App.tsx` and its 81 tests while mounting V2 `ResearchDeskUI` from `main.tsx`; V2 entry graph avoids legacy `marked`/`dompurify` imports by rendering untrusted prose as escaped React text with `white-space: pre-wrap`, reducing bundle size and eliminating HTML injection sinks.
- Local V2 Zod schemas avoid modifying V1 `@sbdc/contracts` (other-Unit boundary) while validating every HTTP/SSE shape; unknown event types are ignored and malformed/foreign events stop the stream safely.
- Bearer-only capability transport via `fetch` streaming (not EventSource); opaque cursor is the only replay query/header value; capability stored only in same-origin `sbdc.v2.history` whitelist and removed only after delete 200; delete retries reuse the same Idempotency-Key.
- Pure `deskReducer` is the single client state authority; tool cards keyed by stable `invocation_id`, evidence by `evidence_id`, messages by `message_id`, report sections/drafts by section id; replay/dup safe.
- Theme saved→system→dark applied before paint; strict CSP/no third-party scripts/fonts/iframes; semantic tokens from design-system-mapping; exact dialog/drawer focus traps and focus return; polite live region only for meaningful transitions.
- Preserved 150 KB gzip budget gate unchanged; only fixed Windows `fileURLToPath` path resolution so the gate could execute and verify on this host.
- Neither v2 source nor tests use live network/provider keys; all external boundaries are deterministic fetch/ReadableStream doubles.

## Tests and Verification

Environment: Windows host, Node v24.18.0, npm; workspace root `C:\Users\Administrator\Downloads\AI-SBDC`; `u1-shell` dependencies pre-installed (no network install performed).

- **U6 unit-scoped suite:** `npm --prefix u1-shell test -- tests/v2` — **passed: 7 files / 77 tests** (RunGateway 13, SseClient 9, theme 6, HistoryIndex 5, ResearchDeskReducer 19, ResearchDeskUI 18, Security 6; no skips/failures).
- **Full `u1-shell` package regression:** `npm --prefix u1-shell test` — **passed: 18 files / 158 tests** (legacy V1 11 files/81 tests intact + U6 7 files/77 tests).
- **Strict TypeScript typecheck:** `npm --prefix u1-shell run typecheck` (`tsc --noEmit`) — **passed, 0 errors**.
- **Production build + bundle budget gate:** `npm --prefix u1-shell run build` (`vite build && node scripts/assert-bundle-budget.mjs`) — **passed**:
  - `dist/index.html` 0.94 kB (gzip 0.54 kB)
  - `dist/assets/index-C3L4YG6u.css` 25.67 kB (gzip 5.63 kB → 5,622 bytes)
  - `dist/assets/index-BBS4iTrV.js` 279.19 kB (gzip 79.62 kB → 78,792 bytes)
  - `BundleBudget: total 84414 bytes gzip (budget 153600)` → `BundleBudget: OK` (≤150 KB gzip).
- **Traceability sensors:** functional-design pass true (95 ACs + 18 reverse UI rules), nfr-requirements pass true (8 NFRs), nfr-design pass true (17 upstream IDs), infrastructure-design pass true (27 IDs), code-generation pass true (verified below).
- **Coverage:** attempted `npx --prefix u1-shell vitest run --coverage` (from `u1-shell`) → **not executable on this host**: `MISSING DEPENDENCY Cannot find dependency '@vitest/coverage-v8'` (declared devDependency absent from installed `node_modules`; `package.json` also has no `test:coverage` script). `vite.config.ts` coverage config (`provider: "v8"`, `include: ["src/**"]`, `thresholds.lines: 80`) left unchanged; no threshold lowered/skipped; Build and Test/CI must install declared dependencies and run the full-suite coverage floor.
- **Lint/format:** not available — current `u1-shell` package has no Prettier/ESLint configs/deps/scripts; U6 did not add tooling outside approved package. Recorded caveat; U1/U7 CI pipeline baseline owns adding default-config Prettier/ESLint and CI enforcement.
- **Runtime E2E / Postgres / live provider:** not run in U6; U6 tests use deterministic fetch/SSE doubles and do not require the shared temp PostgreSQL or live runtime (runtime Units U1–U5 own their integration/E2E suites; U6 was instructed not to modify runtime or run AI-DLC engine state/gates).

## Deviations / Notes / Caveats

- **V1 legacy preserved:** `App.tsx` remains protected V1 source/tests; `main.tsx` now mounts V2 `ResearchDeskUI`. Legacy `app.css` remains imported alongside additive `v2.css`; V1 source is tree-shaken out of production V2 bundle, keeping gzip budget well below limit.
- **Bundle script Windows fix:** original `new URL("../dist/", import.meta.url).pathname` produced invalid `C:\C:\...` on Windows; changed to `fileURLToPath(...)` without altering 150 KB budget, asset accounting, or failure behavior.
- **Index HTML third-party fonts removed:** Google Fonts preconnect/link removed to satisfy strict CSP/no-third-party scripts; system font fallback (existing stack) used.
- **Manual accessibility/visual verification not executed:** automated DOM/reducer/source tests cover focus traps, landmarks, ARIA labels/roles, live-region semantics, theme resolution/persistence/labels, CSS reduced-motion/responsive/44px/token source contracts; axe/Lighthouse, NVDA/VoiceOver, 200%/400% zoom, and measured contrast-ratio sign-off remain follow-up verification (recorded in `nfr-requirements/accessibility-requirements.md` and `infrastructure-design/monitoring-design.md`). No claim of executed manual a11y audit or production SLO.
- **Empty-diff unit-scope caveat:** coverage/lint/format tooling absence means those gates could not be reproduced locally; all available gates (`typecheck`, full tests, build + budget) were run green and no configs/thresholds were weakened.
