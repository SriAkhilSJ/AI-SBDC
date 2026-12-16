# Team-Level Rules

> This team's affirmed practices and corrections. Loaded after `org.md` as
> strict-additive guidance.
> Populated by the practices-discovery affirmation gate. Edit at the gate,
> not directly.

## Way of Working
- **Integration branch**: main
- **Changes reach main**: by pull request
- Work lands through pull requests so every change is reviewed before it merges. Merging straight to main with no review means there is nothing left to change at the end — the pull-request step is the checkpoint. Trunk-based otherwise: short-lived V2 branches are squash-merged into `main` through pull requests, one commit per pull request.
- V2 work continues on `v2-architecture-baseline` as the V2 working branch; commits are pushed there for ChatGPT architecture-session review, and the branch merges into `main` by pull request once the V2 architecture and contracts are approved.
- Conventional commit prefixes (`feat:`, `fix:`, `docs:`, `chore:`, `style:`) with optional scopes such as `(u1)`, `(u2)`, `(v2)`, `(aidlc)` are the observed commit-message convention.

## Walking Skeleton
- Build a thin end-to-end slice first: a minimal version that runs the whole way through, built to prove the pieces connect before the real features go in.
- For V2, build the thin end-to-end V2 slice first and verify it with a recorded end-to-end command before later Units start.

## Testing Posture
- **Methodology**: bdd
- **Methodology evidence**: Behavior-driven development is the affirmed practice: write behavior scenarios first, then the code those scenarios describe.
- **Ordering**: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.
- Scope floor: MVP targets 80% line coverage per package, run before merge. The 80 percent MVP floor is the team practice; enforcing it per package is the chosen V2 implementation approach.
- Tooling for V2: pytest for the Python runtime and Vitest for TypeScript.
- CI enforcement for V2: CI runs typecheck, tests with the 80 percent line-coverage floor, and lint for changed packages before merge.
- Tests stay deterministic and network-free, using test doubles instead of external API calls, so the workflow can be tested without external API keys (AT-09).

## Guard Policy

<!-- Affirmed by the team. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless project.md or the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment
- Existing practice: merges go to a test (staging) tier first, and production goes live only after manual approval and a healthy check.
- Keep the existing Next.js frontend and PDF renderer on Vercel.
- Hosting for the Python runtime and PostgreSQL is not yet decided: choose a free-tier or local/available host during Environment Provisioning (no paid infrastructure budget, no AWS dependency).
- Stage first and promote to production only after manual approval and a healthy check.

## Code Style
- Standard tools for the language — no custom style rules: formatter and linter defaults for whatever language the project uses, checked before merge.
- V2 implementation choice: add default-config Prettier and ESLint for TypeScript, and Ruff plus Black for Python; run them before merge and in CI where practical.
- Keep strict TypeScript compiler settings and the `typecheck` (`tsc --noEmit`) script in each TypeScript package, and keep the 150 KB gzip bundle budget check in `u1-shell`.
- Code is organized by package and layer, shared contracts live in `u3-contracts`, and files carry design-rationale header comments.
## Forbidden

<!-- Team-specific forbidden patterns -->

## Mandated

<!-- Team-specific mandates -->

## Corrections

<!-- Self-learning loop appends here. -->
