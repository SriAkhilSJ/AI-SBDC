# Infrastructure Design Questions — u4-evidence-auditor

## Context and Scope

- **Unit:** `u4-evidence-auditor` (U4, embedded module in the U1-owned Python runtime service; depends on U3; owns only `AuditFinding`/`ReworkCycle` in the shared PostgreSQL database).
- **Inputs:** U4 `nfr-design/` (`performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`), `functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md` (C-05/C-07/C-08/C-16/C-20), `inception/domain-design/components.md`, U4 `nfr-requirements/tech-stack-decisions.md`, and the U1 infrastructure baseline.
- **Purpose:** pin deployment, infrastructure services, monitoring, CI/CD, secrets, rollback, and environment promotion for U4. Already settled and not re-asked: no paid infrastructure budget, no AWS dependency, single Python 3.12+ FastAPI/LangGraph runtime process plus PostgreSQL, no new queue/cache/object store, no new frontend, NFR6 owned U6, ≥80% coverage/BDD/Ruff/Black/mypy strict, `u1-shell` 150 KB budget retained, Build and Test independently verifies Python 3.12+, migrations, restart recovery, coverage.

## Q1. [architect] Which infrastructure, deployment, monitoring, and CI/CD pattern should U4 use?

Context: U4 is an embedded module in the U1 Python runtime and owns only the existing `audit_finding`/`rework_cycle` tables (already constrained by CHECK/FKs). U4 adds no independent service, process, network listener, or cloud resource; its infrastructure footprint must stay within the U1 single-host/free-tier baseline and CI pipeline.

A. Inherit U1 single-host deployment unchanged: one Python 3.12+ virtualenv/Uvicorn process with one worker on the project machine or a single local/free-tier host; PostgreSQL 16+ database `sbdc_v2` on the same local/private host; loopback/HTTPS reverse-proxy pattern; no new containers/CDN/DNS/load balancer/cache/queue/search service. Use existing tables `audit_finding`/`rework_cycle` and constraints (cycle CHECK 0..2, cycle_number CHECK 1..2, unique `(run_id, cycle_number)`, FKs) with no new migration/DDL; U4 SQL stays in `AuditRepository`. No new environment variables/secrets: reuse U1 `SBDC_DATABASE_URL`, `SBDC_CURSOR_SECRET`, and ProviderGateway provider config via U3; `.env` remains ignored and test jobs use ephemeral PostgreSQL + generated test-only secret. Monitoring reuses U1 in-process allowlisted logs/metrics and canonical auditor events via EventSink (no external telemetry/dashboards/alerts/SLI/SLO claims). CI reuses `.github/workflows/ci.yml` (`python-runtime` job runs U4 tests + affected regressions/coverage ≥80%/lint/format/mypy strict + SQL migrations + restart recovery; existing TypeScript/bundle-budget jobs unchanged; no live keys/network). Environments/promotion/rollback follow U1 manual single-host procedure: local/dev-demo + ephemeral CI; no auto-deploy; stage green commit/venv, migrations, startup readiness/E2E health check, then production only after manual approval + healthy staging; rollback via previous green commit/venv restoration and optional manual `pg_dump` (no destructive U4 down-migration needed), with no zero-downtime or paid HA claim. (Recommended)
B. Provision a separate Python container/service, managed Redis/Celery queue, and CDN for U4 auditing.
C. Add paid observability SaaS, dedicated monitoring cluster, new U4-only secrets/webhooks, and a new database.
D. Skip U4 migrations/CI coverage gates and deploy directly to production on push.

[Answer]: A. Inherit U1 single-host deployment and PostgreSQL `sbdc_v2` unchanged using existing `audit_finding`/`rework_cycle` tables/constraints (no new migration/DDL), no new containers/CDN/DNS/LB/cache/queue/search or env vars/secrets; reuse U1 allowlisted logs/metrics and canonical EventSink auditor events (no external telemetry/SLO claims); reuse `.github/workflows/ci.yml` `python-runtime` job with deterministic keyless/network-free U4 tests, affected regressions, coverage ≥80%, Ruff/Black, mypy strict, migrations and restart recovery; existing TypeScript/bundle-budget jobs unchanged; manual single-host staging-then-production approval and rollback; no auto-deploy, zero-downtime, HA, or SLO claims.

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
