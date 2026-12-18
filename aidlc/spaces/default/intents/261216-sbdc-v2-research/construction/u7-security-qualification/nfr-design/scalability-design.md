# Scalability Design - u7-security-qualification

Grounded in `nfr-requirements/scalability-requirements.md`, `functional-spec.md` (WF-1, WF-4), `rules.md` (BR8.1, BR8.2, BR8.7), `contract-summary.md` (C-22, one active run), and `nfr-design-questions.md` (Q1 = A).

## Design Summary

U7 adds no horizontal scaling, queue, worker pool, cache, or parallel-run capability. Qualification validates the existing single-owner/single-active-run MVP envelope with bounded workloads and leaves deployment scaling unchanged from U1/U2.

## Single-Owner Single-Active-Run Qualification (NFR4.30 cross-ref)

- AT-05 gathers two concurrent create calls on the same runtime/ASGI client and asserts the existing PostgreSQL admission lock/partial unique index yields one 201 and one 409 `conflict` (`recovery_action=resume`) and one run row. It then completes runs sequentially (one active at a time) and checks isolated run-scoped reads/deletes. No test disables the admission guard or seeds two active runs.
- AT-02 performs two sequential plan/reject cycles for unrelated sectors to prove context-sensitive planning without parallel execution.
- Bounded fixture data: 12 evidence records per completed run (2 search calls + 12 fetch tool invocations), at most 4 synthesis calls in AT-09 across two runs, and bounded loops with no unbounded retry/backoff sleeps in tests.

## Scaling Assumptions and Non-Goals

- No throughput/latency scaling target or production availability SLO is asserted by U7; CI runs one `python-runtime` job on a single `ubuntu-latest` runner with one ephemeral PostgreSQL service container.
- No new queue, cache, Redis/S3, read replica, container orchestration, or multi-tenant sharding is introduced; U1/U2 single-host/free-tier deployment baseline remains unchanged.
- Long-term growth beyond single active run/history until deletion remains future work outside MVP scope.

## Traceability

- Supports NFR4.30 bounded qualification workload and existing U1-U6 single-active-run contract; U7 introduces no new detailed NFR ID beyond those in `nfr-requirements/`.
