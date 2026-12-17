# Interaction Specification

Grounded in `wireframes.md`, `user-flow.md`, `stories.md`, `requirements.md`, `team-practices.md`, `design-system-mapping.md`, `mockups.md`, and `accessibility-checklist.md`. Component specifications follow the component-specification template.

## 1. Global Interaction Rules

- **Single continuous conversation:** all interaction happens inline in the Research Desk conversation. No separate research dashboard, no navigation away from the active conversation, no centered narrow column. Hero appears only for empty/new research and is hidden once a conversation starts.
- **Single-flight actions:** `Send`, `Approve plan`, `Reject plan / Revise idea`, `Try again`, `Resume research`, `Export PDF`, and `Delete run` ignore duplicate activation while pending and never create duplicate runs, executions, tool calls, or cards. Repeated requests are idempotent or safely rejected.
- **One active run per conversation:** while a run is planning, awaiting approval, researching, auditing, or reconnecting, the composer fields and `Send` are disabled with explanatory text; only after a terminal outcome does the composer re-enable for a new research run. This prevents accidental concurrent execution in the single-conversation MVP.
- **State truthfulness:** UI shows real backend states/events; never simulates progress or fake percentages. Research is not marked complete until a terminal event; `Stopped with limitations` and `Failed` never show report/PDF actions or `Completed` labels.
- **Progressive disclosure defaults:** research activity summary visible with detailed logs collapsed; evidence source link, retrieval date, excerpt preview visible with raw excerpt/technical metadata collapsed; Auditor summary visible with reasoning details expandable. Use native `<details>/<summary>` or buttons with `aria-expanded` and Enter/Space keyboard support.
- **Focus rules:** sending keeps focus predictable; validation moves focus to first invalid field; blocking errors receive focus/alert announcement; plan rejection returns focus to composer; terminal outcome moves focus to outcome heading or announces via live region; dialogs trap focus and return it to their trigger on close; streaming deltas never steal focus or re-announce every token.
- **Live announcements:** one polite status region announces meaningful conversation state changes only (`Building your research plan`, `Plan awaiting approval`, `Researching`, `Auditor checking`, `Reconnecting`, tool queued/running/completed/error, reconnect/resume, Auditor cycle count, and exact terminal outcome). History status updates use separate labels (`Planning`, `Awaiting approval`, `In progress`, `Completed`, `Completed with limitations`, `Stopped with limitations`, `Failed`, `Rejected`). Blocking errors use an inline alert region; no token-by-token announcements.
- **Theme:** one header button toggles between `Switch to light theme` and `Switch to dark theme`; resolution saved preference → system `prefers-color-scheme` → dark fallback; preference stored in `localStorage` key `sbdc.theme`; no settings page or additional theme control.
- **Privacy of identifiers:** full run IDs/bearer tokens never appear in visible labels, sample data, logs, or telemetry; UI labels runs with idea summary/date/status.
- **Keyboard map:** Tab/Shift+Tab navigates visible controls in DOM order; Enter/Space activates buttons; Escape closes drawers/dialogs and returns focus to trigger; native details toggles via Enter/Space; no keyboard traps; skip link is first focusable element.

## 2. Component Specifications

## ResearchDeskShell

| Field | Value |
|---|---|
| Component | `ResearchDeskShell` |
| Description | Existing Research Desk layout shell containing minimal sidebar, conversation main region, and bottom composer |
| Category | layout |

### States

| State | Description | Trigger |
|---|---|---|
| default | Full-height flex layout; sidebar + main + composer | app load |
| mobile-drawer-open | Sidebar drawer visible over single-column conversation | Menu button on mobile |
| light-theme / dark-theme | Semantic tokens applied via `data-theme` | preference/system/resolution |
| reduced-motion | Shimmer/smooth scrolling/transitions disabled | `prefers-reduced-motion: reduce` |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| children/slots | React nodes | yes | — | Sidebar content, main conversation, composer |
| theme | `light \| dark` | no | resolved preference | Applied `data-theme` value |
| drawerOpen | boolean | no | false | Mobile drawer visibility |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (320–767px) | Single-column stacked conversation; sidebar hidden behind `Menu` drawer/top strip; no horizontal overflow; 44px targets |
| tablet (768–1023px) | Fixed 260px sidebar (existing desktop behavior); history visible and reachable; conversation gets 24px padding |
| desktop (1024–1439px) | Expanded minimal 260px sidebar; 32px conversation padding; full-width left-aligned conversation |
| large desktop (1440px+) | Same structure with comfortable padding; avoid a new dashboard grid |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Banner header, complementary sidebar `aria-label="Research history sidebar"`, main `aria-label="AI-SBDC conversation"` |
| Keyboard interaction | Skip link to composer first; logical DOM/tab order; no focus traps except open dialogs/drawer |
| Label / aria-label | Named landmarks as above |
| Contrast ratio | WCAG AA semantic tokens in both themes (`4.5:1` text, `3:1` large/UI) |
| Screen reader | Landmark names and heading order announced logically |
| Focus management | Drawer/dialog focus trap; return focus on close; no focus steal during stream |

