# Delivery Planning Questions

## Context and Scope

- **Inputs:** approved `requirements.md`, `stories.md` (22 Must Have stories), refined `mockups.md`, `components.md`, `unit-of-work.md`, `unit-of-work-dependency.md`, `unit-of-work-story-map.md`, `contract-summary.md` (22 contract rows, 7 spec blocks), and `team-practices.md`.
- **Unit DAG:** strict dependency chain `U1 u1-research-skeleton → U2 u2-director-approval → U3 u3-research-workers-evidence → U4 u4-evidence-auditor → U5 u5-reporting-pdf → U6 u6-research-desk-ui → U7 u7-security-qualification`; no independent Unit pairs exist, so any Unit order is a topological order.
- **Affirmed practices:** walking skeleton first (V2 thin end-to-end slice verified by a recorded end-to-end command before later Units start); BDD scenario-first; pytest for Python and Vitest for TypeScript; 80% line coverage floor per package; typecheck, tests, and lint before merge; existing Next.js/Vercel frontend and PDF renderer preserved; no paid infrastructure budget and no AWS dependency.
- **Recorded Construction defaults in state:** Construction Checkpoints enabled; unit-major iteration; serial execution.
- **Team formation:** skipped in `mvp`; per the stage rule, `aidlc-developer-agent` (AI) is planned for every Bolt.

## Q1. [delivery] What should we build first?

Context: U1 is the first resolved Unit in the DAG and `skeleton: on` requires U1's full thin end-to-end slice before later Units. The choice below weights that rule against other sequencing heuristics.

A. Walking-skeleton-first, then risk-first for the remaining Units: prove the whole runtime path on `u1-research-skeleton` first, then de-risk Director/approval, evidence/tooling, auditor, reporting/PDF, UI, and qualification in dependency order. (Recommended)
B. Value-first: prioritize the most user-visible slices first where the DAG allows.
C. Risk-first only: order by highest technical uncertainty even if the slice is not end-to-end.
D. Formal WSJF-only ranking of Units ignoring the walking-skeleton-first requirement.
X. Other (please specify)

[Answer]: A. Walking-skeleton-first for `u1-research-skeleton`, then risk-first for the remaining Units in dependency order. [2026-12-17T13:55:44Z, **Mode:** chat]

## Q2. [delivery] Should we use a formal scoring model for Bolt order?

Context: the 7-Unit dependency graph is a single strict chain. A scoring model cannot change the topological order, but it can document economic rationale.

A. No numeric WSJF ranking; use a concise walking-skeleton-first plus risk-first rationale over the strict chain, with light WSJF-style reasoning in prose. (Recommended)
B. Light numeric WSJF scores per Unit for documentation only (scores cannot override the DAG order).
C. Full numeric WSJF formula with explicit value, time-criticality, risk-reduction, and job-size weights per Unit.
D. Value-first rationale only.
X. Other (please specify)

[Answer]: A. No numeric WSJF ranking; concise walking-skeleton-first plus risk-first rationale over the strict chain with light WSJF-style prose. [2026-12-17T13:55:44Z, **Mode:** chat]

## Q3. [delivery] How big should one Bolt be?

Context: a Bolt is one planned Construction delivery slice ending in something that runs and is verified; the recorded iteration default is unit-major, and each Unit already has a clear responsibility boundary.

A. One Unit of Work per Bolt: 7 Bolts in DAG order (`B1` through `B7`), each with its own Definition of Done, confidence hypothesis, and demo. (Recommended)
B. Bundle related Units into fewer Bolts (for example, combine Director/approval and workers/evidence, or reporting/PDF and UI), reducing to 4–5 Bolts.
C. Cut each Unit into multiple thin vertical slices across Units.
D. One mega-Bolt for all 7 Units.
X. Other (please specify)

[Answer]: A. One Unit of Work per Bolt: 7 Bolts in DAG order (`B1`–`B7`), each with its own Definition of Done, confidence hypothesis, and demo. [2026-12-17T13:55:44Z, **Mode:** chat]

## Q4. [delivery] Can several Bolts run in parallel, and should the recorded Construction settings stay as they are?

Context: the Unit DAG has no independent pair (every Unit after U1 depends on its predecessor), and the recorded state is Construction Checkpoints enabled, unit-major iteration, serial execution.

