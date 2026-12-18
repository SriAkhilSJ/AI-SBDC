# Unit Test Instructions — u6-research-desk-ui

## Testing Contract and Scope

- **Methodology / ordering:** BDD from the team Testing Contract — behaviour scenarios first, then implementation, then suite runs; V2 tests describe observable Given/When/Then S1–S17 behaviour, rules BR1.1–BR1.18, and U6 acceptance criteria.
- **Strategy:** Standard — component/unit test files for contracts/gateway/SSE/theme/history/reducer/focus plus DOM integration and security boundary tests; total 77 new U6 tests in 7 files.
- **Scope floor:** MVP >=80% line coverage for `u1-shell/src/**` via Vitest v8 config in `u1-shell/vite.config.ts` (`include: ["src/**"]`, `thresholds.lines: 80` unchanged). A U6 unit-scoped run does not judge the full-package floor; Build and Test/CI verifies the full suite. **Caveat:** current installed `u1-shell/node_modules` is missing `@vitest/coverage-v8` (declared in package.json) and `u1-shell/package.json` has no `test:coverage` script; `npx vitest run --coverage` fails `MISSING DEPENDENCY Cannot find dependency '@vitest/coverage-v8'`. U6 did not add tooling or weaken thresholds; coverage must be run by CI/Build-and-Test after installing declared devDependencies.
- **Determinism:** all tests are network-free and need no provider/API keys; browser `fetch` and SSE `ReadableStream` are deterministic in-memory doubles; reducer, gateway, SSE parser, history index, theme, focus, and DOM components execute for real. No live runtime/PostgreSQL required for U6 tests (runtime Units own their own suites).
- **U6 scope:** only `u1-shell/**` frontend source/tests/styles/scripts + U6 records; runtime Python, `u2-research-api` routes, and other Units untouched.
- **Legacy preservation:** all 11 existing V1 `u1-shell` test files (81 tests) remain unmodified and must stay green.

## Prerequisites

- Node.js with `npm` available on PATH; dependencies already installed under `u1-shell/node_modules` (no `npm install`/network needed for `typecheck`, `test`, `build`).
- Run all commands from the workspace root `C:\Users\Administrator\Downloads\AI-SBDC` exactly as written (commands include `u1-shell`/`tests/v2` scope inside the command; no bare project-wide command as the unit gate).
- No `.env`, provider keys, network, or PostgreSQL are required for U6 tests. Optional runtime base URL configuration for real deployment is `VITE_SBDC_RUNTIME_BASE_URL` (non-secret); tests use default `/api/v2` with mocked fetch.

## Exact Run Commands (run as written from the workspace root)

- **Test runner readiness / baseline legacy check (verify existing runner):**
  `npm --prefix u1-shell test -- tests/App.flow.test.tsx`
- **U6 unit-scoped full suite (7 files, 77 tests — Build and Test executes as recorded):**
  `npm --prefix u1-shell test -- tests/v2/RunGateway.test.ts tests/v2/SseClient.test.ts tests/v2/theme.test.ts tests/v2/HistoryIndex.test.ts tests/v2/ResearchDeskReducer.test.ts tests/v2/ResearchDeskUI.test.tsx tests/v2/Security.test.ts`
  (Short equivalent scope filter: `npm --prefix u1-shell test -- tests/v2`)
- **Run one U6 file while developing a slice (examples):**
  - `npm --prefix u1-shell test -- tests/v2/RunGateway.test.ts`
  - `npm --prefix u1-shell test -- tests/v2/SseClient.test.ts`
  - `npm --prefix u1-shell test -- tests/v2/ResearchDeskReducer.test.ts`
  - `npm --prefix u1-shell test -- tests/v2/ResearchDeskUI.test.tsx`
  - `npm --prefix u1-shell test -- tests/v2/Security.test.ts`
- **Full `u1-shell` package regression (legacy V1 11 files/81 tests + V2 7 files/77 tests = 18 files/158 tests):**
  `npm --prefix u1-shell test`
- **Strict TypeScript typecheck (U6 changed package):**
  `npm --prefix u1-shell run typecheck`
- **Production build + 150 KB gzip bundle budget gate (mandatory, failing gate):**
  `npm --prefix u1-shell run build`
  Runs `vite build` then `node scripts/assert-bundle-budget.mjs`; must exit 0 and print `BundleBudget: OK` with total ≤153,600 bytes gzip.
- **Coverage command caveat (not currently executable on this host; do not substitute `npm test` as a coverage gate):**
  `npx --prefix u1-shell vitest run --coverage`
  Attempted result: `MISSING DEPENDENCY Cannot find dependency '@vitest/coverage-v8'` because the declared devDependency is not present in installed `node_modules`; `u1-shell` also has no `test:coverage` script. Build and Test/CI must install declared dependencies and run the full-suite coverage floor; threshold/config remain unchanged.
- **Lint/format caveat:** current `u1-shell` package has no Prettier/ESLint configs, dependencies, or `format:check`/`lint` scripts; U6 does not add tooling outside approved package. Teams/CI Pipeline own adding default-config Prettier/ESLint per U1/U7 baseline; record as tooling caveat rather than skipping a gate.

## Expected Coverage Targets

