# Reliability Requirements — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-requirements/`
Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), unit `u2-research-api` (kind: service). Summary confirmation OFF; targets inherited from inception NFR4/NFR5 and the contract error table.

## Inputs

Consumes for this stage: `functional-design/functional-spec.md` (state machine, error mapping, BR7.x/BR4.x), `rules.md`, `requirements.md`, `contract-summary.md` (error/timeout/retry behaviour).

## Availability targets

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| AVAIL1 | Honest posture: **no contractual SLA** on free hosting; aspirational SLO **99% monthly** availability of the first-party API surface, measured from platform logs (observability-requests SLIs), excluding platform-wide incidents. | zero-budget mandate, OPS3 |
| AVAIL2 | Degraded states are first-class, not outages: `unavailable` (key), `retryable` (cold start/idle), `429` (abuse caps) are **specified product states** with defined shell copy — the system is "up" while serving them. | NFR4, NFR5, contract error table |

## Fault tolerance

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| NFR4.1 | Key missing/exhausted → `503 unavailable` (retryable: false) before any provider call; mid-run provider failure or idle-window timeout → terminal `error(interrupted)` — the partial stream stops cleanly and **nothing is persisted** (there is nowhere to persist it). | NFR4, BR4.3, BR7.2 |
| NFR5.1 | Cold starts and hosting pauses: requests exceeding the idle window surface `503 retryable` (retryable: true); the client-side capped jittered backoff (≤ 3 attempts, u3 contract) then the shell's manual Retry — **never an error page, never a hung socket**. | NFR5, contract error table |
| FAULT2 | Provider response malformed / schema-invalid mid-stream → stop with `error(interrupted)` (fail loudly at the boundary); the shell never receives a half-valid terminal event. | construction Error Handling, BR2.3 |
| FAULT3 | Double-submit and racing stops: `stop` on a finished/unknown run is idempotent (no crash, no 500); a second `start` under the client's single-flight discipline that still arrives gets `400 validation`. | BR2.2, contract error table |
| FAULT4 | PDF endpoint failure (renderer OOM, timeout) → standard envelope with `retryable: true` (transient) — the already-completed research result is unaffected; re-requesting the PDF is safe because nothing was consumed. | FD W5, contract error table |

## Graceful degradation

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| DEGR1 | Section-level feed failures degrade to `partial` sections (BR5.4/BR6.2) with the run still completing — a single dead feed is a content blemish, not a run failure. | FD W1/W3 decisions, BR5.4 |
| DEGR2 | Full provider outage mid-run degrades to `interrupted` + Retry; full feed outage degrades to `complete` with `partial` sections and a note — **the product never hangs in an ambiguous state**: every run reaches a terminal event or a terminal error. | FD state machine (W1), BR6.4 |

## Recovery

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| RECOV1 | There is **no state to restore**: no backups, no disaster-recovery plan (SEC2). Instance death loses only in-flight runs, which surface as `interrupted`/`retryable` to their clients; Retry restarts the run from scratch by design. | SEC2, NFR5.1, FD W6 |
| RECOV2 | Deployments are atomic platform pushes; a deploy never corrupts in-flight responses beyond turning them into `retryable` — acceptable at MVP scale. | free-tier hosting model |
