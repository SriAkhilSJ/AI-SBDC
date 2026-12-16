# Practices Discovery Questions

## Q1. [engineering] Integration branch and merge style for V2

Your existing rule is that work lands on `main` through pull requests. V1 pull requests used merge commits while the rule text says squash merges, and the current V2 branch is not yet merged. How should V2 pull requests merge into `main`?

A. Keep `main` as the integration branch; squash-merge short-lived V2 branches through pull requests (matches the current rule, one commit per pull request). (Recommended)
B. Keep `main` as the integration branch; merge V2 pull requests with merge commits (matches observed V1 pull requests #1 to #3).
C. Keep `main` as the integration branch; rebase or fast-forward merge for linear history without squash commits.
D. Work directly on `main` without pull requests.
X. Other (please specify)

[Answer]: A. Keep `main` as the integration branch and squash-merge short-lived V2 branches through pull requests. [2026-12-16T21:44:14Z, **Mode:** chat]

## Q2. [engineering] What should happen to the current `v2-architecture-baseline` branch?

The V2 baseline documents, workflow records, and UI blueprint were committed directly on `v2-architecture-baseline`, which is 28 commits ahead of `main` and not yet merged.

A. Keep using `v2-architecture-baseline` as the V2 working branch and push commits there for ChatGPT review; merge it into `main` by pull request once the V2 architecture and contracts are approved. (Recommended)
B. Merge `v2-architecture-baseline` into `main` by pull request now, then use short-lived branches for each later change.
C. Keep committing directly on `v2-architecture-baseline` for the whole V2 build and merge to `main` only at release.
D. Create a fresh short-lived branch now and leave `v2-architecture-baseline` unmerged.
X. Other (please specify)

[Answer]: A. Keep using `v2-architecture-baseline` as the V2 working branch and push commits there for ChatGPT review; merge it into `main` by pull request once the V2 architecture and contracts are approved. [2026-12-16T21:44:14Z, **Mode:** chat]

## Q3. [product] Walking skeleton for V2

Build a thin end-to-end slice first? A walking skeleton is a minimal version that runs the whole way through, built first to prove the pieces connect before the real features go in. Your existing rule says yes, and the V2 scope points to one complete evidence-backed research cycle on a single idea.

A. Yes: build the thin end-to-end V2 slice first and verify it with a recorded end-to-end command before later Units start. (Recommended)
B. Yes, but only design and contract the slice first; verify it end-to-end after later Units.
C. No: build V2 in layers without a walking-skeleton checkpoint.
X. Other (please specify)

[Answer]: A. Yes: build the thin end-to-end V2 slice first and verify it with a recorded end-to-end command before later Units start. [2026-12-16T21:44:14Z, **Mode:** chat]

## Q4. [quality] Testing approach and Python tooling for V2

Your existing rule chooses behavior-driven development (BDD): write behavior scenarios first, then implement the code, with an 80 percent line-coverage floor for the MVP. V1 uses Vitest for TypeScript; the new Python runtime has no tests or test framework yet.

A. Keep BDD scenario-first and an 80 percent line-coverage floor for each package; use pytest for the Python runtime and keep Vitest for TypeScript. (Recommended)
B. Keep BDD and 80 percent coverage; use Python `unittest` instead of pytest.
C. Use test-after (write tests after code) with pytest and 80 percent coverage.
D. Keep BDD and 80 percent coverage; apply one combined coverage floor across the repo rather than per package.
X. Other (please specify)

[Answer]: A. Keep BDD scenario-first and an 80 percent line-coverage floor for each package; use pytest for the Python runtime and keep Vitest for TypeScript. [2026-12-16T21:44:14Z, **Mode:** chat]

## Q5. [quality] Merge checks and CI enforcement

V1 has strict TypeScript and local test and typecheck scripts, but no CI workflow installs packages or runs unit tests, coverage, typecheck, or lint before merge; only live smoke and proof workflows exist.

A. Add CI that runs typecheck, tests with the 80 percent coverage floor, and lint for changed packages before merge. (Recommended)
B. Require typecheck, tests, and coverage in CI; keep lint as a local pre-merge check for now.
C. Keep all checks local for now and document a manual pre-merge checklist.
D. Require only tests in CI for now; run typecheck and lint locally.
X. Other (please specify)

[Answer]: A. Add CI that runs typecheck, tests with the 80 percent coverage floor, and lint for changed packages before merge. [2026-12-16T21:44:14Z, **Mode:** chat]

## Q6. [operations] Deployment approach for the Python runtime and PostgreSQL

The existing Next.js frontend and PDF renderer deploy on Vercel. V2 adds a Python runtime and PostgreSQL; constraints say no paid infrastructure budget, no AWS dependency, stage before production, and production needs manual approval. Hosting for the runtime and database is not yet chosen.

A. Keep the existing Next.js frontend and PDF renderer on Vercel; choose a free-tier or local/available host for the Python runtime and PostgreSQL during environment provisioning; stage first and promote to production only after manual approval and a healthy check. (Recommended)
B. Run the Python runtime and PostgreSQL locally or in a container for the 12-hour demo; keep the existing frontend and PDF renderer hosted on Vercel and defer hosted runtime deployment.
C. Defer deployment choices to the Environment Provisioning stage; keep only the staging-first and manual-production-approval default.
D. Deploy everything directly to production after tests pass; skip the staging tier and manual production gate.
X. Other (please specify)

[Answer]: A. Keep the existing Next.js frontend and PDF renderer on Vercel; choose a free-tier or local/available host for the Python runtime and PostgreSQL during environment provisioning; stage first and promote to production only after manual approval and a healthy check. [2026-12-16T21:44:14Z, **Mode:** chat]

## Q7. [developer] Code formatting and linting tools

Your existing rule is to use language-standard tools with no custom style rules, checked before merge. V1 has strict TypeScript and typecheck scripts but no ESLint or Prettier configuration; Python formatting and lint tools are not created yet.

A. Add default-config Prettier and ESLint for TypeScript, and Ruff plus Black for Python; run them before merge and in CI where practical. (Recommended)
B. Add default-config Prettier for TypeScript and Black for Python only; skip linters.
C. Keep only the existing TypeScript compiler and typecheck checks; add no formatter or linter configuration yet.
D. Keep TypeScript as it is; use Ruff for Python lint and formatting.
X. Other (please specify)

[Answer]: A. Add default-config Prettier and ESLint for TypeScript, and Ruff plus Black for Python; run them before merge and in CI where practical. [2026-12-16T21:44:14Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Q1 Way of working — Keep `main` as the integration branch and squash-merge short-lived V2 branches through pull requests.
- Q2 V2 working branch — Keep using `v2-architecture-baseline` as the V2 working branch and push commits there for ChatGPT review; merge into `main` by pull request once the V2 architecture and contracts are approved.
- Q3 Walking skeleton — Build the thin end-to-end V2 slice first and verify it with a recorded end-to-end command before later Units start.
- Q4 Testing approach — Keep BDD scenario-first and the 80 percent line-coverage MVP floor per package; add pytest for the Python runtime and keep Vitest for TypeScript.
- Q5 Merge checks and CI — Add CI that runs typecheck, tests with the 80 percent coverage floor, and lint for changed packages before merge.
- Q6 Deployment — Keep the existing Next.js frontend and PDF renderer on Vercel; choose a free-tier or local/available host for the Python runtime and PostgreSQL during environment provisioning; stage first and promote to production only after manual approval and a healthy check.
- Q7 Formatting and linting — Add default-config Prettier and ESLint for TypeScript, and Ruff plus Black for Python; run them before merge and in CI where practical.
- Draft corrections — Mark the walking skeleton, BDD, 80 percent coverage, and staging/manual-production gate as existing affirmed practices; present pytest/Vitest and CI/lint checks as V2 implementation choices; note hosting is still undecided; keep infrastructure/security constraints traceable without inventing new permanent ALWAYS or NEVER rules.

- Looks correct
- Request changes

[Answer]: Looks correct
