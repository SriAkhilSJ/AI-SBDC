# Observability Requirements — u2-director-approval

Grounded in `functional-spec.md` (WF-1–WF-6), `rules.md` (BR3.3), `requirements.md` (NFR4, NFR7, FR13, FR19), `contract-summary.md` (error envelope, timeout/retry, secret redaction, event rules), and `codekb/AI-SBDC/technology-stack.md`.

## Requirement Summary

U2 uses privacy-safe, structured, allowlisted logs and simple in-process counters/durations to observe planning, approval, rejection, retry, plan persistence, and deletion outcomes without exposing user business content, raw provider output, secrets, or full run capability IDs. No paid or third-party telemetry vendor is required or added; U1 remains the owner of durable `RunEvent` storage and the run completion duration.

## Observability Requirements

NFR7.5–NFR7.8 below are the single authoritative U2 definitions; `security-requirements.md` cross-references them without duplicating any NFR7 rows.

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR7.5 | Structured allowlisted U2 log fields | JSON logs for U2 operations carry only allowlisted fields: timestamp, level, event name, keyed/hashed run reference (never raw full run ID), stage/step (`planning`, `approval`, `rejection`, `retry`, `plan_deletion`), state transition from→to, `plan_version`, `task_count`, `error_code`, `duration_ms`, route template, status. Never log request/response bodies, idea/objectives/constraints/place text, prompts/completions, raw provider output, plan/task raw text where untrusted, evidence content, `Authorization` headers, SSE cursors, provider credentials, stack traces, or internal paths. | Log-capture tests seed sentinel input/prompt/credential/run-ID/cursor values and assert allowlisted-only fields with zero sentinel leakage; static grep/check for banned fields in U2 logging calls. |
| NFR7.6 | Safe plain-language errors and failure reasons | U2 user-facing failures use the V2 safe error envelope: stable allowlisted code, plain-language message, `retryable` flag, optional `recovery_action`, optional `fields[]`; `plan_failed` terminal reason is safe and bounded. Errors never include stack traces, internal paths, secrets, raw run IDs, raw user business input, or raw provider output. | Error-path tests assert envelope shape and zero sentinel leakage across invalid plan output, plan_version_conflict, unauthorized, invalid_state, conflict, deletion_incomplete, and provider/planning failures. |
| NFR7.7 | In-process metrics and event counters | Maintain in-process counters/durations for planning started/completed/failed, plan validation failures, approval recorded, rejection recorded, retry accepted/refused (by reason category), plan deletion completed/partial-failed, error_code frequencies, and planning/validation/persistence durations sufficient for demo qualification; no external telemetry SaaS and no raw content in metrics. | Tests assert counters increment and durations are recorded for representative U2 transitions/errors; deterministic suite makes no external telemetry calls; metrics labels contain no run IDs/raw content. |
| NFR7.8 | U2 observability boundaries and no new required configuration | U2 emits durable events only through U1's `EventSink` with safe bounded payload summaries (e.g., `plan_version`, status/outcome codes) and adds no new required startup secret or external telemetry configuration beyond U1's existing settings (`SBDC_CURSOR_SECRET`, provider gateway config). Startup/config diagnostics remain U1's safe key-name-only behavior; U2 never leaks secret values. | Application-start test with existing U1 settings succeeds without new U2 env vars; event payload tests assert safe bounded fields/no raw inputs/credentials; review confirms no new external observability dependency or secret. |

## Constraints

- Logs never contain raw business idea text, evidence excerpts, prompts/completions, raw provider output, SSE cursors, credentials, or full bearer run IDs; keyed/hashed run reference is used only for correlation.
- The durable ordered `RunEvent` log owned by U1 remains the event source of truth; U2 logs/metrics are diagnostic only and never a source of truth or user-facing progress.
- No paid observability vendor and no PII-bearing third-party transmission; no LLM prompt/completion content is exported to telemetry.

## Traceability

- NFR7 → NFR7.5, NFR7.6, NFR7.7, NFR7.8.
