# Performance Design — u6-research-desk-ui

Grounded in `nfr-requirements/performance-requirements.md` (NFR4.1–NFR4.5), `nfr-requirements/security-requirements.md`, `nfr-requirements/accessibility-requirements.md`, `functional-design/functional-spec.md`, `functional-design/rules.md`, `contract-summary.md` (C-01/S-02), and `nfr-requirements/tech-stack-decisions.md`.

## Design Summary

U6 renders V2 events progressively through a pure reducer and keyed React state slices, uses authenticated fetch streaming with cursor replay, renders truthfully without fake progress percentages, applies theme before paint, and stays well inside the 150 KB gzip bundle budget by keeping the V2 entry graph free of the legacy markdown/HTML dependencies.

## Streaming Render Path (NFR4.1, NFR4.2)

- `SseClient` parses SSE frames incrementally from a `ReadableStream` reader (`TextDecoder` streaming, buffer split on blank lines, CRLF normalized), emitting each validated `RunEvent` immediately to `ResearchDeskUI`, which dispatches `{type:"EVENT"}` to the reducer. No batching/deferral or full-history fetch.
- Reducer state uses keyed slices so each event touches only its slice: `messages` by `messageId`, `tools` by `invocationId`, `evidence` by `evidence_id`, `reportDrafts` by `sectionId`, `auditor` single object, `activity` append-only list. Tool cards update in place in one DOM article keyed by `invocation_id`.
- Token-level deltas (`message_delta`, `tool_output_delta`, `report_section_delta`) do not update `state.live`; React renders only changed slices. No artificial timers/skeletons simulate work; tool cards show discrete queued/running/completed/error text and `PDF` shows `Preparing PDF…` while pending, never a percentage.
- Terminal events close the stream immediately (`isTerminalEvent`), preventing further work.

## Bundle Budget Strategy (NFR4.3)

- `src/main.tsx` mounts `ResearchDeskUI` (V2) and imports `styles/app.css` + additive `styles/v2.css`; legacy V1 `App.tsx`/`marked`/`dompurify` are tree-shaken out of the production entry graph while still compiled/tested for legacy tests.
- V2 contracts use the already-bundled `zod`; V2 markdown/report prose renders as escaped plain text with `white-space: pre-wrap` instead of adding markdown/HTML libs to the V2 graph. Icons are inline glyphs/text; no icon/font/analytics dependency; Google Fonts links removed in favor of system font fallback.
- Build gate remains `vite build && node scripts/assert-bundle-budget.mjs` with 153,600-byte limit; measured U6 output 84,414 bytes gzip (JS 78,792 + CSS 5,622). The script keeps its threshold/failure behavior; only Windows path resolution uses `fileURLToPath`.

## Theme Before Paint (NFR4.4)

- `theme.ts` resolves `localStorage["sbdc.theme"]` valid value → `matchMedia("(prefers-color-scheme: light/dark)")` → dark fallback. `initTheme()` sets `document.documentElement.dataset.theme` on mount; `ResearchDeskUI` mirrors `data-theme` on `.v2-shell` so tokens apply consistently. Toggling writes preference and applies immediately without reload. A `matchMedia` change listener updates theme only when no saved preference exists.

## Reconnect/Replay Efficiency (NFR4.5)

- `SseClient` tracks `lastSequence` (initialized from `v1.<sequence>` cursor prefix when provided) and `lastCursor`; duplicates ≤ last sequence are ignored before dispatch; gaps (> last+1) abort and reconnect from last accepted cursor; dropped streams auto-reconnect with exponential backoff (base 600ms capped 5s, max 5 attempts) then surface `interrupted` and allow manual `handle.resume()`; `ResearchDeskUI.handleResume` reuses the same run capability and calls `resume()` or reopens with last cursor, never `POST /runs`.
- Session initialization on a StreamEvent is bounded; server-side keyset replay remains U1-owned.

## Performance Verification

- Unit/DOM tests validate progressive state transitions, no `%` in tool cards, duplicate/gap/replay/terminal behavior, theme resolution/persistence, and single-flight.
- Build script verifies gzip budget; no claim of production SLO/uptime is made.

## Traceability

- NFR4.1, NFR4.2, NFR4.3, NFR4.4, NFR4.5; supports NFR6.4/NFR6.7.
