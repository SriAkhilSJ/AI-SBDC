# Constraint Register

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`) and the confirmed answers in `feasibility-questions.md` (Q1–Q6).

## Technical Constraints

- Website only — no mobile app (intent statement initial scope).
- No live paid market-data feeds; curated and free sources only (intent statement initial scope).
- No accounts or billing in v1 (intent statement initial scope).
- Model access via an OpenAI-compatible key supplied by the founder; the agent must be capable of SBDC-style researching tools (Q1).
- Free hosting only — Vercel, Render, Supabase style (Q4); no AWS requirement.
- AI-built codebase owned by a non-programmer (Q3) — the design must stay simple and conventional.

## Organizational Constraints

- Solo founder; no development team (intent statement: "just me").
- Zero paid budget for v1; free tiers only; the founder provides the LLM key (Q5).
- No deadline for v1 (Q5).
- No competing priorities reported — the project has the founder's focus (Q6).

## Regulatory Constraints

- Not yet defined (Q2): no PCI/HIPAA/SOC2/data-residency requirement has been identified so far.
- Assumed floor until defined: a basic privacy notice covering what users type into the input panel.
