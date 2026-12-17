<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-17T19:41:28Z — Built the U1 walking skeleton under `services/research-runtime/` as a single-process FastAPI/LangGraph/psycopg 3 modular monolith with pinned `langgraph-checkpoint-postgres` `AsyncPostgresSaver` PostgreSQL checkpoints (no in-memory fallback), 19 entity/projection tables in `migrations/0001_initial.sql`, deterministic external doubles only at provider/web/PDF boundaries, and 232 deterministic tests (51 BDD scenarios + 154 unit + 26 integration + 1 E2E).
- 2026-12-17T19:41:28Z — Used `SBDC_TEST_DATABASE_URL` test override for local ephemeral PostgreSQL 17 cluster and host Python 3.11.9 for verification while keeping package metadata/targets at Python >=3.12; full suite passed at 90.98% line coverage, Ruff/Black/strict mypy clean, traceability sensor 155/155 pass.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-17T19:41:28Z — BDD ordering deviation: implementation modules were authored before BDD scenario files in this session, so a pre-implementation failing baseline run was not captured; all BDD scenarios are executable Given/When/Then tests, assert rules/ACs, run green, and none are skipped/xfailed. Recorded in `code-summary.md`.
- 2026-12-17T19:41:28Z — Verified on host Python 3.11.9 and temporary local PostgreSQL 17 port 55432 (removed after), while `pyproject.toml`/Black target Python 3.12 and test fixture default remains port 5432; Build and Test should run under Python 3.12 with PostgreSQL reachable at default URL or `SBDC_TEST_DATABASE_URL`.

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-17T19:41:28Z — Used a lazy-compiled LangGraph graph with `AsyncPostgresSaver` bound to the opened pool and ContextVar ambient UoW/savepoints so multi-repository deletion/atomic steps share one transaction; `thread_id` is one opaque per-run value persisted on `WorkflowCheckpoint` rows.
- 2026-12-17T19:41:28Z — Kept U1 application changes solely under `services/research-runtime/` and stage records; no V1 frontend/PDF/Vercel/workflow modifications and no CI workflow/TS tooling (deferred to U1 CI Pipeline stage).

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-17T19:41:28Z — Build and Test / CI should verify under Python 3.12 and the documented PostgreSQL default/CI service; developer verification used Python 3.11.9 and a temporary local PG 17 cluster.
- 2026-12-17T19:41:28Z — Code-generation adversarial review and any findings remain before Unit code-generation completion; then proceed to Build and Test and CI Pipeline.
