# Monitoring Design — u1-research-skeleton

Grounded in `nfr-design/observability-design.md`, `nfr-design/performance-design.md`, `nfr-design/reliability-design.md`, `nfr-design/security-design.md`, `nfr-design/logical-components.md`, `infrastructure-design-questions.md`, and U1 NFR requirements (NFR4, NFR7, NFR8). U1 has no production SLO and no paid/hosted monitoring infrastructure. This document records the concrete platform surface for the local/free-tier demo: allowlisted JSON logs on stdout/stderr, in-process metrics for deterministic tests, local process readiness, and CI verification gates.

## Metrics & KPIs

| Metric | Source | Threshold | Why it matters |
|---|---|---|---|
| Create/validation handling latency (`duration_ms`) | U1 runtime monotonic timer -> in-process histogram; CI/local deterministic harness | Local/demo verification target: p95 <= 1,000 ms over >=20 requests (not a production SLO) | NFR4.1; create/validation endpoint including durable commit, excluding planning/provider calls |
| State/report/evidence read latency (`duration_ms`) | U1 runtime monotonic timer -> in-process histogram; deterministic harness | Local/demo verification target: p95 <= 500 ms over >=20 authenticated reads per endpoint (not a production SLO) | NFR4.2; indexed direct reads reflect committed state |
| Durable `RunEvent` append latency (`duration_ms`) | U1 orchestrator append timer -> in-process histogram; deterministic harness | Local/demo verification target: p95 <= 100 ms over >=100 appends (not a production SLO) | NFR4.3; commit-before-delivery path stays responsive |
| SSE live delivery latency (`duration_ms`) | Deterministic streaming harness timestamps append vs. frame receipt | Local/demo verification target: <=2,000 ms after commit (not a production SLO) | NFR4.4; live stream is progressive and durable |
| SSE replay start latency (`duration_ms`) | Deterministic streaming harness timestamps connect/validation vs. first matching frame | Local/demo verification target: <=1,000 ms after validation (not a production SLO) | NFR4.4; reconnect/replay starts promptly without whole-history load |
| `completion_duration_ms` | `ResearchRun.completion_duration_ms` and terminal `RunOutcomePayload`, exposed in `RunState` | Non-negative integer; monotonic process-local or reconciled recovery elapsed; persists across restart (not a production SLO) | NFR4.5; measured once from run start to terminal acknowledgment |
| State transition count by `from -> to` | In-process counter registry; allowlisted labels only | Test assertion: every committed transition increments its counter; no raw IDs/user data in labels | NFR7.3; lifecycle visibility without external telemetry |
| Error count by allowlisted `error_code` | In-process error counter registry | Test assertion: representative validation/auth/provider/timeout/PDF/deletion failures increment counter with allowlisted label | NFR7.3; safe failure-frequency observability |
| Event count per run/step | In-process counter plus durable `RunEvent` sequence | Test assertion: counts match committed event rows; no fake progress/percentages | NFR7.3 and FR13/NFR4; confirms durable event flow |
| Tool invocation status counts | In-process counter registry (queued/running/completed/error) | Test assertion: stable invocation identity updates status without duplicate card counts | NFR7.3; bounded research activity monitoring |
| Startup readiness status | Allowlisted stdout log `startup_ready` or non-zero exit with safe `startup_config_error` | Must pass secrets/DB/schema check before serving; no secret values in output | NFR7.4; fail-closed startup without public health endpoint |
| Log sentinel leakage count | CI log-capture tests over seeded sentinels | Must be 0 (test gate, not runtime metric) | NFR7.1/NFR1.5; verifies allowlisted fields and no raw input/secrets/run IDs/cursors |

## Alerts

| Alert | Condition | Severity | Routes to |
|---|---|---|---|
| CI quality-gate failure | Any `ci.yml` job fails: Ruff, strict mypy, pytest/coverage <80%, migration/startup check, changed-package `tsc`/Vitest/Prettier/ESLint, or `u1-shell` build/150 KB budget | Blocking merge | GitHub Actions PR check/logs and local developer console; no paging service |
| Deterministic verification target breach | Local/CI harness observes NFR4 latency/streaming target or NFR5/evidence-integrity assertion failure, or startup/deletion/recovery test failure | Blocking for U1 verification checkpoint | Local test report/console and CI log; no hosted alerting/pager (Operation phases skipped) |
| Log/error redaction failure | Seeded sentinel (raw run capability, cursor, credential, raw input, prompt/evidence, stack trace/path) appears in captured logs/errors or forbidden fields emitted | Blocking CI security gate | GitHub Actions security test log and local console; no external SIEM/telemetry SaaS |
| Startup readiness failure | Missing/weak required secret (for example `SBDC_CURSOR_SECRET`), invalid DB config, or unreachable/unmigrated PostgreSQL at process start | Process exits non-zero; deployment blocked | Process stderr/console log with safe key/expected-form message and host service manager/CI job; never prints secret values |
| Incomplete deletion cleanup | Runtime returns `503 deletion_incomplete` after partial/failed cleanup; persisted `RunDeletionRecord.state=incomplete` | Retryable application response | Authenticated API response and allowlisted log event; caller retries cleanup; startup recovery retries pending records; no pager |

