# Technology Stack Decisions - u7-security-qualification

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (constraints and NFR1-NFR8), `contract-summary.md` (C-22), U1/U2 technology baselines, and `nfr-requirements-questions.md` (Q1 = A). U7 adds no runtime library, database, broker, storage, telemetry, frontend, or deployment dependency; it uses existing pinned tooling and GitHub Actions.

## Selected Stack for U7

| Layer | Selection | Version / Constraint | Rationale |
|---|---|---|---|
| Language/runtime | Python | 3.12+ (CI target `python-version: "3.12"`; local host 3.11.9 caveat recorded) | Same runtime as U1-U5; qualification tests import `app` modules and use pytest against the real runtime. |
| Runtime framework | FastAPI + Uvicorn + LangGraph + psycopg 3 + Pydantic v2 | Existing pinned versions in `services/research-runtime/requirements.txt`; no new dependency | U7 exercises the existing `/api/v2` runtime, PostgreSQL repositories/checkpoints, and deterministic doubles without adding runtime features. |
| Python tests | pytest + pytest-asyncio + pytest-cov | Existing pinned versions in `requirements-dev.txt` | Deterministic Given/When/Then qualification tests, isolated PostgreSQL schema fixture, coverage floor >=80% on `app`. |
| Python lint/format/typecheck | Ruff + Black + mypy strict | Existing pinned versions and `pyproject.toml` configs; no weakening | Enforced in CI `python-runtime` and locally on changed U7 test files. |
| Database | PostgreSQL | 16+ runtime requirement; ephemeral PostgreSQL 17 service container in CI; shared local PostgreSQL 17 in verification | Real durable persistence/checkpoint/restart/deletion qualification with no external DB service or cloud dependency. |
| TypeScript packages (preserved) | Next.js 15 / React 18 / Vite 8 / TypeScript / Vitest | Existing locked versions; untouched by U7 | U7 CI runs changed-package `npm ci` + typecheck/test:coverage/format:check/lint (fail-closed when missing) and `u1-shell` 150 KB gzip budget build. |
| PDF renderer (preserved) | `@react-pdf/renderer`/existing React renderer; Python `DeterministicPdfRenderer` double | Existing versions/contract; untouched by U7 | U7 qualifies the C-10 V2 payload/eligibility/secret boundary deterministically; live Vercel endpoint remains U5-owned. |
| CI | GitHub Actions `.github/workflows/ci.yml` | Free `ubuntu-latest`, Python 3.12, Node 22, PostgreSQL 17 service; no paid runners/tokens | Implements the approved U1/U2 CI design: three always-run required jobs, no path filters, no provider/application secrets. |
| Packaging/config | `.env.example` names only, `.gitignore` env rules, `QUALIFICATION.md` | Existing repo files + U7 notes | Non-secret reproducible packaging; no new env variable or secret is introduced. |

## Deliberate Simplifications / Deviations for U7

- **No new application dependency or source change:** U7 adds only tests, CI workflow, qualification documentation, and record artifacts; it does not modify runtime domain/application code, frontend code, other Unit records, `aidlc-state.md`, or git history/remote.
- **Fail-closed TypeScript prerequisite:** Existing TS packages do not yet provide all required scripts/configs (`format:check`, `lint`, `u1-shell` `test:coverage`). CI is intentionally fail-closed and the missing tooling is documented as an owning-Unit prerequisite rather than faked or skipped.
- **No live provider/Vercel checks:** Deterministic qualification uses doubles and local PostgreSQL only; existing `live-smoke.yml`/`live-proof.yml` remain manual/optional and untouched. U6 UI and U5 live Vercel PDF route are owned/verified by their Units with caveats recorded.
- **No container/cloud IaC:** Single-host local/free-tier packaging remains unchanged; no Dockerfile, Terraform/CDK, paid service, or AWS dependency is added.

## Quality Gate Mapping

- Deterministic keyless/network-free AT-01..AT-10 harness -> NFR5.30 / BR8.1
- Always-run CI jobs and fail-closed changed-package checks -> NFR8.30 / BR8.2
- >=80% Python coverage, Ruff/Black/mypy strict, changed TS gates, 150 KB gzip budget -> NFR8.31 / BR8.3
- Reproducible packaging/env hygiene and unchanged live workflows -> NFR8.32 / BR8.7
- No quality-target weakening -> NFR8.32, BR8.3, BR8.8

## Traceability

- Tech-stack decisions support NFR1.30, NFR2.30, NFR3.30, NFR4.30, NFR5.30, NFR7.30, NFR8.30, NFR8.31, NFR8.32; no new NFRx.y IDs are introduced here. NFR6 is N/A for U7 (UI accessibility owned by U6).
