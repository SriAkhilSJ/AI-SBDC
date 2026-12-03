# Feasibility Assessment

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`) and the confirmed answers in `feasibility-questions.md` (Q1–Q6).

## Technical Viability

- **Overall verdict:** Feasible for an MVP on a zero paid budget, with two named risks to manage (free-tier limits and research-scope breadth, below).
- **Shape:** a single website (intent statement: website only — no mobile app) that takes the user's text input, runs SBDC-style sector research with an AI agent, and produces a PDF report with deep analysis and graphs (intent statement success metric).
- **Model access (Q1):** the founder provides an OpenAI-compatible API key; the agent must be capable of the researching tools SBDC uses — this is the core technical requirement of the build.
- **Hosting (Q4):** no AWS; free hosting such as Vercel, Render, Supabase.
- **Skills (Q3):** the founder does not program — AI builds everything. This is workable but pushes the design toward a small, conventional, well-documented stack rather than anything clever.
- **Budget and timeline (Q5):** zero paid budget for v1 — free hosting and the provided LLM key only, no deadline.
- **Regulatory (Q2):** not yet defined — nothing beyond a basic website is confirmed, so no regulatory constraint blocks the build today.

## Risk Analysis

| # | Risk | Severity | Mitigation |
|---|------|----------|------------|
| R1 | Free-tier hosting limits (sleeping instances, bandwidth, Supabase caps) affect availability | Medium | Choose free tiers with generous limits; design requests to tolerate cold starts |
| R2 | The single provided LLM key is a single point of failure (quota, expiry) | Medium | Fail with a clear message when the key is missing or exhausted; keep usage observable |
| R3 | "Whatever SBDC does — researching tools" is broad and can expand without bound | High | Stage it: MVP ships curated free sources plus the core research loop; extra tools land later |
| R4 | "Pure SBDC" PDF depth with graphs may be hard to hit on a free-only stack | Medium | Generate charts server-side; keep the report template fixed for v1 |
| R5 | Sole owner who does not program maintains AI-generated code | Medium | Keep the surface small and conventional; no framework experiments in v1 |

## Open Items

- Regulatory answer is "not yet defined" (Q2) — tracked as an open question in the RAID log; a basic privacy notice for user-typed input is the assumed floor until defined.
