# Scope Definition & Prioritization Questions

## Q1. [product] What is the minimum viable scope that delivers value?

A. One complete end-to-end research cycle for one unfamiliar business idea: input → Director dynamically plans research → human approves the plan before execution → specialist research workers gather real sources → evidence stored with provenance → Auditor challenges unsupported claims and sends them back for bounded rework → evidence-backed report separating verified findings, estimates, assumptions, and unknowns. Preserve the existing Next.js frontend and PDF renderer; add the Python LangGraph runtime with durable PostgreSQL persistence and minimum security controls; demonstrate the complete cycle.
B. Only architecture documents and a static UI prototype.
C. A full eight-agent research organization with all research types and government integrations.
D. Only fixes to V1 template outputs.
E. Not yet defined.
X. Other (please specify)

[Answer]: A. One complete, evidence-backed research cycle for one unfamiliar business idea: input → Director dynamically plans research → human approves the plan before execution → specialist research workers gather real sources → evidence stored with provenance → Auditor challenges unsupported claims with bounded rework → evidence-backed report separating verified findings, estimates, assumptions, and unknowns. Preserve the existing Next.js frontend and PDF renderer; add the Python LangGraph runtime with durable PostgreSQL persistence and minimum security controls. [2026-12-16T18:42:13Z, **Mode:** chat]

## Q2. [product] What capabilities are must-have versus nice-to-have for this MVP?

A. Must-have: dynamic research plan with human approval; Market Intelligence and Competitor Intelligence specialist capabilities; web research and extraction tools; shared evidence registry with source URL, retrieval date, and supporting excerpt; Auditor with bounded rework; durable PostgreSQL checkpoints and run isolation; evidence-backed report. Nice-to-have (P1 only if time remains): financial scenario calculator, regulatory research, customer research, improved dashboard, additional research connectors.
B. Must-have: all 12 research types and eight fully developed agents. Nice-to-have: none.
C. Must-have: only the report template. Nice-to-have: everything else.
D. Not yet defined.
E. None; not applicable.
X. Other (please specify)

[Answer]: A. Market and Competitor Intelligence are mandatory P0 capabilities. Optional P1 capabilities are financial scenario calculator, regulatory research, customer research, additional research connectors, and improved dashboard/reporting UI. Clarification: optional research capabilities must not become hidden dependencies of the core workflow. Financial, regulatory, and customer research remain optional and are dropped first if time is tight. [2026-12-16T18:42:13Z, **Mode:** chat]

## Q3. [engineering] What are the dependencies between the MVP capabilities?

A. In order: (1) research request/intent contract, opaque run/thread identity, and durable state; (2) Director dynamic planning; (3) human approval interrupt/resume; (4) specialist research workers with web research/extraction and the shared evidence registry; (5) Auditor bounded rework; (6) evidence-backed report generation. Frontend API integration and minimum security controls apply throughout.
B. All capabilities can be built independently in parallel with no shared state.
C. Report generation first, then planning and research.
D. Not yet defined.
E. No dependencies identified.
X. Other (please specify)

[Answer]: A. Contracts and persistence → Director → approval → research workers and evidence → Auditor → report. Frontend API integration and minimum security controls apply throughout. [2026-12-16T18:42:13Z, **Mode:** chat]

## Q4. [delivery] What sequencing preference should govern implementation?

A. Risk-first foundation, then one value-first vertical slice: prove the runtime, durable state, and approval interrupt first, then complete one end-to-end research cycle; add P1 extras only if time remains.
B. Value-first UI polish first, then backend.
C. Dependency-first strictly by layer: all infrastructure, then all agents, then report.
D. Not yet defined.
E. No preference.
X. Other (please specify)

[Answer]: A. Risk-first foundation followed by one complete value-first vertical slice. [2026-12-16T18:42:13Z, **Mode:** chat]

## Q5. [delivery] Are there hard deadlines tied to specific capabilities?

