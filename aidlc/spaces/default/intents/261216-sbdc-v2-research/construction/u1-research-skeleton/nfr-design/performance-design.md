# Performance Design — u1-research-skeleton

Grounded in `nfr-requirements/performance-requirements.md` (NFR4.1–NFR4.5), `nfr-requirements/scalability-requirements.md` (NFR4.6–NFR4.7), `nfr-requirements/security-requirements.md`, `nfr-requirements/observability-requirements.md`, `functional-design/functional-spec.md`, `functional-design/rules.md` (BR3.5, BR3.6, BR3.8, BR5.2, BR7.5, BR7.6), `contract-summary.md` (C-01/S-01, C-01/S-02, C-13), and `nfr-requirements/tech-stack-decisions.md`.

## Design Summary

U1 meets the NFR4 demo targets with indexed direct PostgreSQL reads, one small bounded connection pool, short transactions, durable event commits followed by an in-process wakeup, and bounded keyset-paged SSE replay. There is no API cache, CDN, Redis, message queue, or full-history materialization. All targets remain local/demo verification targets, not uptime or throughput SLOs.

## Create and Validation Path (NFR4.1)

- FastAPI route validation runs before any database write: strict Pydantic v2 models reject malformed JSON, missing required headers, unknown fields, and field limits; normalized values are trimmed once.
- Valid create work is one short transaction: acquire the create/idempotency scope and the short global admission lock, verify no active-lifecycle run and no `RunDeletionRecord` in `in_progress`/`incomplete` (the partial unique index over active lifecycle states is the final race-safe authority), generate the 43-char capability with a CSPRNG, insert `ResearchRun` as `submitted` (history `Planning`), append `run_created`, and commit. The response returns `201` with `Cache-Control: no-store` only after commit.
- Planning starts after the create response is scheduled: the orchestrator background task transitions `submitted -> planning` and emits `planning_started` in a separate transaction. External provider planning time is outside the NFR4.1 validation/create budget.
- Replay of the same create key reads the stored `IdempotencyRecord` and returns the stored response (also `Cache-Control: no-store`) without new writes; a different fingerprint returns `409 conflict` without a run.
- Budget: server-side request receipt to durable response p95 <= 1,000 ms in the local/demo environment. No request handler holds a transaction while waiting for provider, web, or SSE activity.

## Read Path (NFR4.2)

- `GET /runs/state`, `GET /runs/report`, and `GET /runs/evidence` first resolve and authorize the run capability, then issue direct indexed PostgreSQL queries scoped by `run_id`.
- `RunState` is assembled from the current `ResearchRun`, current plan/approval views, latest Auditor summary, and report/export eligibility flags; it does not load event history or evidence excerpts unless the response schema requires them.
- Report reads fetch the single `Report` and its four `ReportSection` rows by `report_id`/`run_id`; evidence reads fetch run-scoped evidence rows and unresolved gaps without reading `RunEvent` history.
- There is no read cache: every response reflects committed durable state, so a stale cache can never return a wrong lifecycle/outcome. Indexes on `run_id`, `(run_id, sequence)`, `(run_id, checkpoint_sequence)`, and the idempotency scope keep lookups bounded.
- Budget: p95 <= 500 ms for demo-sized runs in the local/demo environment.

## Durable Event Append Path (NFR4.3)

- Every event append runs inside the owning step transaction: lock the run row (`SELECT ... FOR UPDATE`), compute the next sequence with `COALESCE(MAX(sequence), 0) + 1` for that run, persist `RunEvent` with a canonical JSON `payload_summary`, enforce unique `(run_id, sequence)`, and commit.
- The append returns only after commit. No event is delivered or acknowledged before durable persistence; the SSE transport never creates or reorders events.
- After commit, the orchestrator signals an in-process per-run `asyncio` notification. If the process dies between commit and notification, the durable event remains readable and is delivered by replay or the bounded poll fallback.
- Budget: p95 <= 100 ms per append over at least 100 appended events in the local/demo environment.

## Progressive SSE Delivery and Replay Path (NFR4.4, NFR4.6)

- SSE validation happens before the response stream opens: authorize the run capability, parse/verify the run-bound cursor (`v1.<sequence>.<hmac>`) in constant time, check `Last-Event-ID` precedence, and reject malformed/foreign/invalid cursors with `400` or ahead-of-log cursors with `409`. No stream is opened on failure.
- Each subscriber tracks only its last delivered sequence and an in-process wake handle. Live delivery reads durable events after that sequence with a bounded keyset page (`WHERE run_id = ? AND sequence > ? ORDER BY sequence LIMIT page_size`; design page size 100), emits stored `payload_summary` unchanged, updates its cursor, and loops until caught up.
- The subscriber waits on the per-run in-process wakeup for newly committed events and also runs a bounded database poll fallback of <= 500 ms. The wakeup makes delivery effectively immediate after commit; the fallback guarantees recovery from missed notifications or restart without putting event truth in memory.
- Replay from an omitted cursor starts at sequence 1; replay from a cursor starts at `sequence > cursor`; reconnect to a terminal run replays remaining persisted events and then closes. Memory per subscriber is bounded by the page size plus response buffers, never by total run history.
- SSE handlers use short pooled database reads and release the connection between waits; no database connection or transaction is held open while a stream is idle.
- Budget: a persisted event reaches an active local stream within <= 2 s; the first matching replay frame starts streaming within <= 1 s after validation in the local/demo environment.

