# Monitoring Design — u3-research-workers-evidence

Grounded in `nfr-design/observability-design.md`, `nfr-design/reliability-design.md`, `nfr-design/security-design.md`, `nfr-design/logical-components.md`, `nfr-requirements/observability-requirements.md` (NFR7.9–NFR7.13), `infrastructure-design-questions.md` (Q1 = A), and the U1/U2 monitoring baseline.

## Monitoring Summary

U3 inherits U1's in-process observability: structured allowlisted JSON logs and in-process metrics exposed only through local logs/CI diagnostics. No external telemetry vendor, metrics backend, dashboard product, paging/alerting service, or distributed tracing is provisioned (no paid budget). There is no production SLO/SLI target for U3; thresholds below are local/demo verification indicators and must not be presented as availability/throughput guarantees.

## Metrics & KPIs

| Metric | Source | Threshold | Why it matters |
|---|---|---|---|
| `u3_worker_tasks_started/completed/partial/error` counters by capability | U3 `U3Workers` + in-process MetricsRegistry (allowlisted labels only; no run IDs/raw content) | Demo verification: each dispatched task increments started once and one terminal status counter; completed executions resumed add no increments/calls | Shows mandatory capability execution outcomes/limitations without leaking content. |
| `u3_tool_invocations_queued/completed/error` by tool_name | U3 ToolInvocation lifecycle/_begin_tool/_complete_tool/_fail_tool | Demo verification: one queued/completed-or-error per stable invocation_id; reused completed/errored invocations add no new queued/completed/error; no duplicate cards | Verifies ToolInvocation lifecycle/idempotency/reuse (BR1.4/BR3.2). |
| `u3_web_retries_exhausted` by error_code; `u3_provider_calls_succeeded/failed` by code | U3 ResearchTooling/ProviderGateway boundaries + worker call sites | Demo verification: ≤3 attempts per logical call; exhausted only after bounded retries; codes allowlisted | Confirms bounded external calls/no unbounded retries (NFR3.8–3.9, NFR4.17–4.18). |
| `u3_evidence_registered/deduplicated/conflicting` | EvidenceRegistry after durable registration/conflict updates | Demo verification: canonical duplicates increment deduplicated/no new row; contradictions set conflicting; counts consistent with read views | Shows provenance/dedup/conflict behavior (BR2.1–2.4). |
| `u3_claims_proposed/verified/partially_supported/unsupported` | EvidenceRegistry after durable claim+links transaction | Demo verification: verified only with independent support and no contradiction; unsupported/conflicting never counted verified; rework decisions counted once | Confirms claim-verification honesty (BR2.3/2.4). |
| `u3_rework_decisions_applied`; `u3_source_limitations` by code | U3 reworkFindings / worker limitation paths | Demo verification: rework decisions applied idempotently on same claim; limitation codes safe allowlisted only | Tracks bounded rework and explicit limitation handling (BR2.5/1.5). |
| `u3_deletion_completed` / `u3_deletion_partial_failed` | U3 deleteByRun per category result | Demo verification: complete increments completed; failure increments partial_failed and returns complete=false/remaining categories; retry converges | Verifies deletion honesty/partial-failure visibility (NFR2.13). |
| `u3_error` by allowlisted code; U3 duration observations (evidence register/dedup, claim link, tool/execution update, rework update, deletion category) | U3 safe error mapper/monotonic timing | Local demo acceptance: U3 local persistence/read operations p95 ≤ 500 ms and evidence/claim-link p95 ≤ 200 ms with pinned fixtures (≥20 samples); no runtime abort on latency over target | Checks NFR4.15–4.19 demo targets; logged only as allowlisted `duration_ms`. |
| `u3_evidence_registered`/`u3_tool_invocations_completed` label hygiene | MetricsRegistry | Demo verification: labels contain no run IDs/raw content/prompts/excerpts/provider output | Prevents content leakage into metrics (NFR7.11, NFR1.16). |

## Alerts

No production paging/alerting infrastructure is provisioned for the MVP (operations phase skipped; no paid observability budget). The following are local/demo diagnostic conditions visible in logs/tests/CI rather than infrastructure alerts:

