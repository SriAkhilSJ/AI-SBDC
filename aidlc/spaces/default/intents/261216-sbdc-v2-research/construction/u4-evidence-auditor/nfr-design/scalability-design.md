# Scalability Design — u4-evidence-auditor

Grounded in `functional-spec.md`, `rules.md` (BR1.3, BR1.4, BR3.1), `nfr-requirements/scalability-requirements.md` (NFR4.26), `contract-summary.md` (C-16/C-20), and `nfr-design-questions.md` (Q1 = A).

## Single-Owner Bounded U4 Envelope

U4 is an embedded module in the single U1 runtime process over the shared PostgreSQL database; no separate compute, queue, cache, or horizontal scaling exists. Findings are bounded by claims × 3 cycles (0..2) × issue types and cycles by 2 rows per run. Queries (`list_findings_by_run`, `list_rework_cycles`) and deletes are `run_id`-scoped; `rework_cycle` has a leading run-scoped unique index, while `audit_finding.run_id` is unindexed (acceptable only under the bounded single-owner MVP envelope), and no global history materialization or in-memory cache is kept across requests. The single-owner MVP claims no throughput, concurrency, or multi-tenant scaling SLO.

## Run-Scoped Storage and Deletion Footprint

`AuditRepository` uses the existing `audit_finding`/`rework_cycle` schema (cycle CHECK 0..2, cycle_number CHECK 1..2, unique `(run_id, cycle_number)`, run/claim FKs) with no new table/column/index. `EvidenceAuditor.delete_by_run` removes only that run's U4 rows per category in short per-category transactions and is idempotent on repeated calls, converging cleanup without scanning unrelated runs.

## Traceability

- Implements NFR4.26; performance bounds in `performance-design.md`.