### Usage Example

```jsx
<ResearchDeskShell theme={theme} drawerOpen={drawerOpen}>
  <ResearchSidebar runs={runs} onNew={startNew} onOpen={openRun} />
  <main aria-label="AI-SBDC conversation">...</main>
  <Composer ... />
</ResearchDeskShell>
```

## ResearchSidebar

| Field | Value |
|---|---|
| Component | `ResearchSidebar` |
| Description | Minimal navigation and research history sidebar (plus mobile drawer content) |
| Category | navigation |

### States

| State | Description | Trigger |
|---|---|---|
| empty | "No research yet. Start with an idea above." | no runs |
| populated | `HISTORY` heading with run rows showing idea summary + status | runs exist |
| active-run | Current run row indicated with text/icon + `aria-current="true"` | run open/active |
| drawer-closed / open | Mobile drawer hidden or open with focus trapped | Menu button |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| runs | RunSummary[] | yes | `[]` | `{ label, status, updatedAt }` without raw run ID display |
| activeRunLabel | string | no | — | Label of open run |
| onNewResearch | function | yes | — | Returns to empty hero S1 |
| onOpenRun | function | yes | — | Reopens run by stored capability |
| onDeleteRun | function | yes | — | Opens Delete dialog for a run |
| mobileOpen | boolean | no | false | Mobile drawer visibility |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Replaced by top strip/menu; drawer overlay with focus trap and focus-return |
| tablet (768–1023px) | Fixed 260px sidebar; history rows wrap gracefully; no collapse control |
| desktop (≥1024px) | 260px visible minimal sidebar; only brand, New research, HISTORY |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `<nav>` or `<aside aria-label="Research history sidebar">`; list semantics for history |
| Keyboard interaction | `+ New research` first; each row/action tabbable; Menu trigger opens drawer; Escape closes and returns focus |
| Label / aria-label | `New research`, per-run `Delete` button labelled with run summary (e.g. `Delete research run: protein snacks idea`) |
| Contrast ratio | WCAG AA text/borders/status pills in both themes |
| Screen reader | Run label + status read as text; no raw IDs |
| Focus management | On drawer open focus first item; on close focus `Menu` trigger; no focus loss after deletion |

### Usage Example

```jsx
<ResearchSidebar runs={runs} onNewResearch={startNew}
  onOpenRun={openRun} onDeleteRun={askDelete} mobileOpen={open} />
```

## HistoryItem (inside ResearchSidebar)

| Field | Value |
|---|---|
| Component | `HistoryItem` |
| Description | One research history row with idea summary, status text/icon, reopen target, and accessible Delete action |
| Category | navigation / display |

### States

| State | Description | Trigger |
|---|---|---|
| default | Idea label + status text | run exists |
| hover | Subtle surface/border emphasis on pointer | pointer over row |
| focus | Visible focus ring + Delete action visible | keyboard focus |
| selected | Active row highlight + `aria-current="true"` | current conversation |
| non-terminal | Status `Planning`, `Awaiting approval`, or `In progress`, row reopenable | run active/pending |
| terminal | `Completed`, `Completed with limitations`, `Stopped with limitations`, `Failed`, or `Rejected` | run ended |
| failed-planning | Status `Failed` with error text and `Try again`; new planning attempt links to failed attempt using preserved idea/objectives/constraints/place and never restarts/mutates the failed run | planning failure |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| label | string | yes | — | Idea summary/date; never raw run ID |
| status | enum | yes | — | Lifecycle/history status |
| current | boolean | no | false | Active conversation marker |
| onOpen | function | yes | — | Reopen read-only/current run view |
| onDelete | function | yes | — | Open Delete confirmation dialog |
| onRetryPlanning | function | no | — | Required for failed-planning rows: creates a new planning attempt linked to the failed attempt with preserved inputs; never restarts or mutates the failed run |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Full-width drawer row; 44px min height; summary wraps; actions reachable by touch |
| tablet (768–1023px) | Compact row; actions reachable by Tab/touch without hover |
| desktop (≥1024px) | Row with inline actions visible on hover/focus; status text visible always |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | List item/button semantics; status pill is text + icon |
| Keyboard interaction | Enter/Space opens row; Delete action Tab-reachable and Enter/Space activates; failed-planning row exposes Tab-reachable `Try again` that starts a new linked planning attempt |
| Label / aria-label | `Open research run: <label> — <status>`; `Delete research run: <label>`; failed-planning retry `Try again for failed planning run: <label>` |
| Contrast ratio | Status text meets AA; never color-only |
| Screen reader | Announces label + status; status changes via polite region |
| Focus management | Focus preserved on row after dialog cancel; next logical row focused or New research after deletion |

