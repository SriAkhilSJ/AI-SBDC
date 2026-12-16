# Intent Capture & Framing Questions

## Sources

- [desc] Initial description: "bro use aidlc"
- [scope] Workflow-selected scope: `mvp`.

## Q1. [product] What business problem should AI-SBDC V2 solve?

The existing AI-SBDC application is being considered for a V2 rebuild. This question fixes the core problem the work is meant to solve.

A. Replace the hard-coded/template V1 report generation with a genuine agentic research workflow that investigates a business idea using real sources and traceable evidence.
B. Add more sector templates and polish the existing V1 report generator.
C. Build a faster generic business-plan generator without evidence traceability.
D. Only fix stability bugs in V1; do not change the research engine.
E. Not yet defined.
X. Other (please specify)

[Answer]: A. Replace the hard-coded/template V1 report generation with a genuine agentic, evidence-driven research workflow that investigates a business idea using real sources and traceable evidence [2026-12-16T16:53:40Z, **Mode:** chat]

## Q2. [product] Who is the primary customer for the first V2 MVP?

This identifies who benefits from the first working version and whose pain should drive the design.

A. A founder or entrepreneur evaluating an unfamiliar business idea, with the project owner as the first user.
B. An SBDC advisor researching on behalf of many clients.
C. A small-business owner validating a specific idea for themselves.
D. An internal engineering team evaluating agentic research workflows.
E. Not yet defined.
X. Other (please specify)

[Answer]: A. A founder or entrepreneur evaluating an unfamiliar business idea, with the project owner as the first user [2026-12-16T16:53:40Z, **Mode:** chat]

## Q3. [product] What outcome would make this MVP successful?

This sets the measurable finish line for the first release.

A. One unfamiliar business idea completes the full cycle: the Director dynamically plans research, specialist agents gather real sources, the Auditor challenges unsupported claims, a human approves the plan, and the report separates verified findings from unknowns.
B. Faster generation of polished PDF reports using the existing templates.
C. Broader sector coverage through additional hard-coded templates.
D. Architecture documents and scaffolding only, with no working end-to-end run.
E. Not yet defined.
X. Other (please specify)

[Answer]: A. One unfamiliar business idea completes the full cycle: the Director dynamically plans research, specialist agents gather real sources, the Auditor challenges unsupported claims, a human approves the plan, and the report separates verified findings from unknowns. Clarified: human approval happens after the Director creates the dynamic research plan and before research execution, and the Auditor sends unsupported findings back for bounded rework rather than merely flagging them [2026-12-16T16:53:40Z, **Mode:** chat]

## Q4. [product] What triggered this V2 work now?

This records why the initiative is happening now rather than later.

A. V1's hardcoded sector fallbacks, in-memory run storage, and template-driven output make it unsuitable for SBDC-grade research; the rebuild is urgent because of a 12-hour delivery window.
B. A regulatory or compliance requirement forced a redesign.
C. A new customer contract or funding requires a research platform.
D. A routine technology refresh only.
E. Not yet defined.
X. Other (please specify)

[Answer]: A. V1's hard-coded sector fallbacks, in-memory run storage, and template-driven output make it unsuitable for SBDC-grade research; the rebuild is urgent because of a 12-hour delivery window [2026-12-16T16:53:40Z, **Mode:** chat]

## Q5. [engineering] Which technical direction is fixed for V2, and what should be kept?

This captures non-negotiable technical constraints for the first version.

A. Use a LangGraph (Python) + FastAPI research runtime with durable persistence (PostgreSQL); preserve the existing Next.js frontend and PDF renderer; deploy the research runtime separately from the Vercel functions.
B. Rebuild everything, including the frontend, in Python.
C. Keep the V1 TypeScript backend and add orchestration inside the existing Vercel functions.
D. No technical direction has been decided yet.
E. Not yet defined.
X. Other (please specify)

[Answer]: A. Use a LangGraph (Python) + FastAPI research runtime with durable persistence (PostgreSQL); preserve the existing Next.js frontend and PDF renderer; deploy the research runtime separately from the Vercel functions [2026-12-16T16:53:40Z, **Mode:** chat]

## Q6. [product] Who are the key stakeholders, and who decides scope and priority?

