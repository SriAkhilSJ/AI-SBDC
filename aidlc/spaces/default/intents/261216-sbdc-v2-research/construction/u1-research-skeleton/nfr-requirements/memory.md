<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-17T16:08:35Z — Derived U1 NFRs from inception NFR1–NFR8; marked NFR6 N/A for backend-only U1 and handed accessibility/themes/responsive behavior to U6, while preserving semantic/safe event text and retaining NFR6 in the project-wide requirement map.
- 2026-12-17T16:08:35Z — Treated performance latency/streaming numbers as local/demo verification targets with stated measurement method, explicitly not production SLAs; demo RTO ≤30s is best-effort only.
- 2026-12-17T16:17:53Z — Revision after adversarial review 1: narrowed NFR1.5 redaction to logs/telemetry/errors/non-public metadata while allowing contract-required authenticated SSE envelope/payload fields and U6's approved browser-storage capability history index; renumbered scalability requirements NFR4.6/NFR4.7 to remove duplicate NFR4.5; scoped completion duration exposure to RunState/RunOutcomePayload; required paged/streaming RunRepository access for bounded replay; pinned strict mypy config.
- 2026-12-17T16:28:42Z — Review 2 still found R-02 because upstream rules.md BR4.4 still forbade run IDs/cursors in browser storage/API responses; aligned BR4.4 statement/logic/summary with permitted contract SSE fields and U6 capability history index; removed duplicate NFR7 table from security-requirements.md so NFR7.1–NFR7.4 are defined once in observability-requirements.md. No further automatic review pass remains (iteration cap reached); artifacts updated for correctness and recorded under guard policy off.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-17T16:08:35Z — Deliberately simplified U1 stack vs codekb planned-V2 architecture: direct psycopg 3 repository adapters instead of SQLAlchemy/Alembic; no Redis/Celery/S3/pgvector/OpenTelemetry/LangSmith/vendor telemetry; recorded in tech-stack-decisions.md with adapter boundaries for later extension.

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-17T16:08:35Z — Chose Python 3.12+/FastAPI/Uvicorn/LangGraph/Pydantic v2/psycopg 3 with pytest+pytest-asyncio+pytest-cov (80% floor), Ruff/Black, mypy and preserved Next.js/React/TypeScript/Vitest/PDF stack over adding production middleware or rewriting the frontend.

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-17T16:08:35Z — Hosting selection for the Python runtime and PostgreSQL remains for Infrastructure Design/Environment Provisioning (local/free-tier only).
- 2026-12-17T16:08:35Z — NFR6 remains a U6 responsibility; U1 provides safe semantic event/state fields but no UI.