### Usage Example

```jsx
<HistoryItem label="Protein snacks idea · 16 Dec" status="In progress"
  onOpen={() => openRun(run)} onDelete={() => askDelete(run)}
  onRetryPlanning={status === 'Failed' ? () => retryPlanning(run) : undefined} />
```

## ThemeToggleButton

| Field | Value |
|---|---|
| Component | `ThemeToggleButton` |
| Description | Single native header button cycling light/dark preference with persistence and resolution labels |
| Category | input / navigation |

### States

| State | Description | Trigger |
|---|---|---|
| default-light-label | Accessible name `Switch to light theme` when currently dark | theme = dark |
| default-dark-label | Accessible name `Switch to dark theme` when currently light | theme = light |
| focus | Visible focus ring | Tab/click |
| hover/pressed | Subtle accent feedback | pointer/active |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| theme | `light \| dark` | yes | resolved theme | Current applied theme |
| onToggle | function | yes | — | Toggle/write saved preference and apply theme |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Native button in header/top strip; 44px min hit area |
| tablet / desktop / large | Native button in conversation header right side; label shown or accessible name available |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Native `<button type="button">` |
| Keyboard interaction | Tab to focus; Enter/Space toggles |
| Label / aria-label | `Switch to light theme` / `Switch to dark theme` matching current state |
| Contrast ratio | Text/icon and focus ring ≥3:1 in both themes |
| Screen reader | Name change announced; status not color-only |
| Focus management | Focus remains on button after toggle |

### Usage Example

```jsx
<ThemeToggleButton theme={theme} onToggle={toggleTheme} />
```

## EmptyHero

| Field | Value |
|---|---|
| Component | `EmptyHero` |
| Description | New/empty research greeting with "Let's build your next business." and supporting line |
| Category | display |

### States

| State | Description | Trigger |
|---|---|---|
| visible | `h1` hero + supporting line shown | new/empty research |
| hidden | Removed from view | conversation started |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| title | string | no | `Let's build your next business.` | h1 hero text |
| subtitle | string | no | `Tell me your idea. I'll investigate the opportunity, gather evidence and challenge the assumptions.` | Supporting line |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | 28px/1.2 h1, left-aligned, full width padding |
| tablet/desktop/large | 32px/1.15 h1, left-aligned; prose block may cap near 760px |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Heading `h1`; no artificial landmark |
| Keyboard interaction | Non-interactive; skip link targets composer |
| Label / aria-label | Visible heading/subtitle text |
| Contrast ratio | AA text contrast in both themes |
| Screen reader | Single h1; not re-announced after conversation starts |
| Focus management | None (composer is entry point) |

### Usage Example

```jsx
<EmptyHero />
```

## Composer

| Field | Value |
|---|---|
| Component | `Composer` |
| Description | Bottom-anchored form capturing idea, objectives, constraints, place and Send action |
| Category | input / form |

### States

