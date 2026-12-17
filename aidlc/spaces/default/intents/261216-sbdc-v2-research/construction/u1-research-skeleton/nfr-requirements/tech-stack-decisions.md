# Technology Stack Decisions — u1-research-skeleton

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (constraints and NFR1–NFR8), `contract-summary.md` (V2 HTTP/SSE, PostgreSQL repository ports, PDF boundary, timeout/retry, error mapping), and `technology-stack.md` (existing V1 TypeScript/Next.js/Vercel stack; V2 Python stack planned only).

## Selected Stack for U1

| Layer | Selection | Version / Constraint | Rationale |
|---|---|---|---|
| Python runtime | Python | 3.12+ | Modern typing/async support; fixed V2 runtime direction. |
| Web framework | FastAPI + Uvicorn | Current compatible stable releases pinned in lockfile/manifest | Fixed V2 API layer; Pydantic-native validation; supports HTTP/SSE routes. |
| Orchestration | LangGraph (Python) | Current stable release pinned | Fixed V2 orchestration engine; supports interrupt/resume and checkpointer integration behind U1's unique-thread/checkpoint contract. |
| Models/validation | Pydantic v2 | Current stable release pinned | Request/response/domain validation aligned with FastAPI; strict boundary schemas. |
| PostgreSQL access | psycopg 3 direct repository adapters | Current stable release pinned; synchronous/async as chosen in implementation | No heavy ORM needed for U1's single-owner MVP; keeps SQL inside owning repository adapters and preserves ports/adapters boundaries. |
| Database | PostgreSQL | Free-tier/local PostgreSQL available in environment | Fixed V2 source of truth for runs, checkpoints, events, evidence, reports, deletion/idempotency records. |
| Python tests | pytest + pytest-asyncio + pytest-cov | Current stable releases pinned | Team practice; supports BDD Given/When/Then scenarios, deterministic doubles, and 80% line-coverage enforcement. |
| Python lint/format | Ruff + Black | Default configs | Affirmed team practice for Python style/lint. |
| Python typecheck | mypy | Default-config mypy is not sufficient; enforce a pinned strict configuration in `pyproject.toml` (`strict = true`, or explicit equivalent flags `disallow_untyped_defs`, `disallow_incomplete_defs`, `disallow_untyped_calls`, `check_untyped_defs`, `no_implicit_optional`, `warn_unused_ignores`, `warn_unused_configs`, `strict_equality`) run in CI | Satisfies typecheck gate for changed Python package; catches contract mismatches early; NFR8.3 requires this strict setting. |
| Frontend (preserved) | Next.js 15 + React 18 + Vite 8 + TypeScript | Existing `u1-shell`/`u2-research-api` pinned versions retained | Preserve existing Research Desk frontend; no structural redesign or framework replacement. |
| Shared TS contracts (preserved) | Zod + existing `@sbdc/contracts` package | Existing pinned version retained; V2 additions only if U6 needs generated client types | Preserve existing frontend/contracts conventions; no new design system/framework. |
| PDF renderer (preserved) | `@react-pdf/renderer` / existing React PDF renderer | Existing versions retained | Preserve existing Vercel-hosted PDF rendering; U5 adds V2 adapter/endpoint later without second renderer. |
| TS tests/quality | Vitest + Testing Library + `tsc --noEmit` + Prettier + ESLint + 150 KB gzip bundle budget | Existing pinned versions/gates retained | Affirmed team practices; U1 adds no frontend bundle code and must not weaken budget gate. |
| CI | GitHub Actions (existing repo workflows extendable) | Free GitHub-hosted runners | Enforce typecheck, tests with coverage floor, lint, and deterministic no-key tests for changed packages. |

## Deliberate Simplifications / Deviations for U1

The codekb planned-V2 architecture baseline mentions SQLAlchemy, Alembic, Redis, S3-compatible storage, pgvector/full-text search, Celery/worker orchestration, and OpenTelemetry/LangSmith. For U1 (single-owner demo walking skeleton, 12-hour window, no paid budget, no AWS), the following are **deliberately omitted for U1** and recorded as conscious simplifications, not denials of the long-term architecture:

- **No SQLAlchemy/Alembic:** psycopg 3 inside U1's isolated repository adapters is sufficient for the 4 U1-owned entities plus skeleton projection adapters and technical records; migration scripts/schema evolution handled as simple SQL migration files when needed. Keep repository interfaces so an ORM/migration framework can be adopted later without changing domain code.
- **No Redis/Celery/worker queue:** single runtime process with durable PostgreSQL state and in-process orchestration; no parallel runs in MVP.
- **No S3-compatible storage:** no report blob store for U1; reports/sections/PDF metadata persist in PostgreSQL and PDF bytes stream transiently; artifact storage can be added later behind a port.
- **No pgvector/full-text search:** evidence retrieval uses structured evidence records and repository queries; no semantic search requirement in the MVP.
- **No OpenTelemetry/LangSmith/vendor telemetry:** in-process metrics and structured allowlisted logs satisfy NFR7 without paid or third-party services; tracing can be added later behind an adapter.
- **No AWS services:** local/free-tier Python runtime + PostgreSQL; existing Vercel frontend/PDF preserved.

These simplifications preserve clean adapter/repository boundaries so later Units/operations can introduce middleware without rewriting domain contracts. They do not conflict with the 12-hour demo, no-paid-budget, no-AWS, single-owner, or no-production-readiness constraints.

## Quality Gate Mapping

- BDD scenario-first → NFR8.1
- pytest/Vitest + ≥80% line coverage per package → NFR8.2
- Ruff/Black + mypy + strict TypeScript `tsc --noEmit` + Prettier/ESLint → NFR8.3
- CI typecheck/tests/coverage/lint + U1 E2E command before U2 → NFR8.4
- `u1-shell` 150 KB gzip budget retained → NFR8.5
- No weakening quality targets → NFR8.6

## Traceability

- Tech stack decisions support NFR1, NFR2, NFR3, NFR4, NFR5, NFR7, NFR8; no new NFRx.y IDs are introduced here beyond those defined in the requirements files.