A. Keep it serial: one Bolt at a time in DAG order, unit-major iteration, Construction Checkpoints enabled with approval at each Unit checkpoint. Parallel Bolts are infeasible under the current strict chain. (Recommended)
B. Switch to stage-major iteration to allow later Code Generation batches (still no independent Unit pair exists in the current DAG, so batches remain single-Unit unless the DAG changes).
C. Keep serial Unit order but switch completion approvals to autonomous after the walking-skeleton checkpoint.
D. Run multiple mobs on separate Units simultaneously despite the dependency chain (requires changing Units Generation first).
X. Other (please specify)

[Answer]: A. Keep it serial in DAG order, unit-major iteration, Construction Checkpoints enabled with approval at each Unit checkpoint; parallel Bolts are infeasible under the strict chain. [2026-12-17T13:55:44Z, **Mode:** chat]

## Q5. [delivery] Which external dependencies or blockers should the plan track?

Context: the external-dependency map needs who owns each external dependency, lead time, blocked Bolt, and contingency if it slips; the MVP has no paid infrastructure budget.

A. Record the known external dependencies with owners, lead times, blocked Bolts, and contingencies: free-tier/local Python runtime + PostgreSQL hosting; LLM provider credentials/connectivity (live smoke only, deterministic doubles for tests); Vercel internal shared secret `SBDC_PDF_ADAPTER_SECRET` and preserved existing `/api/report/pdf` route; public-web source availability/rate limits; 12-hour demo delivery window; no paid budget. (Recommended)
B. Treat the work as fully AI-contained with no external blockers to track.
C. Defer all external dependency planning entirely to Infrastructure Design and keep this map empty.
D. Assume paid hosting/provider budget is available, removing the no-paid-budget constraint.
X. Other (please specify)

[Answer]: A. Record the known external dependencies with owners, lead times, blocked Bolts, and contingencies: free-tier/local Python runtime + PostgreSQL hosting; LLM provider credentials/connectivity (live smoke only, deterministic doubles for tests); Vercel internal shared secret `SBDC_PDF_ADAPTER_SECRET` and preserved existing `/api/report/pdf` route; public-web source availability/rate limits; 12-hour demo delivery window; no paid budget. [2026-12-17T13:55:44Z, **Mode:** chat]

## Q6. [delivery] What worries you most about this build, so we tackle it early?

Context: this chooses the risk register emphasis and early validation checkpoints for `risk-and-sequencing-rationale.md` and `bolt-plan.md`.

A. A balanced top-risk set tackled early: evidence integrity/no fabrication, provider/web bounded failures and timeouts, durable persistence/restart/approval, PDF/Vercel internal adapter boundary, and MVP scope/time discipline; validate through U1 walking skeleton, early U3/U4/U5 capability slices, and deterministic AT/security qualification in U7. (Recommended)
B. Provider outages/rate limits only.
C. Schedule/time pressure only.
D. UI quality/accessibility only.
X. Other (please specify)

[Answer]: A. Balanced top-risk set tackled early: evidence integrity/no fabrication, provider/web bounded failures and timeouts, durable persistence/restart/approval, PDF/Vercel internal adapter boundary, and MVP scope/time discipline; validate through U1 walking skeleton, early U3/U4/U5 capability slices, and U7 deterministic acceptance/security qualification. [2026-12-17T13:55:44Z, **Mode:** chat]

## Q7. [delivery] What has to be true for a Bolt to count as done (Definition of Done and confidence hypothesis)?

Context: team practices require scenario-first behavior tests, 80% per-package line coverage, typecheck/lint, and deterministic network-free tests; U1 must pass a recorded real end-to-end command before later Units start.

A. Every Bolt is done only when: BDD behavior scenarios are written first; tests pass with deterministic doubles and no API keys/network; Python packages meet the 80% line-coverage floor via pytest and TypeScript packages via Vitest; typecheck and lint/format pass; the Bolt's demo slice works; and the confidence hypothesis for that Bolt is confirmed by the demo/tests. For U1, the recorded real end-to-end verification command must pass before U2 starts. (Recommended)
B. Code compiles and a manual demo works; automated tests/coverage are optional until the final Unit.
C. Automated unit tests only, no BDD scenarios and no coverage floor per package.
D. Manual acceptance demo only, with tests deferred to Build and Test.
X. Other (please specify)

[Answer]: A. Every Bolt is done only when BDD behavior scenarios are written first; deterministic network-free tests pass with no API keys; Python packages meet the 80% line-coverage floor via pytest and TypeScript packages via Vitest; typecheck and lint/format pass; the demo slice works; and the confidence hypothesis is confirmed. U1's recorded real end-to-end verification command must pass before U2 starts. Verification command selection is deferred until the U1 checkpoint because V2 runtime/tests are greenfield. [2026-12-17T13:55:44Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