| State | Description | Trigger |
|---|---|---|
| default | Empty fields/placeholders, Send enabled when idea valid | new/idle |
| typing | Preserves all input; no hero changes until Send | user input |
| place-required | Inline prompt "Which place is this idea for? Add a place so no default market is assumed."; Place field focused; idea/objectives/constraints preserved; no run created | submit when place is needed and missing |
| invalid | Field-level error text, `aria-invalid`, content preserved, no run created | empty/whitespace/over-limit submit |
| submitting | Send disabled/busy indicator; duplicate disabled | valid Send in flight |
| planning | Preserve submitted input; composer fields and Send disabled; explanation "Building your research plan…" | after Send until plan ready/failure |
| awaiting-approval | Composer remains disabled; user can `Approve plan` or `Reject plan / Revise idea` in the plan block | plan awaiting approval |
| researching / auditor-checking / reconnecting | Composer remains disabled; explanation "Research in progress. You can start a new research run after this one finishes." | active run executing/reworking/reconnecting |
| terminal | Composer fields and Send re-enable for a new research run; prior run remains available in history/report | Completed, Completed with limitations, Stopped with limitations, Failed, or Rejected |
| collapsed mobile | Remains accessible at bottom with 44px controls | mobile viewport |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| idea | string | yes | `""` | 1–4,000 chars required after trim |
| objectives | string | no | `""` | 0–1,000 chars |
| constraints | string | no | `""` | 0–2,000 chars |
| place | string | no | `""` | 0–200 chars; never defaulted |
| onSubmit | function | yes | — | Receives validated context; single-flight |
| disabled | boolean | no | false | Prevents duplicate submits and disables composer while an active run is in planning, awaiting approval, executing/auditing/reconnecting |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Stacks vertically, full width, 16px padding, 44px controls, no overflow |
| tablet+ | Fields arrange compactly; composer spans conversation width; helper labels visible |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `<form aria-label="Business idea, objectives, constraints, and place">` |
| Keyboard interaction | Tab through fields and Send; Enter/Space activates Send; error focus to first invalid field |
| Label / aria-label | Visible labels; `aria-describedby` helper/error; Send button `Send` |
| Contrast ratio | AA inputs/borders/buttons/error in both themes |
| Screen reader | Field labels, limits, required status, and error text announced; error `role="alert"` |
| Focus management | Invalid submit focuses first invalid field; successful submit keeps focus sensible without duplicate focus loops |

### Usage Example

```jsx
<Composer idea={idea} objectives={objectives} constraints={constraints} place={place}
  onSubmit={submitIdea} error={error} submitting={submitting} />
```

## PlanApprovalBlock

| Field | Value |
|---|---|
| Component | `PlanApprovalBlock` |
| Description | Inline Director research plan with approval/rejection controls and persisted status |
| Category | feedback / input |

### States

| State | Description | Trigger |
|---|---|---|
| awaiting-approval | Plan list + status `Plan awaiting approval`; buttons enabled | plan generated |
| approving | Approve pressed; controls busy/disabled; duplicate prevented | user clicks |
| rejected | Status `Rejected`, text "Plan rejected. Nothing was researched."; no actions | reject pressed |
| approved | Controls removed; research starts | approval confirmed |
| restoring | Same plan shown awaiting approval after restart | reload/restart |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| planTasks | Task[] | yes | — | Dynamic tasks with title/description; no fixed list |
| status | enum | yes | — | awaiting/approved/rejected |
| onApprove | function | yes | — | Persists approval and starts execution |
| onReject | function | yes | — | Marks rejected and returns focus to composer |
| busy | boolean | no | false | Prevents duplicate approval |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Single-column plan items; buttons stack or wrap with 44px targets |
| tablet+ | Inline list; buttons side-by-side in tab order Approve then Reject |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Region `aria-labelledby` heading; status text |
| Keyboard interaction | Tab to Approve then Reject plan / Revise idea; Enter/Space activates |
| Label / aria-label | Buttons `Approve plan` and `Reject plan / Revise idea` |
| Contrast ratio | AA text/buttons |
| Screen reader | Status and plan heading announced; approval/rejection result announced via polite region |
| Focus management | On rejection focus moves to composer; on approval focus stays on conversation/stream region without loss |

### Usage Example

```jsx
<PlanApprovalBlock planTasks={tasks} onApprove={approve}
  onReject={reject} busy={pending} />
```

## StreamingActivityRegion

| Field | Value |
|---|---|
| Component | `StreamingActivityRegion` |
| Description | Live conversation turn area for progressive assistant text, research activity, citations and reconnect state |
| Category | feedback / display |

### States

| State | Description | Trigger |
|---|---|---|
| planning | Director loading steps and status | after Send/retry |
| researching | Streamed text, activity steps, tool cards, evidence | after approval |
| reconnecting | Banner `Connection lost. Reconnecting to your research run… No duplicate run will be created.` + `Resume research` | stream drop |
| partial | Partial results retained with limitation notice | source failure |
| complete | Terminal event received; report/outcome actions appear | run completed/stopped/failed |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| events | StreamEvent[] | yes | `[]` | Ordered sequence with run/seq/timestamp/id fields |
| status | enum | yes | — | planning/researching/reconnecting/complete |
| onResume | function | yes | — | Reconnect/retry from last acknowledged event |
| onCitationOpen | function | yes | — | Reach source detail |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Single-column full-width; tool cards stack; citations wrap without overflow |
| tablet+ | Full-width conversation; inline cards preserved; prose blocks left-aligned |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Region/live status; main conversation landmark; headings per turn |
| Keyboard interaction | Details toggles/citations reachable by Tab; no focus steal while tokens stream |
| Label / aria-label | Meaningful status text; no token-per-token live announcements |
| Contrast ratio | AA prose/status/tool borders |
| Screen reader | Summarizes meaningful status changes; full streamed text readable in order; duplicate events ignored |
| Focus management | Stable during streaming; restore focus only for user actions/errors; terminal completion announces outcome without stealing focus mid-stream |

