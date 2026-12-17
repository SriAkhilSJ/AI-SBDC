# Technology Stack Decisions — u2-director-approval

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (constraints and NFR1–NFR8), `contract-summary.md` (V2 HTTP/SSE, PostgreSQL repository ports, timeout/retry, deletion ports, error mapping), `codekb/AI-SBDC/technology-stack.md` (existing V1 TypeScript/Next.js/Vercel stack; V2 Python stack planned only), and the U1 technology baseline (`construction/u1-research-skeleton/nfr-requirements/tech-stack-decisions.md`).

## Selected Stack for U2

U2 is an embedded module inside the U1-owned Python runtime service; it introduces no new language, framework, database, broker, storage, telemetry, or frontend dependency.

| Layer | Selection | Version / Constraint | Rationale |
|---|---|---|---|
| Language/runtime | Python | 3.12+ | Same runtime as U1; U2 planning/approval use cases are implemented as modules in the U1 Python process (C-03) with no separate service/process to deploy. |
| Web framework | FastAPI + Uvicorn | Existing U1 pinned versions; no new dependency | U2 exposes no new HTTP routes or server; approve/reject/retry/readPlan use cases are invoked through U1's existing `/api/v2` RunGateway. |
| Orchestration | LangGraph (Python) + U1 checkpoints | Existing U1 pinned version; no new dependency | Planning/approval interrupt/resume and the unique run thread are already owned by U1's LangGraph integration; U2 plugs into the existing graph nodes/use cases without adding an orchestration library. |
| Models/validation | Pydantic v2 | Existing U1 pinned version | Plan-output validation (1–12 tasks, both capabilities, title ≤200, description ≤2,000, contiguous sequence, no P1) uses the existing strict validation stack; no new schema library. |
| PostgreSQL access | psycopg 3 direct `PlanRepository` adapter (U2-owned entities) | Existing U1 pinned version and shared migrations | `ResearchPlan`/`PlanTask` persistence uses U2's repository port on the existing shared PostgreSQL database; additive SQL migrations as needed; no SQLAlchemy/Alembic is introduced. |
| Database | PostgreSQL | Existing U1 local/free-tier PostgreSQL | Source of truth for plans, tasks, and approval-related state; `ApprovalDecision` remains U1's repository port (C-03/C-13/C-14). |
| Python tests | pytest + pytest-asyncio + pytest-cov | Existing U1 pinned versions | BDD scenario-first Given/When/Then tests, deterministic provider doubles, ≥80% line coverage for U2 modules/package. |
| Python lint/format | Ruff + Black | Existing default/store configs | Affirmed team practice for Python style/lint; no new linter. |
| Python typecheck | mypy (pinned strict configuration) | Existing U1 `pyproject.toml` strict mode/flags | Satisfies typecheck gate for U2 modules; no loosening of U1 strict settings. |
| Frontend (preserved) | Next.js 15 + React 18 + Vite 8 + TypeScript | Existing pinned versions; untouched by U2 | U2 adds no frontend code; U6 owns UI; 150 KB gzip `u1-shell` bundle budget retained. |
| PDF renderer (preserved) | `@react-pdf/renderer` / existing React PDF renderer | Existing versions; untouched by U2 | U5 owns PDF adapter; U2 does not touch it. |
| CI | Existing GitHub Actions workflows | Existing/free GitHub-hosted runners | Run typecheck, tests with coverage floor, lint for changed Python packages; Build and Test independently verifies Python 3.12+, migrations, restart recovery, coverage. |

## Deliberate Simplifications / Deviations for U2

- **No new infrastructure or libraries:** U2 reuses U1's Python runtime, Pydantic, psycopg 3 repositories, pytest, Ruff/Black, mypy strict, and PostgreSQL. No Redis, S3, Celery/worker queue, pgvector, OpenTelemetry, LangSmith, or paid observability vendor is introduced.
- **No frontend dependency:** U2 owns no UI/browser storage code; U6 remains the sole frontend/browser-storage owner with its approved CSP/browser-storage tests.
- **No separate plan store or cache:** Plans and tasks persist only in PostgreSQL through `PlanRepository`; no in-memory-only production plan state or cross-Unit table access.
- **No provider SDK/retry duplication:** The LLM provider boundary remains `ProviderGateway` with its existing 30 s/3-attempt policy; U2 contains no nested retries and no direct provider credential handling.

## Quality Gate Mapping

- BDD scenario-first for U2 workflows → NFR8.7
- pytest/pytest-cov ≥80% line coverage for U2 modules/package → NFR8.8
- Ruff + Black + mypy strict (and strict TypeScript unchanged) → NFR8.9
- CI typecheck/tests/coverage/lint + Build and Test independent Python 3.12+/migration/restart/coverage verification → NFR8.10
- No quality-target weakening; `u1-shell` 150 KB gzip budget retained → NFR8.11

## Traceability

- Tech-stack decisions support NFR1, NFR2, NFR3, NFR4, NFR5, NFR7, NFR8; no new NFRx.y IDs are introduced here beyond those defined in the U2 requirements files. NFR6 is N/A for U2 (UI owned by U6).
