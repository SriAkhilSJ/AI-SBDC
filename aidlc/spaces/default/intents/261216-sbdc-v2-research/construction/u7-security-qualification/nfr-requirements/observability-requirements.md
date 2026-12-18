# Observability Requirements - u7-security-qualification

Grounded in `functional-spec.md` (WF-2, WF-4), `rules.md` (BR8.4), `requirements.md` (NFR7, NFR1), `contract-summary.md` (error envelope and redaction rules), and `nfr-requirements-questions.md` (Q1 = A). U7 adds no telemetry vendor, dashboard, or runtime log schema; it qualifies the existing allowlisted logging and safe error envelope.

## Requirement Summary

U7 verifies that integrated deterministic workflows, negative authorization/validation paths, and static configuration checks produce allowlisted structured logs and safe error envelopes with no raw capability, cursor, provider key, PDF adapter secret, raw business input, or stack trace. CI logs show deterministic job results without printing secrets. No paid observability or alerting infrastructure is introduced.

## Observability Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR7.30 | Safe log/error/output redaction qualification | Captured runtime logs during the qualification security-negative run contain only `ALLOWED_LOG_FIELDS` (`timestamp`, `level`, `event`, `run_ref`, `stage`, `step`, `transition_from`, `transition_to`, `error_code`, `duration_ms`, `event_count`, `tool_invocation_id`, `method`, `route_template`, `status`) and never include raw run capabilities, cursor secret, raw idea text, `Traceback`, or stack traces; error envelopes include allowlisted codes and plain-language messages and never echo raw input/capability; CI and documentation contain no secret values; existing `live-smoke.yml`/`live-proof.yml` remain optional and are not executed by `ci.yml`. | `test_unauthorized_capabilities_and_negative_validation_are_uniform_and_safe` log/error assertions; static CI/env secret scans in `test_security_config_ci_static.py`; existing U1 `test_observability.py` suite. |

## Constraints

- U7 reuses the existing U1 `SafeLogger`, `MetricsRegistry`, and safe error envelope; it adds no new log event schema, external telemetry SDK, metrics endpoint, or dashboard.
- Qualification assertions inspect captured in-memory streams only; CI logs show test names/results and coverage summary, never provider keys or runtime capability values.
- No production SLI/SLO or paging claim is added by U7.

## Traceability

- NFR7 -> NFR7.30.
