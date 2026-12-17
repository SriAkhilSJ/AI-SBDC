# Performance Requirements — u2-director-approval

Grounded in `functional-spec.md` (WF-1, WF-2, WF-3, WF-4, WF-5), `rules.md` (BR1.1–BR3.3), `requirements.md` (NFR3, NFR4), `contract-summary.md` (C-01/C-03/C-14 timeouts, retry, idempotency and error semantics), `codekb/AI-SBDC/technology-stack.md`, and `functional-design-questions.md` (Q1–Q4 = A). Targets are demo-grade acceptance criteria for local/free-tier runs, not production SLOs.

## Requirement Summary

U2 adds planning, approval, rejection, retry, plan reads, and plan persistence behaviour inside the U1 Python runtime. Measurable targets cover only U2's local handling and persistence; external LLM latency is bounded by `ProviderGateway`'s existing timeout/retry policy and is never counted toward the local endpoint targets. Percentile measurements use monotonic wall-clock durations recorded by the server and a deterministic test harness; local latency samples use ≥20 requests per target.

## Performance Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.8 | U2 local plan/approval request handling latency | For valid and invalid `POST /runs/plan/approve`, `POST /runs/plan/reject`, `POST /runs/retry`, and `GET /runs/state` plan-read paths (authorization, idempotency lookup, decision/plan status persistence through the owning ports, checkpoint/event append, response serialization), server-side handling from request receipt to durable response excludes external provider latency and has p95 ≤ 500 ms in the local/demo environment. Retry returns after persisting the new run and scheduling planning; it does not wait for plan generation. | Instrument the handlers with a monotonic timer; run ≥20 sequential valid/invalid/duplicate requests per path in the deterministic harness against local PostgreSQL and assert p95 ≤ 500 ms; log only duration/status/route template, not payloads. |
| NFR4.9 | Plan validation and atomic persistence latency | After the provider response is received, schema/shape validation of a plan with up to 12 tasks plus the single atomic `PlanRepository` write of `ResearchPlan` and `PlanTask` rows has p95 ≤ 200 ms in the local/demo environment. | Benchmark ≥20 valid and ≥20 invalid provider responses (including boundary 12-task and >12-task cases) with monotonic timing; assert p95 ≤ 200 ms for valid atomic writes and that invalid output performs no write; verify a read-back after acknowledgment. |
| NFR4.10 | Director planning provider-call bound | The planning call has no unbounded wait: `ProviderGateway` owns a 30 s per-attempt timeout and at most 3 total attempts (2 retries) with bounded exponential backoff plus jitter only for transient failures. U2 adds no nested retries and no extra provider attempts; a planning call therefore terminates within the configured bound and is recorded as a planning failure (BR2.3) when attempts/timeouts are exhausted or output is invalid. External provider latency is not part of NFR4.8/NFR4.9 and no latency SLO is claimed for provider generation. | Deterministic provider-double tests simulate success, timeout, 429, 5xx, auth/configuration error, and invalid output; assert attempt counts ≤3, elapsed time stays within configured bound plus backoff, non-transient errors are not retried, and no nested U2 retry exists in code/config checks. |
| NFR4.11 | Measurement discipline, logging, and no SLO claims | U2 uses a monotonic clock for measured durations, records only allowlisted observability fields (`duration_ms`, `plan_version`, `task_count`, route template, status, error_code), never logs raw inputs/prompts/completions/provider output/full run IDs, and does not claim uptime, availability, or throughput SLOs. U1 remains the owner of `completion_duration_ms` for run completion; U2 does not redefine it. | Review logs/metrics payloads for allowlisted-only fields with seeded sentinel leakage tests; verify test harness uses monotonic timing; grep/docs check contains no availability or throughput SLA/SLO promise for U2; confirm completion duration fields remain U1-defined. |

## Measurement Method and Constraints

- Use a monotonic clock; never compute negative durations or trust model-reported timing.
- Local endpoint and persistence targets exclude external provider/network latency, which is bounded separately by NFR4.10 / NFR3.6; a slow provider must surface as a planning failure, never an unbounded hang.
- Log only allowlisted observability fields per `observability-requirements.md`; never log idea/objectives/constraints/place text, raw provider output, prompts, completions, full run IDs, or credentials.
- Targets are verification gates for the MVP demo, not guaranteed hosted-service SLAs; deployment/hosting choices follow the U1/local/free-tier baseline.

## Traceability

- NFR4 → NFR4.8, NFR4.9, NFR4.10, NFR4.11 (U2 performance rows); scalability rows NFR4.12–NFR4.14 are in `scalability-requirements.md`.
