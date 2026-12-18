# Frontend Components — u6-research-desk-ui

Grounded in `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md`, `requirements.md`, `components.md`, `contract-summary.md` (C-01/S-01, C-01/S-02), and refined-mockups (`mockups.md`, `interaction-spec.md`, `accessibility-checklist.md`, `design-system-mapping.md`). All components live under `u1-shell/src/v2/` and use the existing React 18/TypeScript/Zod/Vite stack with additive semantic CSS tokens (`u1-shell/src/styles/v2.css`); no new framework, design system, or dashboard is introduced.

## Component Hierarchy

```text
ResearchDeskUI (ResearchDeskUI.tsx)
├── V2Shell (V2Shell.tsx)
│   ├── SkipLink → composer
│   ├── Header: Menu (mobile), brand, conversation StatusPill, ThemeToggleButton
│   ├── Sidebar (desktop >=768px) / Drawer (mobile)
│   │   ├── Brand block + + New research
│   │   ├── HISTORY heading
│   │   ├── HistoryList → HistoryItem (open button + StatusPill + Delete + optional Try again)
│   │   └── Empty / unavailable states
│   └── Main (landmark "AI-SBDC conversation")
│       ├── LiveRegion (polite, meaningful transitions only)
│       ├── ActionError alert
│       ├── EmptyHero (S1)
│       ├── V2Conversation (V2Conversation.tsx)
│       │   ├── Conversation status pill + user prompt/context bubble
│       │   ├── PlanningBlock (S3)
│       │   ├── PlanFailedAlert (S4) + Try again
│       │   ├── PlanBlock (S5 awaiting / S6 rejected)
│       │   ├── ReconnectBanner / ProviderErrorAlert / BlockedSourcesLine (S8)
│       │   ├── ResearchActivityList + collapsed details
│       │   ├── ToolCards → ToolActivityCard (keyed invocation_id)
│       │   ├── AuditorBlock (S9, keyed cycle/findings, collapsed reasoning)
│       │   ├── AssistantMessages (keyed message_id)
│       │   ├── ReportDraftSections
│       │   ├── EvidenceList → EvidenceCitationAndDetails
│       │   ├── ReportViewBlock (S10/S11) + Export PDF / New research
│       │   ├── StoppedOutcome (S12) / FailedOutcome (S13)
│       │   └── ReadOnlyEvidence view
│       └── V2Composer (V2Composer.tsx) + place prompt (S2A) + disabled explanation
├── DeleteRunDialog (V2Dialogs.tsx, S15)
└── PrivacyNoticeDialog (V2Dialogs.tsx, S16)
```

## Component Specifications

