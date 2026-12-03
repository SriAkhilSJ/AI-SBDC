# Tech Stack Decisions — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/nfr-requirements/`
Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), unit `u1-shell` (kind: ui), Full mode. Summary confirmed before writing (auth 968a2bd9).
Answer: **Q1 A — React 18 + TypeScript + Vite**; all listed defaults accepted without objection.

## Inputs

Consumes for this stage: `functional-spec.md`, `requirements.md`, `contract-summary.md`, and `rules.md` (the u3 contract rules this shell honors — error table, key-safety, single-flight).
Also read: `inception/domain-design/components.md` (component catalogue), `memory/project.md` (Tech Stack section was empty — this file fills it for the UI), `memory/phases/construction.md`.

## Technology Selections

| Area | Choice | Rationale |
|------|--------|-----------|
| UI framework | **React 18 + TypeScript + Vite** (Q1 A) | Component catalogue maps 1:1 to components; streaming multi-state UI is well-trodden; largest ecosystem. Alternatives rejected: Svelte/Vue (B/C — viable but smaller ecosystem, no project tie), Vanilla TS (D — smallest surface but manual DOM/state wiring for the streaming machine and view states). |
| Language | TypeScript (strict) | Same language as u3/u2; `tsc --noEmit` is a hard gate; enables contract-typed event handling. |
| Build | Vite (dev + static `dist/` build) | Instant dev feedback; static output deploys to free static hosting at release (zero-budget mandate); no server rendering needed — the shell is a pure client app. |
| Contract types | `@sbdc/contracts` via `file:../u3-contracts` dependency | Single source of truth for envelopes/events (atomic-change rule): the shell validates SSE events with the same zod schemas u3 ships; no duplicated interfaces (NFR5.1). zod ≈ 13 KB gzip — accepted for boundary validation. |
| Testing | vitest + jsdom + @testing-library/react + @testing-library/user-event | Mirrors u3's minimal tooling; testid hooks from frontend-components.md are the automation anchors; construction testing standards (happy path + ≥2 edge cases) apply. |
| Lint/format | None (no ESLint/Prettier) | Minimal-tooling default accepted with Q1; `tsc --noEmit` + tests are the gates — same posture as u3. |
| Routing | None — state-based views (composer / stream / result / history) | Deep-links to past reports are out of MVP scope; one page, explicit view states. |
| State | Plain modules + React state (no Redux-scale library) | Run state machine + stores (HistoryStore) are small and local; construction error-handling standards keep faults explicit. |
| Styling | Hand-rolled minimal CSS with a small token file, system fonts | unit-of-work implementation notes; zero network font cost (RES1/NFR1.2); mandated sidebar + streaming layout from mockups. |
| Storage | Browser `localStorage` only (FD Q2 A/Q4 A) | No accounts/billing; cap 50, versioned records, silent eviction — decided and confirmed. |
| PDF | Requests the server's PDF endpoint; browser receives bytes (FD W4) | Contract has no share link; generation stays server-side (u3's `@react-pdf/renderer` function). |

## Compatibility (NFR2)

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| NFR2.1 | Browser matrix: **current and previous major** of Chrome, Edge, Safari, Firefox (evergreen, ES2020+ via Vite baseline); no IE. Layout honors the two confirmed ranges — phone < 768 px (drawer, single column, sticky action) and desktop ≥ 768 px (fixed 260 px sidebar) — with no horizontal scroll at 320 px. | NFR2; accessibility-checklist responsive ranges |

## Maintainability (NFR5)

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| NFR5.1 | Every component in frontend-components.md exists with its testid; tests cover happy path + ≥2 edge cases per behaviour; contract types come only from `@sbdc/contracts` (no local re-declarations); HistoryStore records carry `version` so future schema bumps migrate instead of break (FD Q4 A). | NFR5, construction Testing Standards, components.md testing hooks |

## Build & run commands (recorded for the plan)

- Dev: `npm run dev` (Vite)
- Verify (unit): `npx tsc --noEmit && npx vitest run`
- Output: static `dist/` (release-stage hosting concern, not this unit)
