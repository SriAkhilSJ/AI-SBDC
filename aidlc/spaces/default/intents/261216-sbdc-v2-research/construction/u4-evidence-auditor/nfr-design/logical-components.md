# Logical Components — u4-evidence-auditor

Grounded in `functional-spec.md`, `entities.md`, `nfr-requirements/security-requirements.md` (NFR1.18–19), `nfr-requirements/reliability-requirements.md` (NFR2.16–18, NFR3.11, NFR5.11–12, NFR8.17–20), `nfr-requirements/performance-requirements.md` (NFR4.24–25), `nfr-requirements/scalability-requirements.md` (NFR4.26), `nfr-design-questions.md` (Q1 = A), `contract-summary.md` (C-05/C-07/C-08/C-16/C-20), and existing `app/adapters/u4_skeleton.py`.

## Purpose and Boundary

U4 is an embedded module inside the single U1 Python FastAPI/LangGraph runtime process, not a separate service, container, or deployment. It owns the Evidence Auditor/outcome-recommendation adapter (`EvidenceAuditor` in `app/adapters/u4_skeleton.py`), pure outcome criteria/helpers over `app/domain/outcomes.py`, and PostgreSQL projection repository `AuditRepository` for `audit_finding`/`rework_cycle`. U4 reads claims/evidence/worker summaries only through U3's `U3Workers` C-05/C-04 read methods and emits events only through U1 `EventSink`; it writes no other Unit's tables and adds no endpoints, processes, queues, caches, secrets, or third-party services.

## Logical Component Inventory

| Logical component | Type / module role | Owns / access | Depends on | Key NFR patterns applied |
|---|---|---|---|---|
| `EvidenceAuditor` | U4 use-case module in U1 runtime (`app/adapters/u4_skeleton.py`) | `audit(run_id, event_sink) -> AuditResult`; `get_outcome_classification(run_id)`; `list_findings`/`list_rework_cycles`; `delete_by_run` | U3 `U3Workers` C-05/C-04 read ports, `AuditRepository`, U1 `EventSink` | Claim/provenance validation (NFR1.18); never-verified classification (NFR1.18); bounded cycles/outcomes (NFR2.17, NFR4.25); safe events (NFR7.14, NFR1.19); deletion honesty (NFR2.18) |
| `OutcomeCriteria` / `evaluate_outcome_criteria` | Pure U4 decision helpers wrapping `decide_outcome` (`u4_skeleton.py` + `app/domain/outcomes.py`) | Fixed BR2.1/BR2.2 precedence over capabilities, traceable sources, integrity failures, gaps/limitations, report criteria, technical failure | `app/domain/outcomes.py`, `app/domain/state_machine.py` | Deterministic outcomes (NFR5.12); technical failure -> FAILED (NFR3.11); no raw content in reasoning (NFR1.19) |
| `traceable_distinct_source_count` / `_evaluate_claim` / `_build_classifications` | Pure U4 validation/classification helpers | Traceable distinct source count; issue detection; never-verified classification output | `_provenance_ok` from U3 skeleton, domain entities/outcomes | Provenance integrity and >=10 traceable sources (NFR1.18); deterministic testable rules (NFR5.12) |
| `AuditRepository` adapter | U4-owned persistence module (`app/persistence/repositories.py`, psycopg 3) | `audit_finding`/`rework_cycle` tables only: create/list/update findings, create/complete/list cycles, delete categories, delete_by_run | U1 PostgreSQL pool/transaction context | Durable RPO 0 writes (NFR2.16); cycle 1..2 refusal (NFR2.17); run-scoped deletion (NFR2.18, NFR4.26) |
| `AuditDeletionPort` | `EvidenceAuditor.delete_by_run(run_id)` (C-20) | Deletes only U4 categories `audit_findings`, `rework_cycles` per category transaction idempotently; returns shared `DeletionResult` | U1 deletion coordinator savepoint; `AuditRepository` | Honest partial failure/retry (NFR2.18, NFR7.15); no cross-Unit deletes (BR3.1) |
| U4 observability helpers | Shared `auditor_payload`, U1 `EventSink`/error helpers | Canonical safe auditor events; safe error/deletion messages; no external telemetry/config | U1 EventSink/SafeLogger/errors | Allowlisted safe observability (NFR7.14, NFR1.19); safe transparency (NFR7.15) |

