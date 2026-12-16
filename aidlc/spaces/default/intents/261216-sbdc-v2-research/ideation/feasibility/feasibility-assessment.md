# Feasibility Assessment

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`) and the confirmed answers in `feasibility-questions.md` (Q1–Q7).

## Technical Viability

- **Overall verdict:** Aggressive but achievable for a constrained MVP demonstration within the 12-hour window, provided the agreed MVP scope is not expanded. It is not a production-readiness or complete-industry-coverage assessment.
- **Existing systems to preserve (Q1):** Keep the existing Next.js frontend, PDF renderer, and Vercel deployment for the web app. The new Python research runtime integrates with the frontend over HTTP APIs and is deployed separately.
- **Team and stack (Q3):** Existing TypeScript/Next.js/Vercel stack plus a new Python/LangGraph/FastAPI/PostgreSQL runtime, delivered by one project owner working with AI coding agents.
- **Hosting and cloud (Q6):** Preserve the existing Vercel deployment; no AWS dependency is identified. Separate hosting for the Python runtime and PostgreSQL still needs validation and must not be assumed available until deployment options are tested.
- **Budget and timeline (Q4):** 12-hour delivery target with no separate paid infrastructure budget approved. Prefer free, local, or already-available services.
- **External dependencies (Q7):** LLM credentials are supplied through environment variables and real web research uses public web access. No mandatory paid data subscriptions or government API credentials are required for the demonstration. Verify LLM credentials and provider connectivity before building the research workflow; do not silently fall back to an unapproved provider; handle blocked pages, rate limits, and unavailable sources explicitly.
- **Compliance and security (Q2):** No specific regulatory requirement has been identified for this MVP. Minimum security controls remain mandatory: secure secret/API-key handling, isolation between research runs, input validation and safe tool permissions, and protection of research data and approval state.

### Feasibility by Deliverable

| Deliverable | Feasibility | Basis |
|---|---|---|
| FastAPI + LangGraph scaffold | High | Standard Python runtime; no legacy runtime constraint (Q1, Q3) |
| Dynamic Director planning | High | Core graph capability; depends on valid LLM credentials (Q7) |
| Human approval interrupt/resume | High | LangGraph interrupt/resume with durable state (Q1, Q3) |
| Basic specialist research workers | Medium | Real web research depends on provider connectivity and source availability (Q7) |
| Real evidence collection and storage | Medium | Public web access can be blocked, rate-limited, or unavailable; evidence must record source and retrieval context (Q7) |
| Auditor and bounded rework | Medium | Must enforce evidence validation and a bounded rework limit (Intent Statement) |
| PostgreSQL persistence | Medium | Hosting for PostgreSQL is not yet confirmed (Q6) |
| Complete end-to-end demonstration | Medium | Achievable only if the MVP scope remains constrained and dependencies are validated early (Q4, Q7) |

## Risk Analysis

| ID | Risk | Severity | Mitigation |
|---|---|---|---|
| RISK-01 | External LLM provider unavailable or rate-limited | High | Provider health checks and bounded retries; surface failures explicitly; no silent fallback to an unapproved provider (Q7) |
| RISK-02 | Public websites block automated research | Medium | Use multiple sources; record explicit evidence gaps; handle blocked pages, rate limits, and unavailable sources explicitly (Q7) |
| RISK-03 | PostgreSQL deployment delays | Medium | Validate hosting early; use local PostgreSQL for development (Q6) |
| RISK-04 | Single-builder delivery bottleneck | Medium | Use AI coding agents, small commits, and parallelizable tasks (Q3, Q4) |
| RISK-05 | Agent outputs contain unsupported claims | High | Evidence validation, Auditor rework, and maximum two Auditor rework cycles (Intent Statement) |
| RISK-06 | Scope expansion threatens the 12-hour deadline | High | Enforce the agreed MVP exclusions and keep the demonstration to one unfamiliar business idea (Intent Statement, Q4) |
| RISK-07 | Research sources are outdated, inaccessible, duplicated, or contradictory | Medium | Record retrieval dates, source URLs, and evidence quality; never treat inaccessible evidence as verified (Q7) |
| RISK-08 | Business ideas or research data sent to unapproved LLM providers | High | Keep credentials server-side; do not send data to unapproved providers; protect sensitive run data (Q7, minimum security controls) |
| RISK-09 | Approval state or research data is not isolated between runs or lost after restart | High | Unique opaque run/thread IDs; durable PostgreSQL checkpoints; isolation and restart-recovery tests (Q6, Intent Statement) |

## Open Items

- **Hosting validation (Q6):** Confirm a hosting option for the Python runtime and PostgreSQL before relying on it in the demonstration; this is tracked as ASSUMPTION-01/03 in `raid-log.md`.
- **Provider readiness (Q7):** Run an LLM credential and connectivity smoke test before end-to-end execution; this is tracked as ASSUMPTION-02 and DEPENDENCY-03.
- **Regulatory requirements (Q2):** No specific requirement is identified for the MVP; if that changes, update `constraint-register.md` and the security controls.
- **In-product research-plan approver:** Identity remains an open assumption accepted in Intent Capture; it does not block technical feasibility.
