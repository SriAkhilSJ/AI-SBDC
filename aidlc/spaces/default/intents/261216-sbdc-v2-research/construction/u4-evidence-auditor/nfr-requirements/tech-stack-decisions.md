# Tech Stack Decisions — u4-evidence-auditor

Grounded in `requirements.md`, `contract-summary.md` (C-05, C-07, C-08, C-16, C-20), U1 runtime baseline, U2/U3 tech-stack decisions, `codekb/AI-SBDC/technology-stack.md`, and answered `nfr-requirements-questions.md` (Q1–Q2 = A).

| Concern | Decision | Rationale / Constraint |
|---|---|---|
| Runtime | Reuse existing Python 3.12+ FastAPI/LangGraph modular-monolith runtime (`services/research-runtime`); U4 is an embedded module (`app/adapters/u4_skeleton.py`) with domain outcome logic in `app/domain/outcomes.py` | No new service, process, container, queue, or network listener; U4 is in-process behind U1 orchestration |
| Persistence | Existing shared PostgreSQL 16+ via psycopg 3 async repositories; U4 tables `audit_finding`/`rework_cycle` already exist in `migrations/0001_initial.sql` with cycle/cycle_number CHECK bounds and FKs | No new table/column/index/migration required; SQL confined to `AuditRepository`; shared transaction/connection context via `Database.use_connection`/`transaction` |
| Read boundary | U3 `U3Workers` / `EvidenceRegistry` read methods via C-05/C-04 ports (`get_claims_with_evidence`, `get_evidence_summary`, `read_worker_summary`) | Read-only; U4 never writes evidence/claim/link rows |
| Event boundary | U1 `EventSink` with existing `auditor_payload` builder | U1 sole RunEvent writer/lifecycle authority; no new event types or fields beyond C-01/S-02 |
| Domain logic | Pure/deterministic Python dataclasses + helpers (`OutcomeCriteria`, `evaluate_outcome_criteria`, `traceable_distinct_source_count`, `_evaluate_claim`, `is_classifiable_unsupported`, `decide_outcome`) | Testable without DB/provider; fixed precedence and classification rules |
| Observability | Reuse U1 `SafeLogger`/error helpers/`MetricsRegistry` baseline; U4 adds no new logs config/metrics vendor; event payloads are the primary observable output | No paid/third-party telemetry; allowlisted safe data only |
| External providers | None directly; rework claim updates occur in U3 via `ProviderGateway` (30 s/3 attempts) | No API keys/network in U4 code or tests; deterministic doubles only at existing external boundaries |
| Testing & quality | pytest + pytest-asyncio + pytest-cov, Ruff, Black, mypy strict (existing pinned config in `services/research-runtime/pyproject.toml`); BDD scenario-first; deterministic PostgreSQL test schema; ≥80% line coverage floor | No new dependencies; no threshold/config weakening; no TypeScript/frontend changes |

## Traceability

- Supports NFR1.18–NFR1.19, NFR2.16–NFR2.18, NFR3.11, NFR4.24–NFR4.26, NFR5.11–NFR5.12, NFR7.14–NFR7.15, NFR8.17–NFR8.20.
