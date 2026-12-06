# NFR Design Questions — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit `u2-research-api` (kind: service), Full mode. Summary confirmation is OFF for this stage — after your answers I go straight to writing the artifacts.

Inputs read for this stage: `nfr-requirements/performance-requirements.md` (NFR1.1–1.6, RES1–4), `nfr-requirements/security-requirements.md` (AUTH/AUTHZ, NFR3.1, SEC2–SEC6, NFR4.1–4.2, threats), `nfr-requirements/scalability-requirements.md` (SCALE1–8), `nfr-requirements/reliability-requirements.md` (AVAIL1–2, NFR4.1, NFR5.1, FAULT2–4, DEGR1–2, RECOV1–2), `nfr-requirements/observability-requirements.md` (OBS1–9), `nfr-requirements/tech-stack-decisions.md` (Next.js on Vercel free tier, NFR2.1 N/A, NFR5.1, MT1), `functional-design/functional-spec.md` (run state machine, W1–W6), `inception/contract-design/contract-summary.md` (SSE + REST contract, envelope, capped backoff ≤ 3, error table).

Already decided — not re-asked: transit-only TLS 1.2+ and the hardening header set (u3 NFR Design Q1/Q3 A); zod boundary validation with whole-request 400 (u3 Q2 A); 4000-char text / 32 KB section / 32 KB body caps (u3 Q4 A, RES1); per-IP caps 3 runs/min + 30 req/min in-memory per instance (SEC5/SEC6); fixed sector catalogue + server-fetched feeds + model synthesis (FD Q1/Q2 A); `partial` sections on source failure (DEGR1); client-side capped jittered backoff ≤ 3 then manual Retry (contract); zero server persistence (SEC2); server-side `@react-pdf/renderer` (tech-stack); no tracing vendor (OBS7); no automated alerting (OBS8); the OBS1/OBS2 log field lists; platform-automatic scale-out only (SCALE5).

Produced design artifacts after your answers: `performance-design.md`, `security-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md`, `logical-components.md`, `traceability.json`.

Answer all in one line (e.g. "1A 2B"), or say "your recommendation".

## Questions

### Q1: Source-stage latency budget (feed-fetch timeouts and concurrency)

The feeds stage ("checking sources for <sector>") runs before synthesis, and the first `section` event must land ≤ 10 s typical (NFR1.2) with progress narration filling the gap (NFR1.5). `tech-stack-decisions.md` says feeds get "short timeouts" but sets no number, and the pipeline's fetch concurrency is open.

- **A (Recommended): Parallel per-sector, 5 s hard timeout per feed.** All feeds of a sector fetched together (`Promise.allSettled`), 5 s connect+read ceiling each; the whole source stage budgeted ≤ ~6 s typical so NFR1.2 holds; a feed that misses the window makes that section `partial` (DEGR1). Fast and honest.
- **B: 2 s per feed, fast-skip.** Snappiest partials; public feeds are often thin because slow-but-useful sources get cut.
- **C: 10 s per feed, sequential.** Richest sources; first section typically lands well past 10 s, weakening NFR1.2.

[Answer]: A — parallel per-sector fetch (`Promise.allSettled`), 5 s hard timeout per feed, source stage budgeted ≤ ~6 s typical; a missed window makes that section `partial` (DEGR1).

### Q2: Retry posture at the two external boundaries

The contract caps the client's backoff at ≤ 3 and maps mid-run provider drops to "≤3 jittered retries then `error retryable`" (W5). Open: where those retries run, and whether feeds retry at all.

- **A (Recommended): Pipeline-owned provider retries, single-attempt feeds.** The stream pipeline itself performs the ≤ 3 jittered retries on a dropped provider stream (in-run, same SSE); feed fetches are single-attempt (failure → `partial`, DEGR1 — no retry storms against free feeds); no cross-run circuit breaker (SCALE3/SCALE4: no shared mutable state beyond per-IP counters).
- **B: Also one feed retry.** Retry each failed feed once after 1 s before declaring `partial`; slightly better source coverage, slower source stage.
- **C: Per-instance circuit breaker on feed hosts.** Skip failing hosts fast across runs on an instance; adds cross-request state that SCALE3 forbids and buys little at MVP scale.

[Answer]: A — the stream pipeline owns the ≤ 3 jittered retries on a dropped provider stream (in-run, same SSE); feed fetches are single-attempt (failure → `partial`); no cross-run circuit breaker (SCALE3/SCALE4).

### Q3: Observability field depth

OBS1–OBS4 fix the log surface (one request line + ≤ 3 lifecycle lines per run, no content ever). Open: how much diagnostic depth those lines carry.

- **A (Recommended): Exact OBS1/OBS2 fields plus per-phase durations on `run_complete`.** `run_complete` additionally carries `feeds_ms`, `model_ms`, `assembly_ms` — "which stage is slow or dying" is answerable by grep alone (OBS5/OBS6 spirit) while staying ≤ 4 lines/run (OBS4).
- **B: Strictly the OBS2 fields as written.** `duration_ms, sections, partials` and nothing else; slow-stage diagnosis needs reproduction instead.
- **C: Dev-only debug line behind an env flag.** Extra depth in dev; two log shapes to maintain and a flag to keep out of production.

[Answer]: A — exact OBS1/OBS2 fields, with `feeds_ms`, `model_ms`, `assembly_ms` additionally carried on `run_complete` (≤ 4 lines/run kept).

### Q4: Logical boundary at the untrusted-content edge

Functional design names three modules (ResearchOrchestrator, ModelGateway, ReportBuilder). The threat table names two trust boundaries: the key chokepoint (ModelGateway — already its own module) and the feed-content edge (SSRF impossible by catalogue validation; poisoned content labelled untrusted, BR6.3). Should the feed edge be a named logical boundary in the design map?

- **A (Recommended): Yes — name `FeedClient` as a logical component boundary** owning fixed-catalogue validation and the untrusted-content hand-off (it may live inside the orchestrator's code; the design map names it so the threat mitigations have a testable seam and Infrastructure Design sees where the pattern applies).
- **B: No — keep three components.** The feed edge stays a review rule inside ResearchOrchestrator; fewer names, weaker seam.
- **C: Your own cut.**

[Answer]: A — `FeedClient` named as a logical component boundary owning fixed-catalogue validation and the untrusted-content hand-off (testable seam for the threat mitigations).
