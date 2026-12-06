# Unit Test Instructions — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/code-generation/`
Date: 2026-12-03
Stage: Code Generation (stage 17 of 19), unit `u2-research-api`. Test strategy: **Standard** (5–8 tests per component + integration stubs), methodology **BDD**, mvp floor 80% lines + CI before merge.

## Framework & configuration

- Framework: **Vitest** with TypeScript (strict), coverage via `@vitest/coverage-v8`. Node environment (server-side unit; no DOM).
- Configuration file: `u2-research-api/vitest.config.ts` — `coverage.include: ["src/**"]`, `coverage.thresholds.lines: 80` (this unit's source only; the threshold is never lowered to make a run pass).
- Dependencies (`u2-research-api/package.json`): runtime `next`, `react`, `react-dom`, `@sbdc/contracts` (`file:../u3-contracts`), `zod`, `@react-pdf/renderer`; dev `vitest`, `@vitest/coverage-v8`, `typescript`, `@types/node`, `@types/react`.
- One-time setup from the workspace root: `cd u2-research-api && npm install`

## How to run THIS UNIT's tests

Exact commands, run as written from the workspace root:

```
cd u2-research-api && npx vitest run
```

Coverage check (in its own command, last — its threshold exit must not stop a later step):

```
cd u2-research-api && npx vitest run --coverage
```

- The first command is the unit-scoped test command (runnable before the first BDD scenario cycle; exits non-zero only on a failing test).
- The second command is the unit-scoped coverage check (80% line floor on `u2-research-api/src`).
- Type gate (build step, not a test): `cd u2-research-api && npx tsc --noEmit`.

## Expected coverage targets

- Unit-scoped: **≥ 80% lines on `u2-research-api/src`** (checked by the coverage command above).
- Project floor: the Testing Contract's 80% line floor for the whole project is measured by **Build and Test** on the full assembled suite — this unit's run does not judge it, and its threshold is never changed to make a unit run pass.

## Mocking / stubbing guidance

- **Provider (ModelGateway boundary):** stub global `fetch` (or undici `MockAgent`) with fixtures replaying OpenAI-compatible chat-completions SSE chunks (`tests/fixtures/provider-stream-*.txt`); cover stop/length finish reasons and drop-mid-stream. Never hit the network; never use a real key.
- **Feeds (FeedClient boundary):** stub `fetch` with small RSS/HTML fixtures (`tests/fixtures/feed-*.xml`); cover timeout (5 s hard), HTTP error, and parse failure paths.
- **Key:** tests set `VELONA_API_KEY` to a fake value inside the test process only (e.g. `vi.stubEnv`); add a scrub test asserting the value never appears in any returned envelope or captured log line.
- **PDF:** `@react-pdf/renderer` exercised on a tiny built `ReportDraft`; a renderer crash is simulated by stubbing the render entry to throw.
- **Time:** use vitest fake timers for rate-bucket windows and the idle-window mapping.

## Test data management

- All fixtures under `u2-research-api/tests/fixtures/` (feed samples, provider stream samples, expected ReportPayload builders). No live data, no network, no environment coupling. Builders construct `ResearchRun` / `ReportDraft` test objects from `entities.md` shapes.

## Volume & shape

- 5–8 tests per component across 8 components (routes/start+stream, pdf route, orchestrator, gateway, feeds, report builder, envelope, ratelimit) ≈ 45–55 tests, plus 2 integration stubs (`tests/integration/stream.int.spec.ts`, `tests/integration/pdf.int.spec.ts`) for the key boundaries.
- BDD shape: scenario files (`tests/*.scenarios.spec.ts`) are the executable behavior examples and run under the same command; they are written before the implementation slice they describe.
