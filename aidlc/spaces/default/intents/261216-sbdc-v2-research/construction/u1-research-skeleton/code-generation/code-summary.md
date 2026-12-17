# Code Generation Summary — u1-research-skeleton

## What Was Built

U1 walking-skeleton Python runtime under `services/research-runtime/`:

- FastAPI `/api/v2` HTTP/SSE gateway (`app/main.py`, `app/api/routes.py`, `dependencies.py`, `schemas.py`, `sse.py`) with exact C-01/S-01 and C-01/S-02 paths, bearer run-capability auth, V2 safe error envelopes, `Cache-Control: no-store` + `X-Content-Type-Options: nosniff`, explicit-origin CORS, 64 KiB body bound, and no public health/metrics endpoints.
- Startup configuration and fail-closed diagnostics (`app/config.py`, `app/runtime.py`), required `SBDC_CURSOR_SECRET` (>=32 bytes, no default), `SBDC_DATABASE_URL`, optional schema, provider validation only when configured, and startup readiness checks for applied schema + PostgresSaver tables.
- Observability (`app/observability/`): allowlisted JSON logs with keyed `run_ref` and redaction, safe error envelope/allowlisted codes, bounded in-process counters/histograms (no external telemetry).
- Domain (`app/domain/`): strict Pydantic v2 validation with trimming/422 field errors, closed state machine + history mapping, 256-bit capability generation, `v1.<sequence>.<hmac>` run-bound cursor HMAC, derived domain-separated keys, outcome precedence (BR2.3/BR2.5), claim classification boundary, idempotency fingerprint/scope/response helpers, payload builders, entity dataclasses matching `entities.md`.
- Persistence (`app/persistence/`): forward-only `migrations/0001_initial.sql`, async psycopg 3 pool/transactions/UoW with ambient savepoints, repository adapters for all U1 + skeleton projection tables, keyset event paging, run-scoped queries, advisory admission locks, migration CLI (`python -m app.persistence.migrations`) including pinned `langgraph-checkpoint-postgres` `PostgresSaver` schema setup, and `app/persistence/checkpoints.py` adapter.
- Orchestration (`app/orchestrator/`): LangGraph `StateGraph` compiled with pinned `AsyncPostgresSaver` (no in-memory fallback), durable event sink/wakeup registry, orchestrator lifecycle (planning, approval wait, execution, bounded rework, real Auditor, report/terminal, checkpointing, restart recovery, completion-duration measurement), idempotent `RunGateway` commands/reads, and coordinated deletion/tombstone coordinator with revocation-first, per-category savepoints, `lock_timeout` 409, uncached 503 partials, 24h tombstone replay/purge and startup recovery.
- Minimal real U2–U5 skeleton adapters (`app/adapters/`): dynamic U2 planner, U3 workers/tooling lifecycle/EvidenceRegistry, U4 Auditor, U5 four-section report composer + C-10 PDF boundary; external boundaries only (LLM provider, public web, PDF renderer) are deterministic doubles in tests.
- Migrations/config hygiene: `.env.example` (names only), `.gitignore` (`.env`, `.env.*`, `!.env.example`, `.venv/`, `__pycache__/`, `coverage/`, `.coverage`), pinned `requirements.txt`/`requirements-dev.txt`, service README with run/migration/test commands, inline rationale header comments on all new modules.
- Tests: 7 BDD scenario files (WF-1..WF-9), 13 unit/component files, 6 integration files, 1 deterministic E2E walking-skeleton test; traceability in `traceability.json` and source listing in `source-manifest.json`.

## Files Created/Modified

All application changes are under `services/research-runtime/` (see `source-manifest.json` for the complete list of 83 files). No V1 frontend/PDF/Vercel configs, root user files, existing workflows or unrelated workspace files were modified. Stage record files under this `code-generation/` directory: ticked `code-generation-plan.md` checkboxes, `code-summary.md`, `source-manifest.json`, `traceability.json`.

## Key Decisions

- Single modular-monolith Uvicorn process with one bounded async psycopg pool (max 5, checkout timeout 5s) and one PostgreSQL schema; repository methods reuse an ambient transaction via ContextVar so coordinated deletion savepoints and atomic multi-repo steps share one connection.
- LangGraph graph compiled lazily after startup so `AsyncPostgresSaver` binds to the opened pool in a running event loop; checkpointer tables are created by the migration/setup command in the same database/schema.
- `PostgresSaver` thread_id is one opaque `secrets.token_urlsafe(32)` generated per run, persisted on every `WorkflowCheckpoint` row, never derived from user input and never logged.
- Deletion providers run in FK-safe fixed order U5 → U4 → U3 → U2, then U1 own-row cleanup; each adapter isolates categories with nested savepoints; U1 categories remain in `remaining_categories` until every provider completes.
- Deletion revocation persists the keyed hash of the request Idempotency-Key on the `RunDeletionRecord` so startup recovery can complete cleanup and still replay the original completing key's 200 response.
- Cursor/capability security: `K_cursor = SBDC_CURSOR_SECRET`, `K_digest = HMAC(SBDC_CURSOR_SECRET,"sbdc:v1:capability-digest")`, `K_runref = HMAC(SBDC_CURSOR_SECRET,"sbdc:v1:log-run-ref")`, `K_deletekey = HMAC(SBDC_CURSOR_SECRET,"sbdc:v1:delete-idempotency-key")`.
- Windows compatibility: on `win32`, `main.create_app` and the test config select `WindowsSelectorEventLoopPolicy()` because psycopg async requires a selector loop on Windows.

