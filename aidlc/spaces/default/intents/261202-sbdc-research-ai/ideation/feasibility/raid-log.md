# RAID Log

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`) and the confirmed answers in `feasibility-questions.md` (Q1–Q6).

## Risks

- **RISK-01:** Free-tier hosting limits (cold starts, bandwidth, database caps) degrade availability. — response: pick generous free tiers; tolerate cold starts. (Q4, Q5)
- **RISK-02:** The founder-provided OpenAI-compatible key can expire or run out of quota, stopping the product. — response: clear failure messaging and usage observability. (Q1, Q5)
- **RISK-03:** The requirement that the agent be capable of "whatever researching tools SBDC does" can expand beyond MVP scope. — response: stage the toolset; MVP = curated free sources plus the core research loop. (Q1)
- **RISK-04:** Delivering "pure SBDC" PDF depth with graphs on a free-only stack may fall short. — response: server-side chart generation; fixed report template for v1. (intent statement, Q5)
- **RISK-05:** A non-programmer sole owner maintains AI-generated code. — response: small, conventional, well-documented stack. (Q3)

## Assumptions

- **ASSUMPTION-01:** The founder supplies a working OpenAI-compatible key for the life of the MVP. (Q1)
- **ASSUMPTION-02:** Free hosting (Vercel, Render, Supabase style) is sufficient for MVP-scale traffic. (Q4, Q5)
- **ASSUMPTION-03:** No hard regulatory requirement applies to the MVP beyond a basic privacy notice — the regulatory answer is "not yet defined" and may change. (Q2)
- **ASSUMPTION-04:** The product stays website-only with no accounts, billing, or paid data feeds. (intent statement)

## Issues

- None open.

## Dependencies

- **DEPENDENCY-01:** Founder-provided OpenAI-compatible LLM key. (Q1)
- **DEPENDENCY-02:** Free hosting accounts (Vercel, Render, Supabase style) in the founder's name. (Q4)
- **DEPENDENCY-03:** Curated free/public data sources for sector research. (Q1, intent statement)
