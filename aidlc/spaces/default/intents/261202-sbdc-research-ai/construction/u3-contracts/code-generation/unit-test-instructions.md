# Unit Test Instructions — u3-contracts

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u3-contracts/code-generation/`
Date: 2026-12-03
Unit: `u3-contracts` (shared contract package, workspace folder `u3-contracts/`).

## Test framework setup and configuration

- Framework: **Vitest** with TypeScript (strict), coverage via `@vitest/coverage-v8`.
- Configuration file: `u3-contracts/vitest.config.ts` — `coverage.include: ["src/**"]`, `coverage.thresholds.lines: 80` (this unit's source only; the threshold is never lowered to make a run pass).
- Dependencies (in `u3-contracts/package.json`): runtime `zod`; dev `vitest`, `@vitest/coverage-v8`, `typescript`, `@types/node`.
- One-time setup from the workspace root: `cd u3-contracts && npm install`

## How to run THIS UNIT's tests

Exact commands, run as written from the workspace root:

```
cd u3-contracts && npx vitest run
```

```
cd u3-contracts && npx vitest run --coverage
```

- The first command is the unit-scoped test command (runnable before the first BDD scenario cycle; exits non-zero only on a failing test).
- The second command is the unit-scoped coverage check (80% line floor on `u3-contracts/src`); it is last, with no step after it, because its threshold exit must not stop a later step.

## Expected coverage targets

- Unit-scoped: **≥ 80% lines on `u3-contracts/src`** (checked by the coverage command above).
- Project floor: the Testing Contract's 80% line floor for the whole project is measured by **Build and Test** on the full assembled suite — this unit's run does not judge it, and its threshold is never changed to make a unit run pass.

## Mocking / stubbing guidance

- None required: the package is pure schema/validation code with no I/O, network, clock, or environment dependencies. Do not introduce mocks; edge cases come from fixtures (below).

## Test data management

- Fixtures live in `u3-contracts/tests/` beside the scenarios (inline objects + a shared `fixtures.ts` if reuse grows).
- Canonical examples come from `inception/contract-design/contract-summary.md` (OpenAPI/AsyncAPI bodies and the four-row error table) — the integration suite parses those verbatim.
- Boundary data: empty/whitespace strings, 4000/4001-char text, 32 768/32 769-byte section content, 500/501-char messages, `seq` 0 vs 1.

## Test volume (Standard strategy)

| Suite | Component | Tests |
|---|---|---|
| `tests/start-run.test.ts` | Start-run request / accept | ~7 |
| `tests/events.test.ts` | Run events + sections | ~8 |
| `tests/report.test.ts` | Report payload + contacts | ~6 |
| `tests/problem.test.ts` | Error envelope | ~6 |
| `tests/pdf.test.ts` | PDF request/response contract | ~5 |
| `tests/contract-fixtures.test.ts` | Contract-summary boundary (integration) | ~6 |
| **Total** | | **~38** |
