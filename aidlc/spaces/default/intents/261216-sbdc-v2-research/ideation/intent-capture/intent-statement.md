# Intent Statement

## Problem Statement

V1's hard-coded sector fallbacks, in-memory run storage, and template-driven report output make it unsuitable for SBDC-grade research. [Q4] The V2 rebuild must replace hard-coded/template report generation with a genuine agentic, evidence-driven research workflow that investigates a business idea using real sources and traceable evidence. [Q1]

## Target Customer

- A founder or entrepreneur evaluating an unfamiliar business idea; the project owner is the first user. [Q2]

## Success Metrics

- One unfamiliar business idea completes the full cycle: the Research Director dynamically plans research, specialist agents gather real sources, the Evidence Auditor challenges unsupported claims and sends them back for bounded rework, a human approves the plan after planning and before research execution, and the report separates verified findings from unknowns. [Q3]

## Initiative Trigger

- V1's hard-coded sector fallbacks, in-memory run storage, and template-driven output make it unsuitable for SBDC-grade research, and a 12-hour delivery window makes the rebuild urgent. [Q4]

## Initial Scope Signal

- Workflow-selected scope: `mvp` (workflow-selected). [scope]
- User-confirmed product boundary — the first V2 MVP leaves out: eight fully developed agents, production multi-user infrastructure, complete government data integrations, comprehensive industry coverage, autonomous supplier outreach, production security qualification, enterprise-scale deployment, UI redesign, and frameworks beyond LangGraph. [Q7]
- Minimum security controls remain in scope: secure secret and API-key handling, isolation between research runs, input validation and safe tool permissions, and protection of research data and approval state. [Q7]
- The MVP needs a working set of specialist research capabilities, not eight fully developed agents. [Q7]
- Fixed technical direction: LangGraph (Python) + FastAPI research runtime with durable PostgreSQL persistence; preserve the existing Next.js frontend and PDF renderer; deploy the research runtime separately from the Vercel functions. [Q5]

## Assumptions & Open Questions

None.
