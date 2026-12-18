# Functional Specification — u6-research-desk-ui

Grounded in `unit-of-work.md` (U6 definition and S1–S17 ownership), `unit-of-work-story-map.md` (U6 stories US1.1–1.6, US2.1–2.3, US3.1–3.6, US4.1–4.7), `stories.md`, `requirements.md` (FR1, FR5, FR12–FR22, NFR1/2/4/5/6/7/8), `components.md`, `contract-summary.md` (C-01/S-01, C-01/S-02, browser-storage exception), and refined-mockups (`mockups.md`, `interaction-spec.md`, `accessibility-checklist.md`, `design-system-mapping.md`).

This file is the self-contained behavioural source of truth for the UI-only Unit `u6-research-desk-ui`. It does not own runtime orchestration, evidence rules, Auditor decisions, report composition, PDF rendering, or qualification harness behaviour; it consumes those Units through the V2 contract and renders truthful states.

## 1. Scope and Actors

- **Actor:** the single project owner (founder/entrepreneur) using the chat-first Research Desk in the existing `u1-shell` React/Vite/TypeScript shell.
- **UI unit boundary:** `u1-shell/src/v2/` (client contracts, RunGateway API/SSE client, local history index, theme, privacy, reducer, S1–S17 components) and additive styles in `u1-shell/src/styles/v2.css`; entry mounted from `u1-shell/src/main.tsx`; strict CSP and no third-party scripts in `u1-shell/index.html`.
- **Backing runtime Units:** U1 RunGateway C-01/S-01/C-01/S-02, U2 plan/approval/reject/retry, U3 workers/tooling/evidence, U4 Auditor/outcome, U5 report/PDF export via U1 `POST /runs/pdf-export`.
- **Stories directly supported:** US1.1–US1.6, US2.1–US2.3, US3.1–US3.6, US4.1–US4.7 (UI-owned acceptance criteria; backend-only companion ACs are covered by U1–U5 and referenced in `traceability.json`).
- **No new capabilities:** no structural UI redesign, no new design system/framework, no dashboard grid, no settings page, no user-initiated cancellation, no P1 capabilities, no second PDF renderer.

## 2. Screen / State Model (S1–S17)

