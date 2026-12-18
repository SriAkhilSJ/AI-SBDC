# Functional Design Questions — u6-research-desk-ui

## Design Plan

- **Unit:** `u6-research-desk-ui` (U6, kind `ui`).
- **Inputs:** `unit-of-work.md` (U6 definition and S1–S17 ownership), `unit-of-work-story-map.md` (stories mapped to U6: US1.1–1.6, US2.1–2.3, US3.1–3.6, US4.1–4.7), `stories.md`, `requirements.md` (FR1, FR5, FR12–FR22, NFR1/2/4/5/6/7/8), `components.md`, `contract-summary.md` (C-01/S-01, C-01/S-02, browser-storage exception, CTA/status labels), refined-mockups (`mockups.md`, `interaction-spec.md`, `accessibility-checklist.md`, `design-system-mapping.md`), and existing `u1-shell` source/tests.
- **Outputs:** `functional-spec.md`, `frontend-components.md`, `entities.md`, `rules.md` (UI companion docs), `traceability.json` (every U6-mapped AC covered).
- **Corner sweep (Standard depth):** invalid/over-limit input; place needed but absent; privacy unacknowledged; duplicate Send/Approve/Reject/Retry/Resume/Export/Delete; SSE drop/duplicate/gap/malformed/foreign event; provider/network failure with partial output; terminal truthfulness for stopped/failed/rejected; theme saved/system/dark precedence; local history corrupt/unavailable/quota; delete partial 503; unsafe source URL XSS; keyboard/focus traps; mobile drawer no overflow; 150 KB bundle budget. Decisions settled by approved contracts/mockups are carried forward as rules/assumptions, not re-asked.

## Q1. [product] How should the V2 UI integrate with the preserved V1 `u1-shell` entry point without breaking existing V1 shell tests and without a structural redesign?

Context: `u1-shell` contains the existing V1 `App.tsx` with its own tests (`App.flow.test.tsx`, `ShellReducer.test.ts`, etc.) and bundle-budget script. U6 owns the complete V2 `ResearchDeskUI` within the same React/Vite/TypeScript/Zod package and must preserve existing tests, the existing CSS token approach, and the 150 KB gzip budget.

A. Add the V2 `ResearchDeskUI` inside `u1-shell/src/v2/` and mount it as the application entry in `main.tsx` (importing existing `styles/app.css` plus additive semantic-token `styles/v2.css`); keep legacy V1 `App.tsx` and its tests intact and passing, use local V2 Zod schemas for the C-01/S-01/S-02 contract without modifying `@sbdc/contracts`, and preserve the existing layout/component boundaries (shell, sidebar, composer, stream, result, dialogs, history) with styling refinement only. (Recommended)
B. Replace `App.tsx` and delete the V1 tests, rewriting every existing test against V2.
C. Create a separate new frontend package/framework for the V2 Research Desk.
D. Modify `u3-contracts` V1 schemas in place to carry V2 shapes.

[Answer]: A. Add V2 `ResearchDeskUI` in `u1-shell/src/v2/`, mount it from `main.tsx`, preserve legacy `App.tsx`/tests and `@sbdc/contracts`, use local V2 Zod schemas, additive semantic CSS tokens, and the existing chat-first layout boundaries. [2026-12-17T23:05:00Z, **Mode:** chat]

## Q2. [architect] How should the browser store the opaque run capability for history/reopen while honoring the contract's browser-storage exception and security controls?

Context: C-01 says the run capability is a 256-bit bearer secret that never appears in URLs/query/DOM/logs, but U6's local history index intentionally persists the actual capability for owner reopen/reconcile under explicit controls (same-origin storage only, no provider credentials/raw Authorization headers, strict CSP/no third-party scripts, safe text rendering, removal only after `POST /runs/delete` 200, sent only as `Authorization: Bearer` to the configured runtime origin).

A. Persist a whitelisted `{version: 2, entries: [{capability, label, status, createdAt, updatedAt, retryAllowed?}]}` index under same-origin `localStorage` key `sbdc.v2.history`; render only safe idea summary/status, never capability; transmit capability only via `Authorization: Bearer` to the configured runtime base URL; remove the entry only after a 200 delete response; ship strict CSP with no third-party scripts/fonts; document the persistent-storage XSS risk and cover it with negative tests. (Recommended)
B. Store the raw Authorization header and provider API key with history entries for convenience.
C. Put the run capability in the SSE URL query string so EventSource can be used directly.
D. Keep run capabilities in memory only and drop history/reopen.

[Answer]: A. Store the whitelisted capability+label+status history index in same-origin `localStorage`, never render or URL-place the capability, send it only in `Authorization: Bearer` to the runtime origin, remove entries only after delete 200, enforce strict CSP with no third-party scripts, and test persistence/reopen/delete/no-leak/XSS controls. [2026-12-17T23:06:00Z, **Mode:** chat]

## Q3. [design] Which streaming transport should the V2 client use for authenticated SSE and how should reconnect/replay/dedup behave?

Context: `EventSource` cannot attach an `Authorization` header and the capability must never appear in a URL. The contract exposes `GET /api/v2/runs/events` with `Authorization: Bearer`, opaque run-bound `id` cursor, `Last-Event-ID`/`cursor` replay, strictly monotonic `sequence`, terminal event close, duplicate ignore, and gap-triggered reconnect.

A. Use `fetch` with `Authorization: Bearer`, `Accept: text/event-stream`, optional `Last-Event-ID` header and opaque cursor query parameter (never capability), parse SSE frames, ignore duplicate/lower `sequence`, reconnect/replay from the last accepted cursor on gaps/drops with bounded auto-reconnect plus a keyboard-operable `Resume research` manual action, close on terminal events, and update tool cards/evidence/auditor/report state idempotently by stable IDs. (Recommended)
B. Use `EventSource` with the capability in the URL query string.
C. Poll `GET /runs/state` only and never stream events.
D. Reconnect by creating a new run each time.

[Answer]: A. Use authenticated fetch streaming with Bearer header only, opaque cursor replay, monotonic sequence dedupe/gap reconnect, terminal close, bounded auto-reconnect and manual Resume research, with idempotent state updates keyed by stable IDs. [2026-12-17T23:07:00Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
