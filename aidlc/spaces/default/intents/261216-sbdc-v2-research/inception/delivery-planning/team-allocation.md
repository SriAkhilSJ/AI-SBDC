# Team Allocation

Grounded in `team-practices.md`, `requirements.md`, `stories.md`, `mockups.md`, `components.md`, `unit-of-work.md`, `unit-of-work-dependency.md`, `unit-of-work-story-map.md`, and `contract-summary.md`.

A **Bolt** is one planned Construction delivery slice ending in something that runs and is verified. A **mob** is the small delivery group working together on one Bolt. Team Formation was skipped for this `mvp` scope, so the stage rule plans `aidlc-developer-agent` (AI) as the delivery mob for every Bolt. There are no separate human mob teams, no parallel mobs, and no Program Board with multiple concurrent teams; the plan is a single serial delivery line.

## Planned Bolt-to-Mob Assignment

| Bolt | Unit of Work | Planned Mob | Driver Focus | Checkpoint Approval |
|---|---|---|---|---|
| B1 | `u1-research-skeleton` (U1) | `aidlc-developer-agent` (AI) | Runtime/persistence/API skeleton, end-to-end verification command, real lifecycle and approval/evidence/audit/report slice with external doubles | Human approval at U1 checkpoint after BDD tests, coverage, lint/typecheck, and passing recorded end-to-end verification command |
| B2 | `u2-director-approval` (U2) | `aidlc-developer-agent` (AI) | Dynamic Director plan/plan_version, approval interrupt/resume, rejection and planning-failure linked retry | Human approval at U2 checkpoint; U1 verification must already have passed |
| B3 | `u3-research-workers-evidence` (U3) | `aidlc-developer-agent` (AI) | Mandatory Market + Competitor workers, safe web tooling/ToolInvocation, EvidenceRegistry provenance/dedup/independence/conflicts | Human approval at U3 checkpoint |
| B4 | `u4-evidence-auditor` (U4) | `aidlc-developer-agent` (AI) | Evidence Auditor findings, max-two rework cycles, classifications, terminal outcome criteria | Human approval at U4 checkpoint |
| B5 | `u5-reporting-pdf` (U5) | `aidlc-developer-agent` (AI) | ReportComposer four sections, PdfExportAdapter and Vercel-side V2 PDF endpoint/internal secret | Human approval at U5 checkpoint |
| B6 | `u6-research-desk-ui` (U6) | `aidlc-developer-agent` (AI) | ResearchDeskUI S1–S17 including S2A, V2 API/SSE client, accessible themes/responsive, 150 KB budget | Human approval at U6 checkpoint |
| B7 | `u7-security-qualification` (U7) | `aidlc-developer-agent` (AI) | Deterministic AT-01–AT-10 acceptance and security qualification, CI gates, packaging evidence | Human approval at U7 checkpoint and final Delivery Planning gate |

## Mob Working Agreement

- **Single serial line:** the AI delivery agent works B1 → B7 in order; no two Bolts run simultaneously because the Unit DAG is a strict chain and the recorded execution mode is serial/unit-major.
- **Roles within the AI mob:** for each Bolt, `aidlc-developer-agent` acts as driver for implementation and as navigator for self-review against the approved contracts, requirements, stories, mockups, and tests; architecture/quality checks use the declared stage sensors and existing review tooling where enabled.
- **Knowledge continuity:** the same AI agent carries context across consecutive Bolts; each Bolt leaves its BDD scenarios, tests, coverage evidence, demo script, and contract-conformance evidence in the record for the next Bolt.
- **Human checkpoints:** the single project owner (human) approves each Unit checkpoint with Construction Checkpoints enabled; no autonomous completion was selected.
- **Supporting expertise:** no separate human specialists are assigned; the `aidlc-developer-agent` owns implementation across the Python runtime, PostgreSQL repository adapters, Next.js/Vercel UI/PDF adapter, and qualification harness, escalating architecture/contract questions to the human via the approval process.

## Capability Coverage

| Capability | Bolt Owner | Supporting Contract / Specification |
|---|---|---|
| Runtime/API/PostgreSQL durability | B1 U1 | `contract-summary.md` C-01–C-03, C-13; `components.md` ResearchOrchestrator/RunGateway |
| Director/approval/rejection/retry | B2 U2 | `contract-summary.md` C-03, C-14, C-18; `requirements.md` FR3–FR5, FR22 |
| Workers/Evidence/Tooling | B3 U3 | `contract-summary.md` C-04–C-06, C-11–C-12, C-15, C-19; `requirements.md` FR6–FR8, FR18–FR19 |
| Auditor bounded rework/outcomes | B4 U4 | `contract-summary.md` C-07–C-08, C-16, C-20; `requirements.md` FR9–FR10 |
| Report/PDF adapter | B5 U5 | `contract-summary.md` C-09–C-10, C-17, C-21; `requirements.md` FR11, FR15 |
| Research Desk UI | B6 U6 | `contract-summary.md` C-01–C-02; `mockups.md` S1–S17/S2A; `requirements.md` FR12–FR14, FR20–FR21, NFR6, NFR8 |
| Qualification/packaging | B7 U7 | `contract-summary.md` C-22; `requirements.md` NFR1–NFR8; `team-practices.md` |

## Escalation and Handoff

- Any contract ambiguity discovered while implementing a Bolt is raised to the human at that Bolt's checkpoint; no consumer silently changes a provider payload.
- B1 must not pass its checkpoint until its real recorded end-to-end verification command passes; U2–U7 start only after the preceding Bolt checkpoint is approved.
- If a Bolt exceeds its time budget, the drop-first order in `bolt-plan.md` applies; mandatory persistence, isolation, evidence quality, approval behavior, and qualification gates are never weakened.
