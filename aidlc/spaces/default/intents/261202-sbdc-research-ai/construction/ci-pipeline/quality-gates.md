# Quality Gates — AI-SBDC

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/ci-pipeline/`
Date: 2026-12-06 · Gate policy for merges to `main` (blocking unless noted).

## Blocking gates (must pass on every PR and push to main)

| # | Gate | Command | Threshold | Evidence source |
|---|------|---------|-----------|-----------------|
| 1 | Contracts type-check | `cd u3-contracts && npx tsc --noEmit` | exit 0 (strict, noUncheckedIndexedAccess, exactOptionalPropertyTypes) | build-and-test BLD-u3 |
| 2 | Contracts tests | `cd u3-contracts && npx vitest run` | 44/44 pass | build-and-test TST-u3 |
| 3 | Contracts coverage | `cd u3-contracts && npx vitest run --coverage` | ≥80% lines on `src/**` (actual 100%) | build-and-test COV-u3 |
| 4 | Shell type-check | `cd u1-shell && npx tsc --noEmit` | exit 0 (strict, noUnused) | build-and-test BLD-u1 |
| 5 | Shell tests | `cd u1-shell && npx vitest run` | 70/70 pass | build-and-test TST-u1 |
| 6 | Shell coverage | `cd u1-shell && npx vitest run --coverage` | ≥80% lines on `src/**` (actual 83.04%) | build-and-test COV-u1 |
| 7 | Shell bundle budget | `cd u1-shell && npm run build` | initial JS+CSS gzip ≤ 153 600 B (actual 94 853 B) | build-and-test BLD-u1 (NFR1.2) |
| 8 | API type-check | `cd u2-research-api && npx tsc --noEmit` | exit 0 (strict, noUncheckedIndexedAccess) | build-and-test BLD-u2 |
| 9 | API tests | `cd u2-research-api && npx vitest run` | 73/73 pass (69 + 4 loop-back regression) | build-and-test TST-u2 |
| 10 | API coverage | `cd u2-research-api && npx vitest run --coverage` | ≥80% lines on `src/**` (actual 95.01%) | build-and-test COV-u2 |
| 11 | API build (with shell sync) | `cd u2-research-api && npm run build` | exit 0, 4 routes compiled, shell synced | build-and-test BLD-u2 / SHELL-HOST |
| 12 | Shell-host regression | covered by gate 11 (`tests/shell-host.scenarios.spec.ts`, 4 tests) | all pass | build-and-test SHELL-HOST |

## Advisory (non-blocking) checks

- `linter` and `type-check` sensors also scan matching TS/JS snippets inside the design markdown under `aidlc/.../construction/ci-pipeline/` (advisory at write time, blocking at gate entry per sensors protocol).
- Coverage is reported per-package; there is no single cross-package percentage gate for MVP (each package owns its own floor).

## Enforcement rules

- A PR cannot merge while any blocking gate is red.
- `main` is protected: direct pushes are disallowed; merges require a green CI run + PR review (team practice: PR review before merge).
- Coverage floors are not weakenable to make a step pass (build-and-test policy); a regression below 80% lines fails the gate.
- The bundle budget (153 600 B gzip) is a hard NFR1.2 limit; exceeding it fails the build script itself.
- Vercel deploy-on-merge is gated on the same green CI run (Vercel Git integration checks the required status checks before deploying).

## CI-BEFORE-MERGE target (from build-and-test matrix)

The `CI-BEFORE-MERGE` row in `build-and-test-summary.md` (N/A, "CI Pipeline sets up CI to run these tests before merge") is now closed by gates 1–12 above.
