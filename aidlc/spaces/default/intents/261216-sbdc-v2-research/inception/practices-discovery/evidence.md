# Practices Discovery — Evidence

Stage: `practices-discovery` (Step 5 Lead Integration; collaborators off — no support-agent contributions were produced).

Date: 2026-12-16 (UTC). This is a read-only evidence artifact; no builds, tests, installs, or application edits were run.

## Evidence snapshot

- Repository evidence was inspected at commit `a8cd167b7b0b4b09b4effbf679b710f7c3f589e1` on branch `v2-architecture-baseline`.
- Commit `806404dfd98c62e55393cb7ed452ccc2b585a8e4` (current HEAD at integration) only adds discovery artifacts for this stage; no application code changed between the evidence snapshot and this integration.
- No builds, tests, or installs were run while preparing this artifact.

## Sources inspected

- Repository state and git history: `git rev-parse HEAD`, `git branch -a`, `git log --merges`, `git log main..v2-architecture-baseline`, `git merge-base`, `git status --short`
  - Snapshot HEAD: `a8cd167b7b0b4b09b4effbf679b710f7c3f589e1` on `v2-architecture-baseline`
  - Branches: `main`, `v2-architecture-baseline`, `feat/professional-report-upgrade`, `arena/d2f0aa35-ai-sbdc`, `arena/021bc91b-ai-sbdc`; default remote `origin/main`
- CI / deployment configuration: `.github/workflows/live-smoke.yml`, `.github/workflows/live-proof.yml`, `u2-research-api/vercel.json`, `u2-research-api/next.config.mjs`
- Package/build/test configuration and scripts: `u1-shell/package.json`, `u2-research-api/package.json`, `u3-contracts/package.json`, `u1-shell/vite.config.ts`, `u2-research-api/vitest.config.ts`, `u3-contracts/vitest.config.ts`, `u1-shell/scripts/assert-bundle-budget.mjs`, `README.md`
- Reverse-engineering CodeKB: `aidlc/spaces/default/codekb/AI-SBDC/business-overview.md`, `architecture.md`, `code-structure.md`, `technology-stack.md`, `dependencies.md`, `code-quality-assessment.md`, `reverse-engineering-timestamp.md`
- Reverse-engineering handoff: `aidlc/spaces/default/intents/261216-sbdc-v2-research/inception/reverse-engineering/developer-scan.md`
- Current rules: `aidlc/spaces/default/memory/org.md`, `team.md`, `project.md`
- Project documents: `docs/nfr-budget-report.md`, `V2-ARCHITECTURE.md` (§14, §17), `V2-ACCEPTANCE-TESTS.md` (§6)
- Current intent artifacts: `ideation/intent-capture/intent-statement.md`, `ideation/feasibility/feasibility-questions.md`, `ideation/feasibility/constraint-register.md`, `ideation/scope-definition/scope-document.md`, `ideation/scope-definition/intent-backlog.md`, `ideation/rough-mockups/rough-mockups-questions.md`
- Workspace state: `aidlc/spaces/default/intents/261216-sbdc-v2-research/aidlc-state.md` (Brownfield; scope `mvp`; depth Standard; test strategy Standard; collaborators off)

## What the lead inspected or inferred

### Way of Working

- `team.md` already affirms `main` as the integration branch, changes reaching `main` by pull request, and trunk-based short-lived work; it states squash-merges into `main`.
- Git history shows V1 work merged into `main` through pull requests #1–#3: `5326ecc` (PR #3 `feat/professional-report-upgrade`), `68c3bfb` (PR #2 `arena/021bc91b-ai-sbdc`), `2d62fae` (PR #1 `arena/d2f0aa35-ai-sbdc`).
- Branch `v2-architecture-baseline` is 28 commits ahead of `main` (merge-base `623739a`) at the snapshot and holds V2 baseline docs and AI-DLC workflow commits directly; not yet merged to `main`.
- Commit messages follow conventional prefixes observed in history: `feat:`, `fix:`, `docs:`, `chore:`, `style:` with optional scopes (`fix(u2):`, `fix(aidlc):`, `docs(v2):`, `docs(aidlc):`).
- `project.md` Corrections (2026-12-16): use the ChatGPT architecture session as mentor/validator for V2 work and push branches/commits to GitHub.
- `constraint-register.md` C-10/C-12/C-13: single project owner working with AI coding agents; project owner reviews each approval gate and each pushed branch/commit; ChatGPT architecture session is a standing mentor/validator.

