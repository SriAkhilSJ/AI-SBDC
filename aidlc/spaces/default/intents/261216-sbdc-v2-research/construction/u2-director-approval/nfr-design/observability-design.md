# Observability Design — u2-director-approval

Grounded in `nfr-requirements/observability-requirements.md` (NFR7.5–NFR7.8), `nfr-requirements/security-requirements.md` (NFR1.8–NFR1.12), `functional-spec.md` (WF-1–WF-6), `rules.md` (BR3.3), `contract-summary.md` (C-02/C-03/C-14, error envelope, event payload rules), and `tech-stack-decisions.md`.

## Design Summary

U2 reuses U1's structured allowlisted JSON logger, safe error envelope, and in-process metrics registry. It emits no external telemetry and adds no new required configuration. Planning/approval/rejection/retry/plan-deletion operations log only safe allowlisted fields and increment in-process counters/durations; durable `RunEvent` records are appended only through U1's `EventSink` with bounded safe payloads.

## Structured Logging Design (NFR7.5)

- **Logger:** reuse U1's `SafeLogger` (structured JSON lines, allowlist filter). U2 modules never call `print`, raw `logging` with arbitrary payloads, or string-format raw inputs/secrets.
- **Allowlisted fields:** `timestamp`, `level`, `event` (`plan_started`, `plan_validated`, `plan_ready`, `plan_persisted`, `plan_validation_failed`, `plan_failed`, `approval_recorded`, `rejection_recorded`, `retry_accepted`, `retry_refused`, `plan_deleted`, `plan_delete_failed`), `run_ref` (keyed/hashed, never raw capability), `stage` (`planning`/`approval`/`rejection`/`retry`/`plan_deletion`), `from_state`/`to_state`, `plan_version`, `task_count`, `status`, `error_code`, `duration_ms`, `route_template`.
- **Prohibited fields:** request/response bodies, idea/objectives/constraints/place text, prompts/completions, raw provider output, plan/task raw text in logs, evidence content, `Authorization`/bearer run IDs, SSE cursors, provider credentials, stack traces, internal paths, or full provider error bodies. Provider errors are mapped to allowlisted error codes before logging.
- **Redaction verification:** seeded sentinel values (fake capability, raw idea/objectives/place, prompt text, provider output, credential) run through planning/approval/error paths; captured logs are scanned to assert none appear and every record carries only allowlisted fields.

## Safe Error Handling and Recovery Guidance (NFR7.6)

- U2 raises/returns the V2 safe error envelope via U1's error helpers with allowlisted codes: `validation_error` (400/422), `unauthorized_run` (401), `not_found` (404 for non-run resources), `invalid_state` (409), `plan_version_conflict` (409), `conflict` (409 from idempotency/admission), `deletion_incomplete` (503 from coordinated delete), and provider/planning failure categories (`provider_unavailable`, `provider_timeout`, `rate_limited`) surfaced as safe planning-failure reason/terminal `plan_failed` event (not as HTTP 5xx for a created run). `plan_failed` is never placed in the HTTP error envelope; it is the terminal SSE event/RunState failure_code (consistent with contract error mapping).
- Messages are plain-language, with `retryable` and optional `recovery_action` (`retry`, `resume`, `start_new_research`, `retry_delete`, `check_configuration`) where applicable; planning failure `failure_reason` and `plan_failed` message are built from bounded safe templates (e.g., "The research plan could not be generated. Try again."), never raw model/provider text or exception strings.
- Tests assert every error path carries an allowlisted code/status and zero seeded sentinel leakage.

## In-Process Metrics and Counters (NFR7.7)

- Reuse U1's in-process `MetricsRegistry` (no external endpoint/vendor) with bounded label values only:
  - counters: `u2_planning_started`, `u2_plan_ready`, `u2_plan_failed{reason_category}`, `u2_plan_validation_failed`, `u2_approval_recorded`, `u2_rejection_recorded`, `u2_retry_accepted`, `u2_retry_refused{reason}`, `u2_plan_deleted`, `u2_plan_delete_partial_failed`, `u2_error{code}`;
  - duration observations (ms): plan validation+persist, approve/reject handler, retry handler; no raw content labels.
- Counters increment only after the corresponding durable commit/outcome so they reflect actual results. Tests assert increments/durations for representative paths and assert labels/registry contain no run IDs or raw text. No external telemetry calls exist.

## U2 Observability Boundaries and No New Configuration (NFR7.8)

- U2 emits durable events only via U1 `EventSink.append` using the exact C-01/S-02 payloads, and these authenticated SSE event payloads are the contract-required permitted content (never copied into logs, errors, metrics, or telemetry):
  - `run_created` → `StatusPayload` (`lifecycle_state`, `history_status`, optional `summary`);
  - `plan_ready` → `PlanPayload` (`lifecycle_state=awaiting_approval`, `history_status="Awaiting approval"`, `plan_version`, `tasks[]` each with `plan_task_id`, `title`, `description`, `capability` in `{market_intelligence, competitor_intelligence}`, `sequence` 1..N); tasks are validated ≤12 and bounded title ≤200/description ≤2,000 so the required payload is bounded;
  - `plan_approved` / `run_rejected` → `ApprovalPayload` (`decision`, `decided_at`, `plan_version`, `lifecycle_state` executing/rejected, `history_status` In progress/Rejected);
  - `plan_failed` → `PlanningFailedPayload` (`lifecycle_state=failed`, `history_status=Failed`, `failure_code=plan_failed`, safe `message`, `retryable`, `retry_allowed=true`).
  Raw provider output, prompts/completions, run capability, provider credentials, SSE cursors, and non-contract internal metadata are never included in these payloads or in logs/errors/metrics. Plan task title/description appear only in the contract-required `plan_ready` event delivered over the authenticated stream, never in logs, errors, or metrics.
- U2 adds no new required environment variable, secret, or telemetry configuration; U1's existing startup config validation (`SBDC_CURSOR_SECRET`, database/provider config) remains the startup gate with safe key-name-only diagnostics. U2 code must not swallow errors silently: all failure paths either return the safe envelope or record a safe log/counter.

## Tracing, Alerting, Dashboards, and SLI/SLO Position

- No distributed tracing, external alerting, or dashboards are added for U2 (single-process MVP, no paid observability budget). Existing logs/metrics are sufficient for demo diagnosis; durable `RunEvent` remains the user-facing progress source of truth.
- No production SLI/SLO is defined; path latency and failure counts are verification targets only. The allowed target claims remain in `performance-requirements.md`.

## Traceability

- NFR7.5 → structured allowlisted logging design and redaction verification.
- NFR7.6 → safe error handling and recovery guidance.
- NFR7.7 → in-process metrics and counters.
- NFR7.8 → U2 observability boundaries, safe EventSink payloads, no new configuration.