### Usage Example

```jsx
<StreamingActivityRegion events={events} status={status}
  onResume={resume} onCitationOpen={openEvidence} />
```

## ToolActivityCard

| Field | Value |
|---|---|
| Component | `ToolActivityCard` |
| Description | Inline first-class tool invocation card updated in place by stable invocation_id |
| Category | feedback / display |

### States

| State | Description | Trigger |
|---|---|---|
| queued | Tool name + `Queued` status, pending detail | invocation enqueued |
| running | Live status and incremental output/detail | tool started |
| completed | Final result summary, remains visible | tool completed |
| error | Plain error, partial output preserved, `Retry` when safe | tool failed |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| invocationId | string | yes | — | Stable id used for in-place updates |
| toolName | string | yes | — | e.g. `Web Search`, `Evidence Extraction`, `PDF Writing & Export` |
| status | enum | yes | — | queued/running/completed/error |
| summary | string | no | — | Current result/error summary |
| details | ReactNode | no | — | Collapsed technical details |
| onRetry | function | no | — | Safe retry for recoverable failure |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Full width inline card; details toggle wraps cleanly; 44px summary/target |
| tablet+ | Full-width inline card within conversation column; no separate dashboard |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Article/region labelled by tool name (`aria-label="<Tool> tool activity"`) |
| Keyboard interaction | Native details/button with Enter/Space toggles; retry tabbable |
| Label / aria-label | Status pill text (`Queued`, `Running`, `Completed`, `Error`) + icon |
| Contrast ratio | AA status/tool text/borders |
| Screen reader | Announces meaningful status transition once; details only on request |
| Focus management | Updates in place without moving focus; error retry returns focus if activated |

### Usage Example

```jsx
<ToolActivityCard invocationId="inv-1" toolName="Web Search"
  status="running" summary="Retrieving and extracting candidate results..." />
```

## EvidenceCitationAndDetails

| Field | Value |
|---|---|
| Component | `EvidenceCitationAndDetails` |
| Description | Compact citation marker + evidence source detail (URL, retrieval date, excerpt, expandable raw metadata) |
| Category | display / navigation |

### States

| State | Description | Trigger |
|---|---|---|
| collapsed | Citation marker and preview details visible; raw excerpt/metadata hidden | default |
| expanded | Full raw excerpt/technical metadata visible | user activates details |
| unavailable | Source gap/limitation shown explicitly with no fabricated link | blocked/unavailable source |
| read-only | Same records shown read-only in stopped/failed view | stopped/failed run |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| evidenceId | string | yes | — | Stable evidence record ID |
| citationLabel | string | yes | — | Descriptive link/button name (e.g. `Source 1: <title>`) |
| url | string | yes | — | Source URL (clickable) |
| retrievedAt | string | yes | — | Retrieval timestamp/date text |
| excerptPreview | string | yes | — | Short excerpt visible |
| rawExcerpt | string | no | — | Expandable full excerpt |
| metadata | object | no | — | Collapsible technical metadata |
| conflictOrLimitation | string | no | — | Explicit conflict/limitation note |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Citation markers wrap; details stack single-column; links keep accessible targets |
| tablet+ | Compact citation inline; details reveal inline/under source list |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Native link/button for citation; region/list for Evidence sources; native details/summary |
| Keyboard interaction | Tab to citation and source link; Enter opens link; Enter/Space toggles details |
| Label / aria-label | Descriptive accessible name includes source/title; marker not bare number only where ambiguous |
| Contrast ratio | Link text/excerpt/borders AA in both themes |
| Screen reader | Retrieval date read as text; excerpt/citation relationship clear; expandable state announced |
| Focus management | Focus stays on toggle/source after expansion; external link focus visible |

### Usage Example

```jsx
<EvidenceCitationAndDetails evidenceId="EV-1" citationLabel="Source 1: Industry report"
  url="https://example.org/report" retrievedAt="16 Dec 2026"
  excerptPreview="Short supporting quote." rawExcerpt="Full excerpt..." />
```

## AuditorStatusBlock

| Field | Value |
|---|---|
| Component | `AuditorStatusBlock` |
| Description | Inline Auditor validation and bounded rework status with expandable reasoning |
| Category | feedback / display |

