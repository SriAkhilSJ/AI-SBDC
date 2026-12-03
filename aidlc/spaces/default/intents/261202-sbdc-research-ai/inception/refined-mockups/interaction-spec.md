# Interaction Specification

Component-level specs for the refined mockups, in the `component-spec-template.md` format. Scope decisions: single-page streaming flow, two breakpoints only (phone <768px, desktop ≥768px — mobile-first), hand-rolled CSS, WCAG 2.2 AA. Stories referenced: US1.1–US6.3 (`../user-stories/stories.md`).

---

## FreeTextInput

| Field | Value |
|---|---|
| Component | FreeTextInput |
| Description | Multiline composer capturing the user's idea/place words (US1.1) |
| Category | input |

### States

| State | Description | Trigger |
|---|---|---|
| default | Empty, hint visible | page load |
| focus | Accent ring, hint dims | Tab / click |
| filled | Text present, submit enables | input has non-whitespace |
| error | Inline hint "Write what to build first." | submit attempted while empty (US1.3) |
| disabled | During single-flight submit/run | run in progress |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| value | string | yes | "" | Current text (emoji/unicode-safe, cap ~4000) |
| disabled | boolean | no | false | Locks input during a run |
| onSubmit | function | yes | — | Starts place resolution → run (single-flight, AC1.3.2) |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| phone (<768px) | Full width, sticky bottom Research action above safe area |
| desktop (≥768px) | Centered, max-width 760px |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `textbox` (aria-multiline=true) |
| Keyboard interaction | Tab to focus; Enter submits, Shift+Enter newline |
| Label | Visible label "What do you want to build?" |
| Contrast ratio | WCAG AA text 4.5:1 |
| Screen reader | Hint and error announced via `aria-describedby` |
| Focus management | Remains in field after validation error |

---

## PlaceChip / PlaceAskField

| Field | Value |
|---|---|
| Component | PlaceChip / PlaceAskField |
| Description | Place read from the user's words, or asked when absent (US1.2) — never a default |
| Category | input |

### States

| State | Description | Trigger |
|---|---|---|
| default | Hidden | no text yet |
| detected | Chip shows parsed place, editable | place parsed from text (AC1.2.1) |
| ask | Ask field shown, Research blocked until answered | no place in text (AC1.2.2) |
| edited | Chip/field holds user override | user edits (AC1.2.3) |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| detectedPlace | string \| null | no | null | Parsed from FreeTextInput |
| mode | "chip" \| "ask" | yes | "chip" | Which representation renders |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `group`; ask field `textbox` with label "Which place is this for?" |
| Keyboard interaction | Tab into chip edit / ask field; Enter confirms |
| Label | Visible: "Place:" |
| Screen reader | Announces detected place and any change |
| Focus management | Focus moves to ask field when mode flips to "ask" |

---

## DepthSelector

| Field | Value |
|---|---|
| Component | DepthSelector |
| Description | Short vs Deep report depth (US4.1) |
| Category | input |

### States

| State | Description | Trigger |
|---|---|---|
| default | Short selected | page load (AC4.1.2) |
| focus | Ring on selected/next radio | Tab |
| changed | Selection updates pending download label | user selects |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| value | "short" \| "deep" | yes | "short" | Current depth |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| phone | Inline row under composer; wraps under Download on result |
| desktop | Inline row, same line as Research / Download |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `radiogroup` / `radio` |
| Keyboard interaction | Arrow keys move selection, Tab enters group |
| Label | Visible "Depth:" |
| Contrast ratio | Selected state not color-only — filled dot + border |
| Screen reader | Announces "Short, selected" etc. |

---

## StreamResponseArea

| Field | Value |
|---|---|
| Component | StreamResponseArea |
| Description | Chat-style streaming region for live research (US2.2, NFR1) |
| Category | display |

### States

| State | Description | Trigger |
|---|---|---|
| loading | Progress line + growing section list | run started |
| success | Full result; stream complete | run completed (→ Result view) |
| partial | ⚠ badges on incomplete sections (US2.4) | some sources failed (AC2.4.1) |
| error | Error block + Retry, stream cleared of "complete" cues (US2.3) | interrupted / all sources failed (AC2.4.2) |
| empty | n/a — never shown; empty state belongs to start view | — |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| chunks | stream events | yes | [] | Appended incrementally; no fixed cap (NFR1) |
| status | "streaming"\|"done"\|"failed" | yes | — | Drives state |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `region` aria-label "Research results"; live region `aria-live="polite"` announcing section arrivals only |
| Keyboard interaction | Region focusable (tabindex=0) to scroll/review; Retry is a button |
| Contrast ratio | AA for streamed text |
| Screen reader | "Research complete" announced once at end; errors via `role="alert"` |
| Focus management | On error, focus moves to Retry |

---

## RecommendationCard

