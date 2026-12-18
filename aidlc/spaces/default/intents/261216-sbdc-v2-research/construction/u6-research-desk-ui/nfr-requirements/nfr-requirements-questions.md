# NFR Requirements Questions — u6-research-desk-ui

## Context and Scope

- **Unit:** `u6-research-desk-ui` (U6, kind `ui`, existing Vercel Vite/Next.js React frontend extension).
- **Inputs:** `functional-spec.md`, `rules.md`, `requirements.md` (FR1, FR5, FR12–FR22, NFR1/2/4/5/6/7/8), `contract-summary.md` (C-01/S-01, C-01/S-02, browser-storage exception, error envelopes, PDF export), `technology-stack.md` (existing React 18/Vite/TypeScript/Zod/Vitest stack), and refined-mockup accessibility/theme/design-system specs.
- **Purpose:** pin measurable UI NFRs for security/privacy, reliability/reconnect, accessibility/theme/responsive, deterministic testability, and quality gates. Already settled and not re-asked: preserve existing stack and 150 KB gzip bundle budget; no new framework/design system/dashboard; 80% line coverage floor / BDD / Vitest / Testing Library; strict TypeScript; deterministic network-free tests with fetch/SSE doubles; no live provider keys; no paid telemetry.

## Q1. [security] What exact browser-storage and transmission contract should U6 implement for the run capability and history?

Context: the contract intentionally allows U6's local history index to store the actual opaque bearer run capability under an explicit exception, with controls for same-origin storage only, no provider credentials/raw Authorization headers, strict CSP/no third-party scripts, safe text rendering, capability only in Authorization Bearer to the runtime origin, never URL/DOM/logs/telemetry/sample data, and entry removal only after successful `POST /runs/delete` 200.

A. Implement `HistoryIndex` over same-origin `localStorage` key `sbdc.v2.history` with Zod-validated whitelisted entries `{capability, label, status, createdAt, updatedAt, retryAllowed?}`; label is idea summary (≤60 chars) and status is the exact FR22 history label. Never render capability or include it in URL/query/body/cookie/filename/logs. Attach capability only as `Authorization: Bearer` on runtime-origin requests via `RunGateway`/`SseClient`; create-run POST has no Authorization. Remove entry only after 200 delete; failures (including 503 deletion_incomplete) keep entry/dialog. Ship strict CSP in `index.html` with no third-party scripts/fonts/iframes; render all untrusted/model/evidence text via React text nodes with no `dangerouslySetInnerHTML`/`innerHTML`; allow evidence links only for http(s); error copy is fixed safe text. Document persistent-storage XSS risk and cover with negative tests. (Recommended)
B. Store full run inputs and raw Authorization headers in localStorage for easier debugging.
C. Put the capability in the SSE query string and use `EventSource`.
D. Skip CSP and sanitization because React escapes text by default.

[Answer]: A. Use same-origin whitelisted `sbdc.v2.history` with actual capability + safe label/status/timestamps only; capability only in Authorization Bearer to runtime origin and never rendered/URL/logged; remove only after delete 200; strict CSP/no third-party scripts; safe React text rendering and http(s)-only links; fixed safe error copy; test the persistent-storage XSS risk controls. [2026-12-17T23:20:00Z, **Mode:** chat]

## Q2. [design] What measurable accessibility, theme, and responsive targets should U6 commit to?

Context: NFR6/FR12 and refined mockups require WCAG 2.1 AA baseline, keyboard-first operation, visible focus, named landmarks/headings, polite live-region announcements (never per-token), sufficient contrast, reduced motion, 44px mobile targets, no horizontal overflow, and theme precedence saved → system → dark with persistence.

A. Commit to: WCAG 2.1 AA semantic tokens light/dark from `design-system-mapping.md` (normal text ≥4.5:1, large/UI/focus ≥3:1; status always text+icon); single header native button labelled `Switch to light theme`/`Switch to dark theme`; theme resolution saved `sbdc.theme` → `prefers-color-scheme` → dark fallback applied to document root before paint and updated on system change without saved preference; skip link first focusable to composer; named landmarks (banner header, `Research history sidebar`, `AI-SBDC conversation`, composer form); modal/drawer Tab trap + Escape + focus return; validation focus first invalid field; reject focus composer; terminal outcome focus heading; polite live region only meaningful status changes; native `<details>` progressive disclosure; 44×44px targets; no horizontal overflow at 320px; `prefers-reduced-motion` disables animations/transitions; responsive two-range model `<768px` mobile drawer/top strip and `>=768px` fixed 260px sidebar with 24px tablet/32px desktop padding. (Recommended)
B. Implement keyboard/ARIA only for dialogs and ignore live region/focus rules.
C. Keep light theme only and system-theme only with no persistence.
D. Add a new component library/design system to achieve accessibility.

[Answer]: A. Implement semantic light/dark tokens, exact theme precedence/persistence/labels, skip link, named landmarks, focus management/traps and returns, polite meaningful-only live announcements, native details, 44px targets, reduced motion, no overflow at 320px, and the two-range responsive model without a new design system. [2026-12-17T23:21:00Z, **Mode:** chat]

## Q3. [quality] How should reliability, deterministic testability, bundle budget, and coverage be verified for U6?

Context: NFR2/5/8, FR13/FR17, and team practices require deterministic network-free tests with fetch/SSE doubles, 80% line coverage floor, strict TypeScript, BDD scenarios, and the 150 KB gzip `u1-shell` bundle budget as a failing gate.

A. Implement pure reducer + client tests + DOM integration tests under `u1-shell/tests/v2/` using Vitest/Testing Library with mocked fetch and ReadableStream SSE doubles (no network/provider keys): state rendering S1–S17, API client/security/auth transmission, SSE reconnect/replay/dedupe/gap, theme resolution/persistence, focus/dialog/drawer traps, history persistence/reopen/delete failure/success, privacy, CSP/XSS/XSS-source scan, credential-storage negatives, and bundle budget. Keep strict `tsc --noEmit`, preserve all legacy V1 tests, run `npm --prefix u1-shell run build` which runs `assert-bundle-budget.mjs` (150 KB gzip) and verify total gzip ≤150 KB; record honest caveats where current u1-shell tooling lacks installed coverage/lint/format binaries rather than weakening or faking gates. (Recommended)
B. Use live network/provider calls in tests and skip bundle budget if close.
C. Lower the 150 KB budget or remove legacy tests to make room.
D. Add a new test framework and lint/format tooling to the package now.

[Answer]: A. Add Vitest/Testing Library tests under `u1-shell/tests/v2/` using deterministic fetch/SSE doubles and strict typecheck, preserve legacy tests, run production build + 150 KB gzip budget gate, and record honest tooling caveats without weakening gates or adding new tooling. [2026-12-17T23:22:00Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