## Completion Duration Measurement (NFR4.5)

- U1 adds no new `ResearchRun` attribute: the durable run start is `ResearchRun.created_at` (server UTC timestamp persisted in the create transaction), and the terminal end is `completed_at` persisted in the terminal transaction. `completion_duration_ms` is written once with the terminal transition, exposed in `RunState` and the terminal `RunOutcomePayload`, and reused unchanged on later reads/restarts. `Report`/`ReportView` schemas are not changed by U1.
- **Same process/boot path:** the orchestrator keeps a process-local monotonic anchor `start_mono_ns = time.monotonic_ns()` captured when the run is admitted in this process (or when it first enters this process). The terminal transaction computes `max(0, (terminal_mono_ns - start_mono_ns) // 1_000_000)` using the monotonic clock only; wall-clock adjustments and model-reported timing are never used in this path.
- **Restart/reboot-recovered path:** the in-memory anchor does not survive a process restart or host reboot. When startup recovery loads a non-terminal run from PostgreSQL, it captures a fresh `recovery_mono_ns` and a server UTC timestamp `recovery_wall_utc` (monotonic anchor plus wall-clock recovery point). At terminal commit it computes `base_ms = max(0, floor((recovery_wall_utc - created_at).total_seconds() * 1000))` for the durable pre-recovery elapsed interval and `segment_ms = max(0, (terminal_mono_ns - recovery_mono_ns) // 1_000_000)` for the post-recovery segment, then stores `completion_duration_ms = base_ms + segment_ms`. Pre-restart elapsed therefore comes from durable server timestamps, and the post-recovery interval always uses the current monotonic clock, so a reboot or process clock-epoch reset cannot reset the duration to zero or compare two incomparable monotonic epochs. If server wall-clock skew makes `base_ms` negative, it clamps to 0 and increments an allowlisted `clock_skew` metric (no raw data), documented as a demo limitation; normal NTP-synchronized local runs have forward wall time.
- If a run is recovered more than once before terminal, each recovery recomputes `base_ms` from durable `created_at` to the latest recovery wall time and only measures the monotonic segment since that latest load, so segments are not double-counted.
- **Verification:** same-process terminal test asserts monotonic elapsed and persistence; restart/reboot test creates a run, discards in-process anchors, advances wall time, resets the new monotonic anchor lower than the old one, recovers and terminates the run, and asserts non-negative duration that includes pre-restart elapsed (not 0), persists across restart, and appears in `RunState` and `RunOutcomePayload`. No documentation or copy generated by U1 claims availability, uptime, or throughput SLOs.

## Pooling, Async Patterns, and Optimization

- Runtime shape: one Python 3.12+ Uvicorn process with one event loop and one FastAPI app; orchestration runs as an in-process background task because the MVP permits one active run globally.
- Pool: one small bounded psycopg 3 asynchronous connection pool per process (design values: min 1, max 5, checkout timeout 5 s). Requests check out a connection only for short transactions/queries and return it before awaiting streaming sleeps or external calls. Pool exhaustion or checkout timeout maps to the safe `500 internal_error` envelope and never exposes internals.
- Repositories use parameterized SQL through isolated adapters and targeted indexes; no ORM or query cache is added. Transaction boundaries are short; external provider/web/PDF calls occur outside persistence transactions.
- Response validation serializes contract schemas only; no whole-history `RunEvent` list or whole-run evidence materialization is used for SSE. Evidence/report reads are bounded by the contract response shapes for the single-owner demo.

## Measurement and Verification

- Environment: local/demo runtime on the project machine or chosen free-tier/local host with PostgreSQL on localhost; deterministic provider/web doubles; no external API keys or network required.
- Method: server-side monotonic timers measured by the test harness; >= 20 requests for NFR4.1/NFR4.2, >= 100 appends for NFR4.3, timestamped append/connect/first-frame checks for NFR4.4, and restart/terminal checks for NFR4.5. Failures are reported through safe test assertions; logs contain only allowlisted fields (`duration_ms`, `event_count`, `route_template`, `status`, keyed run reference) and never payloads or full run IDs.

## Traceability

- NFR4.1 -> Create and Validation Path
- NFR4.2 -> Read Path
- NFR4.3 -> Durable Event Append Path
- NFR4.4 -> Progressive SSE Delivery and Replay Path
- NFR4.5 -> Completion Duration Measurement
- NFR4.6 -> Progressive SSE Delivery and Replay Path; Pooling, Async Patterns, and Optimization
- NFR4.7 -> Read Path; Pooling, Async Patterns, and Optimization
