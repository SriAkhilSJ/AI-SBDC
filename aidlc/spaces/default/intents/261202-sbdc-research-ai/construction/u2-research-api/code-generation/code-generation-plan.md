# Code Generation Plan — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/code-generation/`
Date: 2026-12-03
Stage: Code Generation (stage 17 of 19), unit `u2-research-api` (kind: service). Test strategy: **Standard** (5–8 tests per component + integration stubs), methodology **BDD** (scenarios first, then the code they describe), scope floor **mvp**: 80% line coverage + CI before merge.

## Summary

- Builds: The u2 research API — Next.js route handlers (`POST /api/runs`, `GET /api/runs/{runId}/stream` SSE, `POST /api/runs/{runId}/pdf`) over the ResearchOrchestrator/ModelGateway/ReportBuilder/FeedClient pipeline implementing `@sbdc/contracts`.
- Touches: new `u2-research-api/` package — `app/api/runs/**`, `src/{pipeline,model,feeds,report,lib,log,ratelimit}`, `tests/**`, `vitest.config.ts`, `tsconfig.json`, `next.config.mjs`, `vercel.json`, `.env.example`.
- Tests: ~50 BDD scenario + unit tests (5–8 per component across 8 components) + 2 integration stubs (SSE stream, PDF bytes); vitest; 80% line floor on `u2-research-api/src`.

## Story → step traceability

U2's 11 story rows (unit-of-work-story-map): **US2.1–2.4, US3.1–3.2, US4.1–4.2, US5.2, US6.2–6.3** (US1.x server side appears via BR1/contract validation).

| Plan steps | Stories | Rules / NFRs |
|---|---|---|
| 3–5 (run start) | US1.1 srv, US6.2 | BR1.1–1.2, BR5.5, BR8.2, NFR3/4 |
| 6–8 (streaming research) | US2.1–2.4, US3.1–3.2, US5.2 | BR2.1–2.4, BR3.1–3.2, BR4.1–4.4, BR6.1–6.2, BR6.5, NFR1 |
| 9–11 (PDF) | US4.1–4.2 | BR6.3, BR7.1–7.2 |
| 12–14 (errors & degradation) | US2.3, US6.2–6.3 | BR2.2–2.3, BR5.1–5.4, NFR3.1/4.1/5.1, W5 table |
| 15–18 (refactor, floors, config, docs) | all rows | Testing Contract, infrastructure-specification, cicd parity |

Data-model elements: **none new** — `ResearchRun`, `ResearchSection`, `SectorSpec`, `FeedResult`, `ModelRequest/ModelResponse`, `ReportDraft`, `PdfJob`, `RateBucket` are all named in `entities.md`; the in-memory run store is their container, not a new element. (No `## Assumptions` section applies; no `Adds:` line.)

## Implementation steps (BDD ordering per the Testing Contract)

### Slice 0 — Scaffold & runner

- [x] **Step 1 — Project structure & production configuration skeleton.** Create `u2-research-api/` as a standalone npm package (`@sbdc/research-api`, `type: module`, TypeScript strict — same shape as `u3-contracts`/`u1-shell`): dirs `app/api/runs/[runId]/stream/`, `app/api/runs/[runId]/pdf/`, `src/{pipeline,model,feeds,report,lib,log,ratelimit}`, `tests/{fixtures,integration}`. `package.json`: runtime `next`, `react`, `react-dom`, `@sbdc/contracts` `file:../u3-contracts`, `zod`, `@react-pdf/renderer`; dev `vitest`, `@vitest/coverage-v8`, `typescript`, `@types/node`, `@types/react`. `tsconfig.json` (strict), `next.config.mjs`, `vercel.json` (per `infrastructure-specification.md`: function streaming on, `/api/*` uncached), `.env.example` naming `VELONA_API_KEY` (name only, never a value). *(BR1, contract 1; infrastructure-specification.)*
- [x] **Step 2 — Test runner bootstrap (runner ready before the first scenario cycle).** `vitest.config.ts` (node env; `coverage.include: ["src/**"]`, `coverage.thresholds.lines: 80` — the threshold is never lowered to make a run pass); `test`/`typecheck` scripts; record the exact unit-scoped commands in `unit-test-instructions.md` (done alongside this plan). *(Testing Contract runner step.)*

### Slice 1 — Run start (POST /api/runs)

