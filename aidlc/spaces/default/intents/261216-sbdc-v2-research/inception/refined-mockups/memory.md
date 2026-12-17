<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-17T06:14:45Z — Followed the seven confirmed A answers: refined specs extend the existing Research Desk in place, reuse u1-shell CSS/structure/tokens, allow only styling/dark-light/responsive/interaction refinements, add a minimal accessible per-run Delete dialog with explicit irreversibility/failure handling, and keep all 22 stories mapped to screens.
- 2026-12-17T06:18:19Z — Applied pre-review mentor corrections: added stronger `--border-strong` control boundaries (keeping `--border` decorative only) and a measured-contrast sign-off gate; clarified that privacy notice dismissal leaves acknowledgment unset and Send/start reopens it; added S2A place-required prompt; marked accessibility checklist checks as future verification gates, not claimed passes.
- 2026-12-17T06:31:40Z — Revised after human Request Changes on advisory review: composer disabled while one active run (planning/awaiting approval/researching/auditing/reconnecting) and enabled at terminal; tablet >=768 keeps fixed 260px sidebar validated against existing CSS; added existing `.feed`/`.hero`/`.composer`/`.stream`/`.result` and hard-coded color overrides baseline; added failed-planning Try again action; restated S11 both-capabilities/10-source criteria; standardized reconnect copy and `Resume research` action plus separate conversation/history status vocabularies; expanded contrast pairs to `--bg-soft`/`--surface-raised`; clarified compact citation markers with descriptive accessible names.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-17T06:14:45Z — Combined hero and sidebar criteria into one accessibility/story-realization AC (AC4.5.6) to keep the per-story 3–6 acceptance-criteria limit; moved detailed visual tokens/motion into design-system-mapping.md and component specs into interaction-spec.md rather than adding image-only comps.

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-17T06:14:45Z — Breakpoints (320–767/768–1023/1024–1439/1440+) remain design targets to validate against existing Research Desk CSS during implementation; API developer experience is not applicable here and remains with Contract Design.
