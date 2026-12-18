# Quality Gates and Maintainability Requirements — u6-research-desk-ui

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (NFR8), `technology-stack.md`, existing `u1-shell` `package.json`/`vite.config.ts`/`tsconfig.json`, and team practices (BDD scenario-first, 80% line coverage floor per package, strict TypeScript, Vitest, Prettier/ESLint defaults, 150 KB gzip bundle budget as failing CI gate).

## Requirement Summary

U6 must keep the existing `u1-shell` quality gates intact and never weaken thresholds/configs. Current package scripts/tooling are used as-is: `typecheck` (`tsc --noEmit`), `test` (Vitest), `build` (Vite build + `assert-bundle-budget.mjs`). Missing coverage/lint/format tooling in the current install is recorded honestly as a caveat, not bypassed or fabricated.

## Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR8.1 | BDD scenario-first behaviour tests | V2 tests describe observable Given/When/Then behaviour per screen/rule/acceptance criterion and carry AC/FR/NFR identifiers in test/describe names; no placeholder/skipped/always-passing tests. | `tests/v2/ResearchDeskUI.test.tsx`, `ResearchDeskReducer.test.ts`, `RunGateway.test.ts`, `SseClient.test.ts`, `HistoryIndex.test.ts`, `theme.test.ts`, `Security.test.ts`; all assertions exercise real code. |
| NFR8.2 | 80% per-package line coverage floor | `u1-shell/vite.config.ts` keeps coverage provider v8, `include: ["src/**"]`, thresholds lines 80 unchanged; `@vitest/coverage-v8` remains declared in package.json; no test/config threshold lowered or skipped. U6 unit-scoped run does not judge full-package floor; Build and Test/CI verifies full suite. Caveat: current installed `node_modules` lacks `@vitest/coverage-v8` and `u1-shell/package.json` has no `test:coverage` script, so coverage was not executable in this environment. | Verified `vite.config.ts` unchanged; attempted `npx --prefix u1-shell vitest run --coverage` failed `MISSING DEPENDENCY Cannot find dependency '@vitest/coverage-v8'`; recorded in code-summary. |
| NFR8.3 | Strict TypeScript and lint/format | `tsconfig.json` strict/noUnusedLocals/noUnusedParameters retained; `npm --prefix u1-shell run typecheck` exits 0. Lint/format: current package has no Prettier/ESLint config/deps/scripts; U6 does not add tooling outside approved package — caveat recorded; U1/U7 CI pipeline owns adding default-config tooling and CI enforcement. | `npm --prefix u1-shell run typecheck` passed; source scan/package check confirms absence of Prettier/ESLint. |
| NFR8.4 | Preserve legacy V1 tests and add U6 regression coverage | All 11 existing V1 test files/81 tests remain green and unmodified; U6 adds `tests/v2/` suite (77 tests) with no skips. | `npm --prefix u1-shell test` passed all 18 files/158 tests; `npm --prefix u1-shell test -- tests/v2` passed 7 files/77 tests. |
| NFR8.5 | 150 KB gzip bundle budget gate | Keep `scripts/assert-bundle-budget.mjs` budget 153,600 bytes and failing exit unchanged; `npm --prefix u1-shell run build` runs Vite build + budget script; U6 measured total 84,414 bytes gzip (JS 78,792 + CSS 5,622). Fix only Windows path resolution (`fileURLToPath`) so gate executes; no budget/threshold change. | Build log recorded in code-summary; budget script output `BundleBudget: OK`. |
| NFR8.6 | No weakened configs/gates/scope | No changes to `u1-shell/package.json`, `package-lock.json`, `vite.config.ts`, `tsconfig.json`, `.github` workflows, legacy tests, or other Units' runtime source; no added framework/design system/dashboard; bundle budget/coverage/typecheck configs untouched (except Windows path fix in budget script). | `git status`/manifest review; code-summary lists only U6 paths + record artifacts. |

## Traceability

- NFR8 → NFR8.1, NFR8.2, NFR8.3, NFR8.4, NFR8.5, NFR8.6.
