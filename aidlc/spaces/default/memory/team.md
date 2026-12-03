# Team-Level Rules

> This team's affirmed practices and corrections. Loaded after `org.md` as
> strict-additive guidance.
> Populated by the practices-discovery affirmation gate. Edit at the gate,
> not directly.

## Way of Working

- **Integration branch**: main
- **Changes reach main**: by pull request
- Work lands through pull requests so every change is reviewed before it merges. The person's caution: merging straight to main with no review means there is nothing left to change at the end — the pull-request step is the checkpoint. Trunk-based otherwise: short-lived work, squash-merged into `main`.

## Walking Skeleton

- Build a thin end-to-end slice first: a minimal version that runs the whole way through, built to prove the pieces connect before the real features go in. Confirmed by the person (Q2 = A).

## Testing Posture

- **Methodology**: bdd
- **Methodology evidence**: The person chose BDD in the interview (Q3 = C): behavior scenarios first, then the code they describe.
- **Ordering**: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.
- Scope floor: MVP targets 80% line coverage, run before merge.

## Guard Policy

<!-- Affirmed by the team. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless project.md or the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

- Not yet defined by the person (Q4 = D). The framework default stands for now: merges go to a test version first, and production goes live only after manual approval. Revisit when the free-hosting choice (Vercel, Render, Supabase style) is made.

## Code Style

- Standard tools for the language — no custom style rules (Q5 = A): formatter and linter defaults for whatever language the project uses, checked before merge.
## Forbidden

<!-- Team-specific forbidden patterns -->

## Mandated

<!-- Team-specific mandates -->

## Corrections

<!-- Self-learning loop appends here. -->