| Alert | Condition | Severity | Routes to |
|---|---|---|---|
| Local CI failure: U3 tests/coverage/typecheck/lint | Required Python CI/quality run exits non-zero or U3/package coverage <80% | Blocking (CI) | PR author / merge gate (`python-runtime` check when CI pipeline present) |
| Local CI failure: migration/restart checks | Existing migrations fail on fresh ephemeral PostgreSQL or restart-recovery smoke fails | Blocking (CI) | PR author / merge gate |
| Local demo log indicator: repeated `u3_worker_tasks_error` / `u3_source_limitations` | Web/provider/synthesis failures produce explicit safe limitations; worker summary unusable | Informational for owner | Run UI/history (`Stopped with limitations`/limitations via U4/U1) and host logs; no paging |
| Local demo log indicator: `u3_deletion_partial_failed` | `deleteByRun` returns `complete=false`; U1 coordinator returns 503 `deletion_incomplete` | Informational/operation action for owner | Host logs + UI deletion failure notice; retry delete |
| Local demo log indicator: `u3_evidence_conflicting` / `u3_claims_partially_supported` | Conflict recorded; claim not verified | Informational for owner/auditor | Auditor/report/evidence views (U4/U5/U6); no paging |
| Local demo log indicator: unexpected `u3_error{code=internal_error}` | Unhandled U3/DB error surfaces safe envelope/limitation | Informational for owner/operator | Host logs; investigate locally, no paging/vendor |

## SLIs / SLOs

| SLI | SLO target | Measurement window |
|---|---|---|
| U3 local persistence/read handling latency (excluding external web/LLM) | No production SLO promised. Demo acceptance target: p95 ≤ 500 ms over ≥20 sequential mixed valid/invalid/dedup/conflict requests per path in local/demo harness | Local deterministic benchmark run (not hosted production) |
| U3 evidence registration/dedup + claim-link latency after extraction | No production SLO promised. Demo acceptance target: p95 ≤ 200 ms for 12 evidence records/60 claims per round over ≥20 runs | Local deterministic benchmark run |
| U3 external call bounds | No SLO promised; correctness pass/fail via deterministic tests: web ≤15 s/3 attempts/250+500 ms; LLM ≤30 s/3 attempts/500+1000 ms; no nested retries; exhaustion explicit | Test run / CI |
| U3 worker/evidence/claim/conflict/deletion correctness | No numeric SLO; asserted 100% by deterministic tests (mandatory capabilities, no P1, URL/SSRF/rebinding, provenance/dedup/independence/conflict, rework, resume, deletion partial failure/retry) | Test run / CI |
| Availability/throughput/uptime | No SLO/SLA; explicitly out of scope for U3 and MVP | N/A |

## Logs & Tracing

- **Log aggregation:** structured JSON lines emitted through U1 SafeLogger to process stdout/host logs only; no paid log aggregation vendor or external transmission. Allowlisted fields: timestamp, level, event, keyed/hashed `run_ref` (never raw full run ID), stage (`worker_dispatch`/`web_tool`/`evidence_registry`/`claim_rework`/`u3_deletion`), capability, tool_name, status, counts, `error_code`, `duration_ms`, route template/status. Prohibited: Authorization/capability, SSE cursors, provider credentials, raw idea/objectives/constraints/place, prompts/completions, raw provider output, raw source/excerpts/page content, evidence content, stack traces, internal paths, private target URLs. Contract-required `research_activity`/`tool_*`/`evidence_discovered` payloads are emitted only via U1 EventSink/SSE (shared transaction conn), not copied into logs.
- **Tracing:** none (no OpenTelemetry/LangSmith/vendor). Correlation uses keyed/hashed `run_ref` + stage/capability/tool_name in logs and U1 durable per-run event sequence for replay; no new tracing backend.
- **Dashboards:** none provisioned; demo diagnosis uses local structured logs, U1/U3 in-process metrics counters, deterministic test reports. Existing U1 runtime health/startup checks remain operational signal.
- **Redaction verification:** seeded sentinel tests run capability/cursor/API key/raw input/raw source excerpt/page injection through U3 worker/tool/evidence/rework/error paths and assert zero leakage into logs/errors/metrics/tool summaries/worker summaries; contract-shaped events validated for exact C-01/S-02 fields and evidence content only in authenticated payloads/read views.

## Traceability

- Supports NFR7.9 (structured allowlisted logs), NFR7.10 (safe errors/limitations), NFR7.11 (in-process metrics/counters), NFR7.12 (no new config/telemetry; EventSink payloads with shared transaction context), NFR7.13 (contract content boundary), NFR4.15–4.19 (demo timing/provider bounds/logging), NFR3.8–3.10 (failure/limitation visibility), NFR2.13 (deletion partial-failure visibility), and NFR8.15 (CI verification reporting).