### Walking Skeleton

- `team.md` already affirms building a thin end-to-end slice first (confirmed by the person, earlier interview Q2 = A).
- `V2-ARCHITECTURE.md` §17 sets the first milestone as an "agentic skeleton" (Research Director + Market Intelligence + Competitor Intelligence + Evidence Auditor + one approval interrupt) proved on one idea before adding other specialists.
- `scope-document.md` (Q4): risk-first foundation, then one complete value-first vertical slice. `intent-backlog.md`: U1 Runtime Foundation → U2 Director → U3 Approval → U4 Research Workers → U5 Evidence & Auditor → U6 Reporting & Integration, with U7 Security across U1–U6.

### Testing Posture

- `team.md` already affirms BDD (Methodology `bdd`, chosen by the person in the earlier interview), ordering behavior scenarios before implementation, and an 80% line-coverage scope floor for MVP run before merge.
- The 80 percent MVP floor is the team practice; per-package enforcement is the chosen implementation approach for V2.
- All three V1 packages configure Vitest with `lines: 80` coverage thresholds over `src/**` (`u1-shell/vite.config.ts`, `u2-research-api/vitest.config.ts`, `u3-contracts/vitest.config.ts`).
- `u2-research-api/tests/` includes BDD-style scenario suites (`run-start`, `streaming`, `errors`, `pdf`, `shell-host`) and two integration specs; `u1-shell/tests/` has 12 suites with Testing Library/jsdom; `u3-contracts/tests/` has 7 suites.
- Tests are network-free: `u2-research-api/tests/setup.ts` sets a fake `VELONA_API_KEY`/`MODEL_BASE_URL`/`MODEL_NAME`, and `vitest.config.ts` notes fetch is stubbed per suite. This aligns with scope requirement "deterministic test doubles so the workflow can be tested without external API keys" and AT-09.
- `docs/nfr-budget-report.md` records a historical local run of 193/193 (u1 70/70 at 83.04% coverage, u2 79/79, u3 44/44 at 100%) and 16/16 live smoke checks. These figures are recorded from that document and were not newly verified by this stage.
- Gaps: no CI workflow installs, builds, typechecks, lints, or runs unit tests/coverage; `.github/workflows/live-smoke.yml` and `live-proof.yml` are manual (`workflow_dispatch`) or push-to-the-workflow-file live checks only. `docs/nfr-budget-report.md` is a historical snapshot and has some drift (recorded in `code-quality-assessment.md`).
- Python/LangGraph runtime test tooling does not exist yet; `V2-ACCEPTANCE-TESTS.md` requires acceptance scenarios (AT-01..AT-10 style) and a test-first milestone, and no Python test framework was recorded before the interview.

### Deployment

- Before the interview, `team.md` recorded Deployment as "Not yet defined by the person (Q4 = D)" with the framework default standing (test version first, production only after manual approval; revisit when the free-hosting choice is made). The interview confirmed that existing practice and kept Python/PostgreSQL hosting undecided for Environment Provisioning.
- V1 deployed stack: Vercel + Next.js (`u2-research-api/vercel.json` `framework: nextjs`, `u2-research-api/next.config.mjs` with shell tracing and externalized `@react-pdf/renderer`/`pdfkit`), serving the React shell and API from one origin.
- `vercel.json` sets security headers and (partially stale) function `maxDuration` entries for route files that no longer exist; the live route is the catch-all `app/api/[[...path]]/route.ts`.
- Live post-deploy verification lives only in `.github/workflows/live-smoke.yml` and `.github/workflows/live-proof.yml`, both manual or triggered by a push touching the workflow file, targeting a hardcoded Vercel preview alias; no deploy workflow exists in the repo.
- Feasibility constraints (`constraint-register.md`, `feasibility-questions.md`): preserve existing Vercel deployment for the Next.js frontend/API and PDF renderer (C-04); deploy the new Python runtime separately over HTTP APIs (C-04, C-05); no paid infrastructure budget, prefer free/local/existing hosting (C-02); Python runtime and PostgreSQL hosting not yet validated (C-06, Open Items in `scope-document.md`); LLM credentials via environment variables, no silent fallback to an unapproved provider, handle blocked/rate-limited sources explicitly (C-07); minimum security controls mandatory (C-08).
- `V2-ARCHITECTURE.md` §14: retain Next.js interface and PDF renderer; replace in-memory run store, self-describing run IDs, silent keyless fallback, fixed sector catalogue, curated templates.

