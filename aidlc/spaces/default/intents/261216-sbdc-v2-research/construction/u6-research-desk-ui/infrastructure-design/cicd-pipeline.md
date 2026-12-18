# CI/CD Pipeline — u6-research-desk-ui

Grounded in `infrastructure-design-questions.md` (Q1–Q3), `nfr-design/reliability-design.md`, `nfr-design/security-design.md`, `nfr-design/performance-design.md`, `nfr-requirements/tech-stack-decisions.md`, `functional-design/functional-spec.md`, and `contract-summary.md`. Operation phases are skipped in this workflow; pipeline/deployment below are design + local verification results, with no deployment executed.

## CI Pipeline (Existing `u1-shell` Gates + U1/U7 `ci.yml` Baseline)

U6 modifies only `u1-shell/**` frontend source/tests/records; it does not edit `.github/workflows/**`, `package.json`, lockfiles, or configs. Existing V1 workflows `live-smoke.yml`/`live-proof.yml` and Vercel deployment configuration remain untouched. U1/U7 `ci.yml` baseline defines `python-runtime`, `typescript-checks` (changed-package typecheck/coverage/format/lint), and `shell-bundle-budget` (always runs `u1-shell` build + 150 KB gate). For U6 changes, the required frontend checks are:

| Stage / Job | Trigger | Steps | Pass Gate |
|---|---|---|---|
| Local / Build-and-Test U6 unit-scoped checks | Every U6 change | From workspace root: `npm --prefix u1-shell run typecheck`; `npm --prefix u1-shell test -- tests/v2/RunGateway.test.ts tests/v2/SseClient.test.ts tests/v2/theme.test.ts tests/v2/HistoryIndex.test.ts tests/v2/ResearchDeskReducer.test.ts tests/v2/ResearchDeskUI.test.tsx tests/v2/Security.test.ts` | Exit 0; 7 files / 77 tests pass; zero skipped |
| Full `u1-shell` regression | Every U6 change | `npm --prefix u1-shell test` | Exit 0; 18 files / 158 tests pass (legacy V1 11 files / 81 tests + V2 77) |
| Bundle budget gate (`shell-bundle-budget`) | Every PR/push (same existing job) | `npm --prefix u1-shell run build` → `vite build && node scripts/assert-bundle-budget.mjs` | Build succeeds; total gzip ≤153,600 bytes (U6: 84,414 bytes); script fix only Windows path resolution (`fileURLToPath`); budget/threshold/failure behavior unchanged |
| Changed-package `typescript-checks` (U1/U7 baseline) | Every PR/push | `npm ci`; `npm run typecheck`; `npm run test:coverage`; `npm run format:check`; `npm run lint` in changed packages | U6 keeps typecheck green; coverage script/installed `@vitest/coverage-v8` and Prettier/ESLint configs/deps/scripts are absent from current `u1-shell` package (recorded caveat below); CI baseline/U7 owns adding default-config tooling and enforcement without lowering thresholds |
| Deterministic/no-key security | Part of `u1-shell` tests | V2 tests run offline with mock fetch/ReadableStream; `Security.test.ts` CSP/XSS/capability/storage checks | Must pass with no network/provider keys |

## Exact U6 Unit-Scoped Commands (run from workspace root)

- Typecheck: `npm --prefix u1-shell run typecheck` — passed (0 errors).
- U6 tests: `npm --prefix u1-shell test -- tests/v2` — passed (7 files, 77 tests).
- Full package regression: `npm --prefix u1-shell test` — passed (18 files, 158 tests).
- Build + bundle budget: `npm --prefix u1-shell run build` — passed (Vite build; total 84,414 bytes gzip ≤153,600; `BundleBudget: OK`).

## Coverage, Lint, and Format Caveats (Honest Record)

- `u1-shell/vite.config.ts` retains v8 coverage config with `include: ["src/**"]` and `thresholds.lines: 80` unchanged; `@vitest/coverage-v8` is declared in `package.json` devDependencies but is not present in the installed `node_modules` (`npx vitest run --coverage` fails `MISSING DEPENDENCY Cannot find dependency '@vitest/coverage-v8'`), and `package.json` has no `test:coverage` script. U6 did not add tooling or alter thresholds/scripts; Build and Test / CI Pipeline (U1/U7 baseline) must install declared devDependencies and run the full-suite coverage gate.
- `u1-shell` has no Prettier/ESLint configs, dependencies, or `format:check`/`lint` scripts currently. U6 did not add them (outside approved package tooling scope); CI Pipeline/Build-and-Test owns default-config Prettier/ESLint introduction and baseline resolution per U1/U7 artifacts.

## Branch Protection / Merge Gate

- Required checks (when U1/U7 CI baseline is active): `shell-bundle-budget` and `typescript-checks` must pass; thresholds never lowered/skipped; legacy V1 tests remain part of `u1-shell` test gate; no merge with failing tests/budget or weakened coverage/typecheck config.
- U6 changes preserve `tsconfig.json`, `vite.config.ts`, `package.json`, `package-lock.json`; the only script modification is the Windows path-resolution fix in `scripts/assert-bundle-budget.mjs` keeping the 153,600-byte threshold and exit behavior.

## Deployment / Promotion / Rollback Procedure (Documented, Not Executed)

- **Build artifact:** Vercel static build of `u1-shell` (`dist/index.html` with CSP meta, `/assets/*.js`, `/assets/*.css`) from a green commit with `VITE_SBDC_RUNTIME_BASE_URL` configured per environment (non-secret).
- **Staging first:** Deploy the green commit to existing staging/preview; verify smoke check: page loads under CSP with no console/CSP violations, privacy modal appears first-run, theme toggle works, a run can be created against staging runtime and SSE streams/reconnects, delete works/fails safely. Production promotion requires manual approval plus healthy staging check per team rules.
- **Rollback:** Redeploy previous green commit/static build in Vercel; no server/DB migration is owned by U6; local history/theme storage is versioned/tolerant so rollback does not corrupt user state (corrupt/unknown history versions degrade to unavailable).
- **No deployment executed in this workflow:** Operation phases skipped; U6 verification is local build/typecheck/test/bundle-budget evidence only.