No production paging, PagerDuty, Slack, email, SMS, or third-party alerting integration is configured for U1. The only pass/fail "alert" surface is the deterministic local/CI harness and process exit status.

## SLIs / SLOs

| SLI | SLO target | Measurement window |
|---|---|---|
| Production availability / uptime SLI | None — no production SLO claimed for U1 | N/A (local/demo only) |
| Production throughput SLI | None — no throughput or horizontal-scaling SLO claimed for U1 | N/A (local/demo only) |
| Create/validation latency SLI | Not an SLO — local/demo verification target p95 <= 1,000 ms (NFR4.1) | Deterministic local harness sample >=20 requests per run |
| Read latency SLI | Not an SLO — local/demo verification target p95 <= 500 ms (NFR4.2) | Deterministic local harness sample >=20 reads per endpoint |
| Event append latency SLI | Not an SLO — local/demo verification target p95 <= 100 ms (NFR4.3) | Deterministic local harness sample >=100 appends |
| SSE live delivery / replay-start SLI | Not an SLO — local/demo verification targets <=2 s delivery and <=1 s replay start (NFR4.4) | Deterministic local streaming harness |
| Completion duration SLI | Not an SLO — one non-negative persisted `completion_duration_ms` per terminal run (NFR4.5) | Reported per run across restart tests |
| Recovery time | Not a guarantee — demo best-effort local restart RTO <=30 s (NFR2.5), measured in local harness only | Local restart test |

The column heading is retained per the Infrastructure Design template, but every row explicitly avoids claiming a hosted production SLI/SLO. U1 does not define error budgets, burn-rate alerts, or availability commitments.

## Logs & Tracing

| Aspect | U1 Implementation |
|---|---|
| Log destination | Allowlisted structured JSON to stdout/stderr only; no application log files, no remote log aggregation/shipping, no third-party logging SaaS |
| Collection | Local terminal, optional host service manager (for example systemd/journal) or free-tier platform console; CI captures job stdout/stderr for test assertions |
| Log schema and redaction | Typed allowlisted event schema/filter: timestamp, level, event, keyed hashed `run_ref` (never raw run ID), stage/step, transition from/to, error_code, duration_ms, event_count, non-secret tool_invocation_id, method, route template, status; never bodies, raw idea/objectives/constraints/place, prompts/completions, evidence excerpts/raw content, Authorization values, cursors, credentials, or stack traces |
| Error responses | Central runtime exception handler returns the V2 safe error envelope with allowlisted `code`, plain-language `message`, `retryable`, optional `recovery_action`, and field names/codes only; no stack traces, SQL/paths, secrets, raw IDs, or raw input. Optional reverse proxy at deployment must not emit upstream debug/stack details (generic proxy errors only). Deterministic CI error-path tests seed sentinels and assert zero leakage from envelope/logs |
| Log retention | Determined by local terminal/host service manager/free-tier console only; no application-level log persistence or log retention claim; deterministic tests assert redaction in-memory |
| Tracing | No distributed tracing backend, OpenTelemetry collector, LangSmith, or trace ID propagation; single-process correlation uses hashed `run_ref` plus stage/step and durable `RunEvent.sequence` |
| Metrics collection | In-process counters/histograms only; accessed by tests/internal dependency injection; no Prometheus endpoint, no public metrics endpoint, no external scraper/export |
| Dashboards | None provisioned for U1; deterministic test output and local console logs are the only verification surface; no hosted dashboard service |
| Process health | Startup readiness gate checks required secrets, PostgreSQL connectivity, and schema before serving; process exits non-zero on failure with safe diagnostic; no public `/health` endpoint is added under C-01 |
| Existing frontend/PDF monitoring | Existing Vercel frontend/PDF monitoring unchanged; U1 does not modify the Vercel project |

## Operational Observability Limitations

- U1 is a local/free-tier demo; it has no centralized log retention, metrics backend, tracing, dashboards, paging, or production alert routing. This gap is intentional and documented rather than silently implied.
- In-process metrics are lost on process restart and are not a source of truth; durable operational truth is PostgreSQL `ResearchRun`/`RunEvent`/`RunDeletionRecord` state.
- Any future hosted deployment that requires uptime SLOs, centralized monitoring, or audit retention must add those capabilities explicitly in a later scope/change; they are not claimed by U1.
