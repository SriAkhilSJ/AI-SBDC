# Scalability Requirements — u1-research-skeleton

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (FR12, FR16, FR17, FR20, FR22, NFR4), `contract-summary.md` (one active run, bounded retention/deletion, cursor replay), and `technology-stack.md`.

## Requirement Summary

The MVP is a single-owner, single-conversation Research Desk with no throughput or horizontal-scaling SLO beyond the demo. U1 enforces a single global active-run limit, keeps per-active-run memory bounded, streams durable event replay instead of loading full history into memory, and retains sequential terminal-run history until owner deletion. No fixed event/evidence count caps are invented beyond bounded external response sizes.

## Scalability Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.6 | Demo-scale concurrency and resource envelope | Enforce at most one active run globally (submitted, planning, awaiting_approval, executing, auditing, reworking, or deletion in progress/incomplete); any second create returns 409 conflict. Keep memory bounded per active run (do not load whole history/evidence into memory). SSE replay must read durable RunEvents through a paged/streaming repository access on the RunRepository port — an additive bounded access such as `listRunEventsAfter(run_id, sequence, limit)` returning a bounded page/iterator instead of materializing all remaining events — so memory is bounded by page size, not full remaining history. Retain sequential terminal-run history until owner deletion with no fixed event/evidence count caps beyond bounded external response sizes. No throughput or horizontal-scaling SLO is promised. | Concurrent/duplicate create test returns one active run and 409 for second; long-history replay test uses the paged/iterative RunRepository access and asserts memory bounded by page size rather than full run history; history remains queryable after multiple sequential terminal runs; no hard event/evidence cap rejection in normal tests. |
| NFR4.7 | Sequential run reuse without state leakage | After a run reaches a terminal state and deletion_state is none, a new run can be created and must start from clean run-scoped state; previous run's capability/events/evidence remain isolated and inaccessible to the new capability. | Sequence test creates terminal run A, then run B; assert A state/evidence/events inaccessible with B capability and B starts clean; delete A does not affect B. |

## Scaling Assumptions and Non-Goals

- Deployment shape is one Python runtime process plus PostgreSQL; no Redis/S3/Celery/multi-tenant autoscaling is added for U1 (deliberate simplification recorded in `tech-stack-decisions.md`).
- Long-term growth (multi-user, high-volume event streams, distributed workers) is out of scope for MVP; repository/port boundaries and durable events preserve a migration path.
- No availability or throughput SLA is claimed; demo targets live in `performance-requirements.md` and are explicitly local/demo measurements.

## Traceability

- NFR4 → NFR4.6, NFR4.7 (completion duration is NFR4.5 in `performance-requirements.md`; performance request/stream targets are NFR4.1–NFR4.4 there).
