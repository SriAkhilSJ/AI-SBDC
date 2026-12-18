# Performance Design — u4-evidence-auditor

Grounded in `functional-spec.md`, `rules.md`, `nfr-requirements/performance-requirements.md` (NFR4.24, NFR4.25), `contract-summary.md` (C-05/C-07/C-08/C-16/C-20), `nfr-design-questions.md` (Q1 = A), and existing `app/adapters/u4_skeleton.py`.

## Audit Evaluation and Persistence Path

U4 performs deterministic in-memory claim evaluation over bounded rows returned by U3 read ports, then persists only issue findings (deterministic `AuditFinding` upsert-by-reuse) and at most two `ReworkCycle` rows. Local audit target is demo-grade p95 ≤ 300 ms excluding provider latency; U4 executes no external calls, no caches, no background work, and no unbounded loops. Claim evaluation is a single O(claims × links + evidence) pass with dictionary lookup of evidence; findings/cycles are read once per pass and reused by deterministic ID.

## Bounded Work Envelope

At most three audit passes (cycles 0, 1, 2) and two rework cycles occur per run; each pass creates at most one finding per (claim, cycle, issue type). This satisfies NFR4.24/NFR4.25 and prevents an unbounded auditor→worker→auditor loop. `max_cycles=2` and current `cycle` are included in canonical auditor event payloads; U1 owns `completion_duration_ms` and timing measurements use the injected clock/monotonic harness only. No uptime, availability, or throughput SLO is claimed.

## Traceability

- Implements NFR4.24, NFR4.25; bounded storage/deletion in `scalability-design.md`; external provider timeout/retry remains U3-owned (NFR3.11 in `reliability-design.md`).
