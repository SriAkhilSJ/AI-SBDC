<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->

## Interpretations
- 2026-12-03T12:50:03Z — claim-sources/upstream-coverage fired manually but not imported by code-generation; stage file Imports are required-sections + traceability only, and it says upstream-coverage is intentionally not imported (broad design set) while source-manifest is engine-validated; manual failures recorded as advisory noise, mirrors u3's completed profile.

## Deviations
- 2026-12-03T12:50:03Z — pinned react@18/react-dom@18 and zod@3.25.76 after the plan's unpinned installs pulled React 19 / zod 4; Q1 A named React 18 and u3's contract boundary uses zod 3.25.76, so the pins restore the approved stack rather than change it.
- 2026-12-03T12:50:03Z — stream lifecycle: run-start effect cleanup does not close the SSE handle (phase change re-ran it and killed the stream); terminal events/disconnect/unmount own the close, matching the contract's no-auto-reopen rule.

## Tradeoffs
- 2026-12-03T12:50:03Z — grouped the frontend-components inventory into 9 component files instead of 29 (each still carries its testid): fewer files to navigate, same seams; the plan's file table said one-or-more files per component.
- 2026-12-03T12:50:03Z — marked+DOMPurify over a hand-rolled parser (Q1 A): +~20 KB gzip inside the 150 KB budget (actual 94.9 KB) buys an audited sanitizer.

## Open questions
- 2026-12-03T12:50:03Z — Build and Test (stage 18) project-floor coverage runs the assembled full suite once u2 exists; u1's unit-scoped gates are green standalone (70/70, tsc clean, budget OK).
