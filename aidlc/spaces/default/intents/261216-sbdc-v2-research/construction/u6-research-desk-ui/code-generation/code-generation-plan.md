# Code Generation Plan — u6-research-desk-ui

## Summary

- Builds: Complete V2 `ResearchDeskUI` in the preserved `u1-shell` React/Vite/TypeScript/Zod shell — local V2 contracts, authenticated RunGateway HTTP/SSE client with cursor replay/reconnect/dedup, same-origin history index capability exception, theme/privacy/focus helpers, pure reducer, and S1–S17 components with S2A, S15/S16 dialogs, responsive/accessible semantic CSS, strict CSP, and deterministic Vitest/Testing Library tests.
- Touches: `u1-shell/src/v2/**`, `u1-shell/src/styles/v2.css`, `u1-shell/src/main.tsx`, `u1-shell/index.html`, `u1-shell/scripts/assert-bundle-budget.mjs`, `u1-shell/tests/v2/**`, plus U6 stage record artifacts under `aidlc/spaces/default/intents/261216-sbdc-v2-research/construction/u6-research-desk-ui/`.
- Tests: 77 deterministic network-free Vitest/Testing Library tests across 7 new files (gateway/SSE/theme/history/reducer/UI S1–S17/security/focus) plus all 81 existing legacy V1 tests preserved (158 total); no skips, strict `tsc --noEmit`, production build with 150 KB gzip bundle budget gate.

## Grounding and Approach

- **Functional source of truth:** `functional-design/functional-spec.md`, `frontend-components.md`, `rules.md` (BR1.1–BR1.18), `entities.md`, `traceability.json`; refined mockups S1–S17/S2A (`mockups.md`, `interaction-spec.md`, `accessibility-checklist.md`, `design-system-mapping.md`); stories US1.1–1.6, US2.1–2.3, US3.1–3.6, US4.1–4.7 (U6-mapped acceptance criteria).
- **Contracts:** `inception/contract-design/contract-summary.md` C-01/S-01, C-01/S-02 (exact HTTP/SSE shapes, PlanPayload/ApprovalPayload/PlanningFailedPayload/Report/Evidence, actual-capability history exception + NFR1.5 CSP/XSS/only-Bearer controls, error envelope, CTA/status labels).
- **NFR/infrastructure:** `nfr-requirements/` (performance, security, reliability, observability, accessibility, testability, quality, tech-stack-decisions), `nfr-design/` (performance/security/reliability/observability/logical-components), `infrastructure-design/` (infrastructure-specification/monitoring-design/cicd-pipeline).
- **Existing baseline:** `u1-shell` legacy V1 `App.tsx` + 11 test files/81 tests remain intact; `main.tsx` mounts V2 `ResearchDeskUI`; `@sbdc/contracts` V1 package untouched.
- **Testing Contract:** BDD scenario-first (`Methodology: bdd`; `Ordering: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.`), Standard strategy (unit per component + DOM integration/security boundaries), MVP 80% line coverage floor (config unchanged; caveat recorded), deterministic/network-free fetch/SSE doubles.

## Story-to-Plan-Step Traceability

| Story / requirement | Primary plan steps | Main code files |
|---|---|---|
| US1.1–1.2, FR1/FR2/FR12/FR19/FR20: composer/validation/S2A/privacy/capability boundary | Steps 2–5, 7 | `ResearchDeskUI.tsx`, `V2Composer.tsx`, `V2Dialogs.tsx`, `RunGateway.ts`, `HistoryIndex.ts`, `privacy.ts`, `contracts.ts`, tests |
| US1.3–1.6, FR3–FR5/FR22: planning, plan approval/rejection, planning failure/linked retry | Steps 2–5, 7 | `V2Conversation.tsx`, `ResearchDeskReducer.ts`, `ResearchDeskUI.tsx`, tests |
| US2.1–2.3, FR6/FR7/FR13/FR14/FR16–FR18: streaming, tool cards, evidence, reconnect/provider errors | Steps 2–5, 7 | `SseClient.ts`, `ResearchDeskReducer.ts`, `V2Conversation.tsx`, `RunGateway.ts`, tests |
| US3.1–3.6, FR7–FR11/FR15: citations/evidence/Auditor bounds/four outcomes/four sections/PDF export | Steps 2–5, 7 | `V2Conversation.tsx`, `RunGateway.ts`, `ResearchDeskReducer.ts`, tests |
| US4.1–4.7, FR16/FR20–FR22: history/drawer/statuses/reopen/delete/privacy/reopen-active | Steps 2–5, 7 | `V2Shell.tsx`, `HistoryIndex.ts`, `V2Dialogs.tsx`, `ResearchDeskUI.tsx`, tests |
| US4.5, NFR6: WCAG 2.1 AA, keyboard/focus, themes, responsive, reduced motion | Steps 2–5, 7 | `theme.ts`, `focus.ts`, `v2.css`, `V2Shell.tsx`, `V2Dialogs.tsx`, `V2Composer.tsx`, tests |
| NFR1/2/4/5/7/8: security/CSP/storage, reliability, bundle budget, deterministic tests, quality gates | Steps 1–8 | `index.html`, `RunGateway.ts`, `SseClient.ts`, `HistoryIndex.ts`, `assert-bundle-budget.mjs`, `tests/v2/*`, records |