| ID | Screen / state | Primary trigger | Required UI behaviour |
|---|---|---|---|
| S1 | New research / empty hero | app load or `New research` | Left-aligned hero `Let's build your next business.` with supporting line; composer visible with Business idea (required), Objectives, Constraints, Place; sidebar brand `AI-SBDC / Research Desk`, `+ New research`, `HISTORY`, empty text `No research yet. Start with an idea above.`; hero hides once a run starts; `New research` returns here while keeping history. |
| S2 | Composer validation error | Send with empty/whitespace idea or over-limit field | Exact field-level copy below the field (`Please enter a business idea before sending.`, `Business idea must be 4,000 characters or fewer.`, `Objectives must be 1,000 characters or fewer.`, `Constraints must be 2,000 characters or fewer.`, `Place must be 200 characters or fewer.`); `aria-invalid`/`aria-describedby`; focus moves to first invalid field; all typed text preserved; no run/history row created. |
| S2A | Place required prompt | Send with valid idea but no place in field or explicit idea text | Inline prompt `Which place is this idea for? Add a place so no default market is assumed.`; focus Place field; helper `e.g. Mysuru, India`; idea/objectives/constraints preserved; composer remains place-required until non-blank place; Send continues; no run created until place supplied; never assumes default market. |
| S3 | Director planning / loading | `POST /runs` accepted | Conversation status `Building your research plan`; steps summary; detailed planning log collapsed; composer fields and Send disabled with `Building your research plan…`; no evidence/findings/report before approval. |
| S4 | Planning failed | `plan_failed` event / failed planning state | Inline alert `Could not generate a research plan - provider unavailable.` with native `Try again`; inputs preserved; no approval card/research; history row `Failed` with error and `Try again`; retry calls `POST /runs/retry` with old capability and creates a new linked run (old failed row stays immutable); never Completed. |
| S5 | Plan awaiting approval | `plan_ready` PlanPayload or restored `awaiting_approval` state | Heading `Here's the research plan I'd run for this idea.`; `Nothing has been researched yet. Your approval starts the investigation.`; dynamic tasks in sequence with capability tags; note tasks are generated not template and P1 is not automatic; native buttons `Approve plan` then `Reject plan / Revise idea`; composer disabled with `Plan awaiting your approval. Approve or reject the plan to continue.`; duplicate clicks single-flight; status `Plan awaiting approval`. |
| S6 | Plan rejected / returned composer | reject API/event or restored rejected state | Status `Rejected`; text `Plan rejected. Nothing was researched.`; no approval actions; no research/evidence; focus returns to composer; inputs remain editable; new submission creates a new run; history status `Rejected`; never `Cancelled` and no cancel UI. |
| S7 | Streaming research, tool cards, evidence | `research_started`, activity/message/tool/evidence/report events | Status `Researching`; lead copy; research activity summary visible with detailed logs collapsed; streaming assistant prose; tool cards keyed by stable `invocation_id` updating queued→running→completed/error in place, details collapsed, partial output preserved, safe retry on recoverable error, no fake percentages; evidence source title/URL/retrieved date/excerpt preview visible with raw excerpt/metadata collapsed; compact citations with descriptive accessible names; composer disabled with `Research in progress. You can start a new research run after this one finishes.` |
| S8 | Provider/network error, blocked sources, reconnect | stream drop/network error/provider tool error/source failure | Connection banner `Connection lost. Reconnecting to your research run… No duplicate run will be created.` + `Resume research`; conversation status `Reconnecting` while active; recoverable provider error alert `Research paused - could not reach the AI provider.` + `Try again`; blocked source line `N sources unavailable - reported as limitations.`; partial output/evidence retained; composer remains disabled; resume reconnects same run from last cursor and never creates a duplicate run/card/tool call. |
| S9 | Auditor bounded rework | `auditor_started`/`auditor_rework`/`auditor_completed` | Status `Auditor checking`; cycle text `Rework cycle 1 of 2` / `2 of 2`; findings with issue type/claim/required evidence; summary visible; reasoning details expandable collapsed by default; max two cycles; no unsupported claim labelled Verified; composer disabled. |
| S10 | Completed report | `report_completed` + `run_completed` outcome COMPLETED | Status `Completed`; heading `Completed` / `Outcome: COMPLETED`; four distinct sections `Verified findings`, `Estimates`, `Assumptions`, `Unknowns & limitations`; citations tied to evidence; evidence references expandable with URL/retrieval date/excerpt; technical metadata collapsed; `Export PDF` and `New research`; composer re-enabled; `Export PDF` calls `POST /runs/pdf-export` with Bearer + `report_id`; errors explicit with no false success. |
| S11 | Completed with limitations | outcome COMPLETED_WITH_LIMITATIONS | Same four sections; status `Completed with limitations`; `Outcome: COMPLETED WITH LIMITATIONS`; prominent limitations notice above Verified findings; unresolved items disclosed in sections; `Export PDF` allowed and uses same limitations report; history `Completed with limitations`. |
| S12 | Stopped with limitations + read-only evidence | `run_stopped` outcome STOPPED_WITH_LIMITATIONS | Status `Stopped with limitations`; `Outcome: STOPPED WITH LIMITATIONS`; reason sentence; unresolved gaps when available; `No final report or PDF export is produced.`; actions `Review collected evidence` (fetches `GET /runs/evidence`, renders read-only source links/dates/excerpts/gaps, no report/PDF) and `New research`; never Completed; no Export PDF. |
| S13 | Failed run | `run_failed` non-planning outcome FAILED | Status `Failed`; `Outcome: FAILED`; plain-language failure reason; no report/PDF; `Review collected evidence` when safely persisted evidence exists; `New research`; history `Failed`; never Completed. |
| S14 | History sidebar / mobile drawer / statuses | entries in local history index | Fixed 260px sidebar ≥768px; mobile top strip with `Menu` + focus-trapped drawer; exact statuses `Planning`, `Awaiting approval`, `In progress`, `Completed`, `Completed with limitations`, `Stopped with limitations`, `Failed`, `Rejected` rendered as text+icon; each row exposes accessible `Delete` action labelled `Delete research run: <label>`; failed-planning rows expose `Try again` labelled `Try again for failed planning run: <label>`; no raw run capability/ID in labels/DOM; reopen uses Bearer to fetch state/report/evidence and restores the matching screen; pending/executing reopen replays stream without duplicate work; empty text exact. |
| S15 | Delete run confirmation dialog | Delete action on history row | Modal `role="dialog" aria-modal="true"` labelled `Delete this research run?`, warning `This permanently deletes this run and its evidence, approval state, checkpoints, and stored artifacts. It cannot be undone.`, run label without ID, `Cancel` before `Delete run` in DOM, destructive not autofocused, focus trapped, Escape/Cancel returns focus to trigger; confirm sends `POST /runs/delete` with Bearer + Idempotency-Key; only HTTP 200 removes local history entry/closes dialog/announces `Research run deleted.`; failure (including 503 deletion_incomplete) keeps dialog/data and shows `Could not delete this run. Nothing was removed. Try again.`; retry reuses same Idempotency-Key. |
| S16 | First-run privacy notice modal | Send before explicit acknowledgment | Dialog labelled `Before you start`; discloses PostgreSQL server storage and external AI/public-web provider processing, retention until owner deletion and delete path; `I understand` explicit action records acknowledgment; Escape/close hides without acknowledging and returns focus to composer, but any Send reopens notice and creates no run; focus trapped; no auto-accept. |
| S17 | Global header / theme / shell | all states | Header with banner, theme native button labelled `Switch to light theme` when dark or `Switch to dark theme` when light; resolution saved `sbdc.theme` → system `prefers-color-scheme` → dark fallback; click persists preference; `data-theme` applied to document root before paint and to shell; skip link is first focusable and moves focus to composer; named landmarks; semantic tokens light/dark; WCAG 2.1 AA focus/contrast/44px targets/reduced motion/no horizontal overflow. |

