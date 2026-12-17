<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-17T07:51:18Z — Approved seven capability Units from decomposition plan: U1 walking-skeleton end-to-end runtime slice, U2 Director/Approval, U3 Workers/Evidence, U4 Auditor, U5 Reporting/PDF, U6 ResearchDeskUI (S1–S17 incl. S2A), U7 security/qualification packaging; topology-only DAG left economic order to Delivery Planning.
- 2026-12-17T08:18:15Z — Revised Units Generation after Request Changes: added U2/U4/U5 run-scoped deletion ports/responsibilities and U1 deletion coordination/integration points plus US4.4 row; assigned Vercel-side V2 PDF endpoint/schema adapter to U5 with U6→U1→U5→existing renderer flow and U1 on US3.6; updated US4.1/U2/US4.3 rows; added failing 150 KB gzip budget gate to U7/U6; clarified U2–U5 service kind is design classification for embedded modules; clarified U1 owns ApprovalDecision repository/lifecycle while U2 edits approval use-cases through U1 port.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-17T07:51:18Z — Kept a strict dependency chain from U1 through U7 with no independent Unit pairs rather than forcing parallelism; each Unit still owns its own tests while U7 owns integrated AT-01–AT-10 verification, CI gates, and packaging/security qualification.

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-17T07:51:18Z — U1's exact Construction Verification Command must be recorded at U1 Code Generation Plan Approval and must pass before later Units start; Delivery Planning chooses the Bolt sequence from the fixed DAG.