## Implementation Steps (execute sequentially; mark each checkbox as completed)

- [x] **Step 1 — Verify existing test runner/configuration and record exact unit-scoped command.**
  Confirm `u1-shell` package scripts (`typecheck`, `test`, `build`), Vitest/jsdom/Testing Library config, coverage threshold config, and baseline legacy suite (11 files/81 tests pass). Record unit-scoped U6 commands in `unit-test-instructions.md`; do not add scripts/tooling or change thresholds/configs. Note `@vitest/coverage-v8` missing from installed `node_modules` and absence of Prettier/ESLint as honest caveats.

- [x] **Step 2 — Behavior scenarios/test contracts for S1–S17 (BDD-style).**
  Define executable BDD scenario coverage across `tests/v2/`: gateway API/headers/errors/PDF (`RunGateway.test.ts`), SSE cursor replay/reconnect/dedupe/gap/terminal/malformed/foreign (`SseClient.test.ts`), theme precedence/persistence/listener (`theme.test.ts`), history index capability exception/whitelist/corrupt/remove (`HistoryIndex.test.ts`), pure reducer validation/lifecycle/events/tools/evidence/auditor/report/outcomes/commands/delete (`ResearchDeskReducer.test.ts`), S1–S17 DOM integration flows with fetch/ReadableStream doubles (`ResearchDeskUI.test.tsx`), CSP/XSS/source/credential/focus negatives (`Security.test.ts`). Tests assert AC/FR/NFR IDs in names/assertions and are deterministic/network-free.

- [x] **Step 3 — V2 contracts and gateways/client-state modules.**
  Create `src/v2/contracts.ts` (Zod schemas for C-01/S-01/S-02 requests/responses/events/payload variants/error/status enums/section titles), `RunGateway.ts` (Bearer-only headers on runtime origin, Idempotency-Key POSTs, safe error envelopes, PDF export + safe filename/download), `SseClient.ts` (fetch SSE parser, cursor/Last-Event-ID replay, duplicate ignore, gap reconnect, terminal close, bounded auto-reconnect + manual resume, run_id/schema validation), `HistoryIndex.ts` (same-origin `sbdc.v2.history` Zod-validated whitelist; capability exception), `theme.ts` (saved→system→dark, `sbdc.theme`, labels, system listener), `privacy.ts`, `focus.ts` (focus trap/safeExternalUrl), and `ResearchDeskReducer.ts` (pure S1–S17 state/lifecycle/event/command/focus/live logic). No provider credentials/HTML injection sinks/capability URL usage.

- [x] **Step 4 — S1–S17 accessible React components and orchestration.**
  Create `V2Shell.tsx` (header/banner, theme toggle, skip link, sidebar/history rows/status pills/delete/retry, mobile drawer focus trap/Escape), `V2Composer.tsx` (visible labels, limits/helpers, field errors, S2A place prompt, disabled reasons, Send), `V2Conversation.tsx` (S3 planning, S4 plan failure, S5/S6 plan approval/rejected, S7 streaming activity/messages/tool cards/evidence/citations, S8 reconnect/provider/blocked banners, S9 Auditor cycles, S10/S11 four-section report/limitations/citations/Export PDF, S12/S13 stopped/failed/read-only evidence), `V2Dialogs.tsx` (S15 delete, S16 privacy), and `ResearchDeskUI.tsx` (reducer/effects/handlers/single-flight/stream lifecycle/history reconcile/delete/PDF/focus). Add `data-testid` attributes on interactive elements.

