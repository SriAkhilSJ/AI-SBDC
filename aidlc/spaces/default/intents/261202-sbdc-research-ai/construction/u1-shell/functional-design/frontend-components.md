# Frontend Components — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/functional-design/`
Date: 2026-12-03
Stage: Functional Design (stage 13 of 19), unit `u1-shell` (kind: ui).
Companion to `functional-spec.md`: the component inventory the code generation plan will build. Every interactive element carries a `data-testid` (Critical Rule) — testids listed where they matter.

## Inputs

Consumes for this stage: `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md`, `requirements.md`, `components.md`, `contract-summary.md`.

## Component inventory

| Component | Responsibility | Stories / ACs | Key notes |
|---|---|---|---|
| `AppShell` | Two-column layout (sidebar + main), responsive ranges, route between composer/stream/result/history views | US5.1, US6.1 | Desktop ≥768 px fixed 260 px column; phone <768 px drawer |
| `HistoryPanel` | Sidebar container on every screen; empty state or list | US5.1, US5.3 | testid `history-panel` |
| `HistoryList` | Newest-first list of saved reports (sector + place + relative time) | US5.1, AC5.1.1 | Caps at 50 (silent eviction) |
| `HistoryItem` | One saved report row; click loads read-only view | US5.1, AC5.1.2 | testid `history-item`; heading focus on open |
| `HistoryEmpty` | Dashed placeholder + "Start your first one →" CTA | US5.3, AC5.3.1 | CTA → composer |
| `HistoryDrawer` | Phone off-canvas drawer with overlay (☰) | US5.1 | First item focused on open; Esc closes; focus returns to ☰; testid `history-drawer` |
| `NewResearchButton` | Return from result/history to a cleared composer | US3.1 (flow), AC5.1.2 | testid `new-research` |
| `Composer` | Multiline input, emoji-safe, 4 000 cap, inline hint on reject (no counter) | US1.1, US1.3 | testid `composer`; keeps text on degradation |
| `PlaceChip` | Shows resolved place; polite announcement "Place set to …" | US1.2 | testid `place-chip` |
| `PlaceAskField` | "Which place is this for?" prompt when place ambiguous/missing | US1.2 | Focus moves here when shown; testid `place-ask` |
| `ResearchAction` | Submit button; disabled while single-flight (state ≠ idle/result/history) | US1.1, US1.3 | testid `research-submit` |
| `RecapLine` | Post-submit recap line; keeps focus during streaming | US2.2 | Keyboard anchor per mockups |
| `StreamRegion` | Focusable, labelled "Research results", `aria-live="polite"` (sections only) | US2.2 | testid `stream-region` |
| `ProgressLine` | Renders `progress` events (inline text ≤500 chars) | US2.2 | |
| `SectionCard` | Renders `section`/`partial` events: title + content appended chat-style | US2.2, US2.4 | 32 KB cap enforced upstream by contract |
| `PartialBadge` | ⚠ marker when `section.partial` (sources failed) | US2.4 | Never color-only (AA) |
| `ResultView` | Success screen: card + contacts + actions | US3.1, US3.2 | Enter only on `complete` event |
| `RecommendationCard` | Sector, trending signal, problem statement | US3.1 | |
| `ContactsList` | Place-scoped contacts; explicit no-contacts text when empty | US3.2, AC3.2.2 | testid `contacts-list` |
| `DepthSelector` | `short | deep`, default `short` (UI applies default before request) | US4.1 | testid `depth-selector` |
| `DownloadButton` | POST PdfRequest; save bytes; "Report saved to your device" | US4.1, US4.2 | testid `download-pdf`; no share link exists |
| `ErrorBlock` | Stream/submit error copy + Retry (one pattern product-wide) | US2.3, US6.2 | `role="alert"`, focus to Retry; testid `error-block` |
| `DegradationBlock` | unavailable ("Research is temporarily unavailable." + Try again) / retryable (cold-start copy + Retry) variants | US6.2, AC6.2.1–2 | Same position/pattern as ErrorBlock |
| `RetryButton` | Manual Retry only (no auto stream re-open) | US2.3 | testid `retry-button` |
| `PrivacyNoticeModal` | Short privacy notice; Esc closes, focus returns to trigger | US6.3, NFR3 | Focus-trapped (checklist) |
| `LiveRegion` | Global polite region: place set, section headings, "Research complete", "Report saved to your device" | US6.1 | Announcement plan = accessibility-checklist |
| `HistoryStore` (logic) | localStorage adapter: versioned records, migrate-forward, discard unmigratable, cap 50, save-on-complete only | US5.2, US5.3 | Not a component — module used by AppShell |
| `PlaceResolver` (logic) | place-from-input → chip, or ask-when-missing | US1.2 | Module used by Composer flow |
| `RunClient` (logic) | Starts run, consumes SSE per `u3-contracts`, validates events, drives state machine | US2.2, US2.3 | Single-flight guard lives here |

## Styling constraints (from upstream)

- Hand-rolled minimal CSS, system fonts (unit-of-work implementation notes); focus ring 2px accent / 2px offset everywhere.
- One visual language for all error/degradation states (Screen 5); no color-only indicators (AA).
- Two responsive ranges only; no horizontal scroll on phone.

## Testing hooks

Every table row marked testid is a stable automation anchor; BDD scenarios in code generation target these ids plus the `RunClient`/`HistoryStore` modules directly.