A. The 12-hour MVP window is the hard deadline for one complete end-to-end demonstration; all Must-Have capabilities must be demonstrable by then; P1 extras are not required and are dropped if time is tight.
B. The 12-hour deadline applies only to documentation, not the demonstration.
C. No hard deadline.
D. Not yet defined.
E. Not applicable.
X. Other (please specify)

[Answer]: A. All Must-Have capabilities must be demonstrable within the 12-hour window; P1 extras are dropped first if time is tight. Planning allocations: runtime foundation 1.5h, Director planning 1.5h, human approval 1h, research and evidence 3h, Auditor 1.5h, reporting/integration 1.5h, qualification and demo 2h. If the schedule slips, remove optional capabilities rather than weakening persistence, isolation, evidence quality, or approval behavior. [2026-12-16T18:42:13Z, **Mode:** chat]

## Q6. [product] Which specialist research workers are must-have for the MVP?

A. Market Intelligence and Competitor Intelligence are the two required specialist workers; the MVP needs a working set of specialist research capabilities, not eight fully developed agents. P1 optional extras: Financial scenario calculator, Regulatory research, Customer research.
B. All 12 research types (market, competitor, customer, industry, product, marketing, pricing, financial, supplier/operations, regulatory, location, risk) must be fully developed.
C. No specialist workers; the Director writes everything.
D. Not yet defined.
E. None.
X. Other (please specify)

[Answer]: A. Market Intelligence and Competitor Intelligence are the two mandatory specialist workers. The Director dynamically decides which research tasks are relevant; the two mandatory workers are initial capabilities, not a hardcoded list of every research category the product can ever support. [2026-12-16T18:42:13Z, **Mode:** chat]

## Q7. [engineering] What persistence, isolation, approval, and reporting behaviors are in scope for the MVP?

A. Opaque run IDs with one unique LangGraph thread per run; durable PostgreSQL checkpoints surviving restart; isolated runs that cannot share state; human approval interrupt/resume; shared evidence registry; report distinguishing verified findings from estimates, assumptions, and unknowns; minimum security controls; existing PDF renderer for export if feasible.
B. In-memory run storage; base64 run IDs; no approval persistence.
C. Full multi-tenant production infrastructure with enterprise security qualification.
D. Not yet defined.
E. None beyond a demo script.
X. Other (please specify)

[Answer]: A. Opaque run IDs with one unique LangGraph thread per run; durable PostgreSQL checkpoints surviving restart; isolated runs that cannot share state; human approval interrupt/resume; shared evidence registry; report distinguishing verified findings from estimates, assumptions, and unknowns; minimum security controls; existing PDF renderer for export if feasible. [2026-12-16T18:42:13Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Q1 Minimum viable scope — One complete, evidence-backed research cycle for one unfamiliar business idea, preserving Next.js frontend/PDF renderer, adding Python LangGraph runtime with durable PostgreSQL persistence and minimum security controls.
- Q2 Must-have vs nice-to-have — Market and Competitor Intelligence are mandatory P0; financial scenario calculator, regulatory research, customer research, additional connectors, and improved dashboard/reporting UI are optional P1 and must not become hidden dependencies.
- Q3 Dependencies — Contracts and persistence → Director → approval → research workers + evidence → Auditor → report; frontend integration and minimum security controls throughout.
- Q4 Sequencing — Risk-first foundation followed by one complete value-first vertical slice.
- Q5 Deadline — All Must-Have capabilities demonstrable within the 12-hour window; drop P1 extras first. Planning allocations: runtime 1.5h, Director 1.5h, approval 1h, research/evidence 3h, Auditor 1.5h, reporting/integration 1.5h, qualification/demo 2h.
- Q6 Specialist workers — Market Intelligence and Competitor Intelligence are mandatory; Director dynamically decides relevant tasks; not eight fully developed agents.
- Q7 Persistence/isolation/approval/reporting — Opaque run IDs with one unique LangGraph thread per run; durable PostgreSQL checkpoints surviving restart; isolated runs; human approval interrupt/resume; shared evidence registry; report separating verified findings from estimates/assumptions/unknowns; minimum security controls; existing PDF renderer if feasible.

- Looks correct
- Request changes

[Answer]: Looks correct
