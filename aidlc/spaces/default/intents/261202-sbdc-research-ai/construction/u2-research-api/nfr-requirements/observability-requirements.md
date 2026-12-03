# Observability Requirements — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-requirements/`
Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), unit `u2-research-api` (kind: service). Summary confirmation OFF; posture inherited from u3 OBS1/OPS3 (free tier, no APM vendors).

## Inputs

Consumes for this stage: `functional-design/functional-spec.md` (run lifecycle events), `rules.md`, `requirements.md`, `contract-summary.md`, `construction/u3-contracts/nfr-requirements/tech-stack-decisions.md` (OBS1, OPS3).

## Logging standards

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| OBS1 | **One structured line per request**: `route, method, status, latency_ms, request_id, outcome_code` (contract error code or `ok`). Machine-parseable (JSON lines) on the hosting platform's stdout/stderr. | OBS1 (u3), SEC3 |
| OBS2 | **Run lifecycle lines**: `run_start` (sector, source count — no free text), `run_complete` (duration_ms, sections, partials count), `run_error` (code, phase: gateway/feed/assembly). These are the debugging breadcrumb for "which stage died". | FD state machine, BR7.x |
| OBS3 | **Scrubbed by construction**: no user query text, no place string, no key, no provider response bodies in any log line (SEC3). If a debug need arises, it is answered by request_id correlation, not by logging content. | SEC3, NFR3 |
| OBS4 | Log volume: request line + ≤3 lifecycle lines per run — free-tier log quotas stay comfortable at MVP scale; no per-token logging (cost + content risk). | free-tier quotas, SEC3 |

## Metrics & SLIs

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| OBS5 | SLIs derivable from logs alone (no vendor): (a) **success rate** = runs reaching `complete` ÷ runs started; (b) **time-to-first-event** distribution; (c) **PDF latency** p50/p95; (d) **error mix** by contract code (`validation/unavailable/retryable/interrupted` + 429s). | AVAIL1 measurement plan, PERF1 |
| OBS6 | The **shell's visible states are the primary user-facing telemetry**: since the product has no admin dashboard, any SLI worth watching must be computable by grepping platform logs with the formulas in OBS5 — an implicit constraint on log design. | zero-budget, no-account MVP |

## Distributed tracing

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| OBS7 | **Not for MVP**: no trace vendor, no span propagation beyond the single request id (OBS1). The system is two hops deep (shell → API → provider) — request-id correlation covers it; revisit only if a paid tier justifies a vendor. | OBS1 (u3), zero-budget |

## Alerting & dashboards

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| OBS8 | **No automated alerting** on free tier (no pager, no paid alert routes). Operational signal = platform's own dashboards/logs, reviewed manually; user-reported failures correlate by timestamp + request_id. | zero-budget mandate |
| OBS9 | The only "alert" loop that exists is product-side: a spike of `unavailable` codes means the key is missing/exhausted (check env), a spike of `retryable` means platform pressure (check status page) — each error code names its own remediation, which is the MVP runbook. | NFR4/NFR5, contract error table |
