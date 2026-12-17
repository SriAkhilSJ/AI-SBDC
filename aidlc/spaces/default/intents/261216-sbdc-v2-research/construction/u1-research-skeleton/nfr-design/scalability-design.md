# Scalability Design — u1-research-skeleton

Grounded in `nfr-requirements/scalability-requirements.md` (NFR4.6–NFR4.7), `nfr-requirements/performance-requirements.md` (NFR4.1–NFR4.5), `nfr-requirements/security-requirements.md`, `nfr-requirements/reliability-requirements.md`, `nfr-requirements/tech-stack-decisions.md`, `functional-design/functional-spec.md` (WF-8, WF-9), `functional-design/rules.md` (BR1.5, BR3.8, BR6.1), and `contract-summary.md` (one active run, bounded retention/deletion, cursor replay).

## Design Summary

U1 scales only to the single-owner demo envelope: one runtime process, one PostgreSQL, and at most one active run globally. It enforces the global concurrency guard transactionally in PostgreSQL, keeps memory bounded per active run and per SSE subscriber, streams durable events through keyset paging, and retains terminal-run history until owner deletion. No horizontal autoscaling, sharding, message queue, Redis cache, or fixed event/evidence cap is introduced.

## Single-Active-Run Guard and Deletion-Pending Admission

- The lifecycle guard is a PostgreSQL partial unique index over `research_run` rows whose `lifecycle_state` is in `('submitted','planning','awaiting_approval','executing','auditing','reworking')`. The indexed expression is a constant, so at most one active-lifecycle row can exist. The index does not include `deletion_state`.
- Run admission (`POST /runs` and linked retry creation) and deletion revocation share a short PostgreSQL transaction-scoped admission lock (`pg_advisory_xact_lock` on one fixed admission key). Inside that admission transaction, a create checks both (a) no active-lifecycle run exists (the partial unique index is the final race-safe authority; a unique violation maps to the same conflict) and (b) no `RunDeletionRecord` with state `in_progress` or `incomplete` exists. If either condition is true, admission returns `409 conflict` with `retryable=false` and `recovery_action=resume`, and creates no run or partial record. Deletion revocation acquires the same admission lock only for its short revocation commit, so create vs. revocation serializes deterministically.
- **Deleting a terminal run while another run is active is allowed.** Revocation sets `deletion_state=in_progress` only on the terminal target row; it does not match the active-lifecycle partial index, so no unique conflict occurs. Cleanup removes only the old run's rows and the active run continues unaffected. New run admission remains blocked while the deletion record is `in_progress`/`incomplete`; this admission check is a separate guard from the active-lifecycle index so an existing active run never prevents an older terminal run from being deleted.
- If the deleted target is itself the active run, revocation sets its `deletion_state=in_progress` and revokes its execution; once that happens, admission sees the deletion-pending record and rejects any new run with `409 conflict` until cleanup completes and the record becomes `completed`. Completed deletion tombstones do not block admission.
- Review refinement: Q2 originally described one partial unique index spanning active lifecycle states and deletion-pending states. That combined index would make deleting a terminal run while another run is active violate the index, so this design splits the active-lifecycle partial index from the deletion-pending admission check while preserving the create-time invariant that no new run is admitted while either an active lifecycle run or an in-progress/incomplete deletion exists.
- Lifecycle transitions, deletion revocation, and event sequence assignment lock the affected run row (`SELECT ... FOR UPDATE`) inside the same transaction. No in-process mutex, Redis lock, or queue is used as authority; the in-process orchestrator only avoids duplicate local work and re-reads PostgreSQL state.

## Run Isolation and Sequential Reuse

- Every repository port accepts a `run_id` and scopes every read/write by it; no query lists or mutates rows across runs for a command. Capability authorization resolves one run, and all downstream port calls use that resolved `run_id`.
- Repository-port isolation tests seed a terminal run and a second run (active or repository-level aggregate), then assert reads, writes, event appends, deletion, and evidence/report lookups under one run cannot observe or mutate the other.
- A terminal run with `deletion_state=none` does not block creation of a new run; the new run gets a new `run_id` capability, new thread/checkpoint sequence, new event sequence starting at 1, and no access to the prior run's rows. Cleaning a prior run does not touch a newer run's rows or `createRun` idempotency records.
- Deleting a terminal run while another run is active is explicitly tested: the delete succeeds and cleans only the terminal target while the active run continues; creating a new run while any deletion is `in_progress`/`incomplete` still returns `409 conflict` and creates nothing. A repository/admission test also covers concurrent create vs. revocation serialization under the short admission lock.

## Bounded Memory and Streaming Replay

- SSE subscribers are driven by a small per-subscriber cursor object; they never load all `RunEvent` rows. `RunRepository` exposes a bounded paged access: `listRunEventsAfter(run_id, sequence, limit)` ordered by `sequence`, with a design page size of 100 events and no cap on total durable history.
- The subscriber loops page by page, writing the stored SSE frame unchanged and advancing its last sequence. Memory is bounded by page size and the fixed streaming buffer; history length does not increase resident memory linearly.
- Live delivery wakes on an in-process per-run notification after commit and also polls the durable event table with a bounded <= 500 ms fallback. The wakeup is an optimization only; the durable event table is the source of truth.
- There is no external cache, CDN, or in-memory history cache. Terminal-run history is retained in PostgreSQL until owner deletion; no arbitrary count cap on events or evidence is imposed beyond the contract's bounded response shapes.

## Capacity Envelope and Resource Limits

| Resource | U1 Demo Design Envelope |
|---|---|
| Runtime processes | One Uvicorn process, one event loop, one FastAPI app; no multi-worker mode or horizontal replicas in U1 |
| Active runs | At most 1 active-lifecycle run globally (PostgreSQL partial unique index) and no new run admitted while any deletion record is `in_progress`/`incomplete` (admission check under the short admission lock); terminal-run deletion while another run is active is allowed |
| Database connections | One small bounded psycopg 3 async pool per process (design values: min 1, max 5, checkout timeout 5 s); short checkout per query/transaction |
| SSE subscribers | Each subscriber holds only a last-sequence cursor, wake handle, and bounded page buffer; connections are released between reads |
| Event history | Durable, strictly ordered per run; retained until owner deletion, read incrementally by keyset paging |
| Terminal history | Sequential terminal runs retained until owner deletion; searchable by run capability; no fixed count cap |
| Background work | One in-process orchestration task per active run; no Celery/queue/worker fleet; tasks are resumed from PostgreSQL checkpoints on restart |
| External services | PostgreSQL only; no Redis, S3, pgvector, message broker, or AWS service |

## Scaling Assumptions and Non-Goals

- No throughput, availability, or horizontal-scaling SLO is claimed. The NFR4 targets are local/demo verification budgets.
- The one-process design assumes the deployment keeps exactly one Uvicorn worker. Running multiple workers/replicas would require a shared notification mechanism or rely on the <= 500 ms DB poll fallback and is not a U1 tuning target; the durable PostgreSQL guard remains correct even if multiple processes existed, but U1 does not advertise or test horizontal scaling.
- Long-term multi-user, high-volume streaming, distributed workers, partitions, and autoscaling rules are deferred. Repository ports, durable events, and run-scoped keys preserve a migration path without changing contracts.

## Traceability

- NFR4.6 -> Single-Active-Run Guard and Deletion-Pending Admission; Bounded Memory and Streaming Replay; Capacity Envelope and Resource Limits
- NFR4.7 -> Run Isolation and Sequential Reuse
