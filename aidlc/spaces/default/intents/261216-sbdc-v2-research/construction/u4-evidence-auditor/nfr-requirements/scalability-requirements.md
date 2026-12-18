# Scalability Requirements — u4-evidence-auditor

Grounded in `functional-spec.md`, `rules.md` (BR1.3, BR1.4, BR3.1), `requirements.md` (FR9, FR10, FR16, FR20, NFR4), `contract-summary.md` (C-16, C-20), and answered `nfr-requirements-questions.md` (Q1–Q2 = A).

## Scalability Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.26 | Run-scoped bounded U4 storage, reads, and deletion envelope | U4 persists only bounded `AuditFinding` rows (at most claims × 3 cycles × issue types per run, cycle 0..2) and at most 2 `ReworkCycle` rows per run; all lookups/findings/cycles/deletes are scoped by `run_id` with indexed/unique keys; there is no global cache, unbounded history traversal, or cross-run materialization; deletion is idempotent and converges per category under the single-owner MVP envelope. No horizontal scaling, throughput, or multi-tenant SLO is claimed. | Schema/code review asserts bounded cycles/CHECK constraints and run-scoped queries; tests cover repeated audit passes, run-scoped deletion isolation between two runs, idempotent repeated deletion, and no unbounded loop; no scaling SLO text. |

## Traceability

- NFR4 → NFR4.26 (performance rows NFR4.24–NFR4.25 are in `performance-requirements.md`).
