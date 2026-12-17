<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-17T07:08:14Z — Applied all eight confirmed A answers: modular monolith logical components, separate Market/Competitor workers sharing ResearchTooling/EvidenceRegistry/ProviderGateway, explicit entity ownership (UI/RunGateway/ProviderGateway own none), synchronous in-process orchestration with durable ordered RunEvents/SSE replay, preserved u1-shell UI + PDF renderer adapter, repository-owned PostgreSQL persistence, and gateway/tool/provider security boundaries.
- 2026-12-17T07:10:10Z — Added explicit entity references for PlanTask→ResearchPlan, ClaimEvidenceLink→Claim/EvidenceRecord, and ReportSection→Report/EvidenceRecord after mentor validation; no component boundaries or traceability targets changed.
- 2026-12-17T07:27:02Z — Revised per human Request Changes: added ResearchRun.retryOfRunId linked retry link, added ResearchOrchestrator→ResearchTooling deletion dependency and reciprocal dependents/diagram/summary, added RunEvent.toolInvocationId, renamed worker evidenceOutputs to evidenceRecordIds with EvidenceRecord references, updated US4.4 traceability and ADR-007.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-17T07:08:14Z — Chose a modular monolith with 12 logical components over microservices/CQRS due to single-owner 12-hour MVP constraints, while isolating boundaries through ports/adapters; kept separate Market and Competitor worker components for explicit mandatory capability ownership.

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-17T07:08:14Z — Deployment topology grouping of the 12 logical components and concrete API/SSE/report-to-PDF schemas remain for Units Generation/Contract Design; Python/Postgres hosting validation remains open from feasibility.
