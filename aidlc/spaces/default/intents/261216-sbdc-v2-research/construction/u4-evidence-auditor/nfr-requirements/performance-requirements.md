# Performance Requirements — u4-evidence-auditor

Grounded in `functional-spec.md`, `rules.md` (BR1.1–BR3.3), `requirements.md` (NFR3, NFR4), `contract-summary.md` (C-05, C-07, C-08, C-16, C-20), existing `app/adapters/u4_skeleton.py`, and answered `nfr-requirements-questions.md` (Q1–Q2 = A). Targets are demo-grade local acceptance criteria, not production SLOs.

## Performance Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR4.24 | Local audit evaluation latency | For a run within the MVP envelope (bounded claims/links/evidence and at most 2 cycles), U4's claim evaluation, finding/cycle persistence, classification build, and event payload construction have local server-side p95 ≤ 300 ms excluding external provider/latency owned by U3/U1. | Deterministic PostgreSQL harness with fixed clock; time repeated audit passes and assert bounded local completion with no provider/web calls in U4; report only allowlisted durations, no SLO claim. |
| NFR4.25 | Bounded audit/rework work envelope and no SLO claims | U4 performs at most 3 audit passes per run (initial cycle 0 plus after cycle 1 and cycle 2), creates at most one finding per (claim, cycle, issue type), and requests at most 2 rework cycles; there is no unbounded auditor→worker→auditor loop. U1 remains owner of `completion_duration_ms`; U4 promises no uptime, availability, or throughput SLO. | BDD/unit tests assert cycle/finding bounds and no third cycle; docs/code checks confirm no availability/throughput promise; timing uses monotonic/fake deterministic clock only for local measurements. |

## Measurement Method and Constraints

- No external network/provider calls originate in U4; provider-rework latency is bounded by U3 `ProviderGateway` policy and excluded from local U4 targets.
- Logs/events use fixed safe fields and summaries; never log claim text, evidence excerpts, prompts, completions, secrets, or full run capabilities.
- No cache/global mutable state exists in U4; reads use bounded `run_id`-scoped queries.

## Traceability

- NFR4 → NFR4.24, NFR4.25; scalability row NFR4.26 is in `scalability-requirements.md`.
