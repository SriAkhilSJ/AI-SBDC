# Monitoring Design — u2-director-approval

Grounded in `nfr-design/observability-design.md`, `nfr-design/reliability-design.md`, `nfr-design/security-design.md`, `nfr-design/logical-components.md`, `nfr-requirements/observability-requirements.md` (NFR7.5–NFR7.8), `infrastructure-design-questions.md` (Q1 = A), and the U1 monitoring baseline (`construction/u1-research-skeleton/infrastructure-design/monitoring-design.md`).

## Monitoring Summary

U2 inherits U1's in-process observability: structured allowlisted JSON logs and the in-process `MetricsRegistry` exposed only through local logs/CI diagnostics. No external telemetry vendor, metrics backend, dashboard product, paging/alerting service, or distributed tracing is provisioned (no paid budget). There is no production SLO/SLI target for U2; all thresholds below are local/demo verification indicators and must not be presented as availability/throughput guarantees.

## Metrics & KPIs

| Metric | Source | Threshold | Why it matters |
|---|---|---|---|
| `u2_planning_started` / `u2_plan_ready` / `u2_plan_validation_failed` / `u2_plan_failed{reason_category}` counters | U2 `ResearchPlanner` + in-process `MetricsRegistry` (allowlisted labels only; no run IDs/raw content) | Demo verification: each planning run increments started once; valid plans increment plan_ready; invalid output increments validation_failed and plan_failed; no unexplained missing increments | Shows planning executions and explicit failures without leaking content; verifies BR1.2/BR2.3 paths. |
| `u2_approval_recorded` / `u2_rejection_recorded` counters | U2 `PlanApprovalUseCases` after durable commit | Demo verification: exactly one approval or rejection counter increment per decided run; duplicate/concurrent losers do not increment recorded counters | Confirms single decision/idempotency behavior (BR2.1–BR2.2, BR2.5). |
| `u2_retry_accepted` / `u2_retry_refused{reason}` counters | U2 retry use case under U1 admission lock | Demo verification: accepted only for failed-planning retry with no active run; refusals categorized by safe reason (`invalid_state`, `conflict_active_run`, `unauthorized`) | Validates safe retry admission and one-active-run guard. |
| `u2_plan_deleted` / `u2_plan_delete_partial_failed` counters | U2 `PlanDeletionPort` | Demo verification: complete deletion increments deleted; failure increments partial_failed with `complete=false` result; retry converges once | Verifies deletion reporting honesty/partial failure visibility (NFR2.9). |
| U2 duration observations: plan validation+persist ms; approve/reject handler ms; retry handler ms | Monotonic clock inside U2 handlers/persistence | Local benchmark acceptance: approve/reject/retry/readPlan p95 ≤500 ms excluding provider latency; validation+persist p95 ≤200 ms after provider response (no runtime abort on latency over target) | Checks NFR4.8/NFR4.9 demo targets; logged only as `duration_ms` allowlisted field. |
| Provider planning attempt count/timeout indicator | ProviderGateway-owned retry policy (U1/U3 metrics) + U2 planning outcome | Demo verification: ≤3 attempts per planning operation, 30 s per-attempt timeout, no U2 nested retries; terminal `plan_failed` recorded when bound/invalid output | Confirms bounded external calls (NFR3.6, NFR4.10). |
| `u2_error{code}` counter | U2 safe error mapper | Demo verification: counts allowlisted error codes only; no raw messages/IDs in labels | Tracks safe failure categories for diagnosis. |

## Alerts

No production paging/alerting infrastructure is provisioned for the MVP (operations phase skipped; no paid observability budget). The following are local/demo diagnostic conditions visible in logs/tests/CI rather than infrastructure alerts:

