# Stage Diary — Code Generation (u2-research-api)

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/code-generation/`
Date: 2026-12-03 · lead `aidlc-developer-agent` (inline), plan_approval ON (approved msg `d52889ca`), summary_confirmation off, sensors: required-sections + traceability.

## Diary

- Step 1 inputs read: functional-spec (W1–W6, run state machine), rules (BR1–BR8), entities (8 named, all in-memory), contract-summary (routes `/api/runs`, `/api/runs/{runId}/stream`, `/api/runs/{runId}/pdf`; Problem envelope; SSE union), unit-of-work + story map (U2 traces 11 rows), requirements, infra artifacts.
- Testing Contract rendered (BDD / standard / mvp floor 80%, contract_sha256 4091ce11…); plan + `unit-test-instructions.md` written (18 steps, 5 BDD slices); approved verbatim via the plan-approval ask (choice "Approve Plan", recorded `d52889ca`).
- Workspace reality: no root package.json; `u2-research-api/` was absent → greenfield scaffold (plan Step 1). Command precedent from u3: `cd <pkg> && npx vitest run`.
- **Built all 18 steps**: 4 route files (3 API + static-shell catch-all), 11 src modules, 2 scripts, 5 config files, 14 test files. Tests wrote-then-fixed in one pass (see Learnings).
- Verification: **69/69 tests** (14 files) · `tsc --noEmit` clean (strict + noUncheckedIndexedAccess) · coverage **95.01% lines** on `src/**` (floor 80 met) · `next build` clean (4 dynamic routes).
- Step 5 files: `code-summary.md`, `traceability.json` (61 rows: 23 ACs + 10 NFR + 28 BRs → code paths; 4 N/A rows = u1-owned display halves: AC3.2.2 empty-contacts text, AC4.1.2 depth default, AC5.2.1 persistence, AC6.3.2 privacy notice), `source-manifest.json` (11 write entries), plan checkboxes ticked 18/18.
- AC2.4.2 tightened behavior beyond the rules file's BR4.2 reading: per-section source failure ⇒ `partial` (BR4.2 unchanged); **whole-run** source failure ⇒ `error retryable`, no sections, no `complete` (the AC's literal "not a complete result with empty sections"). Scenario added.
- Post-close fixup earlier this session (infrastructure-design): route names aligned to contract paths (audit note 19:52:23Z).

## Loop-back replay (Build-and-Test loop-back 1)

- 2026-12-03T21:49Z: loop-back #1 re-entered code-generation for u2-research-api only (u1/u3 keep work). Fresh Plan Approval of the repaired plan (Step 19 added as its own step) — recorded `c62cbfa2` "Approve Plan". ARTIFACT_REUSED `modify` for all six record files. Applied the SHELL-HOST fix (`findShellRoot(cwd)` + `shellResponse`) + `tests/shell-host.scenarios.spec.ts` (4 regression tests). 73/73 green, tsc clean. Note: sandbox reset pruned all `node_modules` between turns — `npm ci`/`npm install` re-run per package before gating.

## Learnings

- **The BDD ordering in the plan describes slice intent; the single-agent build wrote scenario suites and implementation in one pass per slice.** The scenarios remain the executable behavior contract; red→green history is not replayable post-hoc. Future units: write and run the scenario file first even in the same turn.
- **Bugs the tests caught before delivery** (the real value of test-first): `callModel` was passed a prompt array instead of `{ messages }` (TypeError → generic error path masked every run); `buildFeedUrl` interpolated into the wrong `{…}` slot; whitespace-only `place` passed `min(1)`; vitest 3 puts `coverage` inside `test` (top-level silently ignored).
- `vi.mock` + alias works when the factory spreads `importOriginal`; a mocked function that touches its arguments must guard them (mocks receive what the CODE sends, and the code may be wrong).
- The `sed -i` used once for test-import fixes violated the file-tools-only rule — audit trail repaired with manual write-audit-log payloads; do not repeat.
