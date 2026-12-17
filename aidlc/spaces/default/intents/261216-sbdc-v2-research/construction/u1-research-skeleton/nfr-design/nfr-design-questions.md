# NFR Design Questions — u1-research-skeleton

## Context and Scope

- **Unit:** `u1-research-skeleton` (U1, walking-skeleton runtime service).
- **Inputs:** U1 `nfr-requirements/` (`performance`, `security`, `scalability`, `reliability`, `observability`, `tech-stack-decisions`), U1 `functional-design/` (`functional-spec.md`, `rules.md`, `entities.md`), and `contract-summary.md`.
- **Purpose:** choose concrete design patterns for resilience, scalability/concurrency, performance/caching, security, durability/recovery, observability, and logical component boundaries. Already settled and not re-asked: Python 3.12+/FastAPI/Uvicorn/LangGraph/Pydantic v2/psycopg 3/PostgreSQL; direct repository adapters; no Redis/S3/Celery/OpenTelemetry/LangSmith/AWS for U1; one active run globally; NFR4 demo targets; strict mypy; pytest/Vitest and 80% per-package coverage; existing Next.js/Vercel frontend and React PDF renderer preserved; NFR6 handed to U6.

## Q1. [architect] Which resilience patterns should govern external calls, failures, and recovery?

Context: NFR3 fixes LLM 30s/3 attempts/500ms then 1s+jitter and web 15s/3 attempts/250ms then 500ms+jitter, no nested retries or silent fallback. NFR2 requires durable restart resume with no repeated committed work, and NFR3.4 requires permanent provider outage to stop honestly with limitations while technical failure fails.

A. No cross-run circuit breaker, bulkhead fleet, or fallback provider in U1; bounded retry and timeout ownership only in ProviderGateway and ResearchTooling with the fixed NFR3 values and transient-only classification; callers never retry; single-flight per run; permanent provider outage that leaves a mandatory capability without usable evidence ends stopped_with_limitations, unrecoverable technical/Auditor failure ends failed, partial evidence stays read-only; no cross-run failure state; restart resumes the active run from its latest checkpoint and deletion resumes via RunDeletionRecord. (Recommended)
B. Add a persistent cross-run circuit breaker that blocks provider calls for 60 seconds after three failures.
C. Add retries in every component layer with an in-memory task queue and automatic fallback to a second provider.
D. Keep external calls unbounded and rely on the user to reconnect or retry manually.
X. Other (please specify)

[Answer]: A. No cross-run circuit breaker, bulkhead fleet, or fallback provider in U1; bounded retry/timeout ownership only in ProviderGateway and ResearchTooling with fixed NFR3 values and transient-only classification; callers never retry; single-flight per run; permanent outage with missing mandatory evidence → stopped_with_limitations, unrecoverable technical/Auditor failure → failed, partial evidence read-only; no cross-run failure state; restart resumes latest checkpoint; deletion resumes via RunDeletionRecord. [2026-12-17T16:41:48Z, **Mode:** chat]

## Q2. [architect] How should global one-active-run concurrency and run isolation be enforced?

Context: NFR4.6 requires at most one active run globally including submitted and deletion-pending runs, and NFR1.3 requires every read/write to be scoped by run capability and run ID with repository-port isolation. No Redis/queue is in U1.

A. Enforce the one-active-run guard transactionally in PostgreSQL with a partial unique index covering active lifecycle states and deletion_state in_progress/incomplete, plus row locks (SELECT ... FOR UPDATE on the run row) for lifecycle transitions, sequence assignment, and deletion state changes; no in-process-only guard, Redis, queue, or distributed lock; conflicting create returns 409 conflict and creates no run; all run-scoped queries filter by run_id with keyset pagination and separate repository-port isolation tests; sequential terminal-run history remains until owner deletion. (Recommended)
B. Enforce one active run only in process memory with no database constraint or lock.
C. Allow multiple parallel active runs now using a Redis lock and background worker queue.
D. Enforce fixed application caps for history, events, and evidence instead of a database concurrency guard.
X. Other (please specify)

[Answer]: A. Transactional PostgreSQL partial unique index over active lifecycle states and deletion_state in_progress/incomplete, plus SELECT ... FOR UPDATE row locks for lifecycle transitions, event sequence assignment, and deletion state changes; no in-process-only guard, Redis, queue, or distributed lock; conflicting create returns 409 conflict and creates no run; all run-scoped queries filter by run_id with keyset pagination and separate repository-port isolation tests; sequential terminal-run history retained until owner deletion. [2026-12-17T16:41:48Z, **Mode:** chat]

