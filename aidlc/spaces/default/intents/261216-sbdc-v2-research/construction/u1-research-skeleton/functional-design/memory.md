<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-17T14:47:28Z — For U1 Functional Design, treated the 17 Domain Design entities as final-owned by U1–U5 while also documenting minimal durable skeleton projections for the U2–U5-owned entities inside U1's walking-skeleton slice; ownership is explicit and later Units deepen/replace projections without changing contracts.
- 2026-12-17T14:47:28Z — Handed UI-only acceptance criteria to U6 and deeper U2/U5 responsibilities to U2/U5 on the same story row rather than falsely marking them covered by U1 rules; all 80 ACs of the 18 U1-mapped stories are explicitly traced.
- 2026-12-17T15:15:27Z — Revision after adversarial review 1 (2 Critical, 5 Major, 7 Minor): added durable RunDeletionRecord/tombstone and ResearchRun.deletion_state/revocation ordering/startup recovery; fixed WorkflowCheckpoint.thread_id uniqueness; added reworking→stopped_with_limitations; modeled submitted entry/active guard; aligned deleted/unknown capability to 401 unauthorized_run and reserved 404 for non-run resources; added failure_code/failure_stage/retry_allowed; made critical-unsupportable vs unsupported-but-classifiable claim boundary testable; added plan-status transitions, additive contract_extensions, ApprovalDecision wording fix, duplicate relationship removal, createRun idempotency retention rule, and skeleton-adapter ownership wording.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- None; stage executed in full mode for the first Construction Unit with all 7 questions answered and summary confirmed Looks correct.

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-17T14:47:28Z — Chose a unified 37-rule model covering intake/access, lifecycle/outcomes, planning/approval/streaming, evidence/tools/security, idempotency/crash consistency, deletion/retention, and reporting/testability, mapping multiple BRs per AC rather than one giant rule per criterion.

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-17T14:47:28Z — Exact server-side cursor secret and idempotency storage are functional rules (SBDC_CURSOR_SECRET required at startup, durable IdempotencyRecord); their deployment/config values resolve during NFR/Infrastructure Design and Code Generation.
- 2026-12-17T14:47:28Z — Full dynamic planning/rework edge rules/U5 Vercel PDF endpoint remain later-Unit responsibilities and are explicitly handed off in traceability.json.
