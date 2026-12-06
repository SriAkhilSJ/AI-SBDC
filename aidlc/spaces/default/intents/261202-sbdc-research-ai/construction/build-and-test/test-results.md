# Test Results — Build and Test (AI-SBDC)

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/build-and-test/`
Date: 2026-12-03 · Exit path: **success (passing run, replay after loop-back 1)**.

## Build status

| Package | Command | Exit | Output |
|---|---|---|---|
| u3-contracts | `npx tsc --noEmit` | 0 | clean |
| u1-shell | `npm run build` | 0 | `BundleBudget: total 94853 bytes gzip (budget 153600)` → OK |
| u2-research-api | `npm run build` | 0 | `sync-shell: copied u1-shell/dist -> public/shell`; `✓ Compiled successfully in 4.4s`; routes `/[[...path]]`, `/api/runs`, `/api/runs/[runId]/pdf`, `/api/runs/[runId]/stream` all dynamic |

## Test results

| Suite | Command | Result |
|---|---|---|
| u3 unit+fixture | `cd u3-contracts && npx vitest run --coverage` | **44/44 passed** (6 files) |
| u1 unit+integration | `cd u1-shell && npx vitest run --coverage` | **70/70 passed** (10 files) |
| u2 unit+scenarios+integration | `cd u2-research-api && npx vitest run --coverage` | **73/73 passed** (15 files — includes `tests/shell-host.scenarios.spec.ts`, the loop-back-1 regression) |

Totals: **187 passed, 0 failed, 0 skipped**. No test written-but-unexecuted.

## Coverage report

| Package | Command | Lines (src) | Floor | Verdict |
|---|---|---|---|---|
| u3-contracts | `npx vitest run --coverage` | **100%** | 80% | Met |
| u1-shell | `npx vitest run --coverage` | **83.04%** | 80% | Met |
| u2-research-api | `npx vitest run --coverage` | **95.04%** | 80% | Met |

Each run used the package's own coverage configuration (multi-repo rule). CI-before-merge row: ci-pipeline owns (N/A here).

## Live production-server smoke (`next start --port 3100`, built u2 with synced shell)

| Check | Result |
|---|---|
| SHELL-HOST `GET /` | **PASS** — 200 `text/html`, u1's `<!doctype html>`, `cache-control: no-cache`, security headers (loop-back-1 fix verified in production layout) |
| SHELL-HOST hashed asset | **PASS** — `/assets/index-B0jb3JvE.css` 200, `cache-control: public, max-age=31536000, immutable` |
| SHELL-HOST SPA fallback | **PASS** — `/some/spa/route` → 200 HTML `index.html` |
| NFR1.6 invalid POST ×6 (`text:""` / `place:"  "`) | 400 validation, `time_total` **0.0041–0.0115 s** (budget 0.1 s) |
| NFR1.1 POST valid | 202 `{runId}` in **0.018 s** |
| NFR1.1 first SSE event | first byte **0.0045 s**; `event: progress` seq 1 (budget 2 s) |
| BR2.1 seq monotonic | seq 1→7 monotonic across progress/error (live capture) |
| AC2.4.2 whole-source failure (sandbox blocks feeds) | run ends `error {code:retryable, "Research hit a temporary snag. Please retry."}` — NO `complete`, NO sections |
| BR7.2 unknown runId stream | 404 `{error:{code:validation,"That research run is no longer available. Start a new research to continue.",retryable:false}}` |
| BR5.2 logs | allowlisted families only (`request`, `run_start`, `error`); no key/internals; durations recorded |

## Failure details

None on this run. (First run's SHELL-HOST failure and its diagnosis remain in the Loop-Back Log below.)

## Finalized Target Verification Matrix

See `build-and-test-summary.md` §Target Verification Matrix — every applicable target `Met`; CI-BEFORE-MERGE `N/A` owned by ci-pipeline.

## Loop-Back Log

### Loop-back 1 — 2026-12-03T21:15:00Z

- **Diagnosis**: production-only shell hosting failure. `GET /` under `next start` serves the missing-shell fallback because `app/[[...path]]/route.ts` computes `shellRoot` relative to the module file (`../../../public/shell`), which resolves to `.next/public/shell` in the compiled output instead of the package's `public/shell`. Caught by the executable target check (live smoke); no unit test covered the route's runtime file resolution.
- **Root-cause stage**: code-generation (`u2-research-api`, `app/[[...path]]/route.ts`).
- **Planned fix**: resolve `shellRoot` from a runtime-stable anchor (`path.join(process.cwd(), "public", "shell")`, which holds under `next start` and `next dev` run from the package root) and add a regression scenario asserting the production path resolution + serving of `index.html`/assets with the infra-spec cache headers.
- **Estimated impact**: 1-line change + 1 regression test; zero financial cost; zero risk to contracts (route behaviour/headers unchanged); ~10 minutes. Not a scope or approach change; no plan-step restructuring beyond adding the regression step.
- **Outcome (2026-12-03T21:55Z)**: fix landed as plan Step 19 (`findShellRoot(cwd)` + `shellResponse`, 4 regression tests); replay verified SHELL-HOST live in production layout. Loop-back bound used: 1/3.

### Loop-back 2 — 2026-12-03T23:55:00Z

- **Diagnosis**: live smoke against the Vercel preview (Stage-4 checklist, post-deploy key test) failed with `GET /api/runs/{id}/stream → 404 {code:validation,"That research run is no longer available…"}` right after `POST /api/runs → 202 {runId}`. The run store is per-instance by design (BR6.5), but the three API endpoints were built as three separate Vercel lambdas (per-route `maxDuration` 15/300/120), so the stream/pdf requests landed in a different instance's empty store. Unit tests could never catch it: `next start` runs everything in one process.
- **Root-cause stage**: code-generation (`u2-research-api` route packaging — one route file per endpoint), surfacing only in the deploy topology.
- **Planned fix**: ship the whole /api surface as ONE function — handler logic moves verbatim to `src/http/handlers.ts` (`startRun`/`streamRun`/`pdfRun`), dispatched from `app/api/[[...path]]/route.ts` (`maxDuration: 300`). PLUS self-describing run ids (`src/pipeline/run-id.ts`, opaque `r1.<base64url>` per contract `z.string().min(1)`): `startRun` only validates + mints the id (idle instance), `streamRun` hydrates the record on a store miss and owns the pipeline (the SSE request pins its instance), `pdfRun` rebuilds the run on a miss. This makes every instance able to serve any run — the store remains ephemeral (BR6.5).
- **Estimated impact**: route packaging + run-id module; 1 test expectation updated (runId was over-specified as UUID; now asserts contract opacity + round-trip); zero financial cost; zero contract change. Function budget note: the runs POST/pdf endpoints now share the 300 s cap (they normally finish in milliseconds). Cost note: a cross-instance PDF click re-runs the pipeline once (rare; deterministic shape, wording may differ from the streamed draft).
- **Outcome (2026-12-04T00:20Z)**: u2 suite re-run 73/73 (15 files) + `next build` type-check green, u1 70/70, u3 44/44 — 187 passed, 0 failed; traceability rows AC2.2.1/AC4.2.1 re-pointed to `src/http/handlers.ts`. Live smoke re-run against the deployment as the closing check. Loop-back bound used: 2/3.