## Tests and Verification

Environment used for local verification: Python 3.11.9 (host Python; code targets Python >=3.12 per pyproject) with installed FastAPI 0.133.1, LangGraph 1.2.11, langgraph-checkpoint 4.4.1, langgraph-checkpoint-postgres 3.3.0, Pydantic 2.13.4, psycopg 3.3.10/pool 3.3.4, pytest 9.0.2, pytest-asyncio 1.3.0, pytest-cov 7.1.0, Ruff 0.15.10, Black 26.5.1, mypy 1.20.2. Local ephemeral PostgreSQL 17 cluster started from installed PostgreSQL binaries on `127.0.0.1:55432` (test-only database `sbdc_v2_test`, role `sbdc_runtime`), selected with the documented test override `SBDC_TEST_DATABASE_URL`; the default `5432` URL recorded in `unit-test-instructions.md` remains the fixture default when the env override is absent.

- Runner readiness smoke: `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_runner_smoke.py -q` — passed (3 tests).
- BDD scenarios (all 7 files): passed (51 tests).
- Unit suite (13 files): passed (154 tests including runner smoke).
- Integration suite (6 files): passed (26 tests).
- Full suite with coverage floor: `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests --cov=services/research-runtime/app --cov-report=term-missing --cov-fail-under=80 -q` — passed: 232 tests passed, total line coverage 90.98% (above 80% floor), after refactor/lint/type fixes.
- E2E verification command: `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/e2e/test_u1_walking_skeleton_e2e.py -q` — passed (1 test; real persisted create → dynamic plan → approval → restart resume → mandatory workers/evidence → real Auditor → 4-section report → SSE replay → PDF → deletion/tombstone, deterministic doubles only at provider/web/PDF boundaries).
- Quality: `python -m ruff check services/research-runtime` — All checks passed; `python -m black --check services/research-runtime` — 76 files unchanged (Black prints a host-Python 3.11 target warning but completes cleanly on Python 3.12); `python -m mypy --config-file services/research-runtime/pyproject.toml services/research-runtime/app` — Success: no issues found in 40 source files.
- Traceability sensor: `bun .aidlc/tools/aidlc.ts engine sensor-traceability --stage code-generation --output-path aidlc/spaces/default/intents/261216-sbdc-v2-research/construction/u1-research-skeleton/code-generation/traceability.json` — pass true, 0 gaps/orphans/invalid targets. N/A ACs hand off to owning Units per `functional-design/traceability.json` (U2/U5/U6).

## Tests Written but Not Executed

None in the U1 suite; all test paths above were executed against the local ephemeral PostgreSQL test schema. Existing V1 TypeScript package tests/quality gates were not run because U1 added no TypeScript files and modified no existing TS packages.

## Deviations / Notes

- BDD ordering deviation: the implementation modules were authored before the BDD scenario files in this session (due to environment constraints and parallel build), so a pre-implementation failing baseline run was not captured. All BDD scenarios were still written as executable Given/When/Then examples, assert rule/AC outcomes explicitly, and are executed green; no scenario is skipped/xfailed and thresholds were not lowered.
- Host Python is 3.11.9 while `pyproject.toml` requires Python >=3.12 per plan; verification ran on 3.11 successfully, but the package metadata and Black target remain 3.12 as specified. Build and Test should run under Python 3.12 with PostgreSQL reachable at `postgresql://sbdc_runtime:sbdc_test@127.0.0.1:5432/sbdc_v2_test` (or `SBDC_TEST_DATABASE_URL`).
- No Dockerfile/CDK/Terraform/CI workflow files were added in U1 Code Generation; CI Pipeline stage owns `.github/workflows/ci.yml` and frontend/TS quality additions. No Vercel/frontend/PDF-renderer files were modified; C-10 export uses the `PdfExportAdapter` boundary placeholder with deterministic test double.
- LangGraph `PostgresSaver` package table generic typing required a `cast(Any, pool)` in the checkpointer adapter; runtime behavior uses the real pinned `AsyncPostgresSaver` with no in-memory fallback.
