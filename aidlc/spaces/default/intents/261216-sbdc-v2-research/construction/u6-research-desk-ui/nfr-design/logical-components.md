# Logical Components — u6-research-desk-ui

Grounded in `nfr-requirements/performance-requirements.md`, `nfr-requirements/security-requirements.md`, `nfr-requirements/reliability-requirements.md`, `nfr-requirements/observability-requirements.md`, `nfr-requirements/accessibility-requirements.md`, `nfr-requirements/tech-stack-decisions.md`, `functional-design/functional-spec.md`, `functional-design/frontend-components.md`, `inception/domain-design/components.md`, `contract-summary.md`, and answered NFR Design questions. U6 is one existing static Vercel React/Vite frontend extension with no new deployable service, backend endpoint, database, or runtime dependency.

## Logical Component Inventory

| Logical component/module | Responsibility in U6 | Contract boundary | External dependencies | Durable data owned/accessed |
|---|---|---|---|---|
| `v2-contracts` (`src/v2/contracts.ts`) | Local Zod schemas for C-01/S-01 requests/responses and C-01/S-02 RunEvent payload variants, error envelope, status/outcome enums, section titles, helpers | Consumes C-01; does not modify V1 `@sbdc/contracts` | `zod` (existing dependency) | None |
| `run-gateway` (`src/v2/RunGateway.ts`) | Bearer-only runtime HTTP client (`createRun`, state/report/evidence reads, approve/reject/retry/delete, PDF export), Idempotency-Key generation, safe error mapping, safe PDF filename/download | C-01/S-01 U1 RunGateway consumer | Browser `fetch`, runtime base URL (`VITE_SBDC_RUNTIME_BASE_URL` or `/api/v2`) | None; capability held in memory/caller |
| `sse-client` (`src/v2/SseClient.ts`) | Authenticated fetch SSE parser/stream: opaque cursor replay, Last-Event-ID, duplicate ignore, gap reconnect, terminal close, bounded auto-reconnect, manual resume, schema/run_id validation | C-01/S-02 U1 RunEvent stream consumer | Browser `fetch`, `ReadableStream`, `TextDecoder`, timers | None |
| `history-index` (`src/v2/HistoryIndex.ts`) | Same-origin local history index under approved capability exception; schema validation, field whitelist, sorting, corrupt detection, removal helper, safe idea label | Used only by ResearchDeskUI/S14/S15 | Browser `localStorage` (`sbdc.v2.history`) | `HistoryEntry` list (capability, label, status, timestamps, retryAllowed) |
| `theme` (`src/v2/theme.ts`) | Theme resolution saved→system→dark, DOM application, persistence, toggle label, system listener, safe storage access | Used by ResearchDeskUI/S17 | `localStorage` (`sbdc.theme`), `matchMedia` | Theme preference string |
| `privacy` (`src/v2/privacy.ts`) | First-run acknowledgment read/write helper | Used by ResearchDeskUI/S16 | `localStorage` (`sbdc.v2.privacy.ack`) | Ack flag |
| `focus` (`src/v2/focus.ts`) | Focus trap helpers (`focusableIn`, `trapTabKey`) and `safeExternalUrl` http(s)-only sanitizer | Used by dialogs/shell/evidence | DOM | None |
| `research-desk-reducer` (`src/v2/ResearchDeskReducer.ts`) | Pure state machine for DeskState/RunView: validation, place extraction, event application (statuses, plan, tools, evidence, auditor, report, terminal outcomes, history status updates), commands/delete/PDF/evidence/focus requests/live messages | Consumes `v2-contracts`, `PlaceResolver`, `HistoryIndex` type | None (pure) | None |
| `research-desk-ui` (`src/v2/ResearchDeskUI.tsx`) | Orchestration root: reducer dispatch, effects (theme, history hydrate/persist, focus requests, delete focus), gateway/stream lifecycle, handlers for submit/privacy/approve/reject/retry/resume/evidence/pdf/open/delete/new, single-flight refs, rejection/terminal focus | Composes shell/composer/conversation/dialogs | `RunGateway`, `SseClient`, `HistoryIndex`, React | Through components |
| `v2-shell` (`src/v2/V2Shell.tsx`) | Header/banner, skip link, theme toggle, desktop sidebar, mobile drawer focus/trap/Escape, history rows/statuses/delete/retry, empty/unavailable states | S14/S17 UI | React, `focus.ts`, `theme.ts` | None (props) |
| `v2-composer` (`src/v2/V2Composer.tsx`) | Accessible composer form fields/helpers/errors/place prompt/disabled reason/Send | S1/S2/S2A UI | React | None (controlled) |
| `v2-conversation` (`src/v2/V2Conversation.tsx`) | S3–S13 rendering: planning, plan approval/rejected, reconnect/provider/blocked banners, activity, tool cards, Auditor, messages, drafts, evidence list, report sections/citations/limitations/PDF actions, stopped/failed/read-only evidence | S3–S13 UI | React, `focus.ts` | None (props) |
| `v2-dialogs` (`src/v2/V2Dialogs.tsx`) | S15 Delete confirmation dialog and S16 Privacy notice dialog with modal semantics/focus trap/Escape/error copy | S15/S16 UI | React, `focus.ts` | None |
| `v2-styles` (`src/styles/v2.css`) | Semantic light/dark tokens, layout, responsive two-range styles, focus states, 44px targets, reduced motion, overflow control | Styling refinement only | Existing `app.css` preserved | None |

## Deployment and Boundary Diagram

```mermaid
flowchart LR
  User[Owner browser] --> RD[ResearchDeskUI in u1-shell Vite/React bundle]
  RD --> GW[RunGateway HTTP client]
  RD --> SSE[SseClient fetch SSE]
  RD --> HI[HistoryIndex localStorage sbdc.v2.history]
  RD --> TH[theme localStorage sbdc.theme]
  RD --> PR[privacy localStorage sbdc.v2.privacy.ack]
  GW -->|Authorization Bearer + Idempotency-Key| RG[U1 RunGateway /api/v2 on runtime origin]
  SSE -->|Authorization Bearer + cursor| RG
  RG --> BG[U1-U5 runtime orchestrator / workers / Auditor / report / PDF adapter]
  RD -.->|Export PDF via runtime only| RG
```

## Boundary and Isolation Notes

- **Single frontend deployable:** existing Vercel static build of `u1-shell`; no new server/function/route/store is introduced. Runtime is a separate origin configured via `VITE_SBDC_RUNTIME_BASE_URL`.
- **U6 never calls Vercel `/api/report/pdf` or a second PDF renderer:** PDF flow is UI → `POST {runtime}/runs/pdf-export` → U1 → U5 adapter → existing renderer. V1 legacy `PdfClient` remains only for legacy V1 `App` tests.
- **No direct cross-Unit backend access:** UI only consumes C-01; U1–U5 own orchestration/evidence/Auditor/report/PDF; U7 owns qualification/CI.
- **Failure containment:** each component has narrow responsibility; pure reducer keeps transitions testable; gateway/SSE isolate transport/security; dialogs/drawer isolate focus traps; corrupt storage degrades sidebar only; no shared mutable globals beyond module constants.

## Traceability

- Supports NFR1.1–NFR1.7, NFR2.1–NFR2.5, NFR4.1–NFR4.5, NFR5.1–NFR5.4, NFR6.1–NFR6.9, NFR7.1–NFR7.5, NFR8.1–NFR8.6; FR1/FR2/FR5/FR12–FR22.