| Component | File | Props / State | Interaction & Accessibility |
|---|---|---|---|
| `ResearchDeskUI` | `src/v2/ResearchDeskUI.tsx` | Reducer `DeskState`; refs for gateway/stream/focus; theme state from `resolveTheme`; history hydrate/persist effects | Owns API/SSE orchestration, single-flight refs (`inFlightRef`, `pdfInFlightRef`), privacy ack flow, focus requests, delete/retry/approve/reject/resume/export/evidence handlers, terminal outcome focus. |
| `V2Shell`, `HistoryList`, `StatusPill` | `src/v2/V2Shell.tsx` | `theme`, `history`, `historyUnavailable`, `activeCapability` (compare only), `conversationStatus`, `drawerOpen`, callbacks | Header banner; sidebar `aria-label="Research history sidebar"`; list semantics; exact FR22 statuses as text+icon; `aria-current="true"` on active row; Delete aria-label `Delete research run: <label>`; failed-planning Try again aria-label `Try again for failed planning run: <label>`; mobile Menu `aria-expanded`/`aria-controls`, drawer initial focus on first item/New research, Tab trap, Escape closes and returns focus to Menu; 44px targets; no raw capability rendered. |
| `V2Composer` | `src/v2/V2Composer.tsx` | Controlled idea/objectives/constraints/place, `errors`, `placePrompt`, `disabled`, `disabledReason`, `submitting`, `onField`, `onSubmit`, refs | `<form aria-label="Business idea, objectives, constraints, and place">`; visible labels + helper copy; `aria-invalid`/`aria-describedby`; errors `role="alert"`; place prompt `role="status"` exact copy; Send button labelled `Send`; Enter/Ctrl+Enter submit; disabled while active/submitting/retrying with explanation; all data-testid attributes for automation. |
| `V2Conversation` | `src/v2/V2Conversation.tsx` | `run: RunView`, `pending`, `pdf*`, `outcomeHeadingRef`, action callbacks | Renders S3–S13 truthfully from lifecycle/terminal flags; plan tasks sorted by sequence with capability tags; Approve/Reject native buttons; reconnect banner `role="status"` + `Resume research`; provider alert `role="alert"` + `Try again`; blocked sources line; tool cards `article aria-label="<Tool> tool activity"`, details collapsed, no percentages, recoverable Retry button; Auditor cycle max 2 and findings; citations with descriptive `aria-label`; report four sections with h3 headings; limitations notice `role="note"`; Export PDF only for eligible completed outcomes; stopped/failed no report/PDF; read-only evidence. |
| `EvidenceList` | in `V2Conversation.tsx` | `items`, `unresolvedGaps`, `readOnly` | Source title link only for sanitized http(s) URLs (`safeExternalUrl`), `target="_blank" rel="noopener noreferrer"` and descriptive accessible name `Source N: title (opens in a new tab)`; unsafe schemes render `Source link unavailable` with no anchor; retrieved date/excerpt visible; raw excerpt/metadata inside native `<details>`; conflict/limitation text; read-only heading/gaps/no-report copy. |
| `ToolCards` | in `V2Conversation.tsx` | `tools: ToolCard[]`, `onRetry` | Updates in place keyed `invocationId`; status text `Queued`/`Running`/`Completed`/`Error` + icon; summary/output/error preserved; retry only when `error.retryable`; technical details collapsed; no `%` progress anywhere. |
| `AuditorBlock` | in `V2Conversation.tsx` | derived from `run.auditor`, `run.auditorFindings` | Text `Auditor checking · Rework cycle N of 2`; findings list with issue/claim/required evidence; summary visible; reasoning details collapsed; resolved/stopped copy; no focus steal. |
| `V2Dialogs` | `src/v2/V2Dialogs.tsx` | Privacy: `open`, `onAck`, `onClose`; Delete: `runLabel`, `deleting`, `error`, `onCancel`, `onConfirm` | Both `role="dialog" aria-modal="true"` labelled/described; Tab trap via `trapTabKey`; Escape closes (Delete disabled while deleting); Privacy initial focus `I understand`, explicit ack only, close/Escape don't acknowledge; Delete initial focus `Cancel`, destructive last in DOM and not autofocused, irreversible scope text, run label without ID, error `role="alert"` exact copy, retry keeps same Idempotency-Key. |
| `Focus helpers` | `src/v2/focus.ts` | `focusableIn`, `trapTabKey`, `safeExternalUrl` | Shared trap and URL sanitizer; blocks `javascript:`, `data:`, `vbscript:`, malformed URLs. |
| `Theme` | `src/v2/theme.ts` | `THEME_KEY`, `resolveTheme`, `applyTheme`, `saveTheme`, `themeToggleLabel`, `initTheme` | saved `sbdc.theme` → system `prefers-color-scheme` → dark; `initTheme` applies `data-theme` before paint and reacts to system changes only without saved preference; label exact. |
| `Privacy` | `src/v2/privacy.ts` | `PRIVACY_ACK_KEY`, `isPrivacyAcked`, `acknowledgePrivacy` | Storage failure safe; unset remains unacknowledged. |

## Client State and Data Flow

