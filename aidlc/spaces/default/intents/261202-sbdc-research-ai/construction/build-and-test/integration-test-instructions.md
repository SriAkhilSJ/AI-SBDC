# Integration Test Instructions — Build and Test (AI-SBDC)

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/build-and-test/`
Strategy: **Standard** (Testing Contract) — key boundary tests + cross-unit interaction. No performance/security instruction files (Comprehensive only).

## Cross-unit boundaries

1. **u3 → u1 / u2 (contract schema boundary)**: u1 and u2 consume `@sbdc/contracts` (`file:../u3-contracts`). The boundary is compile-time + runtime parse: `StartRunRequestSchema`/`ReportPayloadSchema`/`RunEventSchema`/`wrapProblem` at the API edges. Tests: `u2-research-api/tests/routes.spec.ts`, `tests/*.scenarios.spec.ts`, `u1-shell/tests/integration/*`.
2. **u1 → u2 (hosting + API boundary)**: u1's built shell is served by u2's catch-all route at the same origin as `/api/runs*` (infra Q4 A). Check: production `next start` serves `GET /` as u1's `index.html` (HTML, no-cache headers), `/assets/*` immutable, and SPA fallback. Executed as the live smoke in `test-results.md` §smoke.
3. **u2 → model provider (external dependency)**: `src/model/gateway.ts` is the sole key reader; OpenAI-compatible streaming fetch with ≤ 3 jittered retries. Tests mock the network (`tests/gateway.spec.ts`, `tests/integration/stream.int.spec.ts`); no test contacts a live endpoint.

## How to run

```bash
cd u2-research-api && npx vitest run            # includes tests/integration/*.spec.ts (69 tests)
cd ../u1-shell && npx vitest run                # includes tests/integration (70 tests)
cd ../u3-contracts && npx vitest run            # includes fixtures suite (44 tests)
```

Live boundary smoke (optional, needs built u2): `npm run start -- --port 3100`, then POST `/api/runs`, GET `/api/runs/{runId}/stream`, POST `/api/runs/{runId}/pdf`, GET `/` — measured results in `test-results.md` §smoke.

## Coverage targets

Unit-scoped 80% line floors (each package's own `src`): u3 100%, u1 83.04%, u2 95.04% (all from `npx vitest run --coverage` with each package's own config). CI-before-merge obligation is CI Pipeline's (later stage).

## Test data & environment

Fixtures: `u2-research-api/tests/fixtures/{provider-stream-sample.txt,feed-sample.xml}`; fake key in `tests/setup.ts` (asserted never leaked). No external services, no containers.