## Q3. [architect] Which performance, caching, pooling, and streaming patterns should U1 use?

Context: NFR4 targets create/validation p95 <=1s, state/report/evidence reads p95 <=500ms, durable RunEvent append p95 <=100ms, SSE delivery <=2s locally, and replay start <=1s. NFR4.6/NFR4.7 require bounded memory with incremental replay and no hard event/evidence caps beyond bounded response sizes.

A. No external cache, CDN, or query cache for API data; one Uvicorn process with a small bounded psycopg 3 connection pool; indexes for run_id, RunEvent(run_id, sequence), WorkflowCheckpoint(run_id, checkpoint_sequence), and idempotency scope; durable RunEvent append under a run row lock then in-process asyncio wakeup plus bounded database poll fallback (<=500ms) for live/reconnect delivery; keyset-paged SSE replay (bounded page size, no cap on total history) and no whole-history/evidence materialization in memory; reads assembled from direct indexed queries. (Recommended)
B. Keep current run state and all events in process memory as the source of truth for speed.
C. Add Redis caching and a background task queue now.
D. Load the full run history and evidence into memory for every request and stream from memory.
X. Other (please specify)

[Answer]: A. No external cache, CDN, or query cache for API data; one Uvicorn process with a small bounded psycopg 3 connection pool; indexes for run_id, RunEvent(run_id, sequence), WorkflowCheckpoint(run_id, checkpoint_sequence), and idempotency scope; durable RunEvent append under a run row lock then in-process asyncio wakeup plus bounded database poll fallback (<=500ms) for live/reconnect delivery; keyset-paged SSE replay with bounded page size and no cap on total history; no whole-history/evidence materialization in memory; direct indexed reads. [2026-12-17T16:41:48Z, **Mode:** chat]

## Q4. [security] Which security architecture patterns should U1 implement?

Context: NFR1 and BR4.4 require server-side credentials only, 256-bit base64url bearer run capability, strict authorization on every run-scoped endpoint with uniform 401s, safe validation, read-only public-web tooling with private/local/redirect blocking, log/error secret scrubbing, and required SBDC_CURSOR_SECRET with no default. Contract cursor format is v1.sequence.hmac over run_id + ":" + sequence; RunDeletionRecord uses a keyed capability digest; deployed traffic uses HTTPS.

A. FastAPI dependency validates Authorization: Bearer 43-char base64url run capability on every run-scoped route with uniform 401 unauthorized_run for missing/malformed/unknown/foreign/deleted capability; raw capability is returned only once on create/retry and never logged, URL-placed, or browser-stored by U1; RunDeletionRecord capability digest uses keyed HMAC with a domain-separated subkey derived from required SBDC_CURSOR_SECRET (ResearchRun keeps the raw opaque run_id as its repository key in PostgreSQL); cursor is v1.sequence.base64url-HMAC-SHA256 over exact run_id + ":" + sequence verified constant-time before opening SSE (malformed/foreign/invalid 400, ahead 409); strict Pydantic v2 extra-forbid request validation and boundary trimming; JSON-only safe errors, Cache-Control: no-store on run-scoped responses, no cookies or wildcard CORS; ResearchTooling allows only http/https public targets, blocks unsafe schemes/private-local/metadata targets after DNS resolution, revalidates every redirect (max 5), treats fetched/model content as untrusted data, and has no write actions; allowlisted JSON log filter/redactor excludes full run IDs, cursors, secrets, raw input, prompts, evidence, and stack traces; provider credentials from env/secret store at startup only, fail closed on missing required secrets; TLS terminated at deployment proxy (loopback local demo only); no field-level encryption in U1, rely on host/volume disk encryption when available; no multi-user auth beyond the bearer capability. (Recommended)
B. Accept run capability from query, cookie, or body and log raw run IDs/cursors for troubleshooting.
C. Commit provider credential defaults and skip cursor signature validation for local tests.
D. Add multi-user OAuth/RBAC, vault integration, and security certification in U1.
X. Other (please specify)

