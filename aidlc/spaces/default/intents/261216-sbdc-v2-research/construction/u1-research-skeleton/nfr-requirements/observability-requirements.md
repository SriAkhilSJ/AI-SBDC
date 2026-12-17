# Observability Requirements — u1-research-skeleton

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (NFR4, NFR7, FR13, FR19), `contract-summary.md` (error envelope, timeout/retry, secret redaction), and `technology-stack.md`.

## Requirement Summary

U1 uses privacy-safe, structured, allowlisted logs and simple in-process metrics to observe lifecycle transitions, timings, failures, and event counts without exposing user business content, evidence text, secrets, or full run capability IDs. No paid or third-party telemetry vendor is required for the MVP.

## Observability Requirements

NFR7.1–NFR7.4 below are the single authoritative definitions for the Unit; `security-requirements.md` cross-references them without duplicating any NFR7 rows.

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR7.1 | Structured allowlisted log fields | JSON logs carry only allowlisted fields: timestamp, level, event name, keyed/hashed run reference (never raw full run ID), stage/step, state transition from→to, error_code, duration_ms, event_count, non-secret tool_invocation_id, method, route template, status. Never log request/response bodies, idea/objectives/constraints/place text, prompts/completions, evidence excerpts/raw content, Authorization headers, SSE cursors, provider credentials, or stack traces. | Log capture tests seed sentinel idea/evidence/run-ID/cursor/credential values and assert allowlisted-only output with no sentinel leakage; static grep/check for banned fields. |
| NFR7.2 | Safe plain-language errors with recovery action | User-facing errors use the V2 safe error envelope: stable allowlisted code, plain-language message, retryable flag, optional recovery_action; never include stack traces, internal paths, secrets, raw run IDs, or raw user input. Log/error scrubbing is verified in tests. | Error-path tests assert safe envelope shape and zero sentinel leakage across validation, authorization, provider, timeout, PDF, and deletion failures. |
| NFR7.3 | In-process metrics and event counters | Maintain in-process counters/durations for state transitions, duration_ms, event_count, error_code frequencies, and tool invocation statuses sufficient for demo qualification; no external telemetry SaaS required. | Tests assert counters increment and duration is recorded for representative transitions/errors; deterministic suite makes no external telemetry calls. |
| NFR7.4 | Startup/configuration diagnostics | Missing or invalid configuration (e.g., `SBDC_CURSOR_SECRET`, database connection setting) fails startup with a safe message naming the key and expected form; never print the secret value. | Startup failure tests assert key name/expected form present, secret values absent, non-zero exit. |

## Constraints

- Logs never contain raw business idea text, evidence excerpts, prompts/completions, SSE cursors, credentials, or full bearer run IDs; keyed/hashed run reference is used only for correlation.
- Event observability remains the durable ordered `RunEvent` log; logs/metrics are diagnostic only and never a source of truth or user-facing progress.
- No paid observability vendor, no PII-bearing third-party transmission.

## Traceability

- NFR7 → NFR7.1, NFR7.2, NFR7.3, NFR7.4.
