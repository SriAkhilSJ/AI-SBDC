# Project-Level Rules

> Project-specific specialisation and corrections. Loaded after `org.md` and
> `team.md` as strict-additive guidance.
> Populated by practices-discovery and the self-learning loop.
>
> Use sparingly: most teams don't need a project layer. Reach for it
> only when this specific project needs stable, durable guidance beyond the
> team practice (for example, package-specific release checks or an additional
> regression suite for a legacy component).

## Way of Working

<!-- Project-specific specialisation. Example: -->
<!-- This monorepo requires package-scoped branch names and a package owner -->
<!-- review in addition to the team's normal merge policy. -->
<!-- A project that merges into another branch than team.md names says so on its own line, read before team.md's: -->
<!-- - **Integration branch**: develop -->

## Walking Skeleton

<!-- Project-specific specialisation. Example: -->
<!-- The walking skeleton must exercise the legacy service adapter as well -->
<!-- as the new service boundary. -->

## Testing Posture

<!-- Project-specific specialisation. -->

## Guard Policy

<!-- Project-specific. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

<!-- Project-specific specialisation. -->

## Code Style

<!-- Project-specific specialisation. -->

## Tech Stack

<!-- Technology choices locked for this project. -->

## Decided

<!-- Decisions made in earlier stages that should not be re-asked. -->
<!-- Format: DECIDED: [decision] (Stage [slug], [date]) -->

## Scope Overrides

<!-- Custom scope rules for this project. -->

## Forbidden

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: - NEVER [behavior] (affirmed [date]) -->
<!-- Example: - NEVER throw exceptions across service layer boundaries (affirmed 2026-05-17) -->

## Mandated

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: - ALWAYS [behavior] (affirmed [date]) -->
<!-- Example: - ALWAYS use Result<T,E> for fallible operations in service layer (affirmed 2026-05-17) -->

- ALWAYS show the report history in a left sidebar, like ChatGPT. (affirmed 2026-12-03)

- ALWAYS stream the research response back like an AI chat. (affirmed 2026-12-03)

- ALWAYS use the ChatGPT architecture session as a mentor and validator for V2 work, and push branches/commits to GitHub so ChatGPT can read the repository. (affirmed 2026-12-16)

- ALWAYS read the target place from the user's input text: if they specify a place, use it, and do not assume a default market for them. (affirmed 2026-12-16)

## Corrections

<!-- Project-specific corrections from human feedback. -->
<!-- Format: NEVER/ALWAYS [behavior] (learned [date]) -->
- Read the target place from the user's input text: if they specify a place, use it, and do not assume a default market for them (learned 2026-12-02) <!-- cid:261202-sbdc-research-ai:intent-capture:887b73fe791ea5d6042ff48f4ab3b8e57753b56b5a7c0fe3ed7feb6eb0839a04 -->
- ALWAYS use the ChatGPT architecture session as a mentor and validator for V2 work, and push branches/commits to GitHub so ChatGPT can read the repository. (learned 2026-12-16) <!-- cid:261216-sbdc-v2-research:intent-capture:2321d987820d74cf6dd05c1f8c60c8ad2b063e8ba92f10e38591a7b863cf9716 -->
