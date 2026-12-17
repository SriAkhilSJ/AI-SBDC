<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->
- 2026-12-17T16:59:12Z — Applied all seven A design choices confirmed via the architecture mentor: no cross-run circuit breaker or fallback, PostgreSQL partial-unique-index/row-lock one-active-run guard, no API cache with bounded pool and paged SSE, bearer capability + constant-time cursor HMAC + safe tooling, transactional durable steps with stable work identities, allowlisted JSON logs/in-process metrics, and a single modular-monolith Uvicorn process.
- 2026-12-17T17:10:30Z — Revision after adversarial review 1 (R-01 Critical, R-02/R-03 Major, R-04/R-05/R-06 Minor): split active-lifecycle partial unique index from deletion-pending admission check so terminal-run deletion while another run is active is allowed; replaced persisted monotonic start with process-local monotonic anchor + durable created_at/recovery wall-time reconciliation for restart/reboot safety without changing ResearchRun attributes; aligned timeout_ms/max_attempts port fields to validated optional values capped at pinned NFR3 limits; added Cache-Control no-store on capability-bearing create/retry responses and replays; moved deletion cleanup into one row-locked transaction with per-category savepoints and defined concurrent/different-key/lock-timeout behavior.
- 2026-12-17T17:16:22Z — Adversarial review iteration 2 returned READY with all R-01–R-06 verified fixed, no new findings, and traceability 38/38 with zero gaps/orphans; NFR Design unit completion follows.

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->
- 2026-12-17T16:59:12Z — Deliberately omitted circuit breaker/bulkhead fleet, Redis/S3/Celery/queue, external telemetry/OpenTelemetry/LangSmith, and application-level field encryption for U1; documented each as a conscious demo-scope decision with local/free-tier PostgreSQL limitations and adapter boundaries.
- 2026-12-17T16:59:12Z — Used domain-separated HMAC subkeys derived from required SBDC_CURSOR_SECRET for RunDeletionRecord capability_digest and log run_ref, keeping the exact contract cursor HMAC over run_id + ":" + sequence and keeping raw opaque run_id only as the PostgreSQL repository key.

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->
- 2026-12-17T16:59:12Z — Chose one Uvicorn process plus PostgreSQL over horizontal workers/queue now; simpler for a single-owner 12-hour demo and preserves repository/event boundaries for later scaling. The one-active-run guard is still DB-enforced, and SSE uses in-process wakeup plus <=500ms DB poll fallback.
- 2026-12-17T16:59:12Z — Chose no read cache so every response reflects committed state; demo latency targets are met with indexed direct queries and bounded pooling rather than stale caching.

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
- 2026-12-17T16:59:12Z — Hosting, TLS termination, secret storage, and PostgreSQL persistence/backup remain for Infrastructure Design and Environment Provisioning (local/free-tier only; no paid/AWS constraint).
- 2026-12-17T16:59:12Z — The real U1 end-to-end verification command remains selected/recorded at the U1 Code Generation checkpoint (walking-skeleton verification command was deferred to U1).
