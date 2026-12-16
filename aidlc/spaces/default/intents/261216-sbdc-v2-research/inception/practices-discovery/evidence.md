# Practices Discovery — Evidence

Stage: `practices-discovery` (Step 2 Lead Draft; collaborators off — no support-agent contributions were produced).
Draft date: 2026-12-16 (UTC). This is a read-only evidence draft; no builds, tests, installs, or application edits were run.

## Sources inspected

- Repository state and git history: `git rev-parse HEAD`, `git branch -a`, `git log --merges`, `git log main..v2-architecture-baseline`, `git merge-base`, `git status --short`
  - HEAD: `a8cd167b7b0b4b09b4effbf679b710f7c3f589e1` on `v2-architecture-baseline`
  - Branches: `main`, `v2-architecture-baseline`, `feat/professional-report-upgrade`, `arena/d2f0aa35-ai-sbdc`, `arena/021bc91b-ai-sbdc`; default remote `origin/main`
- CI / deployment configuration: `.github/workflows/live-smoke.yml`, `.github/workflows/live-proof.yml`, `u2-research-api/vercel.json`, `u2-research-api/next.config.mjs`
- Package/build/test configuration and scripts: `u1-shell/package.json`, `u2-research-api/package.json`, `u3-contracts/package.json`, `u1-shell/vite.config.ts`, `u2-research-api/vitest.config.ts`, `u3-contracts/vitest.config.ts`, `u1-shell/scripts/assert-bundle-budget.mjs`, `README.md`
- Reverse-engineering CodeKB: `aidlc/spaces/default/codekb/AI-SBDC/business-overview.md`, `architecture.md`, `code-structure.md`, `technology-stack.md`, `dependencies.md`, `code-quality-assessment.md`, `reverse-engineering-timestamp.md`
- Reverse-engineering handoff: `aidlc/spaces/default/intents/261216-sbdc-v2-research/inception/reverse-engineering/developer-scan.md`
- Current rules: `aidlc/spaces/default/memory/org.md`, `team.md`, `project.md`
- Project documents: `docs/nfr-budget-report.md`, `V2-ARCHITECTURE.md` (§14, §17), `V2-ACCEPTANCE-TESTS.md` (§6)
- Current intent artifacts: `ideation/intent-capture/intent-statement.md`, `ideation/feasibility/feasibility-questions.md`, `ideation/feasibility/constraint-register.md`, `ideation/scope-definition/scope-document.md`, `ideation/scope-definition/intent-backlog.md`, `ideation/rough-mockups/rough-mockups-questions.md`
- Workspace state: `aidlc/spaces/default/intents/261216-sbdc-v2-research/aidlc-state.md` (Brownfield; scope `mvp`; depth Standard; test strategy Standard; collaborators off)

## Established evidence

### Way of Working

- `team.md` already affirms `main` as the integration branch, changes reaching `main` by pull request, and trunk-based short-lived work; it states squash-merges into `main`.
- Git history shows V1 work merged into `main` through pull requests #1–#3: `5326ecc` (PR #3 `feat/professional-report-upgrade`), `68c3bfb` (PR #2 `arena/021bc91b-ai-sbdc`), `2d62fae` (PR #1 `arena/d2f0aa35-ai-sbdc`).
- Current branch `v2-architecture-baseline` is 28 commits ahead of `main` (merge-base `623739a`) and holds V2 baseline docs and AI-DLC workflow commits directly; not yet merged to `main`.
- Commit messages follow conventional prefixes observed in history: `feat:`, `fix:`, `docs:`, `chore:`, `style:` with optional scopes (`fix(u2):`, `fix(aidlc):`, `docs(v2):`, `docs(aidlc):`).
- `project.md` Corrections (2026-12-16): use the ChatGPT architecture session as mentor/validator for V2 work and push branches/commits to GitHub.
- `constraint-register.md` C-10/C-12/C-13: single project owner working with AI coding agents; project owner reviews each approval gate and each pushed branch/commit; ChatGPT architecture session is a standing mentor/validator.

### Walking Skeleton

