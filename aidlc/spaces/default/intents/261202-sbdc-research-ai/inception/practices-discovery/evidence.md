# Evidence

## What was inspected or inferred

- Lead (release engineer, running in this conversation): `aidlc-state.md` (Project Type: Greenfield, active space `default`), the five `org.md` sections (Way of Working, Walking Skeleton, Testing Posture, Deployment, Code Style) as suggested defaults, and the person's interview answers in `practices-discovery-questions.md`.
- No independent spoke reviews ran: the collaborators switch is off for this scope, so the quality, developer, and devsecops reviewers did not participate (directive support list empty).
- Design direction the person stated during this stage, recorded as rules: history in a left sidebar like ChatGPT; research response streaming like an AI chat.

## Interview decisions

- Where work lands: the person deferred to the lead ("Ur wish"), with the caution that merging to main with no review leaves nothing to change at the end; the lead chose `main` with pull requests as the checkpoint.
- Walking skeleton: yes — thin slice first (Q2 = A).
- Testing posture: BDD — behavior scenarios first, then the code (Q3 = C).
- Deployment: not yet defined (Q4 = D) — org default retained (test version on merge, manual approval for production).
- Code style: standard tools for the language, no custom rules (Q5 = A).

## Unresolved uncertainty

- Deployment cadence and tooling are not yet defined; confirm once the free-hosting choice (Vercel, Render, Supabase style) is made.
