# Intent Statement

## Problem Statement

V1's hard-coded sector fallbacks, in-memory run storage, and template-driven report output make it unsuitable for SBDC-grade research. [Q4] The V2 rebuild must replace hard-coded/template report generation with a genuine agentic, evidence-driven research workflow that investigates a business idea using real sources and traceable evidence. [Q1]

## Target Customer

- A founder or entrepreneur evaluating an unfamiliar business idea; the project owner is the first user. [Q2]
- The system helps founders evaluate unfamiliar business opportunities by investigating relevant markets, competitors, customers, marketing, finances, operations and risks using traceable evidence. [Q12]

## Success Metrics

- One unfamiliar business idea completes the entire workflow. [Q3][Q9]
- The workflow includes Director dynamic research planning, specialist agents gathering real sources, the Auditor challenging unsupported claims and sending them back for bounded rework, a human approving the plan after planning and before research execution, and a report separating verified findings from unknowns. [Q3]
- At least 10 distinct, traceable sources across relevant research areas. [Q9]
- Material verified claims have supporting evidence, using two independent sources where feasible. [Q9]
- Every evidence record includes source URL, retrieval date, and supporting excerpt. [Q9]
- Maximum two Auditor rework cycles per research run. [Q9]
- Unsupported claims are classified as estimates, assumptions, or unknowns, never presented as verified facts. [Q9]

## Initiative Trigger

- V1's hard-coded sector fallbacks, in-memory run storage, and template-driven output make it unsuitable for SBDC-grade research, and a 12-hour delivery window makes the rebuild urgent. [Q4]
- The 12-hour target is an MVP delivery constraint for a working end-to-end demonstration, not a claim of production readiness or complete industry coverage. [Q13]

## Initial Scope Signal

- Workflow-selected scope: `mvp` (workflow-selected). [scope]
- User-confirmed product boundary — the first V2 MVP leaves out: eight fully developed agents, production multi-user infrastructure, complete government data integrations, comprehensive industry coverage, autonomous supplier outreach, production security qualification, enterprise-scale deployment, UI redesign, and frameworks beyond LangGraph. [Q7]
- Minimum security controls remain in scope: secure secret and API-key handling, isolation between research runs, input validation and safe tool permissions, and protection of research data and approval state. [Q7]
- The MVP needs a working set of specialist research capabilities, not eight fully developed agents. [Q7]
- Fixed technical direction: LangGraph (Python) + FastAPI research runtime with durable PostgreSQL persistence; preserve the existing Next.js frontend and PDF renderer; deploy the research runtime separately from the Vercel functions. [Q5]

## Assumptions & Open Questions

- The in-product research-plan approver is a human role whose identity is not yet confirmed; the project owner is the separate governance decision-maker. [Q3][Q10] [assumption]