- [x] **Step 3 — Behavior scenarios (red).** `tests/run-start.scenarios.spec.ts`: invalid body → `400 validation` whole-request Problem, no run created; missing/blank `place` → 400 (never server-defaulted); `text` > 4000 chars → 400; emoji/unicode/long text accepted; valid body → `202 { runId }` with ResearchRun `created`; over-cap IP → `429` `retryable` Problem (BR5.5 buckets 3 runs/min + 30 req/min). *(US1.1 srv, BR1.1–1.2, BR8.2.)*
- [x] **Step 4 — Feature slice (green): run-start layers.** `src/lib/envelope.ts` (Problem constructor from the fixed safe-copy table — forbidden-pattern scrub), `src/lib/schemas.ts` (`StartRunRequestSchema` re-exported/adapted from `@sbdc/contracts`), `src/ratelimit/bucket.ts` (RateBucket, in-memory per instance), `src/pipeline/run-store.ts` (in-memory `ResearchRun` map — nothing persists, BR6.5), `app/api/runs/route.ts` (POST: validate → rate bucket → 202 → kick pipeline async). *(Same rows + NFR3.1 key-free path.)*
- [x] **Step 5 — Run the run-start scenarios until they pass.**

### Slice 2 — Research streaming (GET /api/runs/{runId}/stream)

- [x] **Step 6 — Behavior scenarios (red).** `tests/streaming.scenarios.spec.ts`: fixed catalogue slice of 3–5 sectors with catalogue display names only (BR3.1–3.2, Q1 A); `progress` narration uses safe copy ("shortlisting sectors", "checking sources for \<sector\>", "drafting section \<title\>"); per-sector public fetches with 5 s hard timeout in parallel (BR4.1, Q2 A); all-fail ⇒ section emitted `partial: true` and the run still completes (BR4.2, US2.4); `seq` monotonic from 1 (BR2.1); section content ≤ 32 768 bytes with `continuation: more` chunks (BR8.2); `complete` fires **only** with a valid `ReportPayload` (recommendation {sector, trending, problemStatement}, contacts[] place-scoped possibly empty, `savedAt` ISO) — interrupted/failed runs never emit `complete` (BR2.3, no-complete guarantee); English output (BR6.4). *(US2.1–2.4, US3.1–3.2, US5.2.)*
- [x] **Step 7 — Feature slice (green): streaming layers.** `src/feeds/catalogue.ts` (SectorSpec[3..5] fixed catalogue + `{place}` interpolation templates + sourceHints/contactsSeeds), `src/feeds/client.ts` (FeedClient: constructed-URL fetches only, 5 s timeout, FeedResult labelled untrusted content), `src/model/gateway.ts` (ModelGateway: `VELONA_API_KEY` read at call time, OpenAI-compatible chat-completions streaming fetch, ≤ 3 jittered in-run retries then `retryable`, key never in logs/errors/events — BR5.1–5.4), `src/report/builder.ts` (ReportDraft → `ReportPayloadSchema` validation before emit — a payload failing validation is `error retryable`, never a malformed `complete`), `src/log/logger.ts` (JSON families `run_start`/`run_complete` w/ `feeds_ms,model_ms,assembly_ms`/`model_stream`; request_id/run_id; no content — OBS4/SEC3), `src/pipeline/orchestrator.ts` (ResearchOrchestrator: shortlist → sources → synthesis per sector, partialKeys, seq emission, terminal transitions), `app/api/runs/[runId]/stream/route.ts` (SSE: seq-ordered events, write-through flush ≤ 250 ms tick, terminal ⇒ close; dead runId → 404 Problem). *(Same rows + NFR1.1–1.5.)*
- [x] **Step 8 — Run the streaming scenarios until they pass.**

### Slice 3 — PDF (POST /api/runs/{runId}/pdf)

- [x] **Step 9 — Behavior scenarios (red).** `tests/pdf.scenarios.spec.ts`: body `{ depth }` honored (Short lighter / Deep fuller synthesis render — BR6.3); raw `application/pdf` bytes, **no share link, never HTML** (BR7.1); dead/expired runId → Problem per contract (BR7.2); depth differing from the run's request is allowed (BR7.2); renderer crash → `retryable` Problem (W4). *(US4.1–4.2.)*
- [x] **Step 10 — Feature slice (green): PDF layers.** `src/report/pdf.tsx` (`@react-pdf/renderer` document rendering recommendation/trending/problem statement/contacts/sections from the in-memory ReportDraft; Short/Deep templates), `app/api/runs/[runId]/pdf/route.ts` (render in-function, stream raw bytes back; run still alive in run-store else Problem). *(Same rows; infrastructure-specification: PDF function, no object storage.)*
- [x] **Step 11 — Run the PDF scenarios until they pass.**

