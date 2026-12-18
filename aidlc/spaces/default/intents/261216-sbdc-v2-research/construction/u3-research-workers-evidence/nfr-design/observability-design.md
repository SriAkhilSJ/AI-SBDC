# Observability Design — u3-research-workers-evidence

Grounded in `nfr-requirements/observability-requirements.md` (NFR7.9–NFR7.13), `nfr-requirements/security-requirements.md` (NFR1.13–NFR1.17), `functional-spec.md` (WF-1–WF-7), `rules.md` (BR1.4, BR1.5, BR3.1, BR3.3), `contract-summary.md` (C-01/S-02 payloads, error envelope, redaction), and `nfr-design-questions.md` (Q1 = A).

## Design Summary

U3 reuses U1's structured allowlisted JSON logger, safe error envelope/messages, and in-process metrics helpers; it emits no external telemetry and adds no new required configuration. Worker/tool/evidence/claim/rework/deletion operations log only allowlisted safe fields and increment bounded-label in-process counters/durations; durable `RunEvent` records are appended only through U1 EventSink with exact C-01/S-02 payloads committed atomically with U3 writes.

## Structured Logging Design (NFR7.9, NFR1.16)

- **Logger:** reuse U1 SafeLogger/helper; U3 modules never `print` raw payloads or string-format raw inputs/secrets/source content.
- **Allowlisted fields:** timestamp, level, `event` (`worker_task_started`, `worker_task_completed`, `worker_task_partial`, `worker_task_error`, `tool_invocation_updated`, `evidence_registered`, `evidence_deduplicated`, `evidence_conflict_recorded`, `claim_proposed`, `claim_verification_changed`, `rework_decisions_applied`, `source_limitation_recorded`, `u3_deletion_completed`, `u3_deletion_partial_failed`), hashed/keyed `run_ref` (never raw capability), stage (`worker_dispatch`/`web_tool`/`evidence_registry`/`claim_rework`/`u3_deletion`), capability, tool_name, status codes, counts (evidence/claim/link/tool), `error_code`, `duration_ms`, route template/status if applicable.
- **Prohibited fields:** request/response bodies, idea/objectives/constraints/place text, prompts/completions, raw provider output, raw source excerpts/page content, evidence content, Authorization/bearer run IDs, SSE cursors, provider credentials, stack traces, internal paths, private target URLs, full raw provider error bodies.
- **Redaction verification:** seeded sentinel capability/cursor/API key/raw input/prompt/page-injection/source excerpt values run through worker/tool/evidence/rework/error paths; captured logs scanned to assert zero sentinels and allowlisted-only fields.

## Safe Error Handling and Recovery Guidance (NFR7.10)

- **Allowlisted codes/messages:** `source_blocked` ("A source could not be accessed safely."), `source_timeout` ("A source did not respond in time."), `provider_unavailable` ("The source is temporarily unavailable." / "The AI provider is currently unavailable."), `provider_timeout` ("The AI provider did not respond in time."), `rate_limited` ("The AI provider is rate limiting requests."), `validation_error` ("The request is invalid."), `internal_error`; tool errors carry `{code, message, retryable}`; execution/limitation text is safe deduplicated ≤500 chars; private target URLs never included.
- **Rework failures:** malformed/non-JSON/missing-list model output raises safe `PlanOutputError`; provider transport failure raises `ProviderCallError`; U1 maps to safe terminal failure envelope/events without raw model output; both write no claim updates.
- **Redaction verification:** error/limitation-path tests assert safe codes/messages and zero sentinel leakage across blocked/timeout/rate-limit/provider/malformed/validation/deletion paths.

## In-Process Metrics and Counters (NFR7.11)

- Reuse U1 in-process MetricsRegistry-style counters/durations with bounded allowlisted labels only:
  - counters: `u3_worker_tasks_started`, `u3_worker_tasks_completed`, `u3_worker_tasks_partial`, `u3_worker_tasks_error` by capability; `u3_tool_invocations_queued/completed/error` by tool_name; `u3_web_retries_exhausted` by error_code; `u3_provider_calls_succeeded/failed` by code; `u3_evidence_registered/deduplicated/conflicting`; `u3_claims_proposed/verified/partially_supported/unsupported`; `u3_rework_decisions_applied`; `u3_source_limitations` by code; `u3_deletion_completed`, `u3_deletion_partial_failed`; `u3_error` by code.
  - duration observations (ms): local evidence registration/dedup, claim link/verification, tool/execution update, rework update, deletion category; monotonic clock; no raw content labels.
- Counters increment only after corresponding outcome/commit; tests assert increments/durations for representative paths and labels contain no run IDs/raw content; no external telemetry calls.

## U3 Observability Boundaries and No New Configuration (NFR7.12, NFR7.13)

- **EventSink payloads:** U3 emits durable events only via U1 `EventSink.append` (with additive `conn` shared transaction context per contract_extensions) using exact C-01/S-02 payload types:
  - `research_activity` → `ResearchActivityPayload` (`stage` capability name, safe `summary`, `status` completed/error);
  - `tool_queued`/`tool_started`/`tool_output_delta`/`tool_completed`/`tool_failed` → `ToolPayload` (`invocation_id`, `tool_name`, `status`, optional bounded `summary` ≤500 in event, `output_delta` ≤500, safe `error` `{code,message,retryable}`); `tool_invocation_id` equals `invocation_id`;
  - `evidence_discovered` → `EvidencePayload` (`evidence_id`, `source_url`, `source_title`, `retrieved_at`, `excerpt`, `conflict_status`).
  Raw excerpts/metadata beyond these permitted fields, prompts/completions, run capability, credentials, SSE cursors, and non-contract internal metadata never appear in events; events are not copied into logs/metrics/telemetry.
- **Content boundary:** contract-required EvidencePayload/ToolPayload fields appear only in authenticated EventSink/API responses; evidence read views (`GET /runs/evidence` via `getEvidenceItems` additive C-05 extension) may include `raw_excerpt`/`metadata`; logs/errors/metrics/worker summary repr never include content—worker execution rows store evidence IDs only, fetch ToolInvocation summary stores bounded pointer `evidence_id=...;final_url=...`, search summary bounded compact URLs/titles ≤4,000 chars.
- **No new config:** U3 adds no required env var/secret/telemetry config beyond U1 (`SBDC_DATABASE_URL`, `SBDC_CURSOR_SECRET`, provider/web config); startup uses existing U1 config validation; U3 code never swallows errors silently (failure paths return safe envelope/limitation or log safe code/counter).

## Tracing, Alerting, Dashboards, and SLI/SLO Position

- No distributed tracing, external alerting, dashboards, or metrics backend added (single-process MVP, no paid observability budget). Existing U1 structured logs/in-process metrics cover demo diagnosis; durable RunEvent remains user-facing progress source of truth.
- No production SLI/SLO defined; targets in `performance-requirements.md` are verification gates only.

## Traceability

- NFR7.9 → structured allowlisted logs/redaction verification.
- NFR7.10 → safe errors/limitations/rework failure handling.
- NFR7.11 → in-process counters/durations.
- NFR7.12 → EventSink payload boundary/shared transaction context/no new config.
- NFR7.13 → contract-required event/evidence content boundary.
