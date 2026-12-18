# Infrastructure Design Questions - u7-security-qualification

## Context and Scope

- **Unit:** `u7-security-qualification` (U7, kind packaging; shared packaging/qualification across U1-U6; depends on all feature Units; owns no product features or infrastructure resources).
- **Inputs:** U7 `nfr-design/` (`performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`), `functional-spec.md`, `inception/contract-design/contract-summary.md` (C-22 and consumed contracts), U7 `nfr-requirements/tech-stack-decisions.md`, and U1/U2 infrastructure baselines.
- **Purpose:** pin CI workflow, ephemeral PostgreSQL, environment/secret handling, monitoring, deployment/rollback, and packaging boundaries for U7. Already settled and not re-asked: no paid infrastructure/AWS dependency; single Python 3.12+ FastAPI/LangGraph runtime + PostgreSQL; no new queue/cache/object store; no new frontend; deterministic keyless/network-free tests; existing live workflows unchanged; quality thresholds not weakened; U6 UI/U5 live Vercel PDF endpoint remain owned by their Units.

## Q1. [architect] Which infrastructure, CI, monitoring, and environment-hygiene pattern should U7 implement?

Context: U7 implements the approved `.github/workflows/ci.yml` that was deferred from U1/U2 code generation, plus deterministic qualification tests, packaging notes, and non-secret env/ignore checks. It must not provision cloud resources, modify Vercel/live workflows, or add runtime source/env vars/secrets.

A. Use free GitHub-hosted `ubuntu-latest` runners with three always-run jobs and no path filters: `python-runtime` on Python 3.12 with an ephemeral `postgres:17-alpine` service container, forward-only migrations before tests, env ignore/untracked check, Ruff/Black/strict mypy, and full pytest incl. qualification with >=80% coverage using only ephemeral test PostgreSQL credentials and a generated in-process test-only cursor secret; `typescript-checks` computing changed TS packages and failing closed if a changed package lacks typecheck/test:coverage/format:check/lint (success note when none changed); `shell-bundle-budget` running `u1-shell` build and independent 150 KB gzip script. No provider/application secrets or GitHub secrets expressions; `.env.example` names/placeholders only; `.gitignore` env rules verified; no new env vars/resources/telemetry; monitoring is the existing allowlisted logs/safe errors verified by tests plus CI check statuses; manual staging-then-production/rollback inherited unchanged from U1/U2; existing `live-smoke.yml`/`live-proof.yml` untouched; document U6 UI, U5 live Vercel PDF endpoint, TS tooling prerequisite, Python 3.11 host vs 3.12 CI, and excluded live checks as honest caveats. (Recommended)
B. Provision paid CI runners/cloud PostgreSQL/monitoring SaaS and add new U7-only secrets.
C. Make CI jobs path-filtered, skip missing TS scripts, lower coverage/bundle thresholds, and add live provider/Vercel steps to CI.
D. Modify existing live workflows or deploy automatically to production on push.

[Answer]: A. Three always-run no-filter GitHub Actions jobs on free ubuntu-latest: `python-runtime` (Python 3.12, ephemeral postgres:17-alpine, migrations, env ignore check, Ruff/Black/strict mypy, full pytest incl. qualification coverage >=80%, ephemeral test DB credential + generated test-only cursor secret, no provider/app secrets); `typescript-checks` (changed package detection, fail-closed required scripts, exact typecheck/test:coverage/format:check/lint commands, success note when none changed); `shell-bundle-budget` (u1-shell npm ci/build + independent 150 KB gzip script). Env templates names only, `.env` ignored/untracked; no new runtime env/resources/telemetry; monitoring via existing allowlisted logs/safe errors + CI results; manual staging-then-production/rollback inherited unchanged; existing live workflows untouched/optional; U6 UI/U5 live Vercel/TS tooling/host-Python/live-check caveats documented honestly. [2026-12-17T23:57:00Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
