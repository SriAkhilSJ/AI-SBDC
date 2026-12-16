# Team Practices — Initial Draft

> Initial draft for the `practices-discovery` stage (brownfield evidence + existing affirmed rules). This draft is not yet affirmed.
> Bullets tagged **[Evidence]** are inferred from repository history/configuration, the reverse-engineering CodeKB, or already-affirmed `memory/team.md` / `memory/project.md`.
> Bullets tagged **[Interview confirmation needed]** are team-intent assumptions that the human interview must confirm or change.

## Way of Working

- **Integration branch**: main
- **Changes reach main**: by pull request
- Work lands through pull requests so every change is reviewed before it merges. The person's caution: merging straight to main with no review means there is nothing left to change at the end — the pull-request step is the checkpoint. Trunk-based otherwise: short-lived work, squash-merged into `main`.
- **[Evidence]** The existing affirmed baseline (above) is supported by repository history: `origin/main` is the default branch and V1 work landed through pull requests #1–#3 (`2d62fae`, `68c3bfb`, `5326ecc`), each merged into `main`.
- **[Evidence]** The current V2 work sits on branch `v2-architecture-baseline` (28 commits ahead of `main`, merge-base `623739a`), with the V2 baseline docs and AI-DLC workflow commits made directly on that branch; it has not been merged to `main` yet.
- **[Evidence]** Project correction of 2026-12-16: use the ChatGPT architecture session as mentor/validator for V2 work and push branches/commits to GitHub so ChatGPT can read the repository.
- **[Interview confirmation needed]** Whether V2 work keeps `main` as the integration branch with short-lived branches merged by pull request (the affirmed baseline), or continues on `v2-architecture-baseline` until the V2 baseline is merged. Also whether pull requests should be merged with merge commits (as PRs #1–#3 did) or squash-merged (as the baseline text says).

## Walking Skeleton

- Build a thin end-to-end slice first: a minimal version that runs the whole way through, built to prove the pieces connect before the real features go in. Confirmed by the person (Q2 = A).
- **[Evidence]** V2 planning artifacts agree: `V2-ARCHITECTURE.md` §17 names the first milestone as an agentic skeleton (Research Director + Market Intelligence + Competitor Intelligence + Evidence Auditor + one approval interrupt) proved on one idea; `scope-document.md` sequences a risk-first foundation then one complete value-first vertical slice; `intent-backlog.md` orders U1 Runtime Foundation through U6 Reporting & Integration.
- **[Interview confirmation needed]** Whether the first V2 end-to-end slice must be verified against the intent's recorded Construction Verification Command (before later Units begin), as the walking-skeleton baseline implies.

## Testing Posture

- **Methodology**: bdd
- **Methodology evidence**: The person chose BDD in the interview (Q3 = C): behavior scenarios first, then the code they describe.
- **Ordering**: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.
- Scope floor: MVP targets 80% line coverage, run before merge.
- **[Evidence]** All three V1 packages configure Vitest with an 80% line-coverage threshold on `src/**` (`u1-shell/vite.config.ts`, `u2-research-api/vitest.config.ts`, `u3-contracts/vitest.config.ts`), and `u2-research-api/tests/` contains BDD-style scenario suites (`run-start`, `streaming`, `errors`, `pdf`, `shell-host`) plus integration specs.
- **[Evidence]** `docs/nfr-budget-report.md` records the last local run as 193/193 tests passing (u1 70/70 at 83.04% coverage, u2 79/79, u3 44/44 at 100%). Tests were not re-run during this read-only draft.
- **[Evidence]** Tests are deterministic and network-free: `u2-research-api/tests/setup.ts` sets a fake `VELONA_API_KEY`/`MODEL_BASE_URL` and suites stub `fetch`. This matches the MVP requirement for deterministic test doubles so the workflow can be tested without external API keys (AT-09).
- **[Evidence / gap]** No CI workflow installs dependencies, builds, typechecks, or runs unit tests and coverage; `.github/workflows/live-smoke.yml` and `live-proof.yml` are manual/path-triggered live checks against a deployed Vercel URL only. The "run before merge" coverage floor is currently enforced locally, not by CI.
- **[Interview confirmation needed]** The test tooling and layers for the new Python/LangGraph runtime (pytest assumed for Python; unit, integration, acceptance AT-01..AT-10, and live smoke coverage), and whether CI will enforce tests, typecheck, and the coverage floor before merge. The BDD methodology and 80% line-coverage floor are preserved unchanged.

## Deployment

- Not yet defined by the person (Q4 = D). The framework default stands for now: merges go to a test version first, and production goes live only after manual approval. Revisit when the free-hosting choice (Vercel, Render, Supabase style) is made.
- **[Evidence]** Current V1 hosting: Vercel + Next.js one-project deployment serving the API lambda and the static shell from one origin (`u2-research-api/vercel.json`, `u2-research-api/next.config.mjs`). Post-deploy verification lives in two GitHub Actions workflows — `live-smoke.yml` (live check battery) and `live-proof.yml` (nonce-stamped live research run) — both manual (`workflow_dispatch`) or push-to-workflow-file triggered against a hardcoded Vercel preview URL. No deployment workflow exists in the repo.
- **[Evidence]** Confirmed feasibility constraints (`constraint-register.md` C-02, C-04, C-05, C-06, C-07; feasibility Q1/Q4/Q6/Q7): keep the existing Vercel deployment for the Next.js frontend/API; deploy the new Python LangGraph runtime separately over HTTP APIs; no paid infrastructure budget (use free, local, or already-available hosting); hosting for the Python runtime and PostgreSQL is not yet validated; no AWS dependency; LLM credentials come from environment variables and there must be no silent fallback to an unapproved provider.
- **[Interview confirmation needed]** V2 environment topology and deployment cadence: where the Python runtime and PostgreSQL are hosted, whether a staging/preview tier precedes production, what gates production promotion (manual approval assumed), and whether live smoke checks run after each deploy.

## Code Style

- Standard tools for the language — no custom style rules (Q5 = A): formatter and linter defaults for whatever language the project uses, checked before merge.
- **[Evidence]** TypeScript compiler settings are strict across the three packages (`strict: true`; plus `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noUnusedLocals`/`noUnusedParameters`, `noImplicitOverride`, `noFallthroughCasesInSwitch` where applicable), and every package has a `typecheck` script (`tsc --noEmit`).
- **[Evidence / gap]** No ESLint or Prettier configuration or lint script exists in the repo; the only lint directive (`// eslint-disable-next-line no-control-regex` in `u2-research-api/src/pipeline/planner.ts:31`) is orphaned. The `u1-shell` build enforces a 150 KB gzip bundle budget (`u1-shell/scripts/assert-bundle-budget.mjs`).
- **[Evidence]** Code is organized by package and layer (`src/http`, `src/pipeline`, `src/feeds`, `src/model`, `src/report`, `src/lib`, `src/ratelimit`, `src/log`, with one shared Zod contract package in `u3-contracts`), and files carry design-rationale header comments. Commit messages follow conventional prefixes (`feat:`, `fix:`, `docs:`, `chore:`, `style:`) with optional scopes such as `(u1)`, `(u2)`, `(v2)`, `(aidlc)`.
- **[Interview confirmation needed]** Whether to add a linter/formatter check for V2 (for example ESLint/Prettier for TypeScript and Ruff/Black for Python, per the org-level default) and whether it blocks merge in CI; the baseline affirms language-standard tools with no custom style rules.
