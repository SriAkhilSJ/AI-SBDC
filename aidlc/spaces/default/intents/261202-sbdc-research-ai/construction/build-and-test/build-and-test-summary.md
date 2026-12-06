# Build and Test Summary — AI-SBDC

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/build-and-test/`
Date: 2026-12-03 · Status: **SUCCESS** (passing run, replay after loop-back 1; prior failure ledger preserved in `test-results.md` §Loop-Back Log).

## Overall build status & prerequisites

All three packages build: u3 `tsc` clean; u1 `vite build` BundleBudget OK (94,853 B gzip < 153,600 B); u2 `next build` clean with `sync-shell: copied u1-shell/dist -> public/shell`. Prereq: npm ci per package; `@vitest/coverage-v8@5.1.2` in u1 (planned dependency).

## Test type inventory (Standard strategy)

- Unit + BDD scenario suites (per unit) — run (187 tests)
- Integration (boundary) suites — run
- Live production-server smoke (contract paths, latency, envelopes, shell hosting) — run
- CI execution before merge — **not this stage** (CI Pipeline, later, owns it)

## Coverage expectations

Unit-scoped 80% line floors, each package's own config: u3 **100%**, u1 **83.04%**, u2 **95.04%** — all Met.

## Target Verification Matrix

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| BLD-u3 | u3-contracts build | tsc clean | clean | test-results §build | build-and-test | Met |
| BLD-u1 | u1-shell build | BundleBudget ≤150 KB gz | 94,853 B gz, OK | test-results §build | build-and-test | Met |
| BLD-u2 | u2 build (prebuild sync) | exit 0 + shell synced | synced + compiled, 4 routes | test-results §build | build-and-test | Met |
| TST-u3 | u3 unit-test-instructions | 44 pass | 44/44 | test-results §unit | build-and-test | Met |
| TST-u1 | u1 unit-test-instructions | 70 pass | 70/70 | test-results §unit | build-and-test | Met |
| TST-u2 | u2 unit-test-instructions | 73 pass (69 + 4 loop-back regression) | 73/73 | test-results §unit | build-and-test | Met |
| COV-u3 | u3 Testing Contract | ≥80% lines (src) | 100% | test-results §coverage | build-and-test | Met |
| COV-u1 | u1 Testing Contract | ≥80% lines (src) | 83.04% | test-results §coverage | build-and-test | Met |
| COV-u2 | u2 Testing Contract | ≥80% lines (src) | 95.04% | test-results §coverage | build-and-test | Met |
| CI-BEFORE-MERGE | mvp scope floor + contracts | tests run in CI before merge | — | — | ci-pipeline | N/A (CI Pipeline, later in this plan, sets up CI to run these tests before merge) |
| NFR1.1 | perf-req (server side) | POST accept + first SSE event ≤2 s warm | accept 18 ms; first SSE event 4.5 ms | live smoke §smoke | build-and-test | Met |
| NFR1.2 | perf-req (server side; u2 meets PERF1 "from the server side only") | source stage bounded ≤6 s (5 s/feed hard timeout + margin); section flushed on assembly | 5 s hard timeout constant asserted (feeds tests); section emitted immediately post-synthesis (integration); smoke degraded run bounded per AC2.4.2 | feeds/orchestrator tests + §smoke | build-and-test | Met |
| NFR1.3 | perf-req/contract | section chunk ≤32 KB, write-through SSE, no fixed cap | chunkSection cap asserted; SSE frame-per-event (seq 1–7 live) | report tests + §smoke | build-and-test | Met |
| NFR1.4 | perf-req (server side) | PDF render ≤15 s Short / ≤25 s Deep (in-process render) | render tests complete in ms-scale wall time (vitest durations, §unit) | tests/pdf.scenarios.spec.ts | build-and-test | Met |
| NFR1.5 | perf-req (server side) | delta forwarded ≤250 ms flush (write-through, no per-token await) | gateway→orchestrator→SSE chain has no batching awaits; frame-per-chunk live | gateway/streaming tests + §smoke | build-and-test | Met |
| NFR1.6 | perf-req/contract | invalid request ≤100 ms → 400 validation | 4.1–11.5 ms (6 samples) | live smoke §smoke | build-and-test | Met |
| NFR5.1 | perf/reliability-req | idle window → interrupted/retryable, never silent | watchdog IDLE_WINDOW_MS 60 s asserted | orchestrator/errors tests | build-and-test | Met |
| NFR3.1 | security-req (AUTHZ1) | ModelGateway sole key principal | only gateway reads VELONA_API_KEY; fake key asserted never leaked | gateway/envelope tests + server logs | build-and-test | Met |
| NFR4.1 | security-req | key missing/exhausted → 503 unavailable before provider call | unit-asserted (no fetch when key absent) | gateway tests | build-and-test | Met |
| NFR4.2 | security-req (fixed envelope, scrub) | fixed safe copy; no key/internals in events or logs | live envelopes exact table shape; server logs allowlisted families only | errors tests + §smoke + server log capture | build-and-test | Met |
| BR7.2 | rules | unknown runId → Problem envelope on stream + pdf | 404 `{code:validation, "That research run is no longer available…"}` both routes | live smoke §smoke | build-and-test | Met |
| SHELL-HOST | infra spec (Q4 one-origin; cache headers) | `GET /` serves u1's built index.html (no-cache), hashed assets immutable, SPA fallback | PASS in production layout: HTML + `no-cache`, asset `immutable`, SPA fallback (loop-back-1 fix `findShellRoot(cwd)`, regression suite `tests/shell-host.scenarios.spec.ts`) | live smoke §smoke + regression tests | build-and-test | Met |

## Readiness assessment

- **Build-ready**: yes.
- **Test-ready**: yes (187 tests green across packages + live smoke).
- **Deployment-ready**: yes, for the deployment this plan performs (CI Pipeline → Vercel Git deploy-on-merge; the person's `VELONA_API_KEY` in the Vercel dashboard). Cross-unit traceability: 53/53 IDs covered (`cross-unit-traceability.md`).

## Known limitations / outstanding items (said at the gate)

- **Live-provider timings** (real model first-token latency, live Google News fetch) cannot be produced in this sandbox (network allowlist + no secret by design); rows are scoped to the server side as `performance-requirements.md` itself states ("u2 meets the cross-unit PERF1 timings from the server side only"). A post-deploy smoke on the Vercel preview would close the external half.
- Browser-engine behaviour was not exercised (no real browser here): u1's journeys ran in jsdom (jest-dom matchers) — integration evidence only, not native browser evidence. The person decides at the gate with that in front of them.
- Loop-Back Log (1 entry, bound 1/3) preserved in `test-results.md`.
