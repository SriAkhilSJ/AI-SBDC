# Code Summary — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/code-generation/`
Date: 2026-12-03
Stage: Code Generation (stage 17 of 19), unit `u1-shell` (kind: ui), Full mode. Plan approved (msg 698c4110, recorded "Approve Plan").

## Build result

| Gate | Command | Result |
|------|---------|--------|
| Types | `npx tsc --noEmit` | **exit 0** (strict, noUnused) |
| Tests | `npx vitest run` | **70/70 pass, 10/10 files** (happy path + ≥2 edge cases per behaviour) |
| Build + budget | `npm run build` | **exit 0** — initial JS+CSS **94 853 bytes gzip** ≤ 153 600 budget (NFR1.2) |

## Steps executed (per plan)

1. **Scaffold** — `package.json`, `tsconfig.json`, `vite.config.ts` (vitest config, coverage v8 under `test/`, lines 80), `index.html`, `tests/setup.ts`, `.gitignore`, `scripts/assert-bundle-budget.mjs` — file tools only, no mkdir.
2. **Install (exact plan commands)** — `npm install`; `npm install react react-dom marked dompurify zod`; `npm install @sbdc/contracts file:../u3-contracts`; `npm install -D <dev set>`. Corrections applied after the plan ran: `react@18`/`react-dom@18` + `@types/react@18` (Q1 A says React 18; the unpinned install pulled 19) and `zod@3.25.76` (aligns with u3's zod — single version across the contract boundary).
3. **Source** — 11 lib/state files + 9 component files + App/main/styles per the plan's design→file map; every interactive element carries its `frontend-components.md` testid.
4. **Tests** — the 10 suites from `unit-test-instructions.md`.
5. **Verify** — the three commands above, all green.
6. **Artifacts** — README.md (this stage's), this code-summary, write records, sensors.

## Build notes (deviations & fixes, all plan-consistent)

- **Stream lifecycle:** the run-start effect's cleanup initially closed the live SSE handle when phase moved `submitting → streaming` (deps change). Fixed: cleanup only guards the async start; the stream closes on terminal events/disconnect/unmount (contract: no auto re-open).
- **Save → sidebar refresh:** entering `result` fires save in a parent effect after the child history panel already read the store. Fixed with `historyTick` (HISTORY_SAVED/SAVE_FAILED actions) driving the panel's refresh key.
- **Composer place flow:** the form defers entirely to App — resolver decides chip vs ask-field; privacy notice gates the first run before any network call.
- **jsdom Blob caveat:** `new Response(blob)` fails under jsdom (Blob lacks `.stream()` for undici) — tests use a string body; production code path unchanged (browser Blob).
- **Continuation merge:** `SectionView.more` tracks the previous event's `continuation: "more"` so same-key chunks append (contract §section).
- **React 18 + zod 3.25.76 pins** (above) keep Q1 A and the u3 contract boundary honest.

## Coverage

Configured: v8 under `test/`, threshold lines 80 — fired via the coverage sensor in the sensor step.