### States

| State | Description | Trigger |
|---|---|---|
| checking | "Evidence Auditor is checking claims" | auditor started |
| rework-1 / rework-2 | Cycle count `Rework cycle 1 of 2` or `2 of 2` with gaps listed | unsupported claims |
| resolved | Auditor found no unresolved unsupported claims | validation pass |
| stopped-limitations | Auditor cannot continue responsibly → Stopped with limitations | after max cycles/insufficient evidence |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| cycle | 0 \| 1 \| 2 | yes | — | Current bounded cycle (max 2) |
| findings | Finding[] | yes | `[]` | Unsupported/weak/conflicting claims with required evidence |
| summary | string | no | — | Auditor summary |
| details | ReactNode | no | — | Reasoning details collapsed |
| outcome | enum | no | — | resolved/stopped-limitations |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Findings stack; details expand full width |
| tablet+ | Inline block within conversation; details collapsed |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Region/heading; polite live status |
| Keyboard interaction | Details toggle via Tab + Enter/Space |
| Label / aria-label | Status text includes cycle count; `Review collected evidence` label where applicable |
| Contrast ratio | AA text/status |
| Screen reader | Cycle count and outcome announced as text; not every finding token |
| Focus management | Does not steal focus while automatic rework runs |

### Usage Example

```jsx
<AuditorStatusBlock cycle={1} findings={findings}
  summary="Two claims need stronger evidence" outcome="rework" />
```

## TerminalOutcomeRegion (Report / Limitations / Stop / Fail)

| Field | Value |
|---|---|
| Component | `TerminalOutcomeRegion` |
| Description | Terminal state block showing distinct outcome, actions, report sections or read-only evidence |
| Category | feedback / display |

### States

| State | Description | Trigger |
|---|---|---|
| completed | Outcome `Completed`; four report sections; citations; Export PDF + New research | FR10 full criteria pass |
| completed-with-limitations | Outcome `Completed with limitations`; prominent limitations notice above Verified findings; Export PDF + New research | FR10 limitation criteria pass |
| stopped-with-limitations | Outcome `Stopped with limitations`; reason/gaps; Review collected evidence + New research; no report/PDF | insufficient evidence/critical failure |
| failed | Outcome `Failed`; reason; optional Review collected evidence + New research; no report/PDF | technical/runtime failure |
| failed-planning | Outcome `Failed` with planning-failure reason; `Try again` creates a new linked planning attempt with preserved inputs; no report/PDF or approval card | planning failure before executable work |
| rejected | Outcome `Rejected`; no execution; composer focus | plan rejection |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| outcome | enum | yes | — | completed/completed-with-limitations/stopped-with-limitations/failed/failed-planning/rejected |
| reason | string | no | — | Required for stopped/failed/rejected |
| reportSections | Section[] | no | — | Four sections for completed variants |
| citations | Citation[] | no | — | Linked evidence metadata |
| onExportPdf | function | no | — | Only for completed variants |
| onReviewEvidence | function | no | — | Read-only evidence view for stopped/failed when evidence exists |
| onNewResearch | function | yes | — | Return to empty hero/composer |
| onRetryPlanning | function | no | — | For failed-planning outcome: creates a new planning attempt linked to the failed attempt using preserved inputs; never restarts/mutates failed run |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Sections stack full width; actions stack/wrap with 44px targets |
| tablet+ | Inline headings/prose with citations; actions side by side in DOM order |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Headings for outcome and each report section; status/live announcement on outcome change |
| Keyboard interaction | Citation links, details toggles, Export PDF, Review collected evidence, New research all keyboard operable |
| Label / aria-label | Full outcome text + icon, never color-only; PDF action explicitly labelled |
| Contrast ratio | AA text, warning/error surfaces, buttons; limitations notice text readable |
| Screen reader | Outcome and limitations/reason read in order; stopped/failed never announced as completed |
| Focus management | On terminal outcome moves focus to outcome heading or announces; actions reachable after report content; not during token stream |

### Usage Example

```jsx
<TerminalOutcomeRegion outcome="completed-with-limitations" reportSections={sections}
  onExportPdf={exportPdf} onNewResearch={newResearch} />
```

## ErrorRecoveryBanner

| Field | Value |
|---|---|
| Component | `ErrorRecoveryBanner` |
| Description | Inline error, blocked-source limitation, or reconnect banner with safe recovery action |
| Category | feedback |

### States