## 3. Interaction Workflows

### WF-UI-1 Intake, validation, place prompt, privacy (US1.1, US4.4, FR1, FR20)
1. User edits Business idea, Objectives, Constraints, Place. All typed content is held in composer state and preserved across validation/errors/rejections.
2. Send click: if first-run privacy acknowledgment is not recorded, open S16 dialog and stop before any validation/run creation. `I understand` records acknowledgment under `sbdc.v2.privacy.ack`, closes dialog, and resumes the Send attempt. Escape/close returns focus to composer with acknowledgment unset; next Send reopens the notice.
3. Validate client-side: empty/whitespace idea, idea >4,000, objectives >1,000, constraints >2,000, place >200 produce field errors with `aria-invalid`, `aria-describedby`, `role="alert"`, focus on first invalid field, no fetch.
4. Resolve place: use typed Place if non-blank; otherwise extract an explicit `in/near/around <Place>` from the idea text and copy it into the Place field; otherwise show S2A place prompt, focus Place, preserve inputs, create no run. Never default a market.
5. Send `POST /api/v2/runs` with JSON `{idea, objectives?, constraints?, place}` and `Idempotency-Key` UUID. On 201 parse `CreateRunResponse`; store capability + safe label/status in local history index; render S3 planning; open authenticated SSE stream for the new run. On error show safe message/field errors, keep inputs, no history row. While submitting or active, Send/composer disabled and duplicate activation is ignored (single-flight).

### WF-UI-2 Planning, approval, rejection, planning retry (US1.3–US1.6, FR3–FR5)
1. Apply `planning_started`/status updates to S3; status pill/header/history show `Planning`.
2. On `plan_ready` PlanPayload: render S5 plan tasks in sequence, status `Plan awaiting approval`, history `Awaiting approval`, composer disabled.
3. `Approve plan`: single-flight `POST /runs/plan/approve` with Bearer + Idempotency-Key + `{plan_version}`; on 200 update status to `Researching`, history `In progress`, hide approval controls; duplicate click ignored while pending.
4. `Reject plan / Revise idea`: single-flight `POST /runs/plan/reject` with Bearer + Idempotency-Key; on 200 mark run terminal rejected, history `Rejected`, show `Plan rejected. Nothing was researched.`, return focus to composer, re-enable composer; no research/report/PDF.
5. On `plan_failed`: S4 alert + `Try again`; history `Failed` with `retryAllowed=true`; `Try again` calls `POST /runs/retry` with failed run Bearer + Idempotency-Key; on 201 store new capability/status Planning, preserve inputs, start SSE for new run; old failed entry remains `Failed` with `Try again` action.
6. Terminal/event restores: history `Try again` for failed-planning rows follows the same linked retry flow without mutating the failed run.