[Answer]: A. FastAPI dependency validates `Authorization: Bearer` 43-char base64url 256-bit run capability on every run-scoped route with uniform 401 unauthorized_run for missing/malformed/unknown/foreign/deleted capability; raw capability returned once on create/retry and never logged, URL-placed, or browser-stored by U1; RunDeletionRecord capability_digest uses keyed HMAC with a domain-separated subkey derived from required SBDC_CURSOR_SECRET (ResearchRun keeps opaque run_id as its repository key in PostgreSQL); cursor `v1.sequence.base64url-HMAC-SHA256` over `run_id + ":" + sequence` verified constant-time before opening SSE (malformed/foreign/invalid 400, ahead 409); strict Pydantic v2 extra-forbid validation and boundary trimming; JSON-only safe errors, Cache-Control: no-store on run-scoped responses, no cookies/wildcard CORS; ResearchTooling allows only http/https public targets, blocks unsafe schemes and private-local-metadata targets after DNS resolution, revalidates redirects (max 5), treats fetched/model content as untrusted data, no write actions; allowlisted JSON log filter/redactor excludes full run IDs, cursors, secrets, raw input, prompts, evidence, stack traces; provider credentials from env/secret store at startup only, fail closed on missing required secrets; TLS terminated at deployment proxy (loopback local demo only); no field-level encryption in U1, rely on host/volume disk encryption when available; no multi-user auth beyond bearer capability. [2026-12-17T16:41:48Z, **Mode:** chat]

## Q5. [architect] How should durability, checkpoints, idempotency, deletion recovery, and backup work?

Context: NFR2 requires RPO 0 for acknowledged writes, one unique workflow thread and monotonic checkpoints per run, restart resume without repeating committed work, crash consistency, durable deletion revocation/cleanup from RunDeletionRecord, and best-effort local RTO <=30s. NFR3.1/3.2 bounded retry and BR5.1 idempotency rules also apply.

A. One PostgreSQL schema and transaction boundary per durable step: a command service locks the run row, validates the legal transition, writes domain/skeleton records, appends ordered RunEvent(s) with sequence starting at 1, increments checkpoint_sequence, records the IdempotencyRecord outcome, commits, then wakes SSE/returns; unique constraints enforce one ApprovalDecision per run, unique (run_id, sequence), unique (run_id, checkpoint_sequence), and unique idempotency scope; crash before commit leaves no acknowledged state; external work uses stable step/task/tool invocation IDs plus committed completion markers so restart reuses completed work and reconciles/retries an uncommitted step without duplicate card/side effect; LangGraph checkpoints at major boundaries via the PostgreSQL checkpoint adapter; startup recovery scans non-terminal runs and resumes from the latest checkpoint, and scans in-progress/incomplete RunDeletionRecords and resumes cleanup; deletion revocation is committed before cleanup and partial cleanup (503) is not cached; idempotent in-progress duplicate requests serialize on a transaction-scoped advisory lock or return 409 conflict retryable true; no separate backup/PITR/multi-AZ service in U1 (local/free-tier PostgreSQL persistence only, documented as a demo limitation). (Recommended)
B. Keep checkpoints in process memory and restart the whole run from scratch after a restart.
C. Persist only terminal state and re-execute all external steps after every crash.
D. Add Kafka/outbox cluster and multi-region replication now.
X. Other (please specify)

[Answer]: A. One PostgreSQL schema and transaction boundary per durable step: lock run row, validate legal transition, write domain/skeleton records, append ordered RunEvent(s) with sequence starting at 1, increment checkpoint_sequence, record IdempotencyRecord outcome, commit, then wake SSE/return; unique constraints enforce one ApprovalDecision per run, unique (run_id, sequence), unique (run_id, checkpoint_sequence), and unique idempotency scope; crash before commit leaves no acknowledged state; external work uses stable step/task/tool invocation IDs plus committed completion markers so restart reuses completed work and reconciles/retries uncommitted steps without duplicate card/side effect; LangGraph checkpoints at major boundaries via PostgreSQL adapter; startup recovery scans non-terminal runs and resumes from latest checkpoint, and scans in-progress/incomplete RunDeletionRecords and resumes cleanup; deletion revocation committed before cleanup and partial cleanup 503 not cached; duplicate in-progress requests serialize on a transaction-scoped advisory lock or return 409 conflict retryable true; no separate backup/PITR/multi-AZ service in U1 (local/free-tier PostgreSQL persistence only, documented demo limitation). [2026-12-17T16:41:48Z, **Mode:** chat]

## Q6. [operations] What observability implementation approach should U1 use?

Context: NFR7 requires allowlisted structured JSON logs, safe plain-language errors with recovery actions, in-process counters/durations, and startup diagnostics without secrets. No paid telemetry vendor is available, and NFR4 targets are local verification gates, not production SLOs.

