# @sbdc/shell — u1-shell

The browser shell for the SBDC research MVP: ChatGPT-style left history sidebar + streaming research chat, per the mandated design (project.md). React 18 + TypeScript + Vite; consumes `@sbdc/contracts` (symlinked from `../u3-contracts`).

## Commands

```bash
npm install        # install dependencies
npm run dev        # Vite dev server
npm test           # vitest run (jsdom + Testing Library)
npm run typecheck  # tsc --noEmit
npm run build      # vite build + BundleBudget assert (initial JS ≤ 150 KB gzip)
```

Unit verification gate: `npx tsc --noEmit && npx vitest run` (plus `npm run build` for the bundle budget).

## Structure

```
src/
  App.tsx                 — orchestration: reducer + run/stream/save effects
  state/ShellReducer.ts   — run state machine (single-flight, terminal-event gate)
  state/StreamConsumer.ts — SSE consumption, zod validation, unknown-event ignore
  lib/                    — HistoryStore, PlaceResolver, PdfClient, DegradationRouter, PerfMarks, contracts re-export
  components/             — AppShell, HistoryPanel, Composer, StreamView, ResultView,
                             Blocks, MarkdownSection (DOMPurify), PrivacyNoticeModal, LiveRegion
  styles/app.css          — hand-rolled tokens; phone <768px drawer, desktop ≥768px sidebar
tests/                    — 10 suites (reducer, stream, XSS corpus, storage, flows, …)
scripts/assert-bundle-budget.mjs — NFR1.2 gzip budget gate (runs inside npm run build)
```

## Design authorities

`aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/` — functional-design, nfr-requirements, nfr-design, infrastructure-design, code-generation (plan + test instructions).