### WF-UI-3 Streaming, tools, evidence, Auditor, report/PDF (US2.1–US2.3, US3.1–US3.6, FR6/7/9–15)
1. Apply events strictly in sequence: ignore duplicate `sequence`; on gap/drop reconnect from last accepted cursor; ignore unknown event types; malformed/foreign events surface safe error and stop stream; terminal events close the stream.
2. Event mapping: `research_activity` → activity list; `message_*` → keyed assistant message prose; `tool_*` → tool card keyed `invocation_id` with status queued/running/completed/error, accumulated output, preserved error, optional safe retry calling same-run resume; `evidence_discovered` → evidence list keyed `evidence_id`; `auditor_*` → auditor state/cycle/findings; `report_section_delta` → report draft sections; `report_completed` → four-section report; `run_completed`/`run_stopped`/`run_failed` → terminal state and focus outcome heading.
3. Tool failure with source-family error increments blocked-source count and shows limitation line; provider-family error shows S8 provider alert with `Try again` (resumes same run, no duplicate run); connection drop shows reconnect banner/status `Reconnecting` with `Resume research` button.
4. Completed outcomes render four sections in fixed order with citations resolved to evidence indices and evidence details; limitations outcome shows prominent notice; Export PDF enabled only for COMPLETED/COMPLETED_WITH_LIMITATIONS with a report id, single-flight, posts report_id to `/runs/pdf-export` with Bearer + Idempotency-Key, downloads returned PDF bytes; failure shows explicit alert and never success. Stopped/failed/rejected never render Export PDF or report; stopped/failed may fetch and show read-only evidence.

### WF-UI-4 History, reopen, delete (US4.1, US4.4, US4.7, FR20–FR22)
1. History index loads from `sbdc.v2.history` (`HistoryIndex.list()`); corrupt/unavailable storage degrades sidebar to `History unavailable this session.` without breaking composer.
2. Every run event updating lifecycle/history status updates the stored entry status; labels are idea summaries (max 60 chars), never capabilities/IDs.
3. Open row: `GET /runs/state` with Bearer; for completed variants also `GET /runs/report` and best-effort `GET /runs/evidence`; for stopped/failed best-effort evidence; restore S10/S11/S12/S13/S5/S6/S3; active runs reopen stream from cursor-free start/dedupe to continue; update stored status from authoritative state. 401/404 shows safe error and does not auto-delete history entry.
4. Delete: Delete row opens S15 with focus on Cancel, focus trap, Escape/Cancel returns focus to trigger. Confirm sends `POST /runs/delete` with Bearer + Idempotency-Key; HTTP 200 removes entry from storage/state, closes dialog, closes stream if current run, announces `Research run deleted.`, moves focus to next row or `New research`; non-200/network failure keeps entry/dialog and shows exact failure copy, retry reuses Idempotency-Key.
5. `New research` closes stream, resets conversation/composer to S1 while history remains.

### WF-UI-5 Theme, shell, responsive, accessibility (US4.5, NFR6)
1. On load, resolve theme: saved `sbdc.theme` valid value → system `prefers-color-scheme` (light/dark match) → dark fallback. Apply `data-theme` on document root before content paints; update live on system change only when no saved value.
2. Theme button label reflects current applied theme (`Switch to light theme` when dark, `Switch to dark theme` when light); click toggles, persists saved value, keeps focus on button.
3. Responsive: `<768px` single column with header Menu button and focus-trapped drawer (focus first item/new research, Escape/close returns focus to Menu, 44px targets); `>=768px` fixed 260px sidebar; `>=1024px` desktop padding; no horizontal overflow; `prefers-reduced-motion` disables animations/transitions.
4. Landmarks: banner header, sidebar `Research history sidebar`, main `AI-SBDC conversation`, composer form label; skip link first focusable moves focus to composer; polite live region announces meaningful status changes only (never per-token deltas).

## 4. State Transitions (Client View State)

```mermaid
stateDiagram-v2
    [*] --> New: load / New research
    New --> Submitting: Send (privacy acknowledged, valid, place present)
    New --> ValidationError: Send (invalid) / PlaceRequired
    ValidationError --> New: edit
    PlaceRequired --> New: place supplied
    Submitting --> Planning: 201 CreateRunResponse
    Submitting --> New: create error (inputs preserved)
    Planning --> PlanAwaiting: plan_ready
    Planning --> PlanFailed: plan_failed
    PlanAwaiting --> Researching: plan_approved / Approve 200
    PlanAwaiting --> Rejected: run_rejected / Reject 200
    PlanAwaiting --> Reconnecting: stream drop
    Researching --> Reconnecting: stream drop
    Reconnecting --> Researching: replay/live event accepted
    Researching --> AuditorChecking: auditor_* / auditing
    AuditorChecking --> Researching: rework event
    AuditorChecking --> Completed: run_completed COMPLETED
    AuditorChecking --> CompletedWithLimitations: run_completed COMPLETED_WITH_LIMITATIONS
    Researching --> Completed: run_completed COMPLETED
    Researching --> CompletedWithLimitations: run_completed COMPLETED_WITH_LIMITATIONS
    Researching --> Stopped: run_stopped
    AuditorChecking --> Stopped: run_stopped
    Researching --> Failed: run_failed
    AuditorChecking --> Failed: run_failed
    PlanFailed --> Planning: Retry (new linked run)
    Completed --> Researching: new Send (terminal composer enabled)
    CompletedWithLimitations --> Researching: new Send
    Stopped --> New: New research
    Failed --> New: New research / Retry (planning failure)
    Rejected --> Researching: new Send (new run)
    Completed --> New: New research
    CompletedWithLimitations --> New: New research
```

