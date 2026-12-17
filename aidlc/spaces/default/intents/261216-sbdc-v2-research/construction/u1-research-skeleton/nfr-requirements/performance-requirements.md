# Performance Requirements — u1-research-skeleton

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (NFR4 and NFR3/FR13 constraints), `contract-summary.md` (timeout/response/error semantics), and `technology-stack.md` (existing V1 stack; V2 runtime planned).

## Requirement Summary

These are demo-grade measurable targets, **not production uptime/throughput SLOs**. Measurement environment is the local/demo runtime on the project machine or chosen free-tier/local host with PostgreSQL on localhost; percentile measurements use monotonic wall-clock durations recorded by the server and a deterministic test harness; samples are ≥20 requests for request/read targets and ≥100 appends for event append latency.

## Performance Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.1 | Create/validation request handling latency | For valid and invalid `POST /runs` requests, server-side handling from request receipt to durable response (excluding asynchronous planning and external provider calls) p95 ≤ 1,000 ms in the local/demo environment. | Instrument request handler with monotonic timer; run ≥20 sequential valid/invalid requests in deterministic test harness and assert p95 ≤ 1,000 ms; log only duration/status not payload. |
| NFR4.2 | State/report/evidence read latency | `GET /runs/state`, `GET /runs/report`, and `GET /runs/evidence` responses p95 ≤ 500 ms for demo-sized runs in the local/demo environment. | Measure ≥20 authenticated reads per endpoint with monotonic timer; assert p95 ≤ 500 ms under local PostgreSQL demo data. |
| NFR4.3 | Durable RunEvent append latency | Appending a RunEvent (sequence assignment + durable persistence) p95 ≤ 100 ms per event in the local/demo environment; persistence completes before delivery/acknowledgment. | Instrument append path with monotonic timer over ≥100 events; assert p95 ≤ 100 ms and durable read-back before acknowledgment. |
| NFR4.4 | Progressive SSE delivery and replay start | A persisted RunEvent is delivered on an active SSE stream within ≤ 2 seconds in the local/demo environment; replay begins streaming first matching event within ≤ 1 second of connection/cursor validation. No artificial batching of a whole run and no fake progress. | Deterministic streaming harness timestamps append, connection, and first/target frame receipt; assert ≤2 s delivery and ≤1 s replay start; assert no completion event before terminal outcome. |
| NFR4.5 | Completion duration measurement and reporting | Every terminal run records non-negative monotonic `completion_duration_ms` from run start to terminal acknowledgment and exposes it through RunState and the terminal RunOutcomePayload; Report/ReportView does not contain this field (U5 report metadata is not changed by U1); no uptime, availability, or throughput SLO is promised or claimed. | Restart and real-run tests assert monotonic non-negative duration, persistence across restart, and presence in RunState and terminal RunOutcomePayload; contract/report copy checks contain no availability/throughput SLO claim. |

## Measurement Method and Constraints

- Use a monotonic clock for durations; never compute negative durations or use model-reported timing.
- Measure server-side handler/appends and client-observed SSE delivery separately in deterministic tests; exclude external provider/network latency from NFR4.1–NFR4.4 targets because those are bounded separately by NFR3 timeout/retry rules.
- Log only allowlisted observability fields (duration_ms, event_count, route template, status, hashed run ref) per `observability-requirements.md`; never log idea text, evidence content, or full run IDs.
- Targets are verification gates for the MVP demo, not guaranteed hosted-service SLAs; deployment/hosting selection is deferred to Infrastructure Design/Environment Provisioning with local/free-tier constraints.

## Traceability

- NFR4 → NFR4.1, NFR4.2, NFR4.3, NFR4.4, NFR4.5.