External/shared boundaries consumed (not owned by U4): U3 `EvidenceRegistry`/`U3Workers` read ports and rework application; U1 `ResearchOrchestrator` lifecycle/events/checkpoints/failure mapping; U1 deletion coordinator (C-20); shared PostgreSQL database; U5 `ReportComposer` consumes C-08 read output. U4 owns no HTTP route and no UI/browser component.

## Service Boundaries and Component Isolation Strategy

- **Single-process module boundary:** U4 components are Python modules inside the U1 runtime; no RPC/serialization boundary between U1 and U4. Boundaries are enforced by repository port (`AuditRepository`), read ports (C-05), event boundary (EventSink), and the two U4-owned tables.
- **Ownership isolation:** U4 SQL exists only in `AuditRepository` against `audit_finding`/`rework_cycle`; it never updates `research_run`, `run_event`, `claim`, `evidence_record`, `claim_evidence_link`, or report tables. U1's transaction coordinator invokes U4 deletion inside a savepoint without transferring ownership.
- **Contract isolation:** U4 inputs/outputs follow C-07 (`AuditService`), C-08 (`OutcomeClassificationReadPort`), C-16 (`AuditRepository`), C-20 (`deleteByRun`/`DeletionResult`), and existing `AuditResult`/`ClaimClassification` shapes; no breaking contract change.
- **Failure isolation:** claim-evaluation/finding persistence failure is per-run and propagates to U1 FAILED at auditing; missing mandatory capability yields STOPPED provider_unavailable; deletion partial failure scoped to U4 categories remains retryable under U1 deletion record; other runs unaffected.

## Failure Domains and Blast Radius

- **Primary failure domain:** the single U1 Python runtime process and its PostgreSQL dependency are shared across Units; a process/DB outage affects active work and U1 restart recovery resumes non-terminal runs/deletions; U4 findings/cycles reload durably from PostgreSQL.
- **Per-run blast radius:** provenance/claim gap, critical/classifiable finding, or technical audit failure affects only the targeted run; outcomes/reports follow BR2.1; no fabricated evidence or cross-run data.

## Shared Resource Identification

| Shared resource | Owner/manager | U4 usage rule |
|---|---|---|
| PostgreSQL database & connection pool | U1 runtime | `AuditRepository` uses the psycopg 3 pool/transaction context; short parameterized SQL; writes only `audit_finding`/`rework_cycle`; `run_id`-scoped queries; CHECK-bounded cycles. |
| U3 EvidenceReadPort / rework | U3 | Read claims/evidence/links/summaries only; U3 applies rework claim updates; U4 never writes U3 tables. |
| U1 EventSink / durable RunEvent store | U1 | U4 emits canonical auditor payloads only via EventSink; no direct RunEvent SQL. |
| U1 orchestrator & deletion coordinator | U1 | U1 controls lifecycle auditing/reworking, technical FAILED mapping, and invokes U4 `delete_by_run` port. |
| U1 SafeLogger / error helpers / MetricsRegistry | U1 observability modules | U4 uses fixed safe messages/events; no new telemetry/config. |
| Frontend/browser storage | U6 | U4 has no UI/browser storage code. |

## Infrastructure Design Handoff

- **No new infrastructure/components:** U4 requires only existing U1 Python 3.12+ runtime, FastAPI, LangGraph, psycopg 3, and PostgreSQL; no additional compute, queue, cache, object store, secret, network endpoint, or hosting.
- **PostgreSQL migrations:** existing `migrations/0001_initial.sql` defines `audit_finding` (cycle CHECK 0..2) and `rework_cycle` (cycle_number CHECK 1..2, UNIQUE (run_id, cycle_number)) with run/claim FKs. `audit_finding.run_id` has no dedicated index, so its run-scoped lookups/deletes are unindexed and acceptable only under the bounded single-owner MVP envelope; no new migration/table/column/index is required.
- **Infrastructure NFR patterns to preserve:** shared PostgreSQL durability/RTO assumptions from U1; single-process local/free-tier runtime; CI runs Python 3.12+ tests/coverage/lint/typecheck; Build and Test independently verifies migrations and restart recovery. No new environment variables or secrets required for U4.
- **Observability/monitoring:** existing U1 logs/metrics/health checks cover the single runtime; U4 adds only bounded canonical events within the EventSink; no new dashboards/alerts/vendor integrations.

## Traceability

- Logical components and shared resources implement NFR1.18–NFR1.19, NFR2.16–NFR2.18, NFR3.11, NFR4.24–NFR4.26, NFR5.11–NFR5.12, NFR7.14–NFR7.15, and NFR8.17–NFR8.20 across `performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, and `observability-design.md`.