| State | Description | Trigger |
|---|---|---|
| validation | Field-level error near composer | invalid input |
| plan-failed | Alert "Could not generate a research plan - provider unavailable." + `Try again` | planning failure |
| provider-error | Alert "Research paused - could not reach the AI provider." + `Try again` | recoverable provider failure |
| blocked-sources | Inline limitation `N sources unavailable - reported as limitations.` | source blocked/rate-limited/timeout |
| reconnect | Banner "Connection lost. Reconnecting to your research run… No duplicate run will be created." + `Resume research` | stream drop |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| kind | enum | yes | — | validation/plan-failed/provider-error/blocked-sources/reconnect |
| message | string | yes | — | Exact plain-language copy |
| actionLabel | string | no | — | `Try again`/`Resume research` |
| onAction | function | no | — | Safe recovery; idempotent/no duplicate run |
| partialOutputPreserved | boolean | no | false | Shows retained output note |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Banner spans conversation width; action wraps with 44px target |
| tablet+ | Inline banner above affected content |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `role="alert"` for blocking errors; `role="status"`/polite for reconnect/limitation |
| Keyboard interaction | Action reachable by Tab; Enter/Space activates |
| Label / aria-label | Button label states action (`Try again`, `Resume research`) |
| Contrast ratio | AA warning/error/status colors with icon + text |
| Screen reader | Announces error and recovery; partial output note available |
| Focus management | Blocking error focuses alert/error or announces; safe recovery returns focus after action if appropriate |

### Usage Example

```jsx
<ErrorRecoveryBanner kind="provider-error"
  message="Research paused - could not reach the AI provider."
  actionLabel="Try again" onAction={retry} partialOutputPreserved />
```

## PrivacyNoticeModal

| Field | Value |
|---|---|
| Component | `PrivacyNoticeModal` |
| Description | First-run acknowledgment disclosing server-side PostgreSQL storage and external LLM/web-provider processing |
| Category | feedback / modal |

### States

| State | Description | Trigger |
|---|---|---|
| open | Modal visible, focus trapped, heading + disclosure + `I understand` | first use, unacknowledged, or blocked start attempt |
| dismissed-unacknowledged | Dialog hidden and focus returned to composer, but acknowledgment remains unset; Send/start reopens the notice and creates no run | Escape, close, or `[X]` |
| acknowledged | Explicit `I understand` records acknowledgment, closes dialog, returns focus to composer; never auto-accepts | `I understand` |
| error | Inline error if acknowledgment cannot be saved | storage/API failure |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| open | boolean | yes | — | Controls visibility |
| onAcknowledge | function | yes | — | Records acknowledgment; single-flight |
| busy | boolean | no | false | Disables duplicate acknowledgment |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Dialog fits 320px width with scroll; actions 44px |
| tablet+ | Centered modal with same disclosure content |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | Native `<dialog>`/`role="dialog" aria-modal="true"` labelled by heading |
| Keyboard interaction | Focus trap; Escape/close returns to composer; `I understand` Enter/Space |
| Label / aria-label | Heading "Before you start"; action `I understand` |
| Contrast ratio | AA text/surface/buttons in both themes |
| Screen reader | Modal name/description announced; disclosure read before acknowledgment |
| Focus management | Initial focus in dialog; Escape/close returns focus to composer but does not acknowledge or allow research start; Send/start reopens notice; explicit `I understand` closes and returns focus to composer; background inert |

### Usage Example

```jsx
<PrivacyNoticeModal open={!acked} onAcknowledge={acknowledge} />
```

## DeleteRunDialog

| Field | Value |
|---|---|
| Component | `DeleteRunDialog` |
| Description | Destructive confirmation for per-run deletion listing what is permanently removed |
| Category | feedback / modal |

### States

| State | Description | Trigger |
|---|---|---|
| closed | Not mounted/hidden | default |
| open | Dialog with run summary, irreversible warning, `Cancel`, `Delete run` | Delete action on history row |
| deleting | Buttons busy; no duplicate requests | `Delete run` |
| success | Closes, removes row, announces "Research run deleted." | backend success |
| error | Dialog remains open; inline error "Could not delete this run. Nothing was removed. Try again." | backend failure |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| open | boolean | yes | — | Visibility |
| runLabel | string | yes | — | Idea summary/date, never raw run ID |
| onCancel | function | yes | — | Close and restore focus |
| onConfirmDelete | function | yes | — | Performs deletion; resolves on backend confirmation |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| mobile (<768px) | Full-width dialog within 320px; buttons stack with 44px targets; `Cancel` before `Delete run` in DOM |
| tablet+ | Modal with same content, destructive button visually distinct with text/icon |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `role="dialog" aria-modal="true"` labelled "Delete this research run?" and described by irreversible warning |
| Keyboard interaction | Focus trap; Escape/Cancel closes; Tab order `Cancel` then `Delete run`; not autofocused destructive |
| Label / aria-label | Buttons `Cancel` and `Delete run`; close control labelled `Close` |
| Contrast ratio | AA danger/button/surface; destructive not color-only |
| Screen reader | Names run, deletion scope, irreversibility; announces success/failure |
| Focus management | On open focus heading/Cancel; on cancel returns to triggering Delete action; on success focus moves to next history row or New research; on failure remains in dialog with alert |

