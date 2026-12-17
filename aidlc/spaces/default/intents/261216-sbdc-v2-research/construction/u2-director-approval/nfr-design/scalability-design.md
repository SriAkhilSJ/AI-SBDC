# Scalability Design — u2-director-approval

Grounded in `nfr-requirements/scalability-requirements.md` (NFR4.12–NFR4.14), `nfr-requirements/performance-requirements.md` (NFR4.13), `nfr-requirements/security-requirements.md` (NFR1.9), `functional-spec.md` (WF-1–WF-6), `rules.md`, `contract-summary.md` (one active run, bounded tasks, retention/deletion, C-14/C-18), and `nfr-design-questions.md` (Q1 = A).

## Design Summary

U2 scales only within the single-owner, single-conversation MVP envelope: one Python runtime process plus shared PostgreSQL, no parallel plan generation, no per-user sharding, and no new queue/cache tier. It enforces the global one-active-run admission boundary on retry, keeps each plan bounded to 1–12 tasks, reads plans by run-scoped indexed lookups, and isolates every run's plan/task/approval state by run capability and `run_id`.

## Single-Owner, Single-Active-Run Planning Envelope (NFR4.12)

- **Retry admission:** `POST /runs/retry` executes under U1's existing global admission lock (same lock/key used by run creation). If the target failed run has deletion `in_progress`/`incomplete` (or its durable RunDeletionRecord is pending), return 409 `invalid_state` without creating a row. If another run is active (submitted, planning, awaiting_approval, executing, auditing, reworking, or deletion in progress/incomplete) or deletion is otherwise pending, return 409 `conflict` retryable false `recovery_action: resume` without creating a row; if the target run is not a failed planning attempt, return 409 `invalid_state`. This check is inside the same transaction that creates the new run, so two concurrent retries create at most one new active run (the second observes the active run and returns 409 conflict or duplicate replay for the same idempotency key).
- **One plan per run:** `research_plan.run_id` unique constraint plus U1's per-run serialization ensure at most one plan generation/persist attempt for a run; U2 scheduling invokes planning once per new run and does not spawn parallel planners. A crash/resume path completes the existing committed plan or re-attempts an uncommitted planning step for the same run, never a parallel second plan.
- **No parallelism controls beyond U1:** no user-configurable worker pool, no per-plan async fan-out, no throughput/horizontal-scaling SLO. Planning provider calls are one logical operation per planning step, bounded by ProviderGateway.

## Bounded Plan Memory, Task Cap, and Payload Limits (NFR4.13)

- **Hard plan/task bounds:** Q1 validation enforces 1–12 tasks; title ≤200 characters and description ≤2,000 characters after trimming; `PlanTask.sequence` 1..N. Validation rejects 0/13+ tasks and over-length fields before any write or cache.
- **Bounded reads:** `getPlanByRun(run_id)` uses the unique index on `run_id`; `listTasks(plan_id)` uses `(plan_id, sequence)` unique index and returns ≤12 rows ordered by sequence. No API path loads all runs' plans or all historical tasks; plan read returns only the authorized run's bounded plan view. No in-process plan cache or unbounded list is maintained.
- **Memory safety:** provider output is validated and not retained in memory after persistence; event payloads follow C-01/S-02 exactly: `plan_ready` emits the bounded `PlanPayload` (≤12 validated tasks with title ≤200/description ≤2,000/capability/sequence) over the authenticated stream, while `plan_approved`/`run_rejected` emit ApprovalPayload and `plan_failed` emits PlanningFailedPayload; raw provider output, prompts, and raw user inputs are never included in events. PostgreSQL holds plans/tasks durably; no whole-history materialization occurs in U2 paths.
- **Retention:** plan/task rows for terminal runs are retained until owner deletion or coordinated run deletion (U1/U2 `deleteByRun`), with no fixed cap on historical run count in U2. Deleting a run removes its plan/tasks only, leaving other runs' history intact.

## Sequential Run and Retry Isolation (NFR4.14)

- **New-run identity:** every retry creates a new `ResearchRun` with a new 256-bit capability, new workflow thread/checkpoint lineage (U1), and clean plan/approval state; only the four inputs are copied from the failed run, with `retry_of_run_id` stored server-side only. The failed run's terminal state, failure metadata, inputs, and absence of plan rows remain immutable; no plan rows are copied to the new run.
- **Per-run scoping:** every `PlanRepository` read/update/delete is keyed by `run_id` (join via `research_plan.run_id` or `plan_id` scoped to the authorized run). Two runs A and B can never read or modify each other's plans/tasks; cross-run repository/port isolation is tested with seeded runs beyond the HTTP single-active-run guard.
- **Deletion isolation:** `deleteByRun(run_id)` deletes only that run's `PlanTask` and `ResearchPlan` rows; another run's plan remains intact. Deletion does not touch U1/U3/U4/U5 tables or approval/checkpoint/event rows owned by U1.

## Scaling Assumptions and Non-Goals

- Single process + PostgreSQL (U1 deployment shape); no Redis/S3/Celery/worker queue/cluster, no horizontal auto-scaling, no multi-tenant partitioning.
- No throughput or availability SLO; concurrency is limited to the single active run plus sequential terminal history. Long-term growth paths (per-user partitioning, parallel run support) remain future work behind repository ports, not MVP scope.

## Traceability

- NFR4.12 → single-owner/single-active-run planning envelope (retry admission, one plan per run).
- NFR4.13 → bounded plan memory/task cap/payload limits and retention.
- NFR4.14 → sequential run and retry isolation.