| Field | Value |
|---|---|
| Component | RecommendationCard |
| Description | Chosen sector, trending signal, problem statement (US3.1) |
| Category | display |

### States

| State | Description | Trigger |
|---|---|---|
| success | Full card rendered | run complete |
| partial | Incomplete-source badge inline (FR2.4) | mixed source results |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `article` with heading |
| Keyboard interaction | Links inside (if any) Tab-reachable |
| Label | Heading "Recommended: <sector>" |
| Contrast ratio | Trending flame is decorative — trend also in text (no color-only, NFR2) |
| Screen reader | Reads heading, trend sentence, problem statement in order |

---

## ContactList

| Field | Value |
|---|---|
| Component | ContactList |
| Description | Recent startups scoped to the place (US3.2) |
| Category | display |

### States

| State | Description | Trigger |
|---|---|---|
| success | List of contacts | contacts found (AC3.2.1) |
| empty | "No recent startups found for this place." | none scoped (AC3.2.2) |
| loading | Skeleton rows | fetching during stream tail |

---

## DownloadPdfButton

| Field | Value |
|---|---|
| Component | DownloadPdfButton |
| Description | Downloads the PDF report to the device (US4.2) |
| Category | input |

### States

| State | Description | Trigger |
|---|---|---|
| default | Label shows current depth: "Download PDF — Short" | result ready |
| focus | Accent ring | Tab |
| loading | "Preparing PDF…" disabled | generation in progress |
| success | Brief "Saved" confirmation | file saved (AC4.2.1) |
| error | Retry inline; no share link ever (AC4.2.2) | generation failed |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `button` |
| Keyboard interaction | Enter/Space activate |
| Label | Visible label includes depth |
| Screen reader | Announces loading/success state changes |

---

## HistorySidebar / HistoryItem / HistoryEmpty

| Field | Value |
|---|---|
| Component | HistorySidebar |
| Description | Left-sidebar report history on every screen (US5.1) |
| Category | navigation |

### States

| State | Description | Trigger |
|---|---|---|
| default | List of saved reports, newest first | ≥1 saved (AC5.1.1) |
| empty | Placeholder + "Start your first research →" (US5.3) | no saves |
| drawer (phone) | Off-canvas, ☰ toggles, overlay, Escape closes | <768px |

### Props / Inputs

| Prop | Type | Required | Default | Description |
|---|---|---|---|---|
| items | ReportSummary[] | yes | [] | sector, place, savedAt |
| activeId | string \| null | no | null | Highlighted/open report |

### Responsive Behaviour

| Breakpoint | Behaviour |
|---|---|
| phone (<768px) | Off-canvas drawer, full-height, overlay scrim |
| desktop (≥768px) | Fixed 260px column, always visible |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `nav` aria-label "Report history"; list `list`; items `link`/`button` |
| Keyboard interaction | Tab through items; Enter opens; Escape closes drawer |
| Label | Visible heading "History" |
| Contrast ratio | Active item marked with accent bar + bold (not color-only) |
| Focus management | Drawer: focus first item on open, returns to ☰ on close |

---

## UnavailableMessage

| Field | Value |
|---|---|
| Component | UnavailableMessage |
| Description | Key-missing/exhausted and cold-start retryable messages (US6.2) |
| Category | feedback |

### States

| State | Description | Trigger |
|---|---|---|
| key | "Research is temporarily unavailable." + Try again (AC6.2.1) | key missing/exhausted (NFR4) |
| coldstart | "Taking longer than usual to wake up." + Retry (AC6.2.2) | idle-window timeout (NFR5) |
| network | "The research connection stopped." + Retry (AC2.3) | stream interrupted |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `alert` |
| Keyboard interaction | Retry button Enter/Space |
| Label | Message is the label |
| Screen reader | Announced immediately on appearance |
| Focus management | Focus moves to Retry on appearance |

---

## PrivacyNotice

| Field | Value |
|---|---|
| Component | PrivacyNotice |
| Description | Short notice covering what users type (US6.3 / NFR3) |
| Category | display |

### States

| State | Description | Trigger |
|---|---|---|
| inline | One-liner under composer | start view |
| expanded | Full short text (dialog or disclosure) | user opens |

### Accessibility

| Requirement | Implementation |
|---|---|
| ARIA role | `dialog` (modal) or `button` + disclosure |
| Keyboard interaction | Escape closes; focus trapped in modal variant |
| Label | Visible "Privacy" link |
| Screen reader | Title announced on open |

---

## Global rules (all components)

- Focus: 2px accent outline, 2px offset, never removed.
- Hover: background/border shift only; every hover state has a focus equivalent.
- Touch targets ≥24×24px (WCAG 2.2 AA 2.5.8).
- No color-only signals anywhere (NFR2) — icons/text accompany color.
- Two breakpoints only: `<768px` phone, `≥768px` desktop.
