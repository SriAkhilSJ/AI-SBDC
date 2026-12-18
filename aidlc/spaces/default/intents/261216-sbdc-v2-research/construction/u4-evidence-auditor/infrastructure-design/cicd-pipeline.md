# CI/CD Pipeline — u4-evidence-auditor

Grounded in U4 `nfr-design/reliability-design.md`, `security-design.md`, U4 NFR requirements (NFR8.17–NFR8.20, NFR5.11–NFR5.12, NFR2.16–NFR2.18), U1 CI pipeline baseline, team deployment practices (test/staging first; production only after manual approval and healthy check), and `infrastructure-design-questions.md` (Q1 = A).

## Pipeline Stages (Existing CI Reused)

| Stage | Trigger | Steps relevant to U4 | Gate |
|---|---|---|---|
| Lint/typecheck | PR / push | Existing pinned Ruff, Black, mypy strict on changed Python files including `services/research-runtime/app/adapters/u4_skeleton.py`; config/thresholds unchanged; no new linter config. | Fail on lint/format/type errors; no threshold weakening. |
| Unit/integration/BDD tests | PR / push | Existing `python-runtime` job starts ephemeral PostgreSQL 16+ service, applies forward-only migrations, runs pytest on Python 3.12+ with `pytest-cov`; U4 tests `tests/unit/test_u4_evidence_auditor.py` and `tests/bdd/test_u4_auditor_contract.py` run alongside U1/U2/U3/U5 suites; no external API keys/network; deterministic provider/web doubles only at existing external boundaries. | All tests pass; package line coverage ≥80% via `--cov-fail-under=80`; no skipped/weakened tests. |
| Build-and-test verification fence | Before Unit acceptance | Build and Test independently runs U4 scoped commands, affected U1/U2/U3/U5 regressions, full suite on Python 3.12+, verifies PostgreSQL migrations/restart recovery, and reproduces ≥80% coverage; records results in Code Generation summary. | Independent verification recorded; no quality-target weakening. |
| Frontend checks | PR / push | Existing TypeScript `tsc --noEmit`, Vitest, and `u1-shell` 150 KB gzip bundle-budget check behavior remain; U4 touches no frontend/TS files. Shared CI baseline gap: `.github/workflows/ci.yml` `typescript-checks` requires `test:coverage`, `format:check`, and `lint` scripts absent from the TS packages, so TS-touching PRs fail closed until package scripts/owners align; U4-only changes exit that job successfully. | Keep TypeScript/bundle gates unweakened; U4 changes no TS package. |
| Staging deploy | Merge to staging per team practice | Manual/automated single-host deploy of green commit/venv; apply checked-in migrations; startup readiness gate; run health/E2E smoke (deterministic tests are CI; no auto production deploy). | Healthy staging check required. |
| Production deploy | Manual approval after healthy staging | Same single-host procedure with manual approval; smoke/health check; no zero-downtime/HA claim. | Manual approval + healthy check. |

## Rollback and Recovery

- Rollback restores previous green commit/virtualenv and restarts the single runtime process; U4 adds no schema migration, so rollback needs no destructive down-migration (existing forward-only U4 tables remain compatible).
- Optional manual `pg_dump` before risky local changes; no PITR/multi-AZ/automated backups paid for. Partial deletion retries via U1 `deletion_incomplete` flow; restart recovery resumes non-terminal runs/pending deletions from PostgreSQL.
- No CI workflow file is changed by U4; `.github/workflows/ci.yml` (owned by U1 pipeline baseline) runs the existing `python-runtime` and frontend jobs; `.env`/secrets are never committed and CI uses ephemeral PostgreSQL test credentials plus generated test-only cursor secret.

## Traceability

- Implements NFR8.17–NFR8.20, NFR5.11–NFR5.12; supports NFR2.16–NFR2.18 verification and U1 staging/production deployment practice.