Legend: `Reconnecting` is a presentation overlay on an active run (keeps prior lifecycle; composer remains disabled); `Stopped`, `Failed`, `Rejected`, `Completed`, `CompletedWithLimitations` are terminal for the current run; `New research` resets conversation but history remains.

## 5. Security & Privacy Behaviour

- **Capability handling:** `RunGateway` and `SseClient` attach the run capability only as `Authorization: Bearer <runId>` to the configured runtime base URL (default `/api/v2`, overridable with `VITE_SBDC_RUNTIME_BASE_URL`). Capability is never included in URLs, query strings (only opaque run-bound cursor is allowed as `cursor`/`Last-Event-ID`), request bodies, cookies, DOM text, labels, filenames, logs, or sample data.
- **Local history exception:** `HistoryIndex` persists actual capability + safe label/status/timestamps in same-origin `localStorage` (`sbdc.v2.history`, schema-validated on read, field-whitelisted on write). No provider credentials, API keys, raw `Authorization` headers, or arbitrary object fields are stored. Entries are removed only after `POST /runs/delete` returns 200. Persistent-storage XSS risk is acknowledged and mitigated by strict CSP, no third-party scripts/fonts/iframes, React escaped text rendering (no `dangerouslySetInnerHTML`/`innerHTML`), and http(s)-only source links.
- **Error safety:** server error envelopes are rendered as plain text; fallback status messages are fixed safe copy and never include stack traces, raw response text, or capability values. PDF download filenames default to `sbdc-research-report.pdf` and reject capability-bearing names.
- **Privacy disclosure:** S16 discloses PostgreSQL server-side storage, external AI/public-web processing, retention until owner deletion, and the history delete path.
- **CSP:** `index.html` sets `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self' https: http://127.0.0.1:8000 http://localhost:8000; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'`; Google Fonts links removed; Inter falls back to system fonts.

## 6. Accessibility & Responsive Behaviour

- WCAG 2.1 AA baseline: visible `2px` focus outline with `2px` offset and ≥3:1 ring contrast both themes; semantic tokens from `design-system-mapping.md` (light/dark) with measured contrast gate in `v2.css`; status always text + icon; headings descend logically with one hero h1; named landmarks; skip link first focusable; native buttons/links/details; dialogs trap Tab and handle Escape with focus return; validation focuses first invalid field; rejection focuses composer; terminal outcome focuses outcome heading; streaming never steals focus or announces every token.
- Touch targets ≥44×44px; mobile drawer width ≤88vw; no horizontal overflow (min-width 0, overflow-wrap anywhere, max-width 100% pre); reduced motion CSS disables transitions/animations/smooth scroll; 320px width usable.
- Progressive disclosure: planning/research logs, tool technical details, raw excerpts/metadata, Auditor reasoning, report metadata all inside native `<details>` collapsed by default.

## 7. Edge Cases and Handoffs

- Empty/whitespace idea and optional over-limit fields: client blocks; server 422 fields map back to field errors and place prompt when `field=place code=place_required`.
- 409 conflict on create: safe message that another run is active; no history row created.
- 503 deletion_incomplete: dialog remains, exact failure copy, same Idempotency-Key reused on retry; local capability not removed until 200.
- 401/404 on reopen or export: safe error; reopened rejected/expired capability does not fabricate data; history row not silently deleted.
- Malformed/foreign SSE event: safe error, stream closes; partial output remains; manual Resume can reconnect from cursor.
- Stopped/failed terminal: no report/PDF even if stale report data existed earlier; `run_completed`/`run_stopped`/`run_failed` terminal gate.
- Backend handoffs: runtime orchestration/evidence/Auditor/report composition/PDF renderer and their negative tests remain U1–U5; integrated AT-01–AT-10 and CI packaging remain U7.