| Alert | Condition | Severity | Routes to |
|---|---|---|---|
| Local CI failure: U2 tests/coverage/typecheck/lint | Required `ci.yml` `python-runtime` job exits non-zero or coverage <80% | Blocking (CI) | PR author / merge gate (`python-runtime` check) |
| Local CI failure: migration/restart checks | Fresh ephemeral PostgreSQL migration or restart-recovery smoke fails | Blocking (CI) | PR author / merge gate |
| Local demo log indicator: repeated `plan_failed` | Planning fails due provider error/invalid output; log/event shows safe `plan_failed` and retry allowed | Informational for owner | Run UI/history (`Failed` + safe retry) and host logs; no paging |
| Local demo log indicator: `u2_plan_delete_partial_failed` | `deleteByRun` returns `complete=false`; U1 coordinator returns 503 `deletion_incomplete` | Informational/operation action for owner | Host logs + UI deletion failure notice; retry delete |
| Local demo log indicator: unexpected `u2_error{code=internal_error}` | Unhandled U2/DB error surfaces safe envelope | Informational for owner/operator | Host logs; investigate locally, no paging/vendor |

## SLIs / SLOs

| SLI | SLO target | Measurement window |
|---|---|---|
| U2 local request handling latency (approve/reject/retry/readPlan; provider excluded) | No production SLO promised. Demo acceptance target: p95 ≤500 ms over ≥20 sequential requests per path in local/demo test harness | Local deterministic benchmark run (not hosted production) |
| U2 plan validation+atomic persistence latency after provider response | No production SLO promised. Demo acceptance target: p95 ≤200 ms for ≤12 tasks in local/demo harness | Local deterministic benchmark run |
| U2 planning error rate / provider outcome | No SLO promised; correctness is pass/fail via deterministic tests: valid plan ready, invalid/provider failure → `plan_failed` with retry_allowed=true, no false Completed | Test run / CI (`python-runtime` job) |
| U2 approval/retry idempotency correctness | No numeric SLO; asserted 100% by deterministic tests (one decision/execution, correct 200/409/plan_version_conflict, retry new run/copied inputs) | Test run / CI |
| Availability/throughput/uptime | No SLO/SLA; explicitly out of scope for U2 and MVP | N/A |

## Logs & Tracing

- **Log aggregation:** structured JSON lines emitted through U1's `SafeLogger` to process stdout/host logs only; no paid log aggregation vendor or external transmission. Allowlisted fields: timestamp, level, event, keyed/hashed `run_ref` (never raw full run ID), stage (`planning`/`approval`/`rejection`/`retry`/`plan_deletion`), from_state/to_state, plan_version, task_count, status, error_code, duration_ms, route_template. Prohibited: Authorization/capability, SSE cursors, provider credentials, raw idea/objectives/constraints/place, prompts/completions, raw provider output, plan task text in logs, stack traces, internal paths. Contract-required `plan_ready`/`plan_approved`/`run_rejected`/`plan_failed`/`run_created` payloads are emitted only via U1 EventSink/SSE, not copied into logs.
- **Tracing:** none (no OpenTelemetry/LangSmith/vendor). Correlation uses the keyed/hashed `run_ref` + stage/step fields in logs and U1's durable per-run event sequence for replay; no new tracing backend.
- **Dashboards:** none provisioned; demo diagnosis uses local structured logs, U1 in-process metrics counters, and deterministic test reports. Existing U1 runtime health/startup checks remain the operational signal.
- **Redaction verification:** seeded sentinel tests run through U2 logging/error/event paths and assert no credentials/capability/cursors/raw input/raw provider output/stack traces leak into logs/errors/metrics; contract-shaped events validated for exact C-01/S-02 fields.

## Traceability

- Supports NFR7.5 (structured allowlisted logs), NFR7.6 (safe errors), NFR7.7 (in-process metrics/counters), NFR7.8 (no new configuration/telemetry; EventSink payloads), NFR4.8/NFR4.9/NFR4.10/NFR4.11 (demo timing/provider-bound measurement), NFR3.6, NFR2.9/NFR3.7 (failure/deletion visibility), and NFR8.10 (CI verification reporting).
