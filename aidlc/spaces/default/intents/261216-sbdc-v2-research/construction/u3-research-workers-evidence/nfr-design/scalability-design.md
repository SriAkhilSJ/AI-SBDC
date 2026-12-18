# Scalability Design — u3-research-workers-evidence

Grounded in `nfr-requirements/scalability-requirements.md` (NFR4.21–NFR4.23), `nfr-requirements/reliability-requirements.md`, `functional-spec.md` (WF-1–WF-7), `rules.md` (BR1.1, BR1.2, BR2.1, BR2.2, BR3.1, BR3.2), `contract-summary.md` (C-04/C-12/C-15, retention/deletion), and `nfr-design-questions.md` (Q1 = A).

## Design Summary

The MVP is a single-owner, single-process Research Desk with no throughput or horizontal-scaling SLO. U3 enforces a single-process sequential worker envelope, one durable execution per `(run_id, plan_task_id)`, bounded per-task search/fetch/synthesis/rework workloads and payload/read limits, and run-scoped deletion. No Redis/S3/Celery/worker queue/cluster or autoscaling is introduced.

## Single-Process Envelope (NFR4.21)

- One U1 runtime process executes approved plan tasks sequentially in ascending `sequence` within `dispatchApprovedTasks`; there is no worker thread/process pool, queue, parallel task fan-out, or external worker service.
- Unique execution identity: one execution row per `(run_id, plan_task_id)` in each capability table (`stable_id("exec", run_id, plan_task_id)`), reused on restart/duplicate dispatch; completed executions return stored summary with no new calls/events; completed/errored tool invocations are terminal and reused by stable `invocation_id`.
- No parallelism controls beyond U1; single-owner admission/active-run guard remains U1-owned; retries bounded within ProviderGateway/ResearchTooling only, no nested worker retries.

## Bounded Worker/Tool/Evidence Workload and Payload Limits (NFR4.22)

- **Caps:** at most one search per task (stable search invocation identity) with ≤8 results; fetch/extract ≤8 per task; claims ≤60 per task; rework source excerpts ≤40 per finding call; evidence excerpt ≤500 chars; raw excerpt ≤4,000 chars; tool summary ≤4,000 chars; execution error ≤500 chars; source title ≤300 chars; extracted page text ≤20,000 chars.
- **Bounded reads:** `get_evidence_by_run`, `get_claims_by_run`, `get_links_by_run`, `list_invocations_by_run`, `list_executions_by_run` filter by indexed `run_id`; evidence reads return bounded run-scoped lists ordered by source-quality rank then retrieved_at/evidence_id; no API path loads all runs/history or materializes whole-history views; no in-process unbounded cache.
- **Retention:** U3 rows for terminal runs remain in PostgreSQL until owner deletion or coordinated `deleteByRun`, with no fixed cap on historical run count; coordinated deletion removes only the target run's U3 categories.

## Sequential Run and Rework Isolation (NFR4.23)

- Every U3 read/write/update/delete is keyed by `run_id`; evidence filtering for claim links guarantees same-run links only; claim updates for foreign/missing claims return None; worker/tool rows and evidence/claims from run A are never visible in run B.
- Bounded rework touches only same-run claims/links and recomputes links/verification idempotently; `deleteByRun(A)` deletes only A's U3 rows leaving B/C intact; repeated/duplicate dispatch for A's task reuses A's durable rows.
- Scale test seeds multiple runs and asserts isolation across dispatch, evidence/claim links, rework, reads, and deletion.

## Scaling Assumptions and Non-Goals

- Single process + PostgreSQL (U1 deployment shape); no Redis/S3/Celery/worker queue/cluster, no horizontal auto-scaling, no multi-tenant partitioning.
- No throughput or availability SLO; long-term growth (multi-user, parallel runs, huge corpora) remains future work behind repository ports.

## Traceability

- NFR4.21 → single-process sequential worker envelope/reuse.
- NFR4.22 → bounded workloads/payload caps/bounded reads/retention.
- NFR4.23 → sequential run/rework isolation and deletion isolation.
