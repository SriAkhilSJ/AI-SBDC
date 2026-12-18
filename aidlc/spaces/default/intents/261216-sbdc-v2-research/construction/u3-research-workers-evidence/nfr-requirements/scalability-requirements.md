# Scalability Requirements — u3-research-workers-evidence

Grounded in `functional-spec.md` (WF-1–WF-7), `rules.md` (BR1.1, BR1.2, BR2.1, BR2.2, BR3.1, BR3.2), `requirements.md` (NFR4, FR6–FR8), `contract-summary.md` (C-04/C-12/C-15 bounded workloads, retention/deletion), and `codekb/AI-SBDC/technology-stack.md`.

## Requirement Summary

The MVP is a single-owner, single-process Research Desk with no throughput or horizontal-scaling SLO. U3 enforces a single-owner/single-process envelope with one durable execution per `(run_id, plan_task_id)`, bounded per-task search/fetch/synthesis/rework workloads, bounded payload sizes, run-scoped indexed PostgreSQL reads, and retention until owner deletion or coordinated run deletion.

## Scalability Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.21 | Single-process bounded worker envelope | One U1 runtime process executes approved plan tasks sequentially in ascending sequence; at most one execution row per `(run_id, plan_task_id)` per capability; no worker thread/process pool, queue, or parallel task fan-out is introduced; repeated/duplicate dispatch reuses completed executions/invocations. No throughput or horizontal-scaling SLO is claimed. | Tests with concurrent/duplicate dispatch and repeated runs assert one execution per task, reused completed work, bounded tool calls; source review asserts no new process pool/queue/external worker. |
| NFR4.22 | Bounded worker/tool/evidence/claim workload and payload limits | Search results ≤8 per task; fetch/extract ≤8 per task; claims ≤60 per task; rework excerpts ≤40 per finding call; evidence excerpt ≤500 chars, raw excerpt ≤4,000 chars, tool summary ≤4,000 chars, execution error ≤500 chars, source title ≤300 chars; reads return bounded run-scoped lists (no whole-history/all-runs materialization) and U3 keeps no unbounded in-memory cache; history retained until deletion with no fixed cap on historical run count. | Boundary tests exceed each cap and assert truncation/clamping and bounded reads; repeated terminal runs remain queryable without cap rejection beyond validation bounds; memory/load review confirms no global cache. |
| NFR4.23 | Sequential run and rework isolation | Each run's workers/tools/evidence/claims/links are isolated by `run_id`; deleting one run's U3 rows leaves another run's rows intact; bounded rework updates only same-run claims/links and ignores foreign claims/evidence; a resumed/reworked task reuses its own durable rows without affecting other runs. | Two/three seeded run sequence tests assert cross-run isolation for dispatch, evidence/claim links, rework, reads, and `deleteByRun`; delete A leaves B/C intact. |

## Scaling Assumptions and Non-Goals

- Deployment shape is the single Python runtime process plus PostgreSQL from U1; U3 adds no Redis/S3/Celery/worker queue or horizontal auto-scaling.
- Long-term growth (multi-user, parallel runs, huge source corpora) is out of scope for the MVP; repository/port boundaries and additive schema preserve a migration path.
- No availability or throughput SLA is claimed; demo targets live in `performance-requirements.md` and are explicitly local/demo measurements.

## Traceability

- NFR4 → NFR4.21, NFR4.22, NFR4.23 (U3 scalability rows); performance rows NFR4.15–NFR4.20 are in `performance-requirements.md`.