A. Standard-library logging with a JSON formatter and allowlist-only event schema/filter that drops or redacts unknown fields; log only timestamp, level, event, keyed/hashed run_ref (HMAC with a domain-separated subkey derived from SBDC_CURSOR_SECRET, never raw run_id), stage/step, from/to state transition, error_code, duration_ms, event_count, non-secret tool_invocation_id, method, route template, and status; never log bodies, idea/objectives/constraints/place text, prompts/completions, evidence excerpts/raw content, Authorization values, cursors, credentials, or stack traces; central safe error handler returns allowlisted code/message/retryable/recovery_action; in-process thread/async-safe counters and duration histograms for transitions, event counts, tool statuses, and errors, with no new public metrics endpoint; no external telemetry, OpenTelemetry, LangSmith, dashboards, or pager integration in U1 (deterministic tests and optional local log review are the verification surface); correlation only through hashed run_ref plus stage/step. (Recommended)
B. Log full request/response bodies, prompts, and completions to stdout with only API keys masked; include raw run IDs/cursors.
C. Send traces/logs to a paid third-party vendor and add production PagerDuty alerting.
D. No logs or metrics; rely only on the durable RunEvent log.
X. Other (please specify)

[Answer]: A. Standard-library logging with a JSON formatter and allowlist-only event schema/filter that drops or redacts unknown fields; log only timestamp, level, event, keyed/hashed run_ref (HMAC with domain-separated subkey derived from SBDC_CURSOR_SECRET, never raw run_id), stage/step, from/to state transition, error_code, duration_ms, event_count, non-secret tool_invocation_id, method, route template, status; never log bodies, idea/objectives/constraints/place text, prompts/completions, evidence excerpts/raw content, Authorization values, cursors, credentials, or stack traces; central safe error handler returns allowlisted code/message/retryable/recovery_action; in-process thread/async-safe counters and duration histograms for transitions, event counts, tool statuses, and errors, no new public metrics endpoint; no external telemetry, OpenTelemetry, LangSmith, dashboards, or pager in U1 (deterministic tests and optional local log review are verification surface); correlation only through hashed run_ref plus stage/step. [2026-12-17T16:41:48Z, **Mode:** chat]

## Q7. [architect] How should logical components and failure domains be structured for U1?

Context: components.md defines 12 logical components including U2–U5 capabilities that U1 represents as minimal real in-process skeleton adapters/projections. Tech stack fixes one Python modular-monolith runtime with PostgreSQL, no microservices/queue/cache for U1, separate from the existing Next.js/Vercel frontend and React PDF renderer.

A. One deployable Python modular-monolith runtime (single Uvicorn process) containing internal modules for the 12 logical components plus a shared PostgreSQL repository adapter and observability module; external boundaries remain isolated in ProviderGateway, ResearchTooling, and PdfExportAdapter; logical failure domains are HTTP/SSE edge, orchestration/checkpoint, research pipeline, persistence, and external adapters; shared resources are one PostgreSQL, one process event loop, and one in-process SSE wakeup; no microservices, queue, cache, or second runtime; a process crash affects only the one active run and in-flight streams while terminal history persists and startup recovery resumes the active run; U6 UI and U5 Vercel PDF endpoint stay separate across declared contracts; no new deployment units. (Recommended)
B. Split each logical component into its own microservice with a separate database and message queue now.
C. Put the Python research runtime and PDF renderer inside the Next.js Vercel app and remove U6's separate boundary.
D. Add a separate Redis/Celery worker fleet and object store as U1 components.
X. Other (please specify)

[Answer]: A. One deployable Python modular-monolith runtime (single Uvicorn process) containing internal modules for the 12 logical components plus a shared PostgreSQL repository adapter and observability module; external boundaries isolated in ProviderGateway, ResearchTooling, and PdfExportAdapter; logical failure domains are HTTP/SSE edge, orchestration/checkpoint, research pipeline, persistence, and external adapters; shared resources are one PostgreSQL, one process event loop, and one in-process SSE wakeup; no microservices, queue, cache, or second runtime; a process crash affects only the one active run and in-flight streams while terminal history persists and startup recovery resumes the active run; U6 UI and U5 Vercel PDF endpoint stay separate via declared contracts; no new deployment units. [2026-12-17T16:41:48Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifacts?

- Looks correct
- Request changes

[Answer]: Looks correct
