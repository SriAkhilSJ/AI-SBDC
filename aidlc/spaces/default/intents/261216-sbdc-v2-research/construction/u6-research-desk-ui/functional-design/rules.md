# UI Presentation Rules — u6-research-desk-ui

Grounded in `requirements.md`, `stories.md`, `components.md`, `contract-summary.md`, `unit-of-work.md`, `unit-of-work-story-map.md`, and answered `functional-design-questions.md`. `u6-research-desk-ui` is a `ui` kind Unit; these numbered rules are the client presentation/validation rules implemented in `ResearchDeskReducer.ts`, `RunGateway.ts`, `SseClient.ts`, `HistoryIndex.ts`, and the S1–S17 components. Authoritative UI workflows and screen states are in `functional-spec.md` and component contracts in `frontend-components.md`.

```yaml
rules:
  - id: BR1.1
    statement: Idea is required after trimming and limited to 4,000 chars; objectives ≤1,000, constraints ≤2,000, place ≤200; errors are field-level, preserve all typed content, focus first invalid field, and create no run.
    category: validation
    applies_to: V2Composer and DeskState.fieldErrors
    trigger: Send activated with invalid/over-limit input
    logic: IF idea.trim() empty THEN show empty-idea error and focus idea; IF any field over limit THEN show field error for each; no POST /runs and no history row.
    violation_behavior: Field error role=alert, aria-invalid/aria-describedby, focus first invalid field, preserve all typed text, no run.
    source: [FR1]

  - id: BR1.2
    statement: Place is never defaulted; use typed place or explicit place in idea text, otherwise show S2A place-required prompt and focus Place, creating no run.
    category: validation
    applies_to: resolveSubmittedPlace and V2Composer place prompt
    trigger: Send with valid idea and blank place field
    logic: IF typed place nonblank THEN use it; ELSE IF idea contains explicit in/near/around place THEN copy to Place and use; ELSE show exact prompt "Which place is this idea for? Add a place so no default market is assumed.", focus Place, preserve inputs, no run.
    violation_behavior: No run created until non-blank place; never assume default market.
    source: [FR1, FR12]

  - id: BR1.3
    statement: First-run privacy acknowledgment is explicit and cannot be bypassed; closing without I understand leaves acknowledgment unset and Send reopens the notice.
    category: policy
    applies_to: PrivacyNoticeDialog and ResearchDeskUI Send flow
    trigger: Send before sbdc.v2.privacy.ack is 1
    logic: IF not acknowledged THEN open modal labelled "Before you start" with PostgreSQL/provider disclosure; Escape/close returns focus to composer with ack unset; I understand records ack, closes, returns focus and resumes Send.
    violation_behavior: No POST /runs until explicit acknowledgment; no auto-accept.
    source: [FR20]

  - id: BR1.4
    statement: One active run per conversation and single-flight commands; composer fields and Send disabled while submitting/active; duplicate Send/Approve/Reject/Retry/Resume/Export/Delete activation is ignored.
    category: constraint
    applies_to: ResearchDeskUI handlers, reducer pending flags, V2Composer
    trigger: Run in submitting/planning/awaiting_approval/executing/auditing/reworking/reconnecting or command in flight
    logic: IF active THEN disable composer + Send and show explanation; guard command handlers with in-flight refs/pending state so repeated clicks issue at most one request; one active run per conversation.
    violation_behavior: No duplicate run/command/tool/card; composer re-enables only on terminal outcome or rejection.
    source: [FR12, FR17]

  - id: BR1.5
    statement: Conversation and history status vocabularies are exact and distinct; status uses text + icon, never color alone; terminal outcomes are never mislabelled Completed.
    category: policy
    applies_to: StatusPill, V2Conversation, HistoryList
    trigger: Lifecycle/event/history status change
    logic: Map submitted/planning→Building your research plan (history Planning), awaiting_approval→Plan awaiting approval, executing→Researching, auditing/reworking→Auditor checking (history In progress), reconnecting overlay→Reconnecting, terminal statuses exact Completed/Completed with limitations/Stopped with limitations/Failed/Rejected (history exact labels).
    violation_behavior: No color-only status; stopped/failed/rejected never show Completed or report/PDF.
    source: [FR12, FR21, FR22]

  - id: BR1.6
    statement: Plan approval is required before research; Approve sends plan_version and is idempotent; Reject marks Rejected, executes no research, focuses composer, and offers no cancel/same-run re-plan.
    category: policy
    applies_to: PlanBlock and approve/reject handlers
    trigger: plan_ready / awaiting_approval state
    logic: Show dynamic tasks, note generated-not-template and no automatic P1; Approve POST /runs/plan/approve with Bearer+Idempotency-Key+plan_version; Reject POST /runs/plan/reject; on reject show "Plan rejected. Nothing was researched.", focus composer, preserve inputs, history Rejected.
    violation_behavior: No research before approval; no cancel UI; no same-run re-plan.
    source: [FR4, FR5]

  - id: BR1.7
    statement: Planning failure is terminal Failed with plain-language error and safe Try again creating a new linked run while preserving inputs; failed attempt stays immutable and never shows approval/report/PDF.
    category: policy
    applies_to: PlanFailedAlert, history Try again, retry handler
    trigger: plan_failed event or history failed-planning row action
    logic: Show alert "Could not generate a research plan - provider unavailable." + Try again; POST /runs/retry with failed capability Bearer+Idempotency-Key; on 201 store new capability/status Planning, preserve inputs, start new SSE; old failed entry remains Failed with Try again.
    violation_behavior: No approval card/research/report/PDF on failed attempt; never Completed.
    source: [FR3, FR22]

  - id: BR1.8
    statement: SSE client authenticates only with Authorization Bearer, ignores duplicate sequence, reconnects/replays from last accepted opaque cursor on drop/gap, ignores unknown event types, validates run_id/schema, closes on terminal events, and never places capability in URL.
    category: policy
    applies_to: SseClient and startStream
    trigger: SSE connect/frame/drop/gap/terminal
    logic: fetch GET /runs/events with Accept text/event-stream + Authorization Bearer (+ Last-Event-ID/cursor query only opaque cursor); ignore sequence ≤ last; gap triggers reconnect from last cursor; bounded auto-reconnect then manual Resume; terminal closes; malformed/foreign stops stream with safe error.
    violation_behavior: No capability in URL; no duplicate cards/sections; no duplicate run created on reconnect.
    source: [FR2, FR13, FR17]

  - id: BR1.9
    statement: Tool cards are keyed by stable invocation_id, update queued→running→completed/error in place, preserve partial output and recoverable retry, collapse technical details, and never show fake percentages.
    category: display
    applies_to: ToolCards and reducer tool events
    trigger: tool_queued/tool_started/tool_output_delta/tool_completed/tool_failed
    logic: Upsert by invocation_id; append output deltas; set status/summary; preserve error {code,message,retryable}; retry button only when error.retryable and calls same-run resume; details in native collapsed details; no % text.
    violation_behavior: No duplicate cards; no fabricated progress/percentages; partial output preserved.
    source: [FR13, FR14]

  - id: BR1.10
    statement: Evidence shows http(s)-only clickable source link, retrieval date, excerpt preview with raw excerpt/metadata collapsed; unsafe URLs are never clickable; all text is escaped through React text nodes.
    category: display
    applies_to: EvidenceList, safeExternalUrl, V2Conversation
    trigger: evidence_discovered / evidence fetch / report evidence details
    logic: Deduplicate evidence by evidence_id; render link anchor only when URL parses as http/https with target _blank rel noopener noreferrer and descriptive aria-label; otherwise render "Source link unavailable"; raw excerpt/metadata inside details; conflict status explicit.
    violation_behavior: javascript:/data:/vbscript: never become anchors; no HTML injection; no fabricated evidence.
    source: [FR7, FR8, FR19]

  - id: BR1.11
    statement: Auditor status shows bounded cycle count 1 of 2 / 2 of 2, findings and collapsed reasoning; no third cycle UI; unsupported claims never shown as Verified.
    category: policy
    applies_to: AuditorBlock and auditor event reducer
    trigger: auditor_started/auditor_rework/auditor_completed
    logic: Store cycle 0..2, max_cycles 2, state, summary, findings; render cycle text and findings; details collapsed; no cycle >2; no Verified label on unsupported findings.
    violation_behavior: No third cycle; no unsupported Verified claim; no focus steal during automatic rework.
    source: [FR9]

  - id: BR1.12
    statement: Completed outcomes show four separated sections with citations/evidence details; Completed with limitations adds prominent limitations notice; Export PDF only for completed/completed-with-limitations via POST /runs/pdf-export with Bearer+report_id and explicit errors.
    category: policy
    applies_to: ReportViewBlock, export handler
    trigger: report_completed/run_completed or restored report state
    logic: Render sections in fixed order Verified findings, Estimates, Assumptions, Unknowns & limitations; citations link to evidence; limitations outcome shows outcome line + notice above sections; Export PDF enabled only when eligible and report id exists; failure alert "Could not export the PDF. Nothing was downloaded. Try again."; success status only after response application/pdf saved with safe filename.
    violation_behavior: No false success; no Export PDF on stopped/failed/rejected; no second renderer.
    source: [FR10, FR11, FR15]

  - id: BR1.13
    statement: Stopped with limitations and Failed show reason/gaps, offer Review collected evidence read-only when evidence exists and New research, and never show report/Export PDF/Completed labels.
    category: policy
    applies_to: StoppedOutcome, FailedOutcome, ReadOnlyEvidence
    trigger: run_stopped / run_failed
    logic: Set terminal truth, outcome line uppercase, reason text, no report/PDF; Review collected evidence calls GET /runs/evidence with Bearer and renders read-only source link/date/excerpt/gaps or error; New research resets to S1.
    violation_behavior: Never Completed; no report/PDF; no fabricated evidence; failed planning uses S4 Try again instead of general failed.
    source: [FR10, FR21, FR22]

  - id: BR1.14
    statement: History sidebar/drawer lists exact statuses, labels by idea summary never raw capability/ID, supports reopen via Bearer, failed-planning Try again, safe Delete dialog, deletion only after HTTP 200, and keeps data on failure.
    category: policy
    applies_to: V2Shell, HistoryIndex, DeleteRunDialog, handlers
    trigger: history load/open/delete
    logic: Load same-origin HISTORY_KEY schema-validated entries; row shows label + status pill; open calls GET /runs/state/report/evidence with Bearer and restores screen, active runs replay stream; Delete opens modal focus Cancel with trap/Escape return; confirm POST /runs/delete with Bearer+Idempotency-Key; only 200 removes entry/closes/announces "Research run deleted."; failure shows "Could not delete this run. Nothing was removed. Try again." and reuses same key.
    violation_behavior: Capability never rendered; failure keeps dialog/entry/capability; corrupt storage degrades sidebar only.
    source: [FR20, FR21, FR22]

  - id: BR1.15
    statement: HistoryIndex stores actual capability only in same-origin localStorage with whitelisted fields; no provider credentials/raw Authorization headers; entry removed only after delete 200; CSP strict/no third-party scripts; no HTML injection sinks.
    category: authorization
    applies_to: HistoryIndex, RunGateway, index.html, src/v2
    trigger: history persist, storage read, API/SSE requests, page load
    logic: Whitelist capability,label,status,createdAt,updatedAt,retryAllowed; validate with Zod on read; attach capability only as Authorization Bearer to runtime base URL; create-run no auth; CSP meta with self scripts/styles/no frames/objects; no dangerouslySetInnerHTML/innerHTML; errors fixed safe copy without capability.
    violation_behavior: No secrets/headers in storage; no capability in URL/DOM/logs/samples; corrupt/unknown storage rejected safely.
    source: [FR2, FR19, NFR1]

  - id: BR1.16
    statement: Theme resolves saved sbdc.theme → system prefers-color-scheme → dark fallback, applies data-theme before paint, persists toggle, and labels button Switch to light theme / Switch to dark theme.
    category: policy
    applies_to: theme.ts, ThemeToggleButton, html[data-theme] tokens
    trigger: app load/toggle/system change
    logic: IF saved valid use it; ELSE IF system matches light/dark use it; ELSE dark; apply data-theme to document root; toggle writes saved value, applies, keeps focus; label reflects current theme.
    violation_behavior: No flash/stale theme; no extra settings page/theme control.
    source: [FR12, NFR6]

  - id: BR1.17
    statement: WCAG 2.1 AA baseline includes skip link first focusable, named landmarks, keyboard operation, visible focus, dialog/drawer focus trap and return, polite live region only for meaningful status, reduced motion, 44px targets, no horizontal overflow, no token-by-token announcements.
    category: policy
    applies_to: V2Shell, V2Dialogs, focus.ts, v2.css, reducer live field
    trigger: all states S1–S17
    logic: Skip link focuses composer; landmarks header/sidebar/main/form; trapTabKey wraps dialogs/drawer; Escape closes and restores trigger/composer; reducer live set only for meaningful transitions not deltas; CSS semantic token contrast, min 44px targets, overflow-wrap/min-width 0, reduced-motion media query; native details collapsed.
    violation_behavior: No keyboard traps outside modal/drawer; no focus steal while streaming; no removed focus outline; no color-only status.
    source: [NFR6]

  - id: BR1.18
    statement: Preserve existing React/Vite/TS/Zod shell and 150 KB gzip u1-shell bundle budget; no new framework/design system/dashboard; legacy V1 tests remain green and bundle gate remains failing CI gate.
    category: constraint
    applies_to: u1-shell source, build scripts, package config
    trigger: build/test/CI
    logic: Mount V2 ResearchDeskUI from main.tsx preserving App.tsx/tests and app.css; additive v2.css tokens; local V2 Zod schemas without changing @sbdc/contracts; vite build then assert-bundle-budget.mjs must pass ≤153,600 bytes gzip; thresholds/configs not weakened.
    violation_behavior: Build/budget failure blocks merge; no structural redesign/new framework/dashboard.
    source: [FR12, NFR8]
```

