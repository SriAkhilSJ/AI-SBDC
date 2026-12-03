# Code Generation Plan — u3-contracts

## Summary

- Builds: the shared contract package `u3-contracts/` — strict zod schemas and TypeScript types for all eight contract entities plus the SSE event union and error envelope; no runtime service of its own.
- Touches: `u3-contracts/` (new package: `src/schemas/*`, `tests/*`, `vitest.config.ts`, `package.json`, `tsconfig.json`) and a two-line addition to the root `.gitignore` (named in Step 7).
- Tests: about 38 BDD scenario tests — 5 component suites + 1 integration fixture suite (Standard strategy: 5–8 tests per component + key-boundary integration), unit-scoped 80% line floor on `u3-contracts/src`.

## Testing posture (authoritative — from the tool-produced Testing Contract)

- Methodology: **BDD** — write behavior scenarios first, then implement the code those scenarios describe, then run the suite.
- Strategy: **Standard** — 5–8 tests per component, unit tests plus integration tests for key boundaries.
- Scope floor: **mvp** — 80% line coverage and CI execution before merge; the unit-scoped run checks 80% on this unit's own source, and Build and Test checks the project floor on the assembled full suite.

## Story-to-code traceability

| Story (U3 row) | What U3 owes | Plan steps |
|---|---|---|
| US1.1 | Start-run request shape (long/emoji-safe text, single-flight accept/reject contract) | Steps 3–5 (`start-run` suite) |
| US1.2 | `place` required, never defaulted server-side | Steps 3–5 (`start-run` suite) |
| US1.3 | Empty-input rejection (`400 validation`), double-submit rejection | Steps 3–5 (`start-run` + `contract-fixtures` suites) |
| US2.2 | SSE run-event shapes for progress/sections the shell renders | Steps 3–5 (`events` suite) |
| US2.3 | Error event + interrupted semantics; no `complete` after error | Steps 3–5 (`events`, `problem` suites) |
| US4.2 | PDF request shape; PDF response contract (bytes, no share link) | Steps 3–5 (`pdf` + `contract-fixtures` suites) |
| US6.2 | `unavailable` / `retryable` envelope mapping (cold start, key) | Steps 3–5 (`problem` suite) |
| US6.3 | Error `message` never contains the key or internals | Steps 3–5 (`problem` suite) |

## Steps

