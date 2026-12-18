# Functional Design Questions - u7-security-qualification

## Context and Scope

- **Unit:** `u7-security-qualification` (U7, kind `packaging`, shared packaging/qualification across U1-U6; depends on all feature Units; owns no product features and no new P1 scope).
- **Inputs:** `unit-of-work.md`, `unit-of-work-story-map.md` (US4.3, US4.6), `stories.md` (AC4.3.1-AC4.3.4, AC4.6.1-AC4.6.3), `requirements.md` (NFR1, NFR5, NFR8), `scope-document.md` (AT-01 through AT-10), `V2-ACCEPTANCE-TESTS.md`, `contract-summary.md` (C-22 plus C-01/S-02, C-10, C-11, C-12), and U1/U2 infrastructure baselines.
- **Purpose:** pin how U7 qualifies AT-01..AT-10 and security/packaging without altering runtime/product behaviour. Already settled: deterministic tests use provider/web/PDF doubles with no keys/network; CI required jobs always run; 80% Python coverage, Ruff/Black/mypy strict, changed TS package gates, 150 KB gzip bundle budget; live-smoke/live-proof workflows remain untouched/optional.

## Q1. [product] What is the scope boundary of U7 qualification when some U6 UI or U5 Vercel endpoint work is owned elsewhere?

Context: U7 owns integrated deterministic acceptance and security qualification but may not add product features or modify runtime/UI source. U6 UI and the deployed U5 Vercel V2 PDF endpoint cannot be exercised by a network-free Python suite.

A. U7 qualifies all runtime-observable AT-01..AT-10 and security/restart/deletion/CI checks through the real Python runtime and PostgreSQL with deterministic provider/web/PDF doubles; U6 UI is verified by its own Vitest/bundle-budget gate and U5's live Vercel PDF route by its owning Unit. Any gap is recorded explicitly as a caveat in U7 artifacts rather than faked, skipped-as-pass, or filled by editing other Units' source. (Recommended)
B. U7 implements minimal U6 UI and a live Vercel PDF endpoint itself to cover those paths in Python tests.
C. U7 marks AT-01..AT-10 pass based only on static checks and existing Unit test names without executing qualification assertions.
D. U7 calls live provider/Vercel endpoints from CI to cover UI/PDF paths.

[Answer]: A. U7 qualifies all runtime-observable AT-01..AT-10 and security/restart/deletion/CI checks through the real Python runtime and PostgreSQL with deterministic provider/web/PDF doubles; U6 UI is verified by its own Vitest/bundle-budget gate and U5's live Vercel PDF route by its owning Unit; gaps are recorded explicitly as caveats instead of faked, skipped-as-pass, or filled by editing other Units' source. [2026-12-17T23:59:00Z, **Mode:** chat]

## Q2. [architect] How should CI handle changed TypeScript packages whose required scripts/tooling are currently missing?

Context: `u1-shell`, `u2-research-api`, and `u3-contracts` have `typecheck`/`test`/`test:coverage` (u1-shell currently lacks `test:coverage`) but no Prettier/ESLint scripts/configs. CI must enforce changed-package gates without silently skipping them or weakening the approved design.

A. Keep the approved three always-run jobs with no path filters; `typescript-checks` computes changed TS packages and, for any changed package, checks package.json for `typecheck`, `test:coverage`, `format:check`, and `lint` and exits non-zero if any is missing before running `npm ci` and the exact four commands. If no TS package changed it reports success with a clear note. Existing packages' missing tooling remains an honest, documented prerequisite owned by the Units that change them; U7 does not fake scripts/configs or weaken the gate. (Recommended)
B. Make `typescript-checks` run only when TS files changed and skip missing scripts with a warning.
C. Replace `test:coverage` with `npm test` and remove format/lint from CI until later.
D. Add dummy Prettier/ESLint configs and scripts that always pass.

[Answer]: A. Keep three always-run jobs with no path filters; fail closed when a changed TS package lacks typecheck/test:coverage/format:check/lint; no changed TS package reports success with a note; missing tooling is documented honestly as an owning-Unit prerequisite and gates are not faked or weakened. [2026-12-17T23:59:00Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
