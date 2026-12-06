# Stage Diary — Build and Test (AI-SBDC)

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/build-and-test/`
Date: 2026-12-03 · lead `aidlc-quality-agent` (inline), support `aidlc-devsecops-agent` (inline).

## Diary

- Step 1 inventory built from all three Testing Contracts (u1/u2/u3: bdd + standard, 80% line floors each) + `nfr-requirements/*` + `nfr-design/*`; CI obligation → ci-pipeline (N/A here per Step 1's CI rule); performance-validation is SKIP in this plan, so runtime rows were scoped to what the sources themselves scope to the server side ("u2 meets the cross-unit PERF1 timings from the server side only").
- Executed per-package builds + suites + coverage (multi-repo rule: one coverage run per package with its own config): u3 44/44 + 100%; u1 70/70 + 83.04%; u2 69/69 + 95.04%; all tsc clean; builds OK (BundleBudget 94.8 KB; next build + sync-shell OK).
- **In-stage fix #1 (rung 1)**: u1 missing `@vitest/coverage-v8` (its plan names coverage v8). Installed `@vitest/coverage-v8@5.1.2` to match u1's vitest 5 (3.x fails ERESOLVE).
- **Live production smoke** (`next start`): NFR1.6 400s at 5–15 ms; accept 21 ms; first SSE 6 ms; seq monotonic 1→7; unknown-run 404 envelopes exact; offline-degraded run ended `error:retryable` with no `complete` (AC2.4.2). Server logs: allowlisted families only.
- **SHELL-HOST target FAILED**: `GET /` serves the fallback notice in production — `route.ts` resolves `public/shell` from the compiled module dir (`.next/server/app/…` → `.next/public/shell`). Source defect → failure ladder rung 2/3 → **autonomous loop-back #1** to code-generation (u2-research-api), ledger in `test-results.md` §Loop-Back Log.
- Review for this run deferred to the eventual passing run (loop-back protocol: failed run leaves the stage in-flight; gate NOT presented).

## Deviations

- **Loop-back 1 (2026-12-03T21:15Z)**: planned fix = resolve `shellRoot` from `process.cwd()/public/shell` + regression scenario for production path resolution & serving; impact estimated (1 line + 1 test, ~10 min, zero cost/risk). Per the autonomous loop-back procedure step 1, recorded here and in `test-results.md` §Loop-Back Log before the jump.

## Learnings

- Unit tests that mock module boundaries can pass while the real runtime path breaks: the catch-all file-serving route had zero unit coverage for its path resolution — file-serving routes need at least one test that exercises resolution from a production-like layout (or a smoke check in the stage, which is what caught it).
- `@vitest/coverage-v8` must match the vitest major (5.x for vitest 5); the error surfaces only when the coverage run is attempted, so run the floor command as part of install verification.