### Code Style

- `team.md` already affirms language-standard tools with no custom style rules (earlier interview Q5 = A), checked before merge; org defaults name Prettier/Black/gofmt formatter, ESLint/Ruff/golangci-lint linter, and language-idiomatic naming.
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
- No `## Forbidden` rules exist in `project.md` or `team.md`, and no new hard constraints were inferred from code evidence. Infrastructure, security, provider, scope, and 12-hour constraints recorded in the approved ideation artifacts remain traceable to those artifacts unless the human explicitly promotes them to stamped project rules.

## Interview decisions (completed, Mode: chat)

All seven questions in `practices-discovery-questions.md` were answered on 2026-12-16, and the consolidated summary was confirmed as `Looks correct`.

1. **Q1 — Integration branch and merge style (A):** Keep `main` as the integration branch; squash-merge short-lived V2 branches through pull requests.
2. **Q2 — V2 working branch (A):** Keep using `v2-architecture-baseline` as the V2 working branch and push commits there for ChatGPT review; merge it into `main` by pull request once the V2 architecture and contracts are approved.
3. **Q3 — Walking skeleton (A):** Yes: build the thin end-to-end V2 slice first and verify it with a recorded end-to-end command before later Units start.
4. **Q4 — Testing approach and Python tooling (A):** Keep BDD scenario-first and an 80 percent line-coverage MVP floor per package; use pytest for the Python runtime and keep Vitest for TypeScript.
5. **Q5 — Merge checks and CI enforcement (A):** Add CI that runs typecheck, tests with the 80 percent coverage floor, and lint for changed packages before merge.
6. **Q6 — Deployment approach (A):** Keep the existing Next.js frontend and PDF renderer on Vercel; choose a free-tier or local/available host for the Python runtime and PostgreSQL during environment provisioning (hosting not yet chosen; no paid infra budget; no AWS dependency); stage first and promote to production only after manual approval and a healthy check.
7. **Q7 — Formatting and linting (A):** Add default-config Prettier and ESLint for TypeScript, and Ruff plus Black for Python; run them before merge and in CI where practical.

Draft corrections accepted with the consolidated summary: mark the walking skeleton, BDD, 80 percent coverage, and staging/manual-production gate as existing affirmed practices; present pytest/Vitest and CI/lint checks as V2 implementation choices; note hosting is still undecided; keep infrastructure/security constraints traceable without inventing new permanent ALWAYS or NEVER rules.

## Unresolved uncertainty and future implementation work

- **Hosting choice:** hosting for the V2 Python runtime and PostgreSQL is undecided until Environment Provisioning (free-tier or local/available host; no paid infrastructure budget, no AWS dependency).
- **CI workflow not yet created:** no CI exists for unit tests, typecheck, lint, coverage, or build; the agreed CI enforcement (typecheck, tests with the 80 percent coverage floor per package, and lint for changed packages before merge) still has to be implemented.
- **Lint/format tooling not yet created:** no ESLint, Prettier, Ruff, or Black configuration or scripts exist yet; "checked before merge" is not currently automated.
- **Python runtime tests not yet written:** the Python/LangGraph runtime is documentation-only; no pytest suite exists yet. Acceptance coverage (AT-01..AT-10 style) and the test-first milestone still have to be built under `V2-ACCEPTANCE-TESTS.md`.
- **Historical figures:** the 193/193 test results and coverage percentages in `docs/nfr-budget-report.md` are recorded history, not newly verified by this stage.
- **Deployment configuration drift:** `vercel.json` function entries are stale relative to the catch-all API route; the deployment trigger mechanism is inferred from Vercel Git integration, not from an in-repo workflow.
- **Branch state:** `v2-architecture-baseline` is not merged to `main`; per Q2 it remains the V2 working branch and merges into `main` by pull request once the V2 architecture and contracts are approved.
