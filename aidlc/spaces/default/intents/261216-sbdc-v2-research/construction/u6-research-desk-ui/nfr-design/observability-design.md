# Observability Design — u6-research-desk-ui

Grounded in `nfr-requirements/observability-requirements.md` (NFR7.1–NFR7.5), `nfr-requirements/accessibility-requirements.md`, `functional-design/functional-spec.md`, `functional-design/rules.md`, `contract-summary.md` (C-01/S-02 payloads), and `nfr-requirements/tech-stack-decisions.md`.

## Design Summary

U6's user-facing observability is status pills/text + icons, a single polite live region for meaningful transitions only, inline alerts/banners with recovery actions, collapsed technical metadata/duration, and absence of client-side sensitive logging/telemetry. No third-party analytics or console logging of capabilities/raw content is added.

## Live Announcement Design (NFR7.1)

- `<div className="v2-live-region sr-only" role="status" aria-live="polite" data-testid="live-region">{state.live}</div>` is rendered once in `ResearchDeskUI`.
- `state.live` is set only for meaningful changes:
  - Reducer: place set/asked, validation failure, submit/create failure, planning start, plan ready `Plan awaiting approval`, approval `Plan approved. Research started.`, rejection `Plan rejected. Nothing was researched.`, planning failure `Failed. Could not generate a research plan.`, reconnect `Reconnecting to your research run.`/`Resuming research.`, stream error message, tool state change `Tool <name>: <status>`, evidence added `Evidence source added.`, Auditor cycle/complete/stop, terminal outcome `<HistoryStatus>.`, evidence/PDF/delete success/failure, reopen `Opened saved research run.`, new research `New research.`.
  - Not set for token-level deltas: `message_delta`, `tool_output_delta`, `report_section_delta` do not touch `live`; `message_start`/`message_complete` also do not announce each token.
- New state transitions via `applyEvent` include `base = {reconnecting:false, streamExhausted:false}` so a live event after reconnect clears `Reconnecting` status and restores derived lifecycle status.

## Status Presentation (NFR7.2)

- `StatusPill` renders `<span role data-status=label>` with `aria-hidden="true"` icon (`✓` success, `✕` danger, `!` warn, `◌` active, `•` neutral) + visible text label. Colors reinforce but never replace text.
- Conversation statuses (`ConversationStatus`): `Building your research plan`, `Plan awaiting approval`, `Researching`, `Auditor checking`, `Reconnecting`, `Completed`, `Completed with limitations`, `Stopped with limitations`, `Failed`, `Rejected`. History statuses (`HistoryStatus`): `Planning`, `Awaiting approval`, `In progress`, `Completed`, `Completed with limitations`, `Stopped with limitations`, `Failed`, `Rejected`.
- Tool statuses: `Queued`/`Running`/`Completed`/`Error` text + icon; outcome lines include uppercase full outcome; report sections have h3 headings; limitations notice labelled `role="note"` with icon + text.

## Errors and Recovery Visibility (NFR7.5)

- Blocking/alert states use `role="alert"`: validation field errors, plan-failed alert, provider paused alert, PDF error, delete error, evidence error, action error; reconnect/banners use `role="status"`; error copy fixed/plain-language with recovery buttons `Try again`, `Resume research`, `Review collected evidence`, `New research`, `Cancel`/`Delete run`.
- Partial output/evidence stays mounted across provider/source/tool errors and reconnect; no error state masks retained content.
- Terminal metadata: report technical details `<details>` shows `Report <id> generated <timestamp>` and `Completion duration: N ms` when `completionDurationMs` provided; no uptime/availability/SLO claim.

## Privacy of Telemetry/Storage (NFR7.3)

- No `console.log`/analytics/telemetry SDK in `src/v2/**`; no logging of RunEvents/headers/capabilities/inputs/evidence.
- Storage writes are explicit and minimal: `sbdc.v2.history` whitelisted fields (capability exception + safe label/status/time), `sbdc.theme` (`light|dark`), `sbdc.v2.privacy.ack` (`1`). No cookies, no raw headers/keys.
- DOM never renders capability/run_id; safe error copy never echoes capability/raw stack; `Security.test.ts` scans source/CSP and `HistoryIndex.test.ts` asserts stored fields.

## Testing Hooks

- `data-testid` attributes on live-region, status pills, alerts/banners, tool cards/statuses, evidence, report/outcome elements, dialogs, form fields/errors, history rows/actions, theme toggle, drawer/menu. Tests assert `live-region` content, roles (`alert`/`status`/`dialog`), status/outcome text, no `%` tool progress, and absence of capability in DOM.

## Handoffs

- Server-side structured JSON logs/redaction/metrics are U1-U5-owned; U7 qualifies integrated logs/telemetry negative checks. U6 adds no public metrics endpoint or vendor integration.

## Traceability

- NFR7.1, NFR7.2, NFR7.3, NFR7.4, NFR7.5; supports NFR6.3/NFR6.6/NFR6.9.