### Slice 4 — Errors & degradation (W5 table)

- [x] **Step 12 — Behavior scenarios (red).** `tests/errors.scenarios.spec.ts`: W5 mapping — schema violation → `400 validation` retryable:false; rate cap → `429` retryable:true; key missing/exhausted → `503 unavailable` before any provider call ("Research is temporarily unavailable" copy); provider idle/cold-start timeout → `retryable` (wake-up copy); mid-run provider drop → ≤ 3 jittered retries then `error retryable` event; idle window / listener gone → `error interrupted` event, stream closes, no auto re-open (BR2.2); any failure ⇒ no `complete`, nothing persisted (BR2.3/BR6.5); forbidden-pattern scrub: no key/internals/provider bodies in any envelope or log line (BR5.2, US6.3). *(US6.2–6.3, NFR3.1/4.1/5.1.)*
- [x] **Step 13 — Feature slice (green): error/degradation layers.** Complete the envelope table in `src/lib/envelope.ts`; RES2 idle-window → `interrupted` mapping in orchestrator + stream route; scrubbed `error` log family in `src/log/logger.ts`. *(Same rows.)*
- [x] **Step 14 — Run the error scenarios until they pass.**

### Slice 5 — Floors, config, docs

- [x] **Step 15 — Refactor while the whole scenario suite stays green** (shared types from `@sbdc/contracts`, dedupe prompts/envelope copy, tighten names).
- [x] **Step 16 — Unit tests to the per-component floor + integration stubs.** Complete 5–8 tests per component — `tests/routes.spec.ts` (start+stream routes), `tests/pdf-route.spec.ts`, `tests/orchestrator.spec.ts`, `tests/gateway.spec.ts`, `tests/feeds.spec.ts`, `tests/report.spec.ts`, `tests/envelope.spec.ts`, `tests/ratelimit.spec.ts` — plus key-boundary integration stubs `tests/integration/stream.int.spec.ts` (SSE over mocked gateway+feeds) and `tests/integration/pdf.int.spec.ts` (PDF bytes over a built ReportDraft). *(Testing Contract standard strategy + mvp floor.)*
- [x] **Step 17 — Environment & build configuration.** `npx tsc --noEmit` clean; `cd u2-research-api && npm run build` (`next build`) clean; `vercel.json` matches `infrastructure-specification.md` (streaming enabled, `/api/*` uncached, zero secrets in build graph); security headers parity (HSTS/nosniff/DENY at the edge). *(cicd-pipeline parity rule; infra spec.)*
- [x] **Step 18 — Documentation & traceability.** JSDoc on every exported API in `src/**`; `code-summary.md` content (built-with + how to run); `traceability.json` (stories/BRs/NFRs → source files); `source-manifest.json` listing every application-source path this unit creates (stage Step 5, before review).
- [ ] **Step 19 — Loop-back repair (Build-and-Test loop-back 1: SHELL-HOST).** Fix `app/[[...path]]/route.ts` shell-root resolution: it derives `public/shell` from the compiled module directory (`.next/server/app/[[...path]]/…` → `.next/public/shell`), so production `next start` serves the missing-shell fallback while dev works. Resolve via an exported helper `findShellRoot(cwd)` returning the first existing candidate of `<cwd>/public/shell` (stable under `next start`/`next dev` run from the package root) and the legacy module-relative path, returning null when none exists. Add regression scenario `tests/shell-host.scenarios.spec.ts`: (a) `findShellRoot(tempDir)` finds a fixture shell and null when absent; (b) `GET /` serves `index.html` with `no-cache` when a synced shell exists at cwd, otherwise the fallback notice (deterministic on CI where `public/shell` is not committed, and locally after sync); (c) hashed assets get `immutable`, HTML `no-cache` (infrastructure-specification cache rules); (d) unknown paths fall back to `index.html` (SPA). Story trace: infrastructure-design Q4 one-origin hosting + BR; extends the Step 1 shell-hosting slice. Keep `npx vitest run` green (69 existing + new regression) and `npx tsc --noEmit` clean.

## Testing Contract (rendered, sha256:4091ce11…)

Methodology **BDD**: "Write behavior scenarios first, then implement the code those scenarios describe, then run the suite." Slice steps above follow `plan_profile.steps` (scaffold → runner → scenarios → feature layers → green → refactor → config → docs); the "Frontend behavior" layer is omitted as genuinely inapplicable (u1 owns the UI; u2 is a service). Standard strategy volume (5–8 per component + integration stubs) and the mvp floor (80% lines, CI before merge) are both obligations — neither replaces the other.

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