- `team.md` already affirms building a thin end-to-end slice first (confirmed by the person, Q2 = A).
- `V2-ARCHITECTURE.md` §17 sets the first milestone as an "agentic skeleton" (Research Director + Market Intelligence + Competitor Intelligence + Evidence Auditor + one approval interrupt) proved on one idea before adding other specialists.
- `scope-document.md` (Q4): risk-first foundation, then one complete value-first vertical slice. `intent-backlog.md`: U1 Runtime Foundation → U2 Director → U3 Approval → U4 Research Workers → U5 Evidence & Auditor → U6 Reporting & Integration, with U7 Security across U1–U6.

### Testing Posture

- `team.md` already affirms BDD (Methodology `bdd`, chosen by the person Q3 = C), ordering behavior scenarios before implementation, and an 80% line-coverage scope floor for MVP run before merge.
- All three V1 packages configure Vitest with `lines: 80` coverage thresholds over `src/**` (`u1-shell/vite.config.ts`, `u2-research-api/vitest.config.ts`, `u3-contracts/vitest.config.ts`).
- `u2-research-api/tests/` includes BDD-style scenario suites (`run-start`, `streaming`, `errors`, `pdf`, `shell-host`) and two integration specs; `u1-shell/tests/` has 12 suites with Testing Library/jsdom; `u3-contracts/tests/` has 7 suites.
- Tests are network-free: `u2-research-api/tests/setup.ts` sets a fake `VELONA_API_KEY`/`MODEL_BASE_URL`/`MODEL_NAME`, and `vitest.config.ts` notes fetch is stubbed per suite. This aligns with scope requirement "deterministic test doubles so the workflow can be tested without external API keys" and AT-09.
- `docs/nfr-budget-report.md` records a historical local run of 193/193 (u1 70/70 at 83.04% coverage, u2 79/79, u3 44/44 at 100%) and 16/16 live smoke checks. These were not re-run in this read-only draft.
- Gaps: no CI workflow installs, builds, typechecks, lints, or runs unit tests/coverage; `.github/workflows/live-smoke.yml` and `live-proof.yml` are manual (`workflow_dispatch`) or push-to-the-workflow-file live checks only. `docs/nfr-budget-report.md` is a historical snapshot and has some drift (recorded in `code-quality-assessment.md`).
- Python/LangGraph runtime test tooling does not exist yet; `V2-ACCEPTANCE-TESTS.md` requires acceptance scenarios (AT-01..AT-10 style) and a test-first milestone, but no test framework choice for Python is recorded.

### Deployment

- `team.md` records Deployment as "Not yet defined by the person (Q4 = D)" with the framework default standing (test version first, production only after manual approval; revisit when the free-hosting choice is made).
- V1 deployed stack: Vercel + Next.js (`u2-research-api/vercel.json` `framework: nextjs`, `u2-research-api/next.config.mjs` with shell tracing and externalized `@react-pdf/renderer`/`pdfkit`), serving the React shell and API from one origin.
- `vercel.json` sets security headers and (partially stale) function `maxDuration` entries for route files that no longer exist; the live route is the catch-all `app/api/[[...path]]/route.ts`.
- Live post-deploy verification lives only in `.github/workflows/live-smoke.yml` and `.github/workflows/live-proof.yml`, both manual or triggered by a push touching the workflow file, targeting a hardcoded Vercel preview alias; no deploy workflow exists in the repo.
- Feasibility constraints (`constraint-register.md`, `feasibility-questions.md`): preserve existing Vercel deployment for the Next.js frontend/API and PDF renderer (C-04); deploy the new Python runtime separately over HTTP APIs (C-04, C-05); no paid infrastructure budget, prefer free/local/existing hosting (C-02); Python runtime and PostgreSQL hosting not yet validated (C-06, Open Items in `scope-document.md`); LLM credentials via environment variables, no silent fallback to an unapproved provider, handle blocked/rate-limited sources explicitly (C-07); minimum security controls mandatory (C-08).
- `V2-ARCHITECTURE.md` §14: retain Next.js interface and PDF renderer; replace in-memory run store, self-describing run IDs, silent keyless fallback, fixed sector catalogue, curated templates.

### Code Style