- [x] **Step 1 — Project structure and production configuration skeleton.** Create `u3-contracts/` at the workspace root with `package.json` (private, `name: "@sbdc/contracts"`), strict `tsconfig.json`, `src/` and `tests/` folders. No data-model elements are created in this step.
- [x] **Step 2 — Bootstrap the test runner and record the exact unit-scoped command.** Add dev dependencies `vitest`, `@vitest/coverage-v8`, `typescript`, `@types/node` and runtime dependency `zod`; write `u3-contracts/vitest.config.ts` with `coverage.include: ["src/**"]` and `thresholds.lines: 80` (this unit's own source; never lowered). Runner must be runnable before the first scenario: `cd u3-contracts && npx vitest run`.
- [x] **Step 3 — Behavior scenarios (BDD, written before implementation).** Create six scenario files under `u3-contracts/tests/`:
  - `start-run.test.ts` (~7): valid request parses (emoji/unicode text, `place` present, `depth: short|deep`); empty/whitespace `text` rejected; text over 4000 chars rejected; missing `place` rejected; missing `depth` rejected; `AcceptedRun` requires `runId`; depth follows the OpenAPI contract as required (see note A).
  - `events.test.ts` (~8): each `RunEvent.type` (`progress|section|partial|complete|error`) parses with its required payload; `seq` starts at 1 and is monotonic in fixtures; `progress.text` ≤ 500; `section.content` capped at 32 768 bytes (see note B); `continuation: more` keeps the same `key`; `error` event carries a `ProblemEnvelope`; no payload on wrong variant rejected (discriminated union).
  - `report.test.ts` (~6): full `ReportPayload` parses; empty `contacts` list allowed (renders explicit no-contacts text, AC3.2.2); `problemStatement` ≤ 4000; `Contact` requires `name`, optional `location`/`detail`; `savedAt` must be a timestamp; missing required field rejected.
  - `problem.test.ts` (~6): `code` restricted to `validation|unavailable|retryable|interrupted`; stream-error subset `unavailable|retryable|interrupted`; `message` ≤ 500; `message` never contains the key or internal markers (US6.3, NFR3.1); `retryable` boolean required; envelope wraps as `{ error: {...} }`.
  - `pdf.test.ts` (~5): `PdfRequest.depth` `short|deep`; missing depth rejected; PDF response contract constant is `application/pdf` binary with no share-link field (US4.2).
  - `contract-fixtures.test.ts` (~6, integration/key boundary): the OpenAPI example bodies from `contract-summary.md` parse against the schemas; the error table's four rows map to legal envelope codes; `202 → AcceptedRun`, `400/503 → Problem` shapes match; Atomic-change note: exported types are the single source both units import.
- [x] **Step 4 — Feature slice: implement the contract schemas the scenarios describe.** Create, with each element named by its upstream source (`entities.md`, `contract-summary.md`):
  - `u3-contracts/src/schemas/start-run.ts` — `StartRunRequest` (`text` ≤ 4000, non-blitespace after trim; `place` min length 1, never defaulted; `depth: "short" | "deep"`), `AcceptedRun` (`runId`).
  - `u3-contracts/src/schemas/events.ts` — `RunEvent` discriminated union on `type` (`progress|section|partial|complete|error`) with `seq` ≥ 1; `Section` (`key`, `title` ≤ 200, `content` 32 768-byte cap, `partial?`, `continuation: "none" | "more"`).
  - `u3-contracts/src/schemas/report.ts` — `ReportPayload` (`runId`, `sector`, `trending`, `problemStatement` ≤ 4000, `contacts: Contact[]`, `place`, `savedAt`), `Contact` (`name`, `location?`, `detail?`).
  - `u3-contracts/src/schemas/problem.ts` — `ProblemEnvelope` (`code`, `message` ≤ 500 plain-language, `retryable`), `STREAM_ERROR_CODES` subset, `wrapProblem()` helper producing the `{ error: {...} }` wire shape.
  - `u3-contracts/src/schemas/pdf.ts` — `PdfRequest` (`depth`).
  - `u3-contracts/src/schemas/index.ts` + `u3-contracts/src/index.ts` — re-exports and SSE event-name constants; the one import surface for U1 and U2 (breaking changes are atomic: bump the package contract, both consumers update together — contract ownership rule).
  - Note A: `depth` stays **required** because the OpenAPI contract marks it required; the `default: short` in `entities.md` is the shell's UI default, applied by U1 before it calls the contract.
  - Note B: the confirmed cap is **32 KB = 32 768 bytes** (person's Q4 A and PERF1); `entities.md`'s `max_bytes: 33554432` contradicts its own "32 KB cap (confirmed)" note — the code implements the confirmed 32 KB, and `code-summary.md` records this discrepancy for a later entities.md correction.
- [x] **Step 5 — Run the behavior scenarios until they pass.** `cd u3-contracts && npx vitest run` (all six suites green).
- [x] **Step 6 — Refactor while the scenarios stay green.** Share type helpers, keep discriminated unions exhaustive (`satisfies`/never-default), no behavior change.
- [x] **Step 7 — Environment/build configuration.** Pin dependency versions in `package.json`; add `u3-contracts/node_modules/` and `u3-contracts/coverage/` to the root `.gitignore` (this two-line change to a pre-existing person file is named here because the work cannot be built cleanly without it); no CI in this unit (CI Pipeline stage owns it — CI-before-merge floor is Build and Test's obligation).
- [x] **Step 8 — Documentation and traceability.** JSDoc on every exported schema/type; short `u3-contracts/README.md` (what the package is, how to run its tests); the stage's own `code-summary.md`, `source-manifest.json`, and `traceability.json` are written by the lead after the build (stage Steps 5–6), not by this plan.

## Assumptions

None — every data-model element above is named by `entities.md` or `contract-summary.md`; no element is added that no upstream asks for.

## Testing Contract

```json
{
  "version": 1,
  "methodology": "bdd",
  "source": "team",
  "ordering": "Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.",
  "scope": "mvp",
  "test_strategy": "standard",
  "project_type": "greenfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "- **Methodology**: bdd\n- **Methodology evidence**: The person chose BDD in the interview (Q3 = C): behavior scenarios first, then the code they describe.\n- **Ordering**: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.\n- Scope floor: MVP targets 80% line coverage, run before merge."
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
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "bdd",
    "runner_step": "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
      "Behavior scenarios - define executable examples for the observable feature slice before implementation.",
      "Feature slice - implement the required data, repository, business, API, and frontend layers.",
      "Behavior scenarios - run the scenarios until they pass.",
      "Feature slice - refactor while the scenarios stay green.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:dcf1ee681e23184bfa94863c46cc0d3020c59e992bb686773ac045749afe46a4",
  "contract_sha256": "sha256:4091ce11f407b8bc4b252b575572bd4745de82c6a2b861e3307b2e1224fbd638"
}
```
