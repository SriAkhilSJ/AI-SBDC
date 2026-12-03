# NFR Requirements Questions — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/nfr-requirements/`
Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), unit `u1-shell` (kind: ui), Full mode.

Inputs read for this stage: `construction/u1-shell/functional-design/functional-spec.md`, `inception/requirements-analysis/requirements.md`, `inception/contract-design/contract-summary.md`, plus `inception/domain-design/components.md` (component catalogue) and `memory/project.md` (Tech Stack section is empty — no frontend stack decided yet).

These questions cover decisions the inputs do not settle. Answer all in one line, e.g. "1A 2B" — or say "your recommendation" and I will use the recommended option.

## Q1 — Frontend stack for the shell

The component catalogue (AppShell, PlaceResolver, ResearchOrchestrator, HistoryStore, ReportBuilder…) is framework-agnostic and the Tech Stack section of project memory is empty. Which stack should `tech-stack-decisions.md` lock for u1?

- **A (Recommended): React 18 + TypeScript + Vite.** Component inventory maps 1:1 to components; streaming/multi-state UI is well-trodden; largest ecosystem and hiring familiarity; fast dev builds; pairs with vitest + jsdom + Testing Library for the testid hooks already specified.
- **B: Svelte 5 + TypeScript + Vite.** Less boilerplate, compiled small runtime, simple reactive stores fit the run state machine; smaller ecosystem than React.
- **C: Vue 3 + TypeScript + Vite.** Composition API, gentle learning curve, solid ecosystem; middle ground on boilerplate.
- **D: Vanilla TypeScript + Vite (no framework).** Smallest dependency surface, truest to the "hand-rolled minimal CSS / system fonts" minimalism; the streaming UI and view-state machine then need manual DOM/state wiring (more code, more tests to write by hand).

Everything else in this stage is defaulted without a question (say so if you want any flipped):

- **Tooling:** `tsc --noEmit` + `vitest` (jsdom + Testing Library), same minimal shape as u3; no ESLint/Prettier unless you want them.
- **Views:** state-based (composer / stream / result / history) — no URL router; deep-linking to a past report is out of scope for the MVP.
- **Styling:** hand-rolled minimal CSS with system fonts and a small token file (per unit-of-work implementation notes); no CSS framework.
- **State:** plain stores/modules (no Redux/MobX-scale state library).
- **Storage:** browser `localStorage` only (per your confirmed Functional Design answers — cap 50, versioned records).

## [Answer]

Q1 A — React 18 + TypeScript + Vite, with the listed defaults for tooling, views, styling, state, and storage (no objections to any default).

## Consolidated Summary Confirmation

[Answer]: Looks correct
