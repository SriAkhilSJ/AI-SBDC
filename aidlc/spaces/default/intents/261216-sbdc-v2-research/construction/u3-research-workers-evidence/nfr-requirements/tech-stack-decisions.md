# Technology Stack Decisions — u3-research-workers-evidence

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (constraints and NFR1–NFR8), `contract-summary.md` (C-02/C-04/C-05/C-06/C-11/C-12/C-15/C-19, V2 HTTP/SSE, PostgreSQL repository ports, timeout/retry, deletion ports, error mapping), `codekb/AI-SBDC/technology-stack.md` (existing V1 TypeScript/Next.js/Vercel stack; V2 Python stack planned only), and the U1/U2 technology baseline (`construction/u1-research-skeleton/nfr-requirements/tech-stack-decisions.md`, `construction/u2-director-approval/nfr-requirements/tech-stack-decisions.md`).

## Selected Stack for U3

U3 is an embedded module inside the U1-owned Python runtime service; it introduces no new language, framework, database, broker, storage, telemetry, or frontend dependency.

| Layer | Selection | Version / Constraint | Rationale |
|---|---|---|---|
| Language/runtime | Python | 3.12+ | Same runtime as U1/U2; worker/tooling/evidence/ProviderGateway modules live in the U1 Python process (C-04/C-05/C-15) with no separate service. |
| Web framework | FastAPI + Uvicorn | Existing U1 pinned versions; no new dependency | U3 exposes no new HTTP routes/server; evidence/tool data flows through U1's existing `/api/v2` RunGateway and SSE. |
| Orchestration | LangGraph (Python) + U1 checkpoints | Existing U1 pinned version; no new dependency | U3 workers plug into U1's orchestration/dispatch steps; no new orchestration library. |
| Models/validation | Pydantic v2 | Existing U1 pinned version | Strict parsing/validation of untrusted provider JSON (synthesis/rework) and tool/evidence inputs uses existing stack; no new schema library. |
| HTTP provider client | httpx | Existing U1 pinned version | `HttpProviderTransport` calls approved configured LLM provider only; no new client library. |
| PostgreSQL access | psycopg 3 direct `WorkerExecutionRepository`, `ToolInvocationRepository`, `EvidenceRepository` adapters | Existing U1 pinned version and shared migrations | U3 persists its six entities in existing tables (`migrations/0001_initial.sql`/`0002...`); additive shared transaction/connection context only; no new table/column/migration, no SQLAlchemy/Alembic. |
| Database | PostgreSQL | Existing U1 local/free-tier PostgreSQL | Source of truth for executions, tool invocations, evidence, claims, links; run-scoped transactional writes. |
| Web tooling | Python stdlib (`html.parser`, `ipaddress`, `urllib.parse`, `hashlib`, `dataclasses`) + existing `WebTransport` port | No new dependency | SSRF/URL policy, extraction, canonicalization, dedup/independence keys implemented with stdlib and deterministic test doubles. |
| Python tests | pytest + pytest-asyncio + pytest-cov | Existing U1 pinned versions | BDD scenario-first Given/When/Then tests, deterministic Gateway/WebTransport doubles, ≥80% line coverage for U3 modules/package. |
| Python lint/format | Ruff + Black | Existing default/store configs | Affirmed team practice for Python style/lint; no new linter. |
| Python typecheck | mypy (pinned strict configuration) | Existing U1 `pyproject.toml` strict mode/flags | Satisfies typecheck gate for U3 modules; no loosening of U1 strict settings. |
| Frontend (preserved) | Next.js 15 + React 18 + Vite 8 + TypeScript | Existing pinned versions; untouched by U3 | U3 adds no frontend code; U6 owns UI; 150 KB gzip `u1-shell` bundle budget retained. |
| PDF renderer (preserved) | `@react-pdf/renderer` / existing React PDF renderer | Existing versions; untouched by U3 | U5 owns PDF adapter; U3 does not touch it. |
| CI | Existing GitHub Actions workflows | Existing/free GitHub-hosted runners | Run typecheck, tests with coverage floor, lint for changed Python packages; Build and Test independently verifies Python 3.12+, migrations, restart recovery, coverage. |

## Deliberate Simplifications / Deviations for U3

- **No new infrastructure or libraries:** U3 reuses U1's Python runtime, Pydantic, psycopg 3 repositories, pytest, Ruff/Black, mypy strict, and PostgreSQL. No Redis, S3, Celery/worker queue, vector store, OpenTelemetry, LangSmith, or paid observability vendor is introduced.
- **No schema changes:** existing `migrations/0001_initial.sql`/`0002_retry_fk_and_deletion_key.sql` tables/columns (`evidence_record.source_type`, `conflict_status`, etc.) already cover U3 entities; U3 adds no migration.
- **No frontend dependency:** U3 owns no UI/browser storage code; U6 remains the sole frontend/browser-storage owner.
- **No duplicate external provider client:** ProviderGateway remains the sole LLM credential/timeout/retry boundary; ResearchTooling remains the sole public-web read-only boundary.
- **No separate worker/evidence service:** U3 runs in-process within U1 orchestration using existing ports and shared transaction context.

## Quality Gate Mapping

- BDD scenario-first for U3 workflows → NFR8.12
- pytest/pytest-cov ≥80% line coverage for U3 modules/package → NFR8.13
- Ruff + Black + mypy strict (and strict TypeScript unchanged) → NFR8.14
- CI typecheck/tests/coverage/lint + Build and Test independent Python 3.12+/migration/restart/coverage verification → NFR8.15
- No quality-target weakening; `u1-shell` 150 KB gzip budget retained → NFR8.16

## Traceability

- Tech-stack decisions support NFR1, NFR2, NFR3, NFR4, NFR5, NFR7, NFR8; no new NFRx.y IDs are introduced here beyond those defined in the U3 requirements files. NFR6 is N/A for U3 (UI owned by U6).