### Usage Example

```jsx
<DeleteRunDialog open={open} runLabel="Protein snacks idea · 16 Dec"
  onCancel={cancel} onConfirmDelete={deleteRun} />
```

## 3. Responsive Behavior Specification

| Breakpoint | Shell / Sidebar | Conversation | Composer | Cards/Dialogs | Global rules |
|---|---|---|---|---|---|
| Compact phone 320–767px | Top strip with brand, `Menu`, theme button, `+ New research`; drawer overlay focus-trapped; close returns to Menu | Single column, full width, 16px padding; hero hidden after first turn | Bottom-anchored, stacked fields, 44px targets | Full-width inline cards; modal fits with scroll; no horizontal overflow | 44×44 targets, 8px spacing; no fixed-width content causing overflow |
| Tablet 768–1023px | Fixed 260px sidebar (preserves existing `>=768px` behavior); history visible; no hover-only actions | Full-width left-aligned conversation, 24px padding | Bottom-anchored; helper labels visible; disabled while active run | Inline cards; source previews wrap | Validated against existing `app.css` two-range CSS; any conflict recorded as specific override, no new navigation pattern |
| Desktop 1024–1439px | Fixed 260px sidebar (brand, New research, HISTORY) | Full-width left-aligned beside sidebar, 32px padding; no centered narrow column | Bottom-anchored spanning conversation width | Inline cards; dialogs centered | Hover/focus actions always keyboard accessible; no symmetric side gaps |
| Large desktop 1440px+ | Same fixed 260px sidebar, comfortable padding | Same full-width layout; only prose blocks may cap ~760px, left-aligned | Same composer spanning available width | Same inline patterns | No dashboard grid/new layout model |

**Validation note:** the existing `u1-shell/src/styles/app.css` uses phone `<768px` and desktop `>=768px` with a fixed 260px sidebar. Refined targets preserve that two-range behavior (`320–767`, `768–1023`, `1024–1439`, `1440+` are spacing/width targets only); no tablet collapse control is added. Validate concrete padding/width overrides against the existing stylesheet and record any specific override without changing the chat-first structure.

## 4. Progressive Disclosure Defaults

| Content | Default | Expand control |
|---|---|---|
| Research activity timeline | Summary + current stage visible; detailed logs collapsed | Native `<details>/<summary>` or button with `aria-expanded` |
| Evidence source records | Source title/URL, retrieval date, excerpt preview visible | Raw excerpt + technical metadata collapsed |
| Auditor reasoning | Summary/cycle count visible | Reasoning details collapsed/expandable |
| Planning logs | Inline summary steps visible | Detailed planning log collapsed |
| Tool execution details | Status + summary visible | Full technical details collapsed |
| Technical source metadata / report metadata | Hidden | Collapsed/expandable |

## 5. Story-to-Interaction Notes

- **US1.1–US1.2:** Composer enforces validation and, when a place is needed but missing, shows the inline place-required prompt while preserving inputs and assuming no default market; sends context; run capability stored but never rendered as a visible ID; history rows use idea summary/date.
- **US1.3–US1.5:** Planning → inline plan approval → persisted approval/restart restore → execution only after approve; duplicate send/approve idempotent.
- **US1.6:** Reject plan returns focus to composer; no cancel UI or cancelled state.
- **US2.1–US2.3:** Real streaming events, stable tool cards, reconnect/replay without duplicate run/cards/tools, explicit bounded timeout/retry errors and blocked-source limitations.
- **US3.1–US3.6:** Citations with URL/retrieval date/excerpt, source dedup/independence/conflicts, max 2 Auditor cycles, four terminal outcomes, four report sections, PDF only on completed/completed-with-limitations.
- **US4.1–US4.7:** Durable checkpoint/restart resume and isolation reflected through state restoration; duplicate protection; accessible safe tools/credentials; privacy notice + per-run delete confirmation with failure handling; accessible themes/responsive/progressive disclosure; deterministic test doubles enable full tests; accurate history statuses including non-terminal/terminal and reopen behaviors.
