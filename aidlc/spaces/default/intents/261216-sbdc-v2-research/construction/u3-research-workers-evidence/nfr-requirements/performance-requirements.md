# Performance Requirements — u3-research-workers-evidence

Grounded in `functional-spec.md` (WF-1–WF-7), `rules.md` (BR1.1–BR3.3), `requirements.md` (NFR3, NFR4), `contract-summary.md` (C-04/C-11/C-12/C-15 timeouts/retry/events), `codekb/AI-SBDC/technology-stack.md`, and `nfr-requirements-questions.md` (Q1–Q2 = A). Targets are demo-grade acceptance criteria for local/free-tier runs, not production SLOs.

## Requirement Summary

U3 adds worker dispatch, safe web tooling lifecycle, evidence/claim persistence, rework updates, and run-scoped deletion inside the U1 Python runtime. Measurable targets cover U3 local persistence/read handling and bounded external calls; external web/LLM latency is excluded from local targets and bounded by ResearchTooling/ProviderGateway policies. Percentile measurements use monotonic wall-clock durations and ≥20 samples per target in deterministic harness tests.

## Performance Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.15 | U3 local worker/evidence/tool persistence latency | Local U3 operations (evidence register/dedup, claim propose/link recompute, rework claim update, execution/tool status update, `getEvidenceSummary`/`getClaimsWithEvidence`/`getReportEvidence`/`getEvidenceItems` reads for demo-sized runs) server-side handling excluding external web/LLM latency has p95 ≤ 500 ms in the local/demo environment. | Instrument U3 repository/registry operations with monotonic timer; run ≥20 sequential valid/invalid/dedup/conflict requests against local PostgreSQL and assert p95 ≤ 500 ms; log allowlisted duration/status only. |
| NFR4.16 | Evidence registration/dedup and claim-link latency after extraction | After `ResearchTooling.extract` returns, evidence registration + canonical dedup + claim/link verification computation for up to 60 claims and 12 evidence records has p95 ≤ 200 ms. | Benchmark ≥20 registrations/claim-link rounds with monotonic timing; assert p95 ≤ 200 ms and durable read-back after acknowledgment. |
| NFR4.17 | External web call bound | `ResearchTooling.search`/`fetch`/`extract` has no unbounded wait: default 15,000 ms timeout (cap 15,000), max 3 total attempts (cap 3), transient-only retry with 250 ms then 500 ms base backoff plus clamped (≤20%) jitter; no retry for blocked URLs or 4xx except 429; callers (workers) add no nested retries. | Deterministic WebTransport-double tests simulate success, timeout, connection_reset, 429, 5xx, 404, blocked URL/redirect; assert attempt counts ≤3, backoff samples within bounds, non-transient never retried, invalid bounds rejected before transport. |
| NFR4.18 | External LLM call bound for workers/rework | Synthesis and rework calls use `ProviderGateway` exclusively: default 30,000 ms timeout (cap 30,000), max 3 total attempts, transient-only retry with 500 ms then 1,000 ms base backoff plus clamped jitter; non-transient auth/config errors fail once; 'UnconfiguredProvider' transmits nothing; workers add no nested retries. | Deterministic ProviderGateway-double tests simulate success, rate limit, timeout, outage, auth/config error, invalid/unconfigured provider; assert attempt counts/backoff bounds and explicit safe errors. |
| NFR4.19 | Measurement discipline, logging, and no SLO claims | U3 uses monotonic clock for measured durations, records only allowlisted observability fields (`duration_ms`, `event`, `stage`, `status`, `error_code`, tool/worker/evidence counts, hashed run_ref), never logs raw inputs/prompts/excerpts/provider output/full run IDs/credentials, and claims no uptime/availability/throughput SLOs. | Review logs/metrics payloads with sentinel leakage tests; grep/docs check contains no availability/throughput SLA/SLO promise for U3. |
| NFR4.20 | Bounded worker workload and payload caps | Each task performs at most 1 search (≤8 results), ≤8 fetch/extract calls, ≤60 synthesized claims; rework sends ≤40 source excerpts per finding call; evidence excerpt ≤500 chars, raw excerpt ≤4,000 chars, tool summary ≤4,000 chars, execution error ≤500 chars; no unbounded list/collection processing in U3 paths. | Boundary tests with >8 results, >60 claims, >40 sources, long content assert caps/clamping; read views return bounded run-scoped lists; no whole-history scan. |

## Measurement Method and Constraints

- Use monotonic clock; never compute negative durations or trust model-reported timing.
- Local U3 persistence/read targets exclude external web/LLM latency, bounded separately by NFR4.17/NFR4.18; slow external calls surface as explicit safe limitations/failures, never unbounded hangs.
- Log only allowlisted fields per `observability-requirements.md`; never log raw idea/objectives/constraints/place, excerpts, prompts/completions, provider output, full run IDs, or credentials.
- Targets are verification gates for the MVP demo, not guaranteed hosted-service SLAs.

## Traceability

- NFR4 → NFR4.15, NFR4.16, NFR4.17, NFR4.18, NFR4.19, NFR4.20 (U3 performance rows); scalability rows NFR4.21–NFR4.23 are in `scalability-requirements.md`.