- [x] **Step 5 — Styling, shell entry, CSP, and bundle-budget compatibility.**
  Add additive semantic-token `src/styles/v2.css` (light/dark tokens from design-system-mapping, left-aligned available-width conversation, two-range responsive `<768px` drawer / `>=768px` fixed 260px sidebar, 24px/32px padding, focus outline, 44px targets, overflow prevention, reduced-motion media query); mount `ResearchDeskUI` from `src/main.tsx` importing existing `styles/app.css` + `v2.css` while preserving legacy `App.tsx`/tests; update `index.html` strict CSP meta and remove third-party Google Fonts links; fix Windows path resolution in `scripts/assert-bundle-budget.mjs` using `fileURLToPath` without changing the 153,600-byte budget or failure behavior.

- [x] **Step 6 — Run BDD/unit/integration/security tests, typecheck, and production build/bundle gate.**
  Run `npm --prefix u1-shell test -- tests/v2` (7 files/77 tests pass), `npm --prefix u1-shell test` (18 files/158 tests pass including legacy 81), `npm --prefix u1-shell run typecheck` (pass), `npm --prefix u1-shell run build` (Vite build succeeds; `assert-bundle-budget.mjs` total 84,414 bytes gzip ≤153,600; BundleBudget OK). Fix failures without weakening assertions/thresholds/skips.

- [x] **Step 7 — Refactor and verify code completeness/security edges.**
  Review for unused imports/types, safe error copy, no capability rendering/logging, no fake percentages, terminal truthfulness, focus/dialog/drawer return, delete retry Idempotency-Key reuse, PDF filename sanitization, evidence URL sanitization/XSS, history corrupt degradation; keep tests green and configs unchanged. Record coverage/lint/format caveats honestly.

- [x] **Step 8 — Documentation, summary, manifest, and traceability.**
  Write `code-summary.md`, `source-manifest.json` listing every U6 application/test path created/modified/deleted, `unit-test-instructions.md` with exact unit-scoped commands from workspace root, and `traceability.json` populated via `bun .aidlc/tools/aidlc.ts engine sensor-traceability --stage code-generation --unit u6-research-desk-ui --output-path ... --write-upstream` mapping every upstream ID to existing U6 source/test paths or explicit N/A where backend-owned. Run traceability/required-sections/JSON checks and record results.

## Verification and Quality Gate Expectations

- **First runnable test command / unit-scoped suite:** `npm --prefix u1-shell test -- tests/v2` (workspace root) — 7 files / 77 tests.
- **Full package regression:** `npm --prefix u1-shell test` — 18 files / 158 tests (legacy 11/81 preserved).
- **Strict typecheck:** `npm --prefix u1-shell run typecheck` — exit 0.
- **Build + bundle budget:** `npm --prefix u1-shell run build` — exit 0; total 84,414 gzip bytes ≤153,600.
- **Coverage floor:** `u1-shell/vite.config.ts` lines 80 over `src/**` unchanged; `@vitest/coverage-v8` missing from installed `node_modules` / no `test:coverage` script — recorded caveat; Build and Test/CI must verify full floor; never lower threshold or skip.
- **Lint/format:** no Prettier/ESLint in current package — recorded caveat; no tooling added outside approved package; U1/U7 CI baseline owns enforcement.
- **Deterministic/no keys/no network:** all V2 tests use mock fetch/ReadableStream SSE doubles; no provider keys/network.
- **Testing Contract:** BDD scenario-first, Standard strategy, MVP 80% floor note above; tests behavior-driven, deterministic, no skips/xfails.

## Testing Contract

```json
{
  "version": 1,
  "methodology": "bdd",
  "source": "team",
  "ordering": "Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.",
  "scope": "mvp",
  "test_strategy": "standard",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "team",
      "text": "Behavior-driven development is the affirmed practice: write behavior scenarios first, then implement the code those scenarios describe, then run the suite. MVP targets 80% line coverage per package before merge. Tooling for V2: Vitest for TypeScript. CI runs typecheck, tests with the 80 percent line-coverage floor, and lint for changed packages before merge. Tests stay deterministic and network-free using test doubles."
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other."
  },
  "plan_profile": {
    "methodology": "bdd",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Contracts / schema behavior",
      "API client / SSE transport boundary",
      "Client state / business logic",
      "Frontend DOM behavior",
      "Security / accessibility boundaries"
    ],
    "steps": [
      "Verify runner and record exact unit-scoped command.",
      "Behavior scenarios for UI states and boundaries.",
      "Implement contracts, transport, storage, reducer, components, styles/CSP.",
      "Run scenarios until green and refactor.",
      "Build/bundle budget verification and documentation/traceability."
    ]
  }
}
```
