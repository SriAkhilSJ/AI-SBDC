# Reliability Design — u4-evidence-auditor

Grounded in `functional-spec.md` (WF-1–WF-4), `rules.md` (BR1.4, BR2.1, BR3.1, BR3.2), `nfr-requirements/reliability-requirements.md` (NFR2.16–NFR2.18, NFR3.11, NFR5.11–NFR5.12, NFR8.17–NFR8.20), `contract-summary.md` (C-07/C-08/C-16/C-20), `nfr-design-questions.md` (Q1 = A), and existing `app/adapters/u4_skeleton.py`.

## Durable U4 State and RPO 0

Findings and cycles are persisted through `AuditRepository` (psycopg 3 on the shared PostgreSQL; ambient/shared transaction context via `Database.transaction`/`use_connection`) before `audit()` returns and before completion/rework events are emitted. Deterministic IDs (`stable_id("af", run_id, claim_id, cycle, issue_type)` and `stable_id("rw", run_id, cycle_number)`) are reused on re-audit, so duplicate rows are not created for the same logical finding/cycle after restart. No in-memory-only audit state exists.

## Bounded Rework Cycle Integrity

`audit()` computes current cycle from persisted cycles capped at 2 and requests rework only while `current_cycle < 2`. Previous open cycles are completed with outcome `stopped` if any critical issue else `unresolved`; the next cycle (`current_cycle + 1` in 1..2) is created or reused; on final pass the latest open cycle closes with `stopped`/`unresolved`/`resolved` and current findings are marked unresolved. `AuditRepository.create_rework_cycle` raises `invalid_state` for `cycle_number` outside 1..2 and the existing SQL CHECK backs this. No code path can persist or request a third cycle.

## Outcome Precedence and Technical Failure Handling

`OutcomeCriteria` + `evaluate_outcome_criteria` delegate to `decide_outcome` in fixed order: technical failure -> FAILED; missing mandatory capability -> STOPPED `provider_unavailable`/execution; critical unsupportable or provenance failure -> STOPPED `source_blocked`/auditing; <10 traceable distinct sources -> STOPPED `source_blocked`/auditing; unresolved non-classifiable gaps -> STOPPED; report criteria fail -> STOPPED `source_blocked`/reporting; no gaps -> COMPLETED; remaining classifiable gaps/conflicts/limitations -> COMPLETED_WITH_LIMITATIONS with notice. `_compute_recommendation` reads worker summaries and counts traceable sources from C-05 evidence. Technical exceptions in audit/rework propagate to U1's orchestrator which records terminal FAILED at auditing with preserved evidence and no report/PDF; U4 adds no nested retries or network calls; rework provider retries remain bounded by U3 ProviderGateway.

## Run-Scoped Deletion Partial Failure and Retry

`delete_by_run` iterates categories `audit_findings` (AuditRepository.delete_findings) then `rework_cycles` (delete_rework_cycles), each in its own transaction/savepoint (explicit `conn.transaction()` when a caller supplies conn, else `Database.transaction()`), idempotently. Failures are caught per category so the other still runs; result is `DeletionResult(unit="U4-EvidenceAuditor", deleted_categories, remaining_categories, complete, error="Some U4 categories could not be deleted.")`. A failed category remains retryable and a repeat call converges to `complete=true`; other runs/Units are untouched.

## Deterministic Test Design and Engineering Quality Gates

U4 tests use real PostgreSQL/Harness and U3 registry/repositories with fixed fake clock and no keys/network; only existing external doubles are used when a harness advances runtime. BDD scenarios come first (`tests/bdd/test_u4_auditor_contract.py`) with unit coverage (`tests/unit/test_u4_evidence_auditor.py`) mapped to BR/AC/NFR IDs. U4 scoped tests measured 98% line coverage on `app/adapters/u4_skeleton.py` (package floor ≥80% enforced by Build and Test/CI). Existing Ruff/Black/mypy strict config applies to U4 Python files; no config/threshold weakening, no frontend/TS changes; CI and Build and Test independently verify Python 3.12+, migrations/restart recovery, and coverage.

## Traceability

- Implements NFR2.16, NFR2.17, NFR2.18, NFR3.11, NFR5.11, NFR5.12, NFR8.17, NFR8.18, NFR8.19, NFR8.20.
