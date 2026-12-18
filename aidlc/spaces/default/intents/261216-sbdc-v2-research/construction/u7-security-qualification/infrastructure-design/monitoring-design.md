# Monitoring Design - u7-security-qualification

Grounded in `nfr-design/observability-design.md`, `nfr-design/security-design.md`, `nfr-design/reliability-design.md`, `nfr-design/logical-components.md`, `nfr-requirements/observability-requirements.md` (NFR7.30), `infrastructure-design-questions.md` (Q1 = A), and U1/U2 monitoring baselines.

## Monitoring Summary

U7 adds no monitoring infrastructure, telemetry vendor, dashboard, or paging service. Its monitoring surface is the deterministic qualification/static pytest result, GitHub Actions required-check pass/fail status and logs, coverage summary, and the existing U1 in-process logs/metrics that qualification asserts for redaction. No production SLI/SLO is claimed.

## Metrics & KPIs

| Metric | Source | Threshold | Why it matters |
|---|---|---|---|
| Qualification suite result | `python -m pytest services/research-runtime/tests/qualification -q` and CI `python-runtime` | All tests pass, 0 failed/skipped required behaviour; local run 29 passed in ~43s (Python 3.11.9/shared PostgreSQL 17) | Release-readiness evidence for AT-01..AT-10, security, isolation, restart, deletion, static CI/env checks |
| Python runtime line coverage | `pytest --cov=app --cov-fail-under=80` in CI `python-runtime` | >=80% lines, no threshold reduction | Enforces NFR8.31/BR8.3 quality floor including U7 tests execution |
| Python lint/format/typecheck | Ruff check, Black --check, strict mypy on app | All exit 0 | Enforces affirmed Python quality gates |
| Changed TS package gate status | `typescript-checks` job + package.json script check | All required scripts present; exact commands exit 0; missing script fails closed | Prevents silently skipped/weakened TS gates |
| `u1-shell` gzip bundle size | `npm run build` + independent `node scripts/assert-bundle-budget.mjs` | Total JS/CSS gzip <= 150 * 1024 bytes | Protects frontend bundle budget release gate |
| CI secret leakage count | Static CI/env/source tests + CI env hygiene step | 0 secrets expressions/provider keys/tracked env files; names/placeholders only | Enforces NFR1.30/BR8.4 |
| Log/error redaction sentinel leakage | Qualification security-negative test scanning captured logs/error responses | 0 occurrences of capability tokens, cursor secret, raw input, Traceback; allowlisted keys only | Enforces NFR7.30/BR8.4 |
| AT-04 duration honesty | AT-04 restart scenario | `completion_duration_ms` >= 30,000 for deterministic 30s restart; non-negative, persisted | Verifies existing duration measurement survives restart without SLO claims |
| AT-10 limitation honesty | AT-10 blocked-source and permanent-outage tests | Blocked source disclosed with 11 evidence and no private IP/URL; permanent outage => stopped with 0 competitor evidence and no report/PDF | Proves unavailable/blocked sources are limitations, not fabricated evidence |

## Alerts

No production paging/alerting infrastructure is provisioned (operations phase skipped, no paid observability budget). Local/CI diagnostic conditions act as blocking or informational signals:

| Alert | Condition | Severity | Routes to |
|---|---|---|---|
| Required CI job failure | `python-runtime`, `typescript-checks`, or `shell-bundle-budget` exits non-zero | Blocking merge | GitHub Actions PR check/logs; PR author |
| Qualification/deterministic test failure | Any qualification/runtime assertion fails or required test skipped | Blocking | CI `python-runtime` job log; local pytest console |
| Security/redaction/env hygiene failure | Static test or CI env step finds secret pattern, tracked `.env`, unignored env, missing allowlist, or public health/metrics route | Blocking | CI/python-runtime or test log; owning Unit/operator |
| Coverage/lint/format/typecheck/bundle breach | Coverage <80%, Ruff/Black/mypy failure, changed TS package missing script/failure, or total gzip >150 KB | Blocking merge | specific CI job log |
| Migration/DB readiness failure in CI | `python -m app.persistence.migrations` or pytest fixture migration fails on fresh PostgreSQL 17 | Blocking | CI `python-runtime` job log |
| Documented caveat not closed | U6 UI/live Vercel U5 endpoint/TS tooling prerequisite still recorded as caveat in `QUALIFICATION.md` | Informational for release reviewer, not silently passed | U7 `code-summary.md`/`QUALIFICATION.md`; owning Units |

## SLIs / SLOs

| SLI | SLO target | Measurement window |
|---|---|---|
| Production availability/uptime/throughput | None - no production SLO claimed for runtime/U7 | N/A (local/demo/CI only) |
| Deterministic qualification pass rate | Correctness gate: 100% required qualification tests pass with no skip/xfail for required behaviour | Each CI `python-runtime` run / local qualification run |
| CI gate enforcement correctness | 100% of runs start all three required jobs; changed TS package missing script fails; thresholds unchanged | Each PR/push workflow run |
| Security/env redaction correctness | 0 leaked sentinel/secret occurrences / 0 tracked env files / 0 secrets expressions in ci.yml | Each CI/qualification run |
| AT-04/AT-10 deterministic truthfulness | Pass/fail correctness asserted by tests; AT-04 deterministic restart duration >=30s; AT-10 explicit limitation/stop with no fabricated report/evidence | Each qualification run |

## Logs & Tracing

| Aspect | U7 Implementation |
|---|---|
| Log destination | Existing U1 allowlisted structured JSON logs to stdout/stderr/captured in-memory test stream; CI job logs show pytest progress/summary and coverage table only; no new log vendor/shipping. |
| Collection | GitHub Actions job logs/step summary; local pytest console; U7 static/qualification asserts over captured `SafeLogger` records. |
| Log schema and redaction | Reuses existing `ALLOWED_LOG_FIELDS` and keyed `run_ref`; U7 asserts records contain only allowlisted fields and no raw capability, cursor secret, raw idea input, or `Traceback`. No secret values printed by CI steps. |
| Error responses | Existing V2 safe error envelope verified on 400/401/409/422 paths; no stack traces/raw IDs/raw input/secrets; U7 adds no error handler. |
| Log retention | Determined by CI/local console only; no application-level log persistence or retention claim. |
| Tracing | None added; existing U1 durable event sequence/keyed run ref only. |
| Metrics collection | Existing in-process `MetricsRegistry`/U1 metrics unchanged; U7 asserts duration field behavior but adds no metrics endpoint/scraper. |
| Dashboards | None provisioned; GitHub Actions check results and pytest/coverage output are the verification surface. |
| Process health | Existing U1 startup readiness/migration checks unchanged; CI applies migrations on fresh PostgreSQL before pytest; no public `/health` endpoint added. |

## Operational Observability Limitations

- U7 is packaging/qualification, not a hosted monitoring product; no centralized log retention, APM, tracing, dashboard, paging, or production SLO exists.
- Captured log/metric assertions are deterministic test evidence; runtime observability remains U1-owned in-process/free-tier stdout only.
- A future hosted deployment requiring uptime SLOs/centralized monitoring/audit retention must add those capabilities explicitly in later scope; they are not claimed here.

## Traceability

- Supports NFR7.30 (allowlisted logs/safe errors/redaction), NFR1.30/NFR1.31/NFR1.32 (secret/auth/validation/tool/isolation checks), NFR2.30/NFR3.30/NFR5.30 (restart/failure/determinism evidence), NFR4.30 (bounded qualification/duration honesty), and NFR8.30-NFR8.32 (CI gate evidence).
