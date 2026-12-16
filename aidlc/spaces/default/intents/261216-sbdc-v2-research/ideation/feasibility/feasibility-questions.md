# Feasibility & Constraints Questions

## Q1. [engineering] Which existing systems must AI-SBDC V2 integrate with or preserve?

A. Preserve the existing Next.js frontend and PDF renderer, and keep the existing Vercel deployment for the web app; the new Python research runtime integrates with the frontend over HTTP APIs and is deployed separately.
B. Replace the frontend and PDF renderer with a new stack.
C. Keep everything inside the existing Vercel functions; no separate runtime.
D. No existing systems need to be preserved or integrated.
E. Not yet defined.
X. Other (please specify)

[Answer]: A. Preserve the existing Next.js frontend and PDF renderer, and keep the existing Vercel deployment for the web app; the new Python research runtime integrates with the frontend over HTTP APIs and is deployed separately. [2026-12-16T18:12:25Z, **Mode:** chat]

## Q2. [compliance] Are there regulatory, compliance, or data-residency requirements for the MVP?

A. None specifically identified for this MVP; still apply the minimum security controls already confirmed (secret/API-key handling, run isolation, input validation and safe tool permissions, protection of research data and approval state).
B. Yes — GDPR or other data-residency requirements apply.
C. Yes — HIPAA/health data requirements apply.
D. Yes — PCI/payment card data requirements apply.
E. Not yet defined.
X. Other (please specify)

[Answer]: A. No specific regulatory requirement has been identified for this MVP; minimum security controls remain mandatory (secret/API-key handling, run isolation, input validation and safe tool permissions, protection of research data and approval state). [2026-12-16T18:12:25Z, **Mode:** chat]

## Q3. [engineering] What is the team's current tech stack and skill profile for the MVP?

A. Existing TypeScript/Next.js/Vercel web app plus a new Python runtime (LangGraph, FastAPI, PostgreSQL); delivery is by the project owner working with AI coding agents (single-builder team).
B. Existing TypeScript-only team; no Python skills.
C. Dedicated multi-person Python + frontend team.
D. Not yet defined.
E. None; no implementation team yet.
X. Other (please specify)

[Answer]: A. Existing TypeScript/Next.js/Vercel web stack plus a new Python/LangGraph/FastAPI/PostgreSQL runtime; one project owner working with AI coding agents. [2026-12-16T18:12:25Z, **Mode:** chat]

## Q4. [delivery] What budget and timeline constraints govern the MVP?

A. Twelve-hour MVP delivery window; no separate paid infrastructure budget approved yet — use local, free, or already-available hosting for the demonstration.
B. Twelve-hour delivery window with an approved paid infrastructure budget.
C. No fixed deadline; normal multi-week delivery.
D. Not yet defined.
E. No budget or timeline constraints.
X. Other (please specify)

[Answer]: A. Twelve-hour delivery target with no separate paid infrastructure budget approved; prefer free, local, or existing services. The 12-hour window is aggressive but achievable for a constrained demo if the MVP scope is not expanded. [2026-12-16T18:12:25Z, **Mode:** chat]

## Q5. [delivery] Are there organizational blockers or competing priorities?

A. None identified — the project owner is the sole decision-maker, with no change freeze or competing priority blocking this MVP.
B. Yes — a change freeze or security review blocks deployment.
C. Yes — another project takes priority.
D. Not yet defined.
E. Not applicable; there is no organization beyond the owner.
X. Other (please specify)

[Answer]: A. No known change freeze or competing priority blocks the MVP. [2026-12-16T18:12:25Z, **Mode:** chat]

## Q6. [engineering] What cloud services or accounts are currently in use for this MVP?

A. Existing Vercel deployment for the Next.js frontend/API; no AWS services or accounts identified; the Python runtime and PostgreSQL database need separate hosting for the demonstration.
B. AWS is already in use (name the services and accounts in Other).
C. No cloud services are in use; everything runs locally.
D. Not yet defined.
E. None.
X. Other (please specify)

[Answer]: A. Preserve the existing Vercel deployment; no AWS dependency identified; separate hosting for the Python runtime and PostgreSQL still needs validation. Do not assume hosting is available until deployment options are tested. [2026-12-16T18:12:25Z, **Mode:** chat]

## Q7. [engineering] Which external services or data sources must the MVP depend on, and are credentials available?

A. LLM API credentials are supplied through environment variables; real web research uses public web access; no specific third-party data contracts are required for the demonstration.
B. Requires a paid third-party market-data subscription that is not yet available.
C. Requires government API credentials that are not yet available.
D. Not yet defined.
E. No external dependencies.
X. Other (please specify)

[Answer]: A. LLM credentials are supplied through environment variables and real web research uses public web access; no mandatory paid data subscriptions or government API credentials. Clarifications: verify actual LLM credentials and provider connectivity before building the research workflow; do not silently fall back to an unapproved provider; handle blocked pages, rate limits and unavailable sources explicitly. [2026-12-16T18:12:25Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Q1 Existing systems — Preserve the existing Next.js frontend, PDF renderer, and Vercel deployment; the new Python research runtime integrates over HTTP APIs and is deployed separately.
- Q2 Compliance — No specific regulatory requirement identified for this MVP; minimum security controls remain mandatory (secret/API-key handling, run isolation, input validation and safe tool permissions, protection of research data and approval state).
- Q3 Team and stack — Existing TypeScript/Next.js/Vercel plus a new Python/LangGraph/FastAPI/PostgreSQL runtime; single project owner working with AI coding agents.
- Q4 Budget and timeline — 12-hour delivery target; no separate paid infrastructure budget approved; prefer free, local, or existing services. Aggressive but achievable for a constrained demo if MVP scope is not expanded.
- Q5 Organizational blockers — None known; no change freeze or competing priority blocks the MVP.
- Q6 Cloud services — Preserve Vercel; no AWS dependency identified; separate hosting for the Python runtime and PostgreSQL still needs validation and must not be assumed available.
- Q7 External dependencies — LLM credentials through environment variables and public web research; no mandatory paid data subscriptions or government API credentials. Verify LLM credentials and provider connectivity early; do not silently fall back to an unapproved provider; handle blocked pages, rate limits, and unavailable sources explicitly.

- Looks correct
- Request changes

[Answer]: Looks correct
