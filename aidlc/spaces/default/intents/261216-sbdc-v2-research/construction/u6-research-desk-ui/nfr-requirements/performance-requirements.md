# Performance Requirements — u6-research-desk-ui

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (FR12–FR15, FR18, NFR4, NFR6, NFR8), `contract-summary.md` (C-01/S-02 streaming events, PDF export), and `technology-stack.md` (existing `u1-shell` Vite/React/TypeScript stack). Targets are demo-grade UI responsiveness and bundle gates, not production SLOs or uptime claims.

## Requirement Summary

U6 must progressively render V2 events without blocking the main thread, keep the existing chat-first shell responsive, never fake progress/percentages, and stay inside the 150 KB gzip frontend bundle budget enforced as a failing CI gate.

## Performance Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.1 | Progressive event rendering | Each accepted V2 RunEvent updates visible state in the next render cycle with no artificial batching/deferral and no full-history reload; streaming deltas append to keyed state slices (messages, tools, evidence, auditor, report drafts) so rendering cost is bounded by visible elements. | UI tests emit ordered events through a ReadableStream SSE double and assert progressive DOM updates for planning, tool cards, evidence, Auditor, report sections, and terminal outcomes. |
| NFR4.2 | Truthful progress / no fabricated progress | Tool cards show only discrete queued/running/completed/error states and real summaries/output; PDF export shows `Preparing PDF…` while pending and never displays a fake percentage or simulated progress. | Source scan of `V2Conversation.tsx`/`V2Tool` rendering contains no fabricated percentage; `ResearchDeskUI.test.tsx` asserts tool card text contains no `%` and no progress animations outside real event states. |
| NFR4.3 | Frontend bundle budget | Initial JS/CSS assets referenced from `dist/index.html` plus split JS/CSS assets total ≤150 KB gzip (153,600 bytes), enforced by `u1-shell/scripts/assert-bundle-budget.mjs`; never lowered or skipped. | `npm --prefix u1-shell run build` runs Vite build then the budget script; measured U6 build total is 84,414 bytes gzip (JS 78,792 + CSS 5,622) ≤ 153,600. |
| NFR4.4 | Theme application before paint | Theme `data-theme` is applied from saved/system/dark resolution on mount before conversation content paints; no flash of unreadable text; toggling re-applies without reload. | `theme.test.ts` resolves saved/system/dark and `initTheme()` applies `data-theme`; UI test asserts shell/document root attribute and persistence. |
| NFR4.5 | Streaming/reconnect efficiency | SSE reconnect uses the opaque cursor from the last accepted event; duplicates are ignored without re-rendering state; gap detection triggers reconnect from the accepted cursor; terminal events close the stream immediately. | `SseClient.test.ts` asserts duplicate/gap/replay/terminal behavior and that reconnect URL carries cursor, not capability. |

## Measurement Method and Constraints

- Deterministic unit/DOM tests use Vitest/Testing Library with mocked fetch and ReadableStream SSE doubles; no live network, no provider keys, no real timers beyond small test delays (reconnect tests use `reconnectDelayMs: 2`).
- Bundle measurement is gzip of emitted JS/CSS assets via Node `zlib.gzipSync` in the existing budget script; the script path fix uses `fileURLToPath` for Windows while keeping the 153,600-byte threshold and failure exit unchanged.
- No external cache/CDN/analytics or new performance dependency is added; capability is never logged/rendered, keeping error/telemetry overhead minimal.

## Traceability

- NFR4 → NFR4.1, NFR4.2, NFR4.3, NFR4.4, NFR4.5.