| Module | Responsibility | Key Types / Exports |
|---|---|---|
| `contracts.ts` | V2 Zod schemas for all C-01/S-01 and C-01/S-02 shapes and error envelope; payload schemas; status enums/titles; helpers | `RunEventSchema`, `CreateRunResponseSchema`, `RunStateSchema`, `PlanPayloadSchema`, `ApprovalPayloadSchema`, `PlanningFailedPayloadSchema`, `ReportCompletedPayloadSchema`, `RunOutcomePayloadSchema`, `ReportViewSchema`, `EvidenceViewResponseSchema`, `DeleteResultSchema`, `ErrorEnvelopeSchema`, `SECTION_TITLES`, `isTerminalEvent`, `isActiveLifecycle` |
| `RunGateway.ts` | Authenticated runtime API client; base URL `VITE_SBDC_RUNTIME_BASE_URL` or `/api/v2`; capability only `Authorization: Bearer`; Idempotency-Key on POSTs; safe error mapping; PDF export and safe filename/download | `RunGateway`, `GatewayApiError`, `newIdempotencyKey`, `downloadBlob`, `runtimeBaseUrl` |
| `SseClient.ts` | Authenticated fetch SSE parser/stream: cursor replay, Last-Event-ID, duplicate ignore, gap reconnect, terminal close, bounded auto-reconnect + manual resume, schema + run_id validation | `openRunEventStream`, `parseSseBlock`, `SseStreamHandle` |
| `HistoryIndex.ts` | Same-origin local history index with capability exception; schema validation, field whitelist, corrupt detection, remove/clear, idea label summary | `HISTORY_KEY`, `HistoryIndex`, `ideaLabel`, `HistoryEntrySchema` |
| `ResearchDeskReducer.ts` | Pure reducer for S1–S17 state, validation, place extraction, event application, command/delete/PDF/evidence transitions, focus requests, history status upsert | `deskReducer`, `initialDeskState`, `validateComposer`, `resolveSubmittedPlace`, `runViewFromState`, `makeRunView`, `conversationStatusFor` |

## API Integration Points

- `POST /api/v2/runs` (no Authorization) → `CreateRunResponse.run_id` capability stored in history index, never rendered.
- `GET /api/v2/runs/events?cursor=<opaque>` with `Authorization: Bearer` and optional `Last-Event-ID`; SSE frames parsed as `event:`/`id:`/`data:` JSON RunEvent.
- `POST /api/v2/runs/plan/approve` `{plan_version?}`, `POST /api/v2/runs/plan/reject`, `POST /api/v2/runs/retry`, `POST /api/v2/runs/delete`, `POST /api/v2/runs/pdf-export` `{report_id, depth}` — all with Bearer + Idempotency-Key (except reads).
- `GET /api/v2/runs/state`, `GET /api/v2/runs/report`, `GET /api/v2/runs/evidence` with Bearer.

## Test Hooks / data-testid Contract

Interactive elements expose stable `data-testid` values: `skip-link`, `global-header`, `menu-button`, `theme-toggle`, `history-drawer`, `drawer-close`, `sidebar`, `new-research`, `history-item`, `history-item-row`, `history-status`, `history-delete`, `history-retry`, `history-empty`, `hero`, `composer`, `idea-input`, `objectives-input`, `constraints-input`, `place-input`, `research-submit`, `idea-error`, `objectives-error`, `constraints-error`, `place-error`, `place-prompt`, `composer-disabled-reason`, `turn-status`, `conversation-status`, `planning-loading`, `plan-failed`, `plan-retry`, `plan-approval`, `approve-plan`, `reject-plan`, `plan-rejected`, `reconnect-banner`, `resume-research`, `provider-error`, `provider-retry`, `blocked-sources`, `tool-card-<invocationId>`, `tool-status-<invocationId>`, `tool-output-<invocationId>`, `tool-error-<invocationId>`, `tool-retry-<invocationId>`, `auditor-block`, `auditor-status`, `auditor-findings`, `evidence-<evidenceId>`, `report-view`, `outcome-status`, `outcome-heading`, `outcome-line`, `report-section-<type>`, `citation-<sectionId>-<evidenceId>`, `limitations-notice`, `export-pdf`, `pdf-error`, `pdf-success`, `outcome-stopped`, `outcome-failed`, `review-evidence`, `read-only-evidence`, `delete-dialog`, `delete-cancel`, `delete-confirm`, `delete-close`, `delete-error`, `delete-run-label`, `privacy-notice`, `privacy-disclosure`, `privacy-ack`, `privacy-close`, `live-region`.

## Existing V1 Preservation

- `src/App.tsx` and all legacy components/tests remain unmodified and passing (11 existing test files / 81 tests).
- `src/main.tsx` now mounts `ResearchDeskUI` and imports `styles/app.css` + additive `styles/v2.css`; legacy V1 CSS classes/tokens remain in `app.css` untouched.
- `u3-contracts` V1 package is not modified; V2 Zod contracts live in `u1-shell/src/v2/contracts.ts`.
- `scripts/assert-bundle-budget.mjs` keeps the 150 KB gzip gate unchanged; only fixes Windows `fileURLToPath` path resolution so the gate runs on this host.