This clarifies who must be kept informed and who has final say when scope trade-offs arise.

A. The project owner is the sole decision-maker; advisors (including outside AI sessions or agents) only inform decisions; no separate external stakeholders are involved in this sprint.
B. The project owner decides with an SBDC domain advisor; the advisor influences scope but does not decide.
C. A multi-person team decides; a product owner sets priorities and engineering advises.
D. Not identified yet.
E. No stakeholders beyond the person doing the work.
X. Other (please specify)

[Answer]: A. The project owner is the sole decision-maker; advisors (including outside AI sessions or agents) only inform decisions; no separate external stakeholders are involved in this sprint [2026-12-16T16:53:40Z, **Mode:** chat]

## Q7. [product] What should the first V2 MVP explicitly leave out?

The `mvp` scope is already selected. This question only fixes the product boundary for the first version.

A. Eight fully developed agents, production multi-user infrastructure, complete government data integrations, comprehensive industry coverage, autonomous supplier outreach, production security qualification, enterprise-scale deployment, UI redesign, and frameworks beyond LangGraph.
B. Only UI polish is out; all backend agents and integrations are in scope.
C. Nothing is out; build the full production system in this iteration.
D. Not yet defined.
E. None; there are no exclusions for this MVP.
X. Other (please specify)

[Answer]: A. Eight fully developed agents, production multi-user infrastructure, complete government data integrations, comprehensive industry coverage, autonomous supplier outreach, production security qualification, enterprise-scale deployment, UI redesign, and frameworks beyond LangGraph. Clarified: minimum security controls remain in scope (secure secret and API-key handling, isolation between research runs, input validation and safe tool permissions, protection of research data and approval state); the MVP needs a working set of specialist research capabilities, not eight fully developed agents [2026-12-16T16:53:40Z, **Mode:** chat]

## Q8. [product] What communication or reporting cadence is required during the V2 work?

This captures how stakeholders expect to be kept informed while the work proceeds.

A. No formal cadence; the project owner reviews each AI-DLC approval gate and each pushed branch or commit.
B. A weekly written status report to named stakeholders.
C. A daily standup plus a weekly demo.
D. Not identified yet.
E. Not applicable; there are no other stakeholders to report to.
X. Other (please specify)

[Answer]: A. No formal cadence; the project owner reviews each AI-DLC approval gate and each pushed branch or commit [2026-12-16T16:53:40Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Q1: Problem — Replace the hard-coded/template V1 report generation with a genuine agentic, evidence-driven research workflow using real sources and traceable evidence.
- Q2: Customer — A founder or entrepreneur evaluating an unfamiliar business idea, with the project owner as the first user.
- Q3: Success — One unfamiliar business idea completes the full cycle: Director dynamically plans research, specialist agents gather real sources, the Auditor challenges unsupported claims and sends them back for bounded rework, a human approves the plan after planning and before research execution, and the report separates verified findings from unknowns.
- Q4: Trigger — V1's hard-coded sector fallbacks, in-memory run storage, and template-driven output make it unsuitable for SBDC-grade research; a 12-hour delivery window makes the rebuild urgent.
- Q5: Technical direction — LangGraph (Python) + FastAPI research runtime with durable PostgreSQL persistence; preserve the existing Next.js frontend and PDF renderer; deploy the research runtime separately from the Vercel functions.
- Q6: Stakeholders — The project owner is the sole decision-maker; advisors (including the ChatGPT architecture session) only inform decisions; no separate external stakeholders in this sprint.
- Q7: MVP exclusions — Eight fully developed agents, production multi-user infrastructure, complete government data integrations, comprehensive industry coverage, autonomous supplier outreach, production security qualification, enterprise-scale deployment, UI redesign, and frameworks beyond LangGraph. Clarified: minimum security controls stay in scope (secure secret and API-key handling, isolation between research runs, input validation and safe tool permissions, protection of research data and approval state), and the MVP needs a working set of specialist research capabilities, not eight fully developed agents.
- Q8: Communication — No formal cadence; the project owner reviews each AI-DLC approval gate and each pushed branch or commit.

- Looks correct
- Request changes

[Answer]: Looks correct
