# Performance Design — u3-research-workers-evidence

Grounded in `nfr-requirements/performance-requirements.md` (NFR4.15–NFR4.20), `nfr-requirements/security-requirements.md`, `nfr-requirements/tech-stack-decisions.md`, `functional-spec.md` (WF-1–WF-7), `rules.md` (BR1.1–BR3.3), `contract-summary.md` (C-02/C-04/C-11/C-12/C-15), and `nfr-design-questions.md` (Q1 = A).

## Design Summary

U3 is an embedded module in the U1 Python runtime with no new network service, cache tier, queue, or schema. Performance is achieved by keeping external web/LLM calls outside database transactions, parsing/validating untrusted input in memory before any write, committing every multi-write U3 operation in one short U1-managed PostgreSQL transaction, using run-scoped indexed reads, and reusing bounded response/request limits. Targets are demo-grade local acceptance targets, not production SLOs.

## Local Worker/Evidence/Tool Persistence Path (NFR4.15, NFR4.16)

- **Repository/registry path:** every U3 write/read goes through `WorkerExecutionRepository`, `ToolInvocationRepository`, or `EvidenceRepository` using U1's existing psycopg 3 pool/transaction context (`db.use_connection(conn)`), with parameterized SQL and no per-request pool creation/global cache.
- **Evidence registration/dedup:** canonical URL normalization/hash and `source_type` classification run in memory; `EvidenceRepository.register_evidence` performs one `INSERT ... ON CONFLICT (evidence_id) DO UPDATE` keyed by stable `evidence_id` on the existing `evidence_record` unique/primary keys. Duplicate URLs resolve to one row; `count_distinct_sources` uses `COUNT(DISTINCT dedup_key)` on the `run_id`-filtered table.
- **Claim/link path:** `propose_claim`/`applyReworkDecision`/`applyLinksExisting` run inside one U1-managed transaction: upsert claim, iterate filtered same-run evidence links (bounded by run evidence size) with deterministic `link_id` upserts, update contradicting evidence `conflict_status`, update claim `verification_status`. No whole-history scan; all queries filter by `run_id`/`claim_id`.
- **Worker/tool updates:** one execution row per `(run_id, plan_task_id)` via `save_execution`/`update_execution`; one invocation row per stable `invocation_id` via `record_invocation`/`update_invocation`; `list_executions_by_run`/`list_invocations_by_run` filter by `run_id`.
- **Benchmarks (pinned fixtures and p95 method):** tests instrument local U3 operations with monotonic timers over ≥20 sequential samples per path and compute p95 as the nearest-rank 95th percentile (sorted sample index ceil(0.95*N)-1). NFR4.15 fixture/workload runs ≥20 sequential requests per path mixing valid evidence registration, invalid URL 422 registration, duplicate/canonical-equivalent registration, claim propose with conflict/contradiction links, execution/tool status update, and `getEvidenceSummary`/`getClaimsWithEvidence`/`getReportEvidence`/`getEvidenceItems` reads against PostgreSQL, asserting p95 ≤ 500 ms. NFR4.16 fixture seeds 12 evidence records and proposes/link-checks 60 claims (sorted supports/contradictions, mixed independent/corroborating/conflicting) per round; ≥20 runs assert p95 ≤ 200 ms for registration/dedup + claim-link verification after extraction and consistent read-back.

## Bounded Worker Workload and External Call Bounds (NFR4.17, NFR4.18, NFR4.20)

- **Web tooling:** `ResearchTooling.search`/`fetch`/`extract` accept contract `timeout_ms`/`max_attempts` parameters (extract validates them and is a local non-transport parsing operation; search/fetch apply them to transport retries); defaults/caps are 15,000 ms timeout and 3 max attempts; transient-only retries (timeout/connection_reset/429/5xx) with 250 ms then 500 ms base + clamped (≤20%) jitter; blocked URLs/4xx except 429 never retry; invalid timeout/attempt/query fail 422 before transport; callers add no nested retries. Each task performs at most ONE search (stable search invocation identity) returning at most 8 results, and at most 8 fetch/extract calls per task.
- **LLM gateway:** `ProviderGateway.complete` enforces 30,000 ms default/cap timeout, 3 max attempts/cap, transient-only retries with 500 ms then 1,000 ms base + clamped jitter; non-transient auth/config errors fail once with `check_configuration`; `UnconfiguredProvider` transmits nothing; workers perform one bounded synthesis call per task and one bounded provider call per finding claim in `reworkFindings` with at most 40 source excerpts.
- **Payload caps:** claims per task ≤60; rework source excerpts ≤40; evidence excerpt ≤500 chars, raw excerpt ≤4,000 chars, tool summary ≤4,000 chars, execution error ≤500 chars, source title ≤300 chars. Tool fetch summaries store only `evidence_id=...;final_url=...` pointers; no evidence content copies in execution rows/summaries.
- **Lazy/bounded reads:** `getEvidenceItems`/`getReportEvidence` read only the authorized run's evidence/links and order by source-quality rank then retrieved_at/evidence_id; no unbounded caches or whole-history materialization.

## Measurement Discipline, Logging, and SLO Position (NFR4.19)

- Monotonic clock (`Clock.monotonic_ns`) for all measured U3 durations; never compute negative durations or use model-reported timing.
- Allowlisted log/metric fields only (`duration_ms`, `event`, `stage`, `status`, `error_code`, counts, hashed `run_ref`); never raw inputs/prompts/excerpts/provider output/full run IDs/credentials.
- No uptime, availability, or throughput SLO is claimed; `completion_duration_ms` remains U1-owned.

## Traceability

- NFR4.15 → local U3 persistence/read path and monotonic benchmarks.
- NFR4.16 → evidence registration/dedup + claim-link benchmark path.
- NFR4.17 → ResearchTooling 15 s/3-attempt/250+500 ms bounds.
- NFR4.18 → ProviderGateway 30 s/3-attempt/500+1000 ms bounds/no fallback.
- NFR4.19 → monotonic timing/allowlisted fields/no SLO.
- NFR4.20 → bounded workload/payload caps.