## Rules Summary Table

| Rule | Category | Summary | Source |
|---|---|---|---|
| BR1.1 | validation | Field-level composer validation, preserve input, focus first invalid, no run | FR1 |
| BR1.2 | validation | Place never defaulted; S2A prompt/focus unless supplied/extracted | FR1, FR12 |
| BR1.3 | policy | Explicit first-run privacy acknowledgment; escape reopens on Send | FR20 |
| BR1.4 | constraint | One active run; single-flight actions; disabled composer | FR12, FR17 |
| BR1.5 | policy | Exact status vocabulary text+icon; truthful terminal labels | FR12, FR21, FR22 |
| BR1.6 | policy | Approve/reject flow, focus return, no cancel/same-run re-plan | FR4, FR5 |
| BR1.7 | policy | Planning failure + linked retry, immutable failed attempt | FR3, FR22 |
| BR1.8 | policy | Authenticated SSE, cursor replay, dedupe/gap terminal close | FR2, FR13, FR17 |
| BR1.9 | display | Stable tool cards, no fake percentages, collapsed details | FR13, FR14 |
| BR1.10 | display | Safe http(s)-only evidence links, collapsed raw metadata | FR7, FR8, FR19 |
| BR1.11 | policy | Auditor bounded cycles/findings/collapsed reasoning | FR9 |
| BR1.12 | policy | Four-section report, limitations notice, eligible PDF export only | FR10, FR11, FR15 |
| BR1.13 | policy | Stopped/failed read-only evidence, no report/PDF | FR10, FR21, FR22 |
| BR1.14 | policy | History statuses/reopen/delete dialog and 200-only removal | FR20, FR21, FR22 |
| BR1.15 | authorization | Capability exception storage, CSP, no XSS sinks, minimal auth transmission | FR2, FR19, NFR1 |
| BR1.16 | policy | Theme precedence/persistence/labels | FR12, NFR6 |
| BR1.17 | policy | Accessibility/keyboard/focus/live region/responsive/reduced motion | NFR6 |
| BR1.18 | constraint | Preserve stack/legacy tests/150 KB bundle gate | FR12, NFR8 |
