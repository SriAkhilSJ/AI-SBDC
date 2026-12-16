# Intent Backlog

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`), the feasibility assessment (`ideation/feasibility/feasibility-assessment.md`), the constraint register (`ideation/feasibility/constraint-register.md`), and the confirmed answers in `scope-definition-questions.md` (Q1–Q7). Prioritized with MoSCoW; sequencing is risk-first foundation then one complete value-first vertical slice (Q4).

## Must Have (P0)

- **U1 — Runtime Foundation** — FastAPI, LangGraph, typed contracts, PostgreSQL durable checkpoints, opaque run identity, one unique thread per run, and run isolation. Priority: P0. Dependencies: none. Acceptance: AT-04, AT-05, AT-09. (Q1, Q3, Q7)
- **U2 — Director** — Understand the business idea and dynamically generate relevant research tasks without hardcoded sector or research-category lists. Priority: P0. Dependencies: U1. Acceptance: AT-01, AT-02. (Q1, Q6)
- **U3 — Approval Workflow** — Human approval interrupt after planning and before research execution, persisted approval state, and resume. Priority: P0. Dependencies: U1, U2. Acceptance: AT-03, AT-04. (Q1, Q3, Q7)
- **U4 — Research Workers** — Market Intelligence and Competitor Intelligence specialist workers, web research and extraction tools, and the shared evidence registry. Priority: P0. Dependencies: U1, U3. Acceptance: AT-06, AT-10 (and AT-01). (Q2, Q6)
- **U5 — Evidence & Auditor** — Evidence provenance, claim validation, Auditor challenge, bounded rework with maximum two cycles, and classification of unsupported claims as estimates, assumptions, or unknowns. Priority: P0. Dependencies: U4. Acceptance: AT-06, AT-07, AT-08, AT-10. (Q1, Q2, Q7)
- **U6 — Reporting & Integration** — Evidence-backed final report, Next.js frontend API integration, and PDF export using the existing renderer if feasible. Priority: P0. Dependencies: U5. Acceptance: AT-01, AT-08. (Q1, Q7)
- **U7 — Security & Qualification** — Run isolation, restart recovery, input validation, safe tool permissions, secret handling, end-to-end tests, and demonstration readiness. Priority: P0; applies across U1–U6. Dependencies: U1–U6. Acceptance: AT-03, AT-04, AT-05, AT-09, AT-10. (Q5, Q7)

The Director dynamically decides which research tasks are relevant. The two mandatory workers are initial capabilities, not an exhaustive fixed list of every research category the product can ever support. (Q6)

## Should Have

- Nothing else is committed for this MVP; P0 must complete first.

## Could Have (P1 — optional only after the complete P0 workflow works)

- **P1-FIN** — Financial scenario calculator. (Q2)
- **P1-REG** — Regulatory research. (Q2)
- **P1-CUST** — Customer research. (Q2)
- **P1-CONN** — Additional research connectors. (Q2)
- **P1-UI** — Improved dashboard and reporting UI. (Q2)

## Won't Have (this time)

- All 12 research types and eight fully developed agents. (Q2, Q6, Intent Statement)
- Production multi-user infrastructure, complete government data integrations, comprehensive industry coverage, autonomous supplier outreach, production security qualification, enterprise-scale deployment, UI redesign, and frameworks beyond LangGraph. (Intent Statement)
- Hidden P1 dependencies that block the core workflow. (Q2)
- In-memory-only production state, Base64-encoded request data as run IDs, and shared state between runs. (Q7)

## Sequencing

Risk-first foundation followed by one complete value-first vertical slice (Q4). Dependency order: U1 Runtime Foundation → U2 Director → U3 Approval Workflow → U4 Research Workers → U5 Evidence & Auditor → U6 Reporting & Integration; U7 Security & Qualification applies throughout (Q3).

12-hour planning allocations (Q5): runtime 1.5h; Director 1.5h; approval 1h; research/evidence 3h; Auditor 1.5h; reporting/integration 1.5h; qualification/demo 2h. If time slips, drop P1 extras first; do not weaken persistence, isolation, evidence quality, or approval behavior.
