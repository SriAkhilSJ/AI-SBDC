<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-16T22:11:22Z — Applied all six A answers plus the accepted mentor requirement details: single-owner bearer run IDs without accounts, PostgreSQL retention until owner deletion with updated privacy notice, demo-grade timeout/retry targets without uptime SLO, P0 coverage of the approved chat-first Research Desk states within scope boundaries, public-web source-quality and independence rules, and a new versioned V2 HTTP/SSE contract.
- 2026-12-16T22:11:22Z — Derived 22 traceable functional requirements and 8 non-functional requirements with stable FR/NFR IDs and recorded them in traceability.json; excluded same-run re-planning and mid-execution cancellation UI as approved scope boundaries.

- 2026-12-16T22:17:33Z — Aligned FR10, FR21, and FR22 on lifecycle states `completed_with_limitations` and `stopped_with_limitations`, and clarified per-run bearer-ID owner deletion in FR20 after mentor validation.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-17T03:19:40Z — Revised requirements after human-requested changes from the advisory review: clarified input length limits, explicit COMPLETED/COMPLETED WITH LIMITATIONS/STOPPED WITH LIMITATIONS/FAILED outcomes and run lifecycle mapping, provider/network error UI, theme precedence/persistence, 150 KB bundle budget, and explicit cancellation exclusion plus leave/reconnect/resume behavior. No requirement IDs changed.
- 2026-12-17T04:07:10Z — Applied the second clarification pass from mentor/reviewer: FR21 now lists non-terminal history statuses Planning, Awaiting approval, In progress and requires pending/executing runs to remain visible and reopenable after restart; FR3 and FR22 now state planning-failure lifecycle and history behavior (terminal `failed` with planning-failure reason, history Failed with error and safe retry, retry creates new linked planning attempt, no approval card or executable work).

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-16T22:11:22Z — Chose bearer run IDs over user accounts for the single-owner MVP and a new versioned V2 API contract over V1 compatibility; both trade future multi-user auth/reuse of V1 endpoints for smaller scope and cleaner agentic events.

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-16T22:11:22Z — Python runtime/PostgreSQL hosting and LLM provider credential connectivity remain open from feasibility; exact per-call timeout/retry values are deferred to Design.
