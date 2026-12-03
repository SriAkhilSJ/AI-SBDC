# Code Summary — u3-contracts

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u3-contracts/code-generation/`
Date: 2026-12-03
Stage: Code Generation (stage 16 of 19), unit `u3-contracts`, plan approved by the person (Approve Plan, message 3f5f71d2; earlier review-request pass 1).

## Files created/modified

Created (application source, all under `u3-contracts/`):

| Path | Purpose |
|---|---|
| `u3-contracts/package.json` | Private package `@sbdc/contracts`, pinned dependency versions, unit test scripts |
| `u3-contracts/package-lock.json` | Lockfile from the plan-named `npm install` |
| `u3-contracts/tsconfig.json` | Strict TS config (incl. `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`) |
| `u3-contracts/vitest.config.ts` | Vitest + v8 coverage, `include: src/**`, `thresholds.lines: 80` |
| `u3-contracts/src/index.ts` | Public entry: re-exports + `CONTRACT_VERSION` |
| `u3-contracts/src/schemas/index.ts` | Schema barrel |
| `u3-contracts/src/schemas/start-run.ts` | `StartRunRequest`, `AcceptedRun` |
| `u3-contracts/src/schemas/events.ts` | `RunEvent` union, `Section`, `SSE_EVENT_TYPES`, 32 768-byte cap |
| `u3-contracts/src/schemas/report.ts` | `ReportPayload`, `Contact` |
| `u3-contracts/src/schemas/problem.ts` | `ProblemEnvelope`, codes, `wrapProblem`, forbidden-message patterns |
| `u3-contracts/src/schemas/pdf.ts` | `PdfRequest`, `PDF_CONTENT_TYPE` |
| `u3-contracts/tests/*.test.ts` | 6 BDD suites, 44 tests |
| `u3-contracts/README.md` | What the package is and how to run its tests |

Modified:

| Path | Change |
|---|---|
| `.gitignore` | Appended `node_modules/` and `coverage/` (named in plan Step 7 — required for a clean build) |

## Key implementation decisions

- **zod** schemas as the single import surface for U1 and U2; discriminated union for `RunEvent` (wrong-variant payloads rejected whole-request).
- **32 KB section cap = 32 768 bytes, measured in UTF-8 bytes** (confirmed decision). See Note B below.
- **`depth` required** on start-run and PDF requests (OpenAPI governs; the shell applies its `short` default before calling — Note A).
- **`seq` required ≥ 1** on every event (approved `entities.md` governs over the older AsyncAPI block that omits it).
- **Envelope**: `wrapProblem()` produces the `{ error: { code, message, retryable } }` wire shape; stream-error codes restricted to `unavailable|retryable|interrupted`.
- **US6.3 enforcement**: `ProblemEnvelope.message` refuses key-like tokens (`sk-…`), `ModelGateway`, env-var-style `*API_KEY*` names, and stack frames.
- Unknown request keys are stripped (additive fields stay non-breaking under the atomic-change rule).

## Note A — depth required vs UI default

`entities.md` marks `depth` required with `default: short`; the OpenAPI contract marks it required. The contract requires it; `default: short` is the shell's UI default applied by U1 before the call. Implemented as required.

## Note B — section cap discrepancy (needs a later entities.md correction)

`entities.md` says `max_bytes: 33554432` but its own constraint text says "32 KB cap (confirmed)" — the person confirmed 32 KB twice (Functional Design Q4 A, NFR Requirements PERF1). Code implements **32 768 bytes**; `entities.md`'s numeric value should be corrected in a later amending pass (recorded here rather than editing an approved upstream artifact during build).

## Test coverage summary

- `cd u3-contracts && npx vitest run` → **6 files, 44 tests, all passing**.
- `cd u3-contracts && npx vitest run --coverage` → **100% lines / 100% branches / 100% functions on `src/`** (unit floor 80% passed with margin).
- `cd u3-contracts && npx tsc --noEmit` → clean.
- Suites: start-run 7, events 14, report 6, problem 6, pdf 5, contract-fixtures 6.

## Tests written but not executed in this stage

- None. All suites ran locally in this stage.
- CI execution before merge (Testing Contract scope floor) is owed by the CI Pipeline stage — no CI configuration exists yet in this repository.

## Deviations from the plan

- Test counts are slightly above the plan's "about 38" (44 total): the `events` component was split into `RunEvent` (8 tests) and `Section` (6 tests) so each stays within the Standard 5–8-per-component band.
- `contract-fixtures` asserts "no share-link field" via the schema shape (zod strips unknown keys by default) instead of rejecting an unknown `shareLink` key — consistent with the atomic-change rule that additive fields are non-breaking; `pdf.test.ts` carries the same fact.
- Nothing else deviated; every plan step is ticked in `code-generation-plan.md`.
