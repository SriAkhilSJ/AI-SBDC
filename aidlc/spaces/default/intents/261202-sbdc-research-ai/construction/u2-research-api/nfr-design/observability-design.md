# Observability Design — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit `u2-research-api` (kind: service), Full mode. Summary confirmation OFF for this stage.
Answers: Q1 A, Q2 A, Q3 A (per-phase durations on `run_complete`), Q4 A.

## Inputs

Consumes for this stage: `nfr-requirements/observability-requirements.md` (OBS1–9), `reliability-requirements.md` (AVAIL1), `performance-requirements.md`, `security-requirements.md` (SEC3), `functional-design/functional-spec.md` (run lifecycle), `tech-stack-decisions.md` (OBS1/OPS3 posture).

## Structured logging design (OBS1–OBS4)

**JSON lines on the platform's stdout**, machine-parseable, two families:

1. **Request line (OBS1)** — one per HTTP request:
   `{ route, method, status, latency_ms, request_id, outcome_code }`
   `outcome_code` is the contract error code or `ok`.
2. **Run lifecycle lines (OBS2 + Q3 A)** — ≤ 3 per run:
   - `run_start`: `{ run_id, request_id, sector_count, source_count }` (no free text)
   - `run_complete`: `{ run_id, request_id, duration_ms, sections, partials, feeds_ms, model_ms, assembly_ms }` — the three per-phase durations (Q3 A) make "which stage is slow or dying" answerable by grep alone (OBS5/OBS6), still inside the ≤ 4 lines/run volume rule (OBS4: request line + 3 lifecycle lines, and a failed run emits `run_error` *instead of* `run_complete`).
   - `run_error`: `{ run_id, request_id, code, phase }` where `phase` ∈ `gateway | feeds | assembly`.

**Scrubbed by construction (OBS3/SEC3):** the field lists above are closed — user query text, place strings, sector payloads, the key, and provider response bodies have no field to land in. A debug need is answered by request-id correlation, never by adding content to lines. No per-token logging (OBS4).

## Correlation ID propagation (OBS7)

- `request_id`: a UUID generated server-side at route entry (never client-supplied — no trust in inbound ids, no PII echo), attached to the request line and to any lifecycle lines that request spawns.
- `run_id`: the contract's identity for the run; ties lifecycle lines to each other and to the SSE events the client saw (events carry `runId` per contract).
- That is the entire propagation scheme: the system is two hops deep (shell → API → provider), so request-id + run-id correlation covers every debugging path (OBS7 — no trace vendor, no span propagation at MVP; revisit only if a paid tier justifies one).

## Metrics & SLI definitions (OBS5, OBS6, AVAIL1)

All SLIs are **derivable from logs alone** (no vendor) via fixed grep/formula recipes:

| SLI | Formula | SLO / target |
|-----|---------|--------------|
| Run success rate | runs reaching `complete` ÷ runs started (`run_complete` ÷ `run_start`) | core health; feeds the 99% availability posture (AVAIL1) |
| Time-to-first-event | `stream` request latency to first `progress` event (from request lines + client reports) | ≤ 2 s warm (NFR1.1), ≤ 10 s first section (NFR1.2) |
| PDF latency | p50/p95 of `POST …/pdf` `latency_ms` | ≤ 15 s Short / ≤ 25 s Deep (NFR1.4) |
| Error mix | counts of `outcome_code` ∈ `validation / unavailable / retryable / interrupted` + `429` rates | each code names its remediation (OBS9) |
| Phase balance | distribution of `feeds_ms / model_ms / assembly_ms` (Q3 A) | source stage ≤ ~6 s typical (Q1 A budget) |

**Dashboard specification (OBS6):** there is no admin UI by design (zero-budget, no accounts). The "dashboard" is a documented set of platform-log queries — one recipe per SLI above, kept in this file as the runbook's measurement section. The shell's visible states remain the user-facing telemetry.

## Alerting philosophy (OBS8, OBS9)

- **No automated alerting** on the free tier (no pager, no paid alert routes) — operational signal is the platform's own logs/dashboards reviewed manually; user-reported failures correlate by timestamp + request_id (OBS8).
- **The error codes are the runbook (OBS9):**
  - spike of `unavailable` → the key is missing/exhausted → check the env var;
  - spike of `retryable` → platform pressure / cold starts → check the platform status;
  - spike of `429`/`validation` → abuse patterns or client bugs → check the per-IP counters and the request lines' routes;
  - spike of `interrupted` with `phase=provider` → provider instability → check the provider status.

Each alert loop that exists is product-side copy, not infrastructure.

## Log volume & retention

Request line + ≤ 3 lifecycle lines per run (OBS4) keeps free-tier log quotas comfortable at single-digit-run scale. Retention is the platform's ephemeral default — no commitment beyond it (SEC3), which is acceptable because no SLI needs history longer than the platform keeps (AVAIL1 measurement plan).
