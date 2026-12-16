# Scope Document

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`), the feasibility assessment (`ideation/feasibility/feasibility-assessment.md`), the constraint register (`ideation/feasibility/constraint-register.md`), and the confirmed answers in `scope-definition-questions.md` (Q1–Q7).

## In Scope (MVP)

- One complete end-to-end research cycle for one unfamiliar business idea: input → Director dynamically plans research → human approves the plan before execution → specialist research workers gather real sources → evidence is stored with provenance → Auditor challenges unsupported claims and sends them back for bounded rework → evidence-backed report separating verified findings, estimates, assumptions, and unknowns. [Q1][Q6][Q7]
- Research Director dynamic planning: the Director decides which research tasks are relevant instead of using a hardcoded sector list. [Q1][Q6]
- Human approval checkpoint after planning and before research execution, with interrupt and resume. [Q1][Q7]
- Mandatory specialist capabilities: Market Intelligence and Competitor Intelligence, plus web research and extraction tools and a shared evidence registry recording source URL, retrieval date, and supporting excerpt. [Q2][Q6][Q7]
- Evidence Auditor that challenges unsupported claims, requests bounded rework with a maximum of two cycles, then allows completion or an explicit stop with limitations. [Q1][Q2][Q7]
- Durable persistence and isolation: opaque run IDs, one unique LangGraph thread per run, PostgreSQL checkpoints that survive restart, isolated state between concurrent runs, no Base64-encoded request data as run IDs, and no in-memory-only production state. [Q7]
- Minimum security controls: secure secret/API-key handling, run isolation, input validation and safe tool permissions, and protection of research data and approval state. [Q2, feasibility; Q7]
- Preserve the existing Next.js frontend and PDF renderer; integrate the new Python LangGraph runtime over HTTP APIs and deploy it separately from the Vercel functions; use existing PDF export if feasible. [Q1][Q7]
- Evidence-backed final report distinguishing verified findings, estimates, assumptions, and unknowns. [Q1][Q7]
- Deterministic test doubles so the workflow can be tested without external API keys. [Acceptance tests]
- P0 capabilities only; P1 items are optional and only after the complete P0 workflow works. [Q2]

## Out of Scope (this version)

- Eight fully developed agents and every industry or research category. [Q2][Q6, Intent Statement]
- Optional P1 capabilities: financial scenario calculator, regulatory research, customer research, additional research connectors, improved dashboard/reporting UI. These remain optional and must not become hidden dependencies of the core workflow. [Q2]
- Production multi-user infrastructure, complete government data integrations, comprehensive industry coverage, autonomous supplier outreach, production security qualification, enterprise-scale deployment, UI redesign, and frameworks beyond LangGraph. [Intent Statement]
- A production-readiness claim: the 12-hour target is for a demonstrable MVP, not full production qualification. [Q1][Q5]
- In-memory-only production state, Base64-encoded request data as run IDs, and shared state between runs. [Q7]

## Value Stream

Research request (business idea + objectives + constraints) → Director dynamically plans research tasks → human approval gate (interrupt; persisted approval state) → Market Intelligence and Competitor Intelligence workers use web research and extraction tools to gather real sources → evidence registry stores provenance (URL, retrieval date, supporting excerpt) → Auditor challenges unsupported claims and requests bounded rework (maximum two cycles) → evidence-backed report separates verified findings, estimates, assumptions, and unknowns → frontend displays the result; PDF export using the existing renderer if feasible.

## Dependencies and Sequencing

- **Dependency order (Q3):** (1) research request/intent contract, opaque run/thread identity, and durable state; (2) Director dynamic planning; (3) human approval interrupt/resume; (4) specialist research workers with web research/extraction and the shared evidence registry; (5) Auditor bounded rework; (6) evidence-backed report generation. Frontend API integration and minimum security controls apply throughout.
- **Sequencing preference (Q4):** risk-first foundation, then one complete value-first vertical slice; add P1 extras only if time remains.
- **12-hour planning allocations (Q5):** runtime foundation 1.5h; Director planning 1.5h; human approval 1h; research and evidence 3h; Auditor 1.5h; reporting and integration 1.5h; qualification and demo 2h. If the schedule slips, drop optional capabilities rather than weakening persistence, isolation, evidence quality, or approval behavior.

## Scope Boundaries

- One complete workflow for one unfamiliar business idea; no requirement to support every industry or research category. [Q1][Q6]
- Two mandatory specialist capabilities: Market Intelligence and Competitor Intelligence. The Director dynamically selects relevant tasks; these are not an exhaustive fixed list. [Q2][Q6]
- Evidence integrity: no unsupported claim may be presented as verified. Preserve source URL, retrieval date, and supporting excerpt; clearly label estimates, assumptions, and unknowns. [Q1][Q7]
- Bounded Auditor: maximum two rework cycles, followed by completion or an explicit stop with limitations. [Q1][Q2][Q7]
- Durability and isolation: no in-memory-only production state, no Base64-encoded request data as run IDs, and no shared state between runs. [Q7]
- No hidden P1 dependencies: optional research capabilities and UI improvements cannot block the core workflow. [Q2]
- No production-readiness claim: the 12-hour target is a demonstrable MVP goal. [Q5]

## Success Metrics

- One unfamiliar business idea completes the entire workflow. [Intent Statement]
- At least 10 distinct, traceable sources across relevant research areas. [Intent Statement]
- Material verified claims have supporting evidence, using two independent sources where feasible. [Intent Statement]
- Every evidence record includes source URL, retrieval date, and supporting excerpt. [Intent Statement, Q7]
- Maximum two Auditor rework cycles per research run. [Intent Statement]
- Unsupported claims are classified as estimates, assumptions, or unknowns, never presented as verified facts. [Intent Statement]
- The workflow can be tested without external API keys using deterministic test doubles. [Acceptance tests]

## Required Acceptance Tests

- **AT-01:** Complete one end-to-end research workflow using an unfamiliar business idea.
- **AT-02:** Verify the Director produces a relevant, non-hardcoded research plan.
- **AT-03:** Verify execution cannot begin before human approval.
- **AT-04:** Verify approval and workflow resume after a runtime restart.
- **AT-05:** Verify two concurrent runs cannot read or overwrite each other's state.
- **AT-06:** Verify evidence records retain source URL, retrieval date, and supporting excerpt.
- **AT-07:** Verify the Auditor requests bounded rework for unsupported claims and stops after two cycles.
- **AT-08:** Verify the final report distinguishes verified findings, estimates, assumptions, and unknowns.
- **AT-09:** Verify the workflow can be tested without external API keys using deterministic test doubles.
- **AT-10:** Verify unavailable or blocked sources are reported as limitations, not fabricated evidence.

## Open Items

- Hosting validation for the Python runtime and PostgreSQL remains open (feasibility Q6; ASSUMPTION-01/03).
- LLM credential and provider connectivity smoke test remains open (feasibility Q7; ASSUMPTION-02, DEPENDENCY-03).
- In-product research-plan approver identity remains an accepted open assumption from Intent Capture.
