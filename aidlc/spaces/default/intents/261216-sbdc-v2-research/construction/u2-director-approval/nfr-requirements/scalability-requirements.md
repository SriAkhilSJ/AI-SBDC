# Scalability Requirements — u2-director-approval

Grounded in `functional-spec.md` (WF-1–WF-6), `rules.md` (BR1.2, BR1.3, BR2.4, BR3.1), `requirements.md` (FR3, FR4, FR5, FR16, FR20, NFR4), `contract-summary.md` (one active run, bounded task lists, retention/deletion), and `codekb/AI-SBDC/technology-stack.md`.

## Requirement Summary

The MVP is a single-owner, single-conversation Research Desk with no throughput or horizontal-scaling SLO beyond the demo. U2 enforces the single global active-run admission boundary for new planning/retry attempts, keeps each plan bounded to 1–12 tasks, avoids unbounded reads/caches, and retains plan/task history until owner deletion or coordinated run deletion.

## Scalability Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.12 | Single-owner, single-active-run planning envelope | At most one active run exists globally (submitted, planning, awaiting_approval, executing, auditing, reworking, or deletion in progress/incomplete). A `POST /runs/retry` for a failed planning run succeeds only when no run is active and no deletion is pending; otherwise it returns 409 `conflict` retryable false `recovery_action: resume`. Only one plan generation runs per run; no parallel plan writes or duplicate planning for the same run. No throughput or horizontal-scaling SLO is claimed. | Concurrent retry/approve/reject/create tests assert at most one active run, one accepted retry/new run, and deterministic 409 conflict for a second attempt while an active run exists; verify retry never resets or re-plans the same run. |
| NFR4.13 | Bounded plan/task payload and memory | Every valid plan contains 1–12 tasks; task title ≤200 characters and description ≤2,000 characters after trimming; plan reads return one current plan and its ordered tasks (no whole-history or all-runs materialization); U2 keeps no unbounded in-memory plan cache and persists plans/tasks in PostgreSQL. History of terminal runs and their plan metadata is retained until owner deletion with no fixed cap on historical run count; only plan/task per-plan size is bounded by the Q1 validation limits. | Boundary tests assert 1 and 12 tasks accepted, 0 and 13 rejected, title 200/201 and description 2,000/2,001 handled correctly, and plan read returns bounded ≤12 task list; memory/load tests confirm no full-history load in U2 paths; sequential terminal runs remain queryable without cap rejection beyond validation bounds. |
| NFR4.14 | Sequential run and retry isolation | Each retry creates a new run with a new capability and clean run-scoped plan/approval state while copying only the four preserved inputs; a failed run's terminal state/failure metadata and any other run's plan/tasks remain isolated and immutable. Deleting a run's plan/tasks (via coordinated deletion) does not affect another run's plan or any U1-owned approval/checkpoint/event rows except through U1's deletion coordinator. | Sequence test creates failed run A, retries to new run B, and checks B has no plan from A and A is unchanged; concurrent/sequential run C plan is inaccessible with B's capability; delete A's plan/tasks and assert B/C remain intact. |

## Scaling Assumptions and Non-Goals

- Deployment shape is the single Python runtime process plus PostgreSQL from U1; U2 adds no Redis/S3/Celery/worker queue or horizontal auto-scaling.
- Long-term growth (multi-user, parallel runs, large plan catalogues) is out of scope for the MVP; repository/port boundaries and additive schema preserve a migration path.
- No availability or throughput SLA is claimed; demo targets live in `performance-requirements.md` and are explicitly local/demo measurements.

## Traceability

- NFR4 → NFR4.12, NFR4.13, NFR4.14 (U2 scalability rows); performance rows NFR4.8–NFR4.11 are in `performance-requirements.md`.
