# NFR Design Questions — u6-research-desk-ui

## Context and Scope

- **Unit:** `u6-research-desk-ui` (U6, kind `ui`).
- **Inputs:** `nfr-requirements/` (performance, security, reliability, observability, accessibility, testability, quality, tech-stack-decisions), `functional-design/functional-spec.md`, `functional-design/rules.md`, `contract-summary.md` (C-01/S-01, C-01/S-02, browser-storage exception, PDF boundary), `components.md`.
- **Purpose:** select concrete UI architecture patterns for streaming transport, state/store design, security/CSP/storage, accessibility/focus, resilience/reconnect, and observability/live announcements. Settled constraints not re-asked: React 18/Vite/TS/Zod/Vitest/Testing Library; existing `u1-shell` CSS token approach and two-range responsive model; 150 KB gzip budget; no new framework/design system/dashboard; no provider credentials; no third-party scripts/analytics.

## Q1. [architect] Which client architecture patterns should implement the S1–S17 state machine and authenticated streaming?

Context: the V2 UI must render progressive events, handle reconnect/replay/dedupe/gaps without duplicate runs/cards, enforce one active run/single-flight commands, and keep components testable. `EventSource` cannot carry the Authorization header and capability must never be in URLs.

A. Split into (1) local Zod V2 contract schemas, (2) `RunGateway` API client attaching capability only as `Authorization: Bearer` to the configured runtime base URL, (3) fetch-based SSE client with opaque cursor/Last-Event-ID reconnect, duplicate sequence ignore, gap reconnect, terminal close, bounded auto-reconnect + manual resume, (4) pure `deskReducer` as single client state authority with keyed tools/evidence/messages/report drafts and deterministic focus requests, (5) presentational S1–S17 components wrapped by `ResearchDeskUI` effects/refs for single-flight and lifecycle I/O. (Recommended)
B. Put all fetch/SSE/DOM logic directly in `App.tsx` with imperative DOM mutations.
C. Use EventSource with capability in URL and local component state per screen.
D. Add Redux/XState/React Query or another state library/framework.

[Answer]: A. Use local Zod V2 contracts, RunGateway Bearer-only client, fetch-based SSE with cursor replay/reconnect/dedupe/terminal close, pure keyed deskReducer, and presentational S1–S17 components with ResearchDeskUI orchestration and single-flight refs; no new state library/framework. [2026-12-17T23:40:00Z, **Mode:** chat]

## Q2. [security] How should CSP, capability storage, and safe rendering be structured?

Context: C-01/NFR1.5 permits actual capability in same-origin local history index only under strict controls; XSS/unsafe links/third-party scripts must be blocked; history corruption/deletion failure must degrade safely.

A. Ship strict CSP meta in `index.html` (`default-src 'self'; script-src 'self'; style-src 'self'; ... object-src 'none'; frame-ancestors 'none'; form-action 'self'`), remove Google Fonts and load no third-party scripts/iframes; encapsulate history storage in `HistoryIndex` with Zod-validated read + field-whitelisted write (`sbdc.v2.history`), removing entries only after delete 200; keep secret logic in RunGateway/SseClient; render all untrusted text via React text nodes with no `dangerouslySetInnerHTML`/`innerHTML`; sanitize evidence links with `safeExternalUrl` http/https-only and `rel="noopener noreferrer"`; default/reject capability-bearing PDF filenames; fixed safe error copy. (Recommended)
B. Store the whole request/auth object in localStorage and allow raw HTML markdown for evidence.
C. Allow third-party analytics/fonts and skip link sanitization.
D. Store capability in sessionStorage only and disable history.

[Answer]: A. Enforce strict CSP with no third-party scripts/fonts/iframes, HistoryIndex Zod read/whitelist write with delete-200-only removal, Bearer-only capability in gateway/SSE, React text-node rendering with no HTML sinks, http/https-only evidence links, safe PDF filenames/errors. [2026-12-17T23:41:00Z, **Mode:** chat]

## Q3. [design] Which accessibility, theme, and resilience patterns should be standardized across components?

Context: NFR6/FR12 demand WCAG 2.1 AA baseline, exact theme labels/precedence/persistence, focus management, reduced motion, 44px targets, no overflow, and reconnect/provider/delete errors with safe keyboard-operable recovery.

A. Centralize theme resolution/persistence in `theme.ts` (saved `sbdc.theme` → `prefers-color-scheme` → dark; `data-theme` on document root + shell; live system listener only without saved preference); centralize focus traps in `focus.ts` used by Privacy/Delete dialogs and mobile drawer; reducer emits focusRequest targets (first invalid field, place, composer after reject, outcome heading, alert); one polite live region driven by reducer `live` only for meaningful transitions not token deltas; native `<details>` for progressive disclosure; semantic token CSS (`v2.css`) with contrast pairs, 44px targets, overflow prevention, reduced-motion media query, two-range responsive layout; recovery banners/buttons (`Resume research`, `Try again`) call same-run resume/replay with idempotency keys and keep partial output; deletion failure keeps dialog/entry and reuses same Idempotency-Key; PDF failure explicit; history corrupt degrades sidebar only. (Recommended)
B. Keep theme in component state with no persistence and use color alone for statuses.
C. Use custom JS click handlers for all disclosure widgets and modals without focus traps/Escape return.
D. Retry reconnect by creating a new run each time and clear partial output on error.

[Answer]: A. Centralize theme resolution/persistence/labels, focus traps + reducer focus requests, polite meaningful-only live region, native details, semantic-token responsive/reduced-motion CSS, same-run replay/resume recovery, idempotent delete retry, and truthful history degradation. [2026-12-17T23:42:00Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
