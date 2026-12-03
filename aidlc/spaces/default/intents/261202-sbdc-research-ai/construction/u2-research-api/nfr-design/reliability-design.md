# Reliability Design — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit `u2-research-api` (kind: service), Full mode. Summary confirmation OFF for this stage.
Answers: Q1 A, Q2 A (retry posture below), Q3 A, Q4 A.

## Inputs

Consumes for this stage: `nfr-requirements/reliability-requirements.md` (AVAIL1–2, NFR4.1, NFR5.1, FAULT2–4, DEGR1–2, RECOV1–2), `performance-requirements.md` (RES2), `functional-design/functional-spec.md` (state machine, W5 error mapping), `inception/contract-design/contract-summary.md` (error/timeout/retry table), `tech-stack-decisions.md`.

## Availability posture (AVAIL1, AVAIL2)

No contractual SLA on free hosting; the aspirational SLO is **99% monthly** availability of the first-party API surface, measured from platform logs (observability-design SLIs), excluding platform-wide incidents. Degraded states are *specified product states*, not outages: `unavailable` (key), `retryable` (cold start/idle), `429` (caps) each have defined shell copy — the system is "up" while serving them (AVAIL2).

## Retry policy (Q2 A — the core resilience decision)

| Boundary | Policy | Rationale |
|----------|--------|-----------|
| Provider stream (mid-run drop) | The **stream pipeline owns ≤ 3 jittered retries** (exponential backoff + jitter) against the same run, in-run and in the same SSE; on the 4th failure → `error retryable` event, terminal (W5) | Contract's "≤3 jittered retries" lives server-side where the drop is visible; the client never sees the blips that recover (performance-design NFR1.5 path unchanged) |
| Feed fetches | **Single attempt**, 5 s hard timeout (Q1 A); failure → that section is `partial: true` and the run continues (DEGR1) | Free feeds are unreliable by nature; retry storms cost latency (NFR1.2) for marginal coverage. `partial` is the contract's honest degradation |
| Client → API (503 `retryable`) | Capped jittered backoff ≤ 3 client-side, then the shell's manual Retry (contract) | Decided at contract design; unchanged here |
| PDF endpoint | No retry server-side; failure → `retryable` envelope (FAULT4) and the user re-requests freely | Nothing is consumed by a failed render |

**Circuit breakers: deliberately not used (Q2 A/C rationale).** The NFR guide suggests breakers per external dependency, but this unit keeps no cross-request state (SCALE3/SCALE4) and a breaker is exactly that. At MVP scale the timeout→`partial`/`error` mapping already fails fast and honestly; a per-instance breaker would add shared state, a new failure mode (false opens), and buy little when run volume is single-digit. Revisit if a paid tier brings real traffic.

## Resilience patterns (NFR4.1, NFR5.1, FAULT2–4)

- **NFR4.1 failure mapping:** key missing/exhausted → `503 unavailable` (`retryable: false`) *before* any provider call; mid-run provider failure or idle-window timeout → terminal `error(interrupted)` — the partial stream stops cleanly and nothing is persisted (there is nowhere to persist it). A run is never marked complete without a valid `ReportPayload`.
- **NFR5.1 cold starts / hosting pauses:** requests exceeding the idle window surface `503 retryable` (`retryable: true`); the client's capped backoff then the manual Retry own the recovery — never an error page, never a hung socket (RES2 makes the idle window the safety valve that keeps "no fixed time cap" honest).
- **FAULT2 — malformed provider response:** schema-invalid mid-stream stops with `error(interrupted)` (fail loudly at the boundary); the shell never receives a half-valid terminal event.
- **FAULT3 — double-submit / racing stops:** `stop` on a finished or unknown run is idempotent (no crash, no 500); a duplicate `start` arriving despite client single-flight gets `400 validation`.
- **FAULT4 — PDF failure:** renderer OOM/timeout → `retryable` envelope; the completed research is unaffected and re-requesting is safe.

## Graceful degradation (DEGR1, DEGR2)

| Failure | Degrades to | Still works |
|---------|-------------|-------------|
| Some feeds dead | `partial: true` sections (⚠ labelled) | The run completes; content from live sources is synthesized |
| All feeds dead | `complete` with `partial` sections + a note | The report (model synthesis + structure) still lands |
| Provider outage mid-run | `error(interrupted)` + Retry | Terminal, unambiguous — the product never hangs in between |
| Provider outage at start | `503 unavailable`/`retryable` envelope | Shell shows defined copy; manual Retry available |

Every run reaches a terminal event or a terminal error — no ambiguous in-between states (DEGR2).

## Timeout design (Q1 A)

- Feed fetch: 5 s hard connect+read ceiling per feed (parallel per sector).
- Provider: no fixed total timeout (NFR1 forbids a cap while events flow); the platform idle window (RES2) is the bound, mapping to `interrupted`/`retryable`.
- PDF render: bounded by the platform function window; overrun → `retryable` envelope (FAULT4).

## Health check design

**No app-level health endpoint** (AUTHZ2: anything outside the contract operations 404s). Liveness is the platform's own function model; "is the service healthy" is answered from logs (observability-design SLIs) and from the error-mix dashboard, not from a route an attacker could probe.

## Failover & backup strategy (RECOV1, RECOV2)

- **Failover:** none needed — instances are interchangeable (SCALE4); the platform routes to whichever instance is warm. Instance death loses only in-flight runs (`interrupted`/`retryable` to their clients); Retry restarts the run from scratch **by design** (there is no resume, contractually).
- **Backup:** **N/A — nothing exists to back up** (SEC2). No database, no files, no snapshots; disaster recovery is vacuous. Deployments are atomic platform pushes; a deploy turns in-flight streams into `retryable` at worst (RECOV2), acceptable at MVP scale.
