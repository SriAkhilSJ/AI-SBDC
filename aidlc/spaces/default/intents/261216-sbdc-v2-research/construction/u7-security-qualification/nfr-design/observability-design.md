# Observability Design - u7-security-qualification

Grounded in `nfr-requirements/observability-requirements.md` (NFR7.30), `nfr-requirements/security-requirements.md` (NFR1.30, NFR1.31), `functional-spec.md` (WF-2), `rules.md` (BR8.4), and `nfr-design-questions.md` (Q1 = A).

## Design Summary

U7 adds no log schema, metric, dashboard, tracing, or alerting backend. It verifies the existing U1 `SafeLogger` allowlist, in-memory `MetricsRegistry`, and V2 safe error envelope through deterministic qualification assertions, and checks CI/packaging outputs for secret leakage.

## Structured Logging and Error Redaction Design (NFR7.30)

- **Allowlist verification:** during the security-negative test, `harness.logger.captured_records()` is iterated and each record's keys must be a subset of `app.observability.logging.ALLOWED_LOG_FIELDS`. The concatenated captured log blob must not contain the run capability tokens, `harness.settings.cursor_secret`, raw idea text, or `"Traceback"`. Runtime error responses for invalid create/malformed JSON/bad idempotency key must not echo raw input, capability, or stack trace; envelopes expose only allowlisted `code`/`message`/`retryable`/`fields`.
- **Log content:** U7 tests do not add runtime log calls; existing U1 logging covers startup/state transitions/errors/events/tool invocations/outcome/deletion/recovery with keyed `run_ref` and no raw input/capability/cursor/secret.
- **CI output:** workflow steps do not echo provider keys or application secrets (none are configured); generated test-only cursor secret is exported in-process for pytest only and never printed; Postgres credentials are ephemeral test credentials for the service container. Static tests reject GitHub secrets expressions and provider/PDF key variables in `ci.yml`.
- **Error transparency:** AT-03/AT-07/AT-10 assert safe 409 `invalid_state` envelopes and explicit plain-language limitation/failure text for stopped/limited runs; no report/PDF is falsely returned. AT-10 asserts blocked/private URL/IP values do not leak into worker error text, evidence, or report body.
- **Existing observability unchanged:** `services/research-runtime/app/observability/*` is not modified by U7; the existing U1 observability unit tests remain part of the full CI pytest suite.

## Tracing, Alerting, Dashboards, and SLO Position

- No tracing backend, alerting/paging vendor, dashboard, or external telemetry is added for U7; deterministic test results and GitHub Actions check statuses are the only verification surfaces.
- No production SLI/SLO is defined; local qualification run duration and AT-04 deterministic duration are evidence only.
- CI failure is the blocking "alert" surface for quality/security gate breaches; no hosted alert routing is claimed.

## Traceability

- NFR7.30 -> allowlisted log/error/output redaction qualification.
