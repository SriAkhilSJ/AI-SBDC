# Observability Design — u1-research-skeleton

Grounded in `nfr-requirements/observability-requirements.md` (NFR7.1–NFR7.4), `nfr-requirements/performance-requirements.md`, `nfr-requirements/security-requirements.md`, `nfr-requirements/reliability-requirements.md`, `nfr-requirements/tech-stack-decisions.md`, `functional-design/functional-spec.md`, `functional-design/rules.md` (BR3.5, BR3.8, BR4.4, BR7.5, BR7.6), and `contract-summary.md` (error envelope, SSE, secret redaction).

## Design Summary

Observability in U1 is privacy-safe, local, and deterministic: allowlisted structured JSON logs, a central safe error handler, and in-process counters/duration histograms. Durable `RunEvent` rows remain the user-facing progress/audit source of truth; diagnostic logs and metrics are never authoritative and never carry raw business content, credentials, full capabilities, or SSE cursors. No paid telemetry, OpenTelemetry, LangSmith, dashboards, pager integration, or new public metrics endpoint is introduced.

## Structured Logging Design

- **Implementation:** standard-library Python `logging` with a project JSON formatter and a typed logging facade/filter. The facade accepts only declared event names and typed fields; the formatter emits exactly the allowlist below, stripping or rejecting any unknown extra field before serialization. No raw `dict` or request object is logged directly.
- **Allowlisted fields only:** `timestamp` (UTC ISO-8601), `level`, `event` (static allowlisted event name), `run_ref` (keyed/hashed reference, never raw `run_id`), `stage`, `step`, `transition_from`, `transition_to`, `error_code` (allowlisted), `duration_ms` (non-negative integer), `event_count` (non-negative integer), `tool_invocation_id` (non-secret stable ID), `method`, `route_template` (templated path, never raw query/path params), and `status` (HTTP status or safe domain status). Absent fields are omitted; event-specific fields come only from this set.
- **Keyed correlation:** `run_ref = base64url(HMAC-SHA256(K_runref, run_id))[:16]` using `K_runref = HMAC-SHA256(SBDC_CURSOR_SECRET, "sbdc:v1:log-run-ref")`. It is deterministic for correlation within a deployment, domain-separated, non-reversible, and not usable as a bearer capability. It is never logged in full for raw `thread_id` or other secrets; per NFR1.5/BR4.4 only the hashed run reference is used.
- **Prohibited data:** never log request/response bodies; idea, objectives, constraints, or place text; prompts, completions, model output, or message deltas; evidence excerpts, raw content, source text, or URLs from user research unless already a safe non-sensitive static field (source URLs/excerpts are not logged); `Authorization` headers; run capability values; SSE cursors; provider credentials or secrets; database queries/parameters; stack traces, exception strings, file paths, or internal hostnames.
- **Permitted SSE exception:** contract-required authenticated SSE frames (`RunEvent.run_id`, progressive message/evidence/report deltas) are emitted only on the authorized SSE stream and are never copied into logs, error envelopes, telemetry, or metric labels.

## Safe Logging Test and Redaction Verification

- A log-capture fixture seeds sentinel values for idea text, objectives/constraints/place, prompt/completion, evidence excerpt/raw content, full `run_id`, SSE cursor, provider credential, `Authorization` header, and stack-trace/path content; tests exercise create/validation, authorization failure, planning/provider failure, web block, SSE connect/replay, report/evidence read, PDF failure, and deletion failure paths.
- Assertions verify every emitted record is valid JSON with only allowlisted keys, `run_ref` is present instead of raw `run_id`, sentinel values never appear in any log/error stream, and no `exc_info`/stack trace is serialized. Static checks also scan logger calls/fixtures for banned fields. Event payload tests separately assert contract-required SSE fields stream progressively and are not treated as log leakage.

## Safe Error Handling and Recovery Guidance

- A central FastAPI exception handler and domain error mapper convert all failures into the V2 `ErrorEnvelope`: `{ "error": { "code", "message", "retryable", "recovery_action"?, "fields"? } }`. `code` is drawn only from the contract allowlist; `message` is a static plain-language sentence; `retryable` is explicit; `recovery_action` is one of `retry`, `resume`, `start_new_research`, `review_evidence`, `retry_delete`, `check_configuration` where applicable.
- Validation errors include only field names and allowlisted field codes/messages (`required`, `too_long`, `place_required`, `invalid`), never raw values. Provider/web/timeout errors map to safe stable codes (for example `provider_unavailable`, `provider_timeout`, `rate_limited`, `source_blocked`, `source_timeout`) with plain recovery actions; PDF failures map to `pdf_unavailable`/eligibility errors per contract; deletion partial failure maps to `deletion_incomplete`.
- Internal exception text, SQL, driver errors, stack traces, paths, secrets, raw capabilities, cursors, and raw user input are never serialized to responses or logs. Tests run sentinel-containing failing providers/DB errors and assert the envelope contains only allowlisted fields and no sentinel values.

## In-Process Metrics and Counters

- A lightweight in-process metrics registry is injected into the runtime and updated with thread/async-safe atomic counters and bounded histograms (design: no unbounded label cardinality; labels only static enums such as stage/step/transition/error_code/tool status, never raw `run_id`, user text, URL, or tool argument).
- Recorded instruments include: state transition counts by `from -> to`, `duration_ms` histograms for create/read/event append/replay delivery, `event_count` per run/step, error counts by allowlisted `error_code`, tool invocation status counts, and safe outcome counts (`completed`, `completed_with_limitations`, `stopped_with_limitations`, `failed`, `rejected`).
- Metrics are available to tests and internal diagnostics through an injected dependency; no new public HTTP metrics endpoint is added, no Prometheus/OpenTelemetry exporter is required, and no external telemetry calls occur in the deterministic suite. Values reset per process and are not a durable source of truth.

## Startup and Configuration Diagnostics

- Config loading validates required settings at startup: `SBDC_CURSOR_SECRET` must be present with at least 32 random bytes (256 bits of entropy) and no default; database connection settings must parse; required provider configuration is validated when an approved provider is configured. Missing/invalid settings fail startup closed with non-zero exit and a safe message naming the key and expected form (for example "SBDC_CURSOR_SECRET missing; expected 32+ random bytes from environment/secret store") — never printing the value, prefix, or stack trace.
- Startup logs emit only allowlisted `event=startup_config_error`/`event=startup_ready` records with safe config key names and status; no raw environment dump. If the database is unavailable or schema check fails, startup exits non-zero with a safe `check_configuration` guidance message.

## Tracing, Alerting, Dashboards, and SLI/SLO Position

- **Tracing:** no distributed tracing is implemented (single process, no paid vendor); correlation uses `run_ref` + `stage`/`step` + transition fields in logs and durable `RunEvent.sequence` for replay/audit. No trace IDs are exposed.
- **SLI/SLO:** NFR4 latency/streaming targets are local/demo verification budgets, not production SLOs. U1 defines no uptime, availability, throughput, or error-budget SLO and makes no such claims in logs, errors, reports, or documentation.
- **Alerting/dashboards:** U1 adds no alerting, pager, or dashboard integration. The deterministic verification harness fails tests when local latency/streaming targets or log-redaction assertions fail; operational monitoring/dashboards are deferred beyond the demo. No external notification side effects occur.

## Traceability

- NFR7.1 -> Structured Logging Design; Safe Logging Test and Redaction Verification
- NFR7.2 -> Safe Error Handling and Recovery Guidance
- NFR7.3 -> In-Process Metrics and Counters
- NFR7.4 -> Startup and Configuration Diagnostics
