# Scalability Requirements — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-requirements/`
Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), unit `u2-research-api` (kind: service). Summary confirmation OFF; free-tier posture inherited from u3 tech-stack decisions.

## Inputs

Consumes for this stage: `functional-design/functional-spec.md`, `rules.md`, `requirements.md`, `contract-summary.md`, `construction/u3-contracts/nfr-requirements/tech-stack-decisions.md` (hosting = Next.js on Vercel free tier).

## Load projections

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| SCALE1 | MVP target load: **single-digit concurrent research runs** (organic launch, zero marketing spend) and ≤ **30 requests/minute** aggregate per IP window — the design point is correctness at low scale, not throughput. | zero-budget MVP, SEC5 caps |
| SCALE2 | Burst behaviour: a cold burst of N start requests must either stream (capacity available) or receive `429`/`retryable` envelopes — never unbounded queueing or dropped sockets. | contract error table, NFR5 |

## Concurrency targets

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| SCALE3 | ≥ **5 simultaneous SSE streams per function instance** within default memory (stateless run state, 512 KB report ceiling — RES1/RES3); runs share an instance without cross-talk (no shared mutable state beyond per-IP counters). | RES1, RES3, free-tier instance profile |
| SCALE4 | Cross-instance concurrency is the platform's job: every instance is interchangeable (no leader, no sticky sessions, no local cache required for correctness), so scale-out is configuration-free. | stateless design, SEC2 |

## Scaling triggers & strategy

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| SCALE5 | Scaling is **platform-automatic only** (serverless instances out/in on load); no custom autoscaler, no worker fleet, no queue — the free tier's own model is the strategy. | zero-budget mandate, u3 tech-stack |
| SCALE6 | Per-IP counters are per-instance (SEC6): as instances multiply the effective global cap loosens — accepted and documented; the cap's purpose is abuse dampening on the common (few-instance) case, not global quota enforcement. | SEC6, honesty-over-claiming |

## Data growth

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| SCALE7 | **Zero data growth by design**: no persistence (SEC2) means no tables to shard, no backups, no retention policy, no migration path to plan. Storage scaling concern is vacuous for this unit. | SEC2, Q2 A |

## Capacity planning

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| SCALE8 | Free-tier platform quotas (function count, duration, bandwidth) are the hard ceiling; approaching them surfaces as `retryable`/`429` envelopes per the contract — capacity pressure is a **visible, retryable condition**, never silent degradation. | NFR5, contract error table, u3 OPS2 |