- `team.md` already affirms language-standard tools with no custom style rules (Q5 = A), checked before merge; org defaults name Prettier/Black/gofmt formatter, ESLint/Ruff/golangci-lint linter, and language-idiomatic naming.
- No ESLint/Prettier config or lint script exists in the repo; only an orphaned `// eslint-disable-next-line no-control-regex` comment in `u2-research-api/src/pipeline/planner.ts:31` (`code-quality-assessment.md`).
- Strict TypeScript compiler options in all three packages; `typecheck` (`tsc --noEmit`) script exists in all three `package.json` files.
- `u1-shell` build asserts a 150 KB gzip bundle budget via `scripts/assert-bundle-budget.mjs`.
- Layered module structure and schema-first shared contract package (`u3-contracts`), defensive boundary validation with Zod, file-header design rationale comments (see `code-structure.md`, `architecture.md`).
- Toolchain split noted: `u1-shell` TypeScript 7.0.2 / Vite 8 / Vitest 5 vs `u2`/`u3` TypeScript 5.9.3 / Vitest 3.2.7 (`dependencies.md`).

### Existing human-stated hard constraints carried into `discovered-rules.md`

- `project.md` `## Mandated`:
  - `ALWAYS show the report history in a left sidebar, like ChatGPT.` (affirmed 2026-12-03)
  - `ALWAYS stream the research response back like an AI chat.` (affirmed 2026-12-03)
- `project.md` `## Corrections`:
  - `ALWAYS use the ChatGPT architecture session as a mentor and validator for V2 work, and push branches/commits to GitHub so ChatGPT can read the repository.` (learned 2026-12-16)
  - `Read the target place from the user's input text: if they specify a place, use it, and do not assume a default market for them` (learned 2026-12-02; written in `ALWAYS` form in the draft)
- No `## Forbidden` rules exist in `project.md` or `team.md`, and no new hard constraints were inferred from code evidence. The ideation constraint register (`constraint-register.md`) and scope boundaries remain recorded in the ideation artifacts; if the person wants any of them promoted as stamped project rules, the interview can add them.

## Team-intent assumptions the interview must resolve

1. **Integration branch and merge shape for V2** — baseline says `main` + PR + squash; current `v2-architecture-baseline` branch holds direct commits and PR #1–#3 used merge commits. Confirm whether V2 work merges to `main` by PR (and whether merge commits or squash merges are preferred), and what happens to `v2-architecture-baseline`.
2. **Walking skeleton verification** — confirm the first V2 end-to-end slice should be verified with the recorded Construction Verification Command before later Units proceed.
3. **Testing tooling and CI enforcement** — confirm Python test framework/tooling (pytest assumed) and whether CI should enforce typecheck, lint, unit tests, the 80% line coverage floor, and/or live smoke before merge. The BDD methodology and 80% coverage floor from the baseline are preserved, not weakened.
4. **Deployment topology/cadence** — Deployment is still "not yet defined": confirm hosting for the Python runtime and PostgreSQL (free/local/existing), whether staging/preview precedes production, what gates production (manual approval assumed), and whether live smoke/proof checks are expected after deploy.
5. **Lint/format addition** — confirm whether to introduce ESLint/Prettier (TypeScript) and Ruff/Black (Python) with default rules and whether it blocks merge; baseline is "standard tools, no custom rules".

## Unresolved uncertainty and gaps

- No CI exists for unit tests, typecheck, lint, coverage, or build; historical test/coverage numbers from `docs/nfr-budget-report.md` are not re-verified here.
- Lint/formatter configuration is absent; "checked before merge" is not currently automated.
- `vercel.json` function entries are stale relative to the catch-all API route; deployment trigger mechanism is inferred from Vercel Git integration, not from an in-repo workflow.
- V2 runtime stack (Python/LangGraph/FastAPI/PostgreSQL/Redis/object storage) is documentation-only; no Python test tooling, lint config, or deployment configuration exists yet.
- Python runtime and PostgreSQL hosting remain unvalidated per scope Open Items (`scope-document.md`).
- Branch `v2-architecture-baseline` is not merged to `main`; its status as the V2 working branch vs. a short-lived feature branch is unconfirmed.
- The interview has not yet run (Step 4); this evidence file records only pre-interview findings.