- `u1-shell/src/**` >=80% line coverage (v8 config unchanged). New U6 source lives under `u1-shell/src/v2/**`, `src/main.tsx`, `src/styles/v2.css`; tests cover contracts/validation, gateway auth/headers/errors/PDF, SSE replay/reconnect/dedupe/gap/terminal/malformed/foreign events, theme precedence/persistence/system listener, history capability exception/whitelist/corrupt/remove, reducer S1–S17 transitions/events/commands/delete/focus, DOM flows for every screen S1–S17/S2A, and security/CSP/XSS/capability/focus negatives.
- Existing legacy source remains covered by unchanged legacy tests; no test weakened/skipped and no threshold lowered.
- Build/bundle: total gzip ≤150 KB (measured 84,414 bytes gzip).

## Test Organization and Volume

- `tests/v2/RunGateway.test.ts` (13 tests): V2 schemas/requests, Idempotency-Key, Bearer-only authorization on all run-scoped calls, create no-auth, error envelopes/status fallbacks/network errors, approve/reject/retry/delete, PDF export success/capability-filename sanitization/wrong content-type/503/network, downloadBlob, key generation.
- `tests/v2/SseClient.test.ts` (9 tests): parseSseBlock, header-only auth/no capability URL, ordered apply/terminal close, duplicate ignore, gap reconnect from cursor, initial cursor replay, auto-reconnect/max-attempts/manual resume, 500 retry/401 fatal, malformed/foreign/schema-invalid rejection, CRLF split chunks.
- `tests/v2/theme.test.ts` (6 tests): saved→system→dark precedence, apply/save/label, initTheme system listener only without saved, storage failure safety.
- `tests/v2/HistoryIndex.test.ts` (5 tests): actual capability + safe metadata persistence, field whitelist/no headers or credentials, remove only helper, corrupt/unknown version unavailable, clear/ideaLabel.
- `tests/v2/ResearchDeskReducer.test.ts` (19 tests): status mapping, validation limits/exact copy, place resolution (typed/extracted/never default), hydration/field/ask/new actions, create/failure, planning→plan→approve→research messages, tool cards stable invocation/partial/errors/blocked/provider pause, activity/evidence dedupe/auditor cycles/report drafts, completed+limitations+stopped+failed+plan_failed/rejected terminal truthfulness/immutability, malformed/unknown events, approve/reject/command/retry restore/evidence/PDF/delete/reopen.
- `tests/v2/ResearchDeskUI.test.tsx` (18 tests): S1/S2 validation+focus, S2A place prompt+extract, S16 privacy flow, S3 planning/composer disable/single-flight/capability secrecy, S5 approve S7 transition, S6 reject focus/history, S4 plan failure/retry new linked run, S7 tool cards in place/no %/XSS/evidence/blocked sources/Auditor cycles, S8 reconnect banner/resume same run, S8 provider alert/blocked limitations, S10 report/export success+failure, S11 limitations notice/PDF allowed, S12/S13 stopped/failed read-only evidence/no PDF/New research, S14 history statuses/reopen Bearer/drawer focus, S15 delete dialog focus/503 retry same key/200 removal, S17 theme/skip link/persistence.
- `tests/v2/Security.test.ts` (6 tests): CSP strict/no third-party scripts/fonts/frames, no HTML injection sinks in V2 source, safeExternalUrl schemes, evidence sanitized links/Bearer-only transmission source checks, focus trap utilities.
- **Volume:** Standard strategy satisfied across 7 logical components (contracts, gateway, SSE, history, theme/privacy/focus, reducer, shell/composer/conversation/dialogs/UI) with 77 tests including integration/security boundaries.
- **Coverage caveat:** coverage command not executable on this host (missing installed `@vitest/coverage-v8`, no `test:coverage` script); recorded honestly in `code-summary.md` and `nfr-requirements/quality-requirements.md`.

## Mocking / Stubbing Guidance

- Replace only external boundaries: browser `fetch` and its Response/ReadableStream SSE bodies. Do not mock reducer, gateway logic, SSE parser, history index, theme/focus helpers, or React DOM behaviour for production-path assertions.
- Deterministic doubles simulate 200/201/400/401/404/409/422/500/503 envelopes, network rejections, stream chunks/CRLF/terminal close, duplicate/gap/replay, malformed JSON/schema, foreign `run_id`, PDF bytes/content-type/filename/503, delete 503 then 200.
- Use generated test-only sentinel capabilities (`cap_...`), test-only URLs (`https://example.org/...`), injected HTML/script payloads, and `javascript:` URLs for security negatives; never real provider keys/credentials or network calls.

## Test Data Management

- `beforeEach` clears `localStorage` (`sbdc.theme`, `sbdc.v2.history`, `sbdc.v2.privacy.ack`), resets `data-theme` on document root, restores global stubs/mocks, and resets fetch/stream arrays; `afterEach` restores mocks/spies.
- No shared state across tests; deterministic IDs/timestamps (`2026-12-17...`), deterministic event sequences starting at 1, unique source/test fixtures per case.
- Use generated test-only values only; no randomized unseeded data, no external service state, no live network.

## Failure Diagnostics and Guardrails

- Tests assert safe V2 error copy/roles/status text, request headers (capability only Authorization Bearer, Idempotency-Key present), absence of capability in URLs/bodies/DOM/storage headers, absence of XSS sinks/foreign events, and exact status/outcome labels.
- If a test exposes a spec/tooling gap, never weaken expectations/thresholds or skip/xfail; record the gap/caveat (as done for missing coverage/lint/format tooling) and follow governance.
