# Observability Requirements — u6-research-desk-ui

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (FR12–FR14, NFR6, NFR7), `contract-summary.md` (C-01/S-02 safe bounded payloads), and `technology-stack.md`. U6 adds no third-party telemetry/analytics; user-facing status and accessibility live announcements are the UI observability surface, complementing U1's server-side structured logs.

## Requirement Summary

U6 makes meaningful state changes visible and screen-reader-announced through text + icon statuses and one polite live region, while never leaking the run capability, provider credentials, raw Authorization headers, or unbounded raw token streams into logs/telemetry/storage/sample data.

## Observability Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR7.1 | Meaningful polite live announcements | One `role="status" aria-live="polite"` region announces meaningful conversation transitions only: planning/status changes, plan awaiting approval, approval/rejection, tool queued/running/completed/error, evidence source added, Auditor cycle/completion/stop, reconnect/resume, terminal outcomes, delete success, validation/place prompts. Streaming token deltas (`message_delta`, `report_section_delta`, `tool_output_delta`) never trigger live announcements. | Reducer tests assert `live` for state transitions and undefined for deltas; UI asserts `live-region` text after delete/terminal/plan events and no per-token announcement source patterns. |
| NFR7.2 | Status text + icon visibility | Every status/outcome/tool status renders text plus icon/shape (never color alone): conversation statuses `Building your research plan`, `Plan awaiting approval`, `Researching`, `Auditor checking`, `Reconnecting`, `Completed`, `Completed with limitations`, `Stopped with limitations`, `Failed`, `Rejected`; history statuses exact FR22 labels; tool statuses `Queued`/`Running`/`Completed`/`Error`; outcome lines include full uppercase outcome text. | DOM tests assert status pill text and outcome lines for S3–S13/S14; component renders icons with `aria-hidden="true"` paired with visible text. |
| NFR7.3 | Safe client-side observability and no sensitive leakage | No console logging of capability, raw events, raw inputs, evidence content, or headers; no third-party analytics/telemetry SDK; no capability in DOM/URLs/filenames/sample data; history storage whitelists fields and excludes headers/provider credentials; errors show plain-language safe envelope/fallback copy without stack traces/internals. | `Security.test.ts` source scan; `HistoryIndex.test.ts`; `RunGateway.test.ts` error safety; UI capability-in-DOM/URL/body assertions. |
| NFR7.4 | Completion duration and report metadata visibility | When terminal RunOutcomePayload provides `completion_duration_ms`, the completed report technical metadata collapsed section exposes it (`Completion duration: N ms`) without claiming SLOs; report generated_at/report_id shown in collapsed metadata; no fake uptime/availability claims. | Reducer stores `completionDurationMs`; UI report metadata renders it when present; tests cover completion duration on completed outcome. |
| NFR7.5 | User-facing failure recovery visibility | Blocking/stream/PDF/delete errors are `role="alert"` or inline status with a plain-language explanation and recovery action (`Try again`, `Resume research`, `Review collected evidence`, `New research`); partial output/evidence stays visible. | UI tests assert provider-error, reconnect-banner, plan-failed, delete-error, pdf-error, evidence-error roles/copy/actions. |

## Constraints

- No metrics endpoint, log aggregation, or telemetry vendor is added in U6; U1 owns server-side structured logs and in-process metrics.
- Test-only assertions inspect reducer `live`/DOM instead of adding production console instrumentation.

## Traceability

- NFR7 → NFR7.1, NFR7.2, NFR7.3, NFR7.4, NFR7.5.
