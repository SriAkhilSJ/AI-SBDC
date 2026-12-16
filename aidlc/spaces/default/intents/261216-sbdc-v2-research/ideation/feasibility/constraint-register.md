# Constraint Register

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`) and the confirmed answers in `feasibility-questions.md` (Q1–Q7).

## Technical Constraints

- **C-01:** 12-hour delivery window for an MVP demonstration; strict MVP scope and time-boxed implementation. (Q4, Intent Statement)
- **C-02:** No approved paid infrastructure budget; use free, local, or already-available hosting. (Q4)
- **C-03:** LangGraph-only orchestration framework; no additional agent frameworks. (Intent Statement; Intent Capture Q5/Q7)
- **C-04:** Existing Next.js frontend and PDF renderer must remain and are integrated through HTTP APIs; the Python research runtime is deployed separately from the Vercel functions. (Q1)
- **C-05:** Runtime stack is existing TypeScript/Next.js/Vercel plus Python/LangGraph/FastAPI/PostgreSQL. (Q3)
- **C-06:** No AWS dependency is identified; Vercel is preserved, while Python runtime and PostgreSQL hosting still need validation. (Q6)
- **C-07:** LLM credentials are supplied through environment variables; public web research uses public web access. Verify credentials and provider connectivity before building the research workflow, do not silently fall back to an unapproved provider, and handle blocked pages, rate limits, and unavailable sources explicitly. (Q7)
- **C-08:** Minimum security controls are mandatory: secure secret and API-key handling, isolation between research runs, input validation and safe tool permissions, and protection of research data and approval state. (Q2, Intent Statement)
- **C-09:** The demonstration must prove one unfamiliar business idea can complete the full workflow; comprehensive industry coverage and production readiness are out of scope. (Intent Statement, Q4)

## Organizational Constraints

- **C-10:** Single project owner working with AI coding agents is the delivery team; there is no separate multi-person implementation team identified. (Q3)
- **C-11:** No known change freeze, security review block, or competing priority blocks the MVP. (Q5)
- **C-12:** No formal communication cadence; the project owner reviews each AI-DLC approval gate and each pushed branch/commit. (Intent Statement)
- **C-13:** The ChatGPT architecture session is a standing mentor and validator; branches/commits are pushed to GitHub for review. (Project rule, Intent Statement stakeholder map)

## Regulatory Constraints

- **C-14:** No specific regulatory, compliance, or data-residency requirement has been identified for this MVP. (Q2)
- **C-15:** If a regulatory requirement is identified later, update this register and the minimum security controls before implementation. (Q2)

## Scope Constraints

- **C-16:** First MVP leaves out eight fully developed agents, production multi-user infrastructure, complete government data integrations, comprehensive industry coverage, autonomous supplier outreach, production security qualification, enterprise-scale deployment, and UI redesign. (Intent Statement)
- **C-17:** The MVP needs a working set of specialist research capabilities, not eight fully developed agents. (Intent Statement)
- **C-18:** Maximum two Auditor rework cycles per research run; unsupported claims are classified as estimates, assumptions, or unknowns and never presented as verified facts. (Intent Statement)
