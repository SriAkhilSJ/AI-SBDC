# Infrastructure Design Questions — u2-director-approval

## Context and Scope

- **Unit:** `u2-director-approval` (U2, embedded module in the U1-owned Python runtime service; depends on U1; owns only `ResearchPlan`/`PlanTask` in the shared PostgreSQL database).
- **Inputs:** U2 `nfr-design/` (`performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`), `functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md` (C-02/C-03/C-13/C-14/C-18, DB/CI/runtime constraints), `inception/domain-design/components.md`, U2 `nfr-requirements/tech-stack-decisions.md`, and the U1 infrastructure baseline (`construction/u1-research-skeleton/infrastructure-design/`).
- **Purpose:** pin deployment, infrastructure services, monitoring, CI/CD, secrets, rollback, and environment promotion for U2. Already settled and not re-asked: no paid infrastructure budget, no AWS dependency, single Python 3.12+ FastAPI/LangGraph runtime process plus PostgreSQL, no new queue/cache/object store, no new frontend, NFR6 owned U6, ≥80% coverage/BDD/Ruff/Black/mypy strict, `u1-shell` 150 KB budget retained, Build and Test independently verifies Python 3.12+, migrations, restart recovery, coverage.

## Q1. [architect] Which infrastructure, deployment, monitoring, and CI/CD pattern should U2 use?

Context: U2 is an embedded module in the U1 Python runtime and owns only the existing `research_plan`/`plan_task` tables. U2 adds no independent service, process, network listener, or cloud resource; its infrastructure footprint must stay within the U1 single-host/free-tier baseline and CI pipeline.

A. Inherit the U1 single-host deployment unchanged: one Python 3.12+ virtualenv/Uvicorn process with one worker on the project machine or a single local/free-tier host; PostgreSQL 16+ database `sbdc_v2` on the same local/private host; loopback/HTTPS reverse-proxy pattern; no new containers/CDN/DNS/load balancer/cache/queue/search service. Use existing tables `research_plan`/`plan_task` with additive forward-only SQL indexes/constraints only (unique `research_plan.run_id`, unique `plan_task(plan_id, sequence)`, `run_id` lookups where useful; no destructive DDL/ownership change). No new environment variables/secrets: reuse U1 `SBDC_DATABASE_URL`, `SBDC_CURSOR_SECRET`, and ProviderGateway provider config; `.env` remains ignored and test jobs use ephemeral PostgreSQL + generated test-only secret. Monitoring reuses U1 in-process allowlisted logs/metrics (U2 counters/durations, no external telemetry/dashboards/alerts/SLI/SLO claims). CI reuses `.github/workflows/ci.yml` (`python-runtime` job runs U2 tests/coverage ≥80%/lint/format/mypy strict + SQL migrations + restart recovery; existing TypeScript/bundle-budget jobs stay unchanged; no live keys/network). Environments/promotion/rollback follow the U1 manual single-host procedure: local/dev-demo + ephemeral CI; no auto-deploy; stage green commit/venv, migrations, startup readiness/E2E health check, then production only after manual approval + healthy staging; rollback via previous green commit/venv restoration and optional manual `pg_dump`/additive forward migration, with no zero-downtime or paid HA claim. (Recommended)
B. Provision a separate Python container/service, managed Redis/Celery queue, and CDN for U2 planning/approval.
C. Add a paid observability SaaS, dedicated monitoring cluster, and new U2-only secrets/webhooks.
D. Skip U2 migrations/CI coverage gates and deploy directly to production on push.

[Answer]: A. Inherit U1 single-host deployment and PostgreSQL `sbdc_v2` unchanged with additive forward-only SQL indexes/constraints on existing `research_plan`/`plan_task` tables; no new containers/CDN/DNS/LB/cache/queue/search or env vars/secrets; reuse U1 in-process allowlisted logs/metrics (no external telemetry/dashboards/alerts/SLI/SLO claims); reuse `.github/workflows/ci.yml` `python-runtime` job with deterministic keyless/network-free U2 tests, coverage ≥80%, Ruff/Black, mypy strict, migrations and restart recovery; existing TypeScript/bundle-budget jobs unchanged; manual single-host staging-then-production approval and rollback; no auto-deploy, zero-downtime, HA, or SLO claims. [2026-12-17T23:32:10Z, **Mode:** chat, confirmed via ChatGPT architecture session]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
