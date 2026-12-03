# Performance Requirements — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-requirements/`
Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), unit `u2-research-api` (kind: service). Summary confirmation OFF for this stage; no open ambiguities — all targets inherited from inception NFRs, contract-summary SLAs, and u3's tech-stack PERF1.

## Inputs

Consumes for this stage: `construction/u2-research-api/functional-design/functional-spec.md`, `rules.md`, `inception/requirements-analysis/requirements.md`, `inception/contract-design/contract-summary.md` (error table, retry/timeout, integration boundary), `construction/u3-contracts/nfr-requirements/tech-stack-decisions.md` (PERF1, OPS1–3, hosting posture).

## NFR1 — Performance (inception requirements)

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| NFR1.1 | Time-to-first stream event after `POST start` ≤ **2 s** when warm; cold starts tolerated up to the hosting idle window and then map to `retryable` (NFR5.1) rather than a stall. The shell's first progress line is fed by this event. | NFR1; contract PERF1 (time-to-first progress ≤ 2 s) |
| NFR1.2 | First `section` event ≤ **10 s** typical on the free model endpoint (model first token + synthesis preamble); exceeding it without any event → idle-window handling, never silent buffering. | NFR1, contract PERF1 |
| NFR1.3 | Each `section` event chunk ≤ **32 KB** and is flushed as soon as assembled; the run streams for its full duration with **no fixed time cap** while events flow (NFR1 verbatim) — SSE is written through, never accumulated-then-sent. | NFR1, contract-summary chunk cap, u3 OPS1 |
| NFR1.4 | PDF ready ≤ **15 s** after `complete` for Short depth (Deep ≤ 25 s target) — `@react-pdf/renderer` renders inside the function and streams bytes back; the endpoint never blocks the already-finished research stream. | contract PERF1, FD W5, u3 Q3 A |
| NFR1.5 | Provider token forwarding: each model delta reaches the SSE writer with ≤ **250 ms** flush latency (no per-token await bottlenecks; writer uses buffered flush per animation-frame-equivalent tick). | streaming-primary experience (project.md Mandated), NFR1 |
| NFR1.6 | Validation path (empty text, missing place, bad sector, double-submit) answers ≤ **100 ms** with `400 code: validation` — no provider call is made for invalid input. | contract error table, BR2.2 |

## Resource constraints (server)

| ID | Constraint | Source |
|----|-------------|--------|
| RES1 | Per-run memory bounded: run state + current section buffer only; total assembled report capped at **512 KB** (sections × 32 KB ceiling) — beyond it the run fails `interrupted` with a clear message instead of OOM-ing the function. | free-tier function memory, FD assembly rules |
| RES2 | Function execution window covers the streaming run; the **idle window (no event for the platform maximum) is the safety valve** — it terminates the stream as `interrupted`/`retryable` per the error table, satisfying NFR1's "no fixed cap while active" honestly. | u3 OPS1/OPS2, NFR1, NFR5 |
| RES3 | Concurrency per function instance: target ≥ **5 simultaneous SSE streams** within default memory (stateless run state — no cross-request caches); beyond that the platform scales instances out (scalability-requirements). | free-tier scaling model |
| RES4 | No disk/tmp growth: nothing is written to durable storage (SEC2); PDF bytes are produced and returned in-flight. | zero-persistence decision |

## Out of scope for u2

Browser render/interaction budgets (performance-requirements of u1-shell) and envelope/schema shape guarantees (u3) are other units' rows; u2 meets the cross-unit PERF1 timings from the server side only.
