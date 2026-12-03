# Scalability Design — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit `u2-research-api` (kind: service), Full mode. Summary confirmation OFF for this stage.
Answers: Q1 A, Q2 A, Q3 A, Q4 A.

## Inputs

Consumes for this stage: `nfr-requirements/scalability-requirements.md` (SCALE1–8), `performance-requirements.md` (RES1–4), `security-requirements.md` (SEC5–6), `tech-stack-decisions.md` (Next.js on Vercel free tier), `functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md`.

## Scaling architecture (SCALE4, SCALE5)

The unit is **one stateless serverless service** on the platform's free tier. The scaling architecture is deliberately the platform's own: every function instance is interchangeable — no leader election, no sticky sessions, no local cache any correctness path depends on. Run state lives entirely inside its own SSE response lifecycle (per-request only), so an instance can serve any request the moment it exists.

```
browser (u1) ──HTTPS──▶ platform edge ──▶ instance A ──▶ model provider
                                        instance B ──▶ feed sources
                                        instance C ──▶ (PDF render)
                scale-out/in is the platform's decision, never ours
```

## Load distribution (SCALE1, SCALE2)

- **Design point:** single-digit concurrent research runs (organic launch, zero marketing spend) and ≤ 30 req/min aggregate per IP window — correctness at low scale, not throughput (SCALE1).
- **Burst behaviour (SCALE2):** a burst of starts either streams (instance capacity available) or receives `429`/`retryable` envelopes from `RouteEdge` — never unbounded queueing, never dropped sockets. Requests do not wait in an internal queue; there is no internal queue.
- **Per-instance concurrency:** ≥ **5 simultaneous SSE streams** within default memory (SCALE3 = RES3); the per-IP counters are the only shared mutable state on an instance (SCALE3).

## Data partitioning strategy (SCALE7)

**N/A — zero data growth by design.** No persistence (SEC2) means no tables to shard, no partition keys, no retention or migration path. This section exists to record that the concern is vacuous for this unit, not overlooked. The only data-shaped artifact in flight is the ≤ 512 KB assembled report, which dies with its response.

## Capacity thresholds & auto-scaling rules (SCALE5, SCALE6, SCALE8)

| Threshold | Behaviour |
|-----------|-----------|
| Per-IP: 3 runs/min or 30 req/min | `429` envelope at `RouteEdge` (SEC5) — abuse dampening only; per-instance counters loosen as instances multiply (SCALE6, accepted and documented) |
| Per-instance: concurrent streams > soft capacity (~5 target, bounded by memory RES1/RES3) | New starts see platform behaviour: more instances appear (scale-out) or requests get `429`/`retryable` (SCALE2) — the service never silently degrades a live stream's flush budget (NFR1.5) to squeeze in one more run |
| Platform free-tier quotas (duration, bandwidth, function count) | Surface as `retryable`/`429` envelopes per the contract error table — capacity pressure is a visible, retryable condition (SCALE8), never a silent slowdown |

**Auto-scaling rules: platform-automatic only (SCALE5).** No custom autoscaler, no worker fleet, no queue service, no warm-pool budget. The free tier's own model *is* the strategy; every rule above is a mapping to the envelope contract, not infrastructure machinery.

## Failure-domain note (cross-ref)

Instance death loses only in-flight runs, surfaced as `interrupted`/`retryable` to their clients (RECOV1, reliability-design). Blast radius is one instance's in-flight runs — never another run's data (there is none) and never another instance's state (there is none to share). See `logical-components.md` for the full blast-radius map.
