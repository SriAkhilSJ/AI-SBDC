# Code Generation Plan — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/code-generation/`
Date: 2026-12-03
Stage: Code Generation (stage 17 of 19), unit `u1-shell` (kind: ui), Full mode — **plan phase** (build follows plan approval).

## Scope

Build the complete shell application from the design stack: React 18 + TypeScript + Vite (Q1 A), consuming `@sbdc/contracts` (file dependency on `../u3-contracts`), rendering the mandated ChatGPT-style left history sidebar + streaming chat surface, with DOMPurify-sanitized markdown sections (Q1 A, nfr-design), PerfMarks observability (Q2 A), and the state machine per `functional-spec.md`.

Directory: **`u1-shell/`** at the repo root (sibling of `u3-contracts/`).

## Inputs (design authority)

`functional-design/functional-spec.md`, `functional-design/frontend-components.md`, `nfr-requirements/*` (NFR1–NFR5), `nfr-design/{performance-design,security-design,logical-components}.md`, `infrastructure-design/*`, `inception/domain-design/components.md`, `inception/contract-design/contract-summary.md`, `inception/refined-mockups/{mockups.md,accessibility-checklist.md}`.

## Dependency set (exact)

Runtime: `react`, `react-dom`, `marked` (markdown renderer), `dompurify` (sanitizer), `zod` (via contracts; direct dep for HistoryRecord schema), `@sbdc/contracts` (`file:../u3-contracts`).
Dev: `typescript`, `vite`, `@vitejs/plugin-react`, `vitest`, `jsdom`, `@testing-library/react`, `@testing-library/user-event`, `@testing-library/jest-dom`, `@types/react`, `@types/react-dom`, `@types/node`.

## Steps

All commands run exactly as written, cwd `u1-shell/` unless noted.

### Step 1 — Scaffold

1. Write `package.json` (name `@sbdc/shell`, type module, scripts: `dev`/`build`/`preview`/`test`/`typecheck`) with file tools only — no mkdir; parent directories are created by the file tools.
3. Write `tsconfig.json` (strict, JSX react-jsx, ES2020, moduleResolution bundler, types vitest/globals), `vite.config.ts` (react plugin, test config: environment jsdom, setupFiles `tests/setup.ts`, coverage v8 under `test/`, thresholds lines 80), `index.html` (root div, system-font stack, `<script type="module" src="/src/main.tsx">`), `tests/setup.ts` (`@testing-library/jest-dom` import), `.gitignore` (node_modules, dist, test, coverage).

### Step 2 — Install (exact commands, in order)

```
npm install
npm install react react-dom marked dompurify zod
npm install @sbdc/contracts file:../u3-contracts
npm install -D typescript vite @vitejs/plugin-react vitest jsdom @testing-library/react @testing-library/user-event @testing-library/jest-dom @types/react @types/react-dom @types/node
```

(`npm install` first materializes the written package.json; the contracts install symlinks the u3 package.)

### Step 3 — Source files (design→file map)

| File | Design source | Notes |
|------|---------------|-------|
| `src/main.tsx`, `src/App.tsx` | FD shell | mount, view routing by state |
| `src/state/ShellReducer.ts` | logical-components ShellReducer | state machine + single-flight + terminal gate |
| `src/state/StreamConsumer.ts` | StreamConsumer | zod event validation, unknown-ignore, rAF queue |
| `src/lib/PerfMarks.ts` | PerfMarks (Q2 A) | 4 marks, dev console report, prod no-op |
| `src/lib/HistoryStore.ts` | HistoryStore | index/payload, cap 50, version+validate-on-read, quota path |
| `src/lib/PlaceResolver.ts` | PlaceResolver | place-from-input → chip/ask |
| `src/lib/PdfClient.ts` | PdfClient | PdfRequest POST → bytes save + announce |
| `src/lib/DegradationRouter.ts` | DegradationRouter | Problem code → variant/copy |
| `src/components/MarkdownSection.tsx` | MarkdownSection (Q1 A) | marked → DOMPurify allowlist → single sanctioned innerHTML; links hardened |
| `src/components/*.tsx` | frontend-components.md inventory | AppShell, HistoryPanel/List/Item/Empty/Drawer, Composer, PlaceChip, PlaceAskField, ResearchAction, RecapLine, StreamRegion, ProgressLine, SectionCard, PartialBadge, ResultView, RecommendationCard, ContactsList, DepthSelector, DownloadButton, ErrorBlock, DegradationBlock, RetryButton, PrivacyNoticeModal, LiveRegion |
| `src/lib/contracts.ts` | NFR5.1 | **re-export only** from `@sbdc/contracts` — no local type re-declarations |
| `src/styles/tokens.css`, `src/styles/app.css` | styling default | system fonts, focus ring 2px, two responsive ranges |
| `vite.config.ts` size plugin or `scripts/assert-bundle-budget.mjs` | NFR1.2 BundleBudget | initial gzip ≤ 150 KB, run inside `npm run build` |

Every interactive component carries its `data-testid` from `frontend-components.md`.

### Step 4 — Tests

Per `unit-test-instructions.md`: suites for ShellReducer, StreamConsumer, MarkdownSection (XSS corpus), HistoryStore, PlaceResolver, PdfClient, DegradationRouter, PerfMarks, FocusManager/LiveAnnouncer, App flows (composer→stream→result, history open, degradation). Happy path + ≥2 edge cases each (construction Testing Standards).

### Step 5 — Verify (commands, exactly)

```
npx tsc --noEmit
npx vitest run
npm run build
```

All must exit 0 (build includes BundleBudget assert).

### Step 6 — Artifacts + sensors

1. `README.md` (run/dev/test commands, structure).
2. `code-summary.md` (build report: steps done, counts, notes).
3. Write records + `write-audit-log` for every file created.
4. `sensor-traceability --write-upstream` for traceability.json, fill coverage, fire sensors: `test-pass`, `test-coverage`, `traceability`, `source-manifest` (explicit writes list — **no directory claims that could sweep gitignored output**), `required-sections` as applicable.

## Out of scope

Deployment wiring (u1 infra design documents it; release stage executes), u2 API endpoints (unit's own stage), custom domain, Sentry.

## Testing Contract

```json
{
  "version": 1,
  "methodology": "bdd",
  "source": "team",
  "ordering": "Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.",
  "scope": "mvp",
  "test_strategy": "standard",
  "project_type": "greenfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "- **Methodology**: bdd\n- **Methodology evidence**: The person chose BDD in the interview (Q3 = C): behavior scenarios first, then the code they describe.\n- **Ordering**: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.\n- Scope floor: MVP targets 80% line coverage, run before merge."
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "bdd",
    "runner_step": "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
      "Behavior scenarios - define executable examples for the observable feature slice before implementation.",
      "Feature slice - implement the required data, repository, business, API, and frontend layers.",
      "Behavior scenarios - run the scenarios until they pass.",
      "Feature slice - refactor while the scenarios stay green.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:dcf1ee681e23184bfa94863c46cc0d3020c59e992bb686773ac045749afe46a4",
  "contract_sha256": "sha256:4091ce11f407b8bc4b252b575572bd4745de82c6a2b861e3307b2e1224fbd638"
}
```
