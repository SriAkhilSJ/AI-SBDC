# Monitoring Design — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/infrastructure-design/`
Date: 2026-12-03
Stage: Infrastructure Design (stage 16 of 19), unit `u2-research-api` (kind: service), Full mode. Summary confirmed before writing (auth 2a649d90).
Answers: Q1 A, Q2 A, Q3 A, Q4 A (see `infrastructure-design-questions.md`).

## Inputs

Implements the `observability-design` strategy (JSON log families, request-id/run-id correlation, grep-recipe dashboards, no alerting/tracing vendor — OBS6–OBS8) against the platform chosen in `infrastructure-specification.md` (Vercel free tier). Thresholds come from `performance-design.md` / `reliability-design.md` (NFR1.1–1.6, NFR5.1, DEGR1/2).

## Metrics & KPIs

| Metric | Source | Threshold | Why it matters |
|---|---|---|---|
| Run total duration (`run_start` → `run_complete`) | `run_complete` JSON line on platform stdout (`feeds_ms,model_ms,assembly_ms` sum + overhead, Q3 A) | Complete ≤ 90 s p95 (NFR1.1) | Headline experience budget — the number the user feels |
| Source stage duration (`feeds_ms`) | `run_complete` line | ≤ 6 s typical; 5 s hard timeout per feed (NFR1.2) | Research freshness without stalling the stream (DEGR1 partial on miss) |
| First model delta latency (`model_stream` first event) | `model_stream` log family | ≤ 2.5 s to first bytes (NFR1.3) | Perceived responsiveness of the chat-style stream |
| Report assembly (`assembly_ms`) | `run_complete` line | ≤ 1 s (NFR1.4) | Keeps the stream gap-free between sections |
| PDF build time (`pdf_build_ms`) | `POST /api/runs/{runId}/pdf` handler log line | Short ≤ 15 s (Deep ≤ 25 s target) (performance-design NFR1.4 path) | Download SLA; render must never block the research stream |
| Request validation latency | `request` log family | ≤ 100 ms → 400 `code:validation` (NFR1.6) | Cheap fast-fail before any provider/feed work |
| Partial sections (`partial_count`) | `run_complete` line | Any > 0 → inspect feed window | DEGR1 honesty marker: `partial` beats `error` |
| Provider retries (`model_retry`) / terminal failures (`model_fail`) | pipeline log family | retries ≤ 3 in-run (Q2 A); `model_fail` any > 0 → provider health check | Provider jitter visibility (SCALE3/4) |
| Feed failures (`feed_retried`, `feed_dead`) | pipeline log family | `feed_dead` any → that section goes `partial` | Public-feed flakiness is expected; the log says which one |
| Rate-limit hits (429) | `request` log family (SEC5/6 counters) | Trend watch — spike = abuse or a link gone viral | Capacity/abuse signal for the per-IP caps |
| Error envelope codes (400/422/429/503/500 counts) | `error` log family (fixed-copy envelope) | 5xx any > 0 → investigate; 4xx trend watch | The envelope code IS the signal — no stack traces exist (NFR4.2) |
| Cold vs warm starts (idle-window hits → `retryable`) | `error`/`request` log family | Repeated `retryable` within a session → RES2 client backoff path | Free-tier cold-start visibility without an APM |

## Alerts

MVP stance (OBS8, zero-budget): **no automated alerting, pager, or uptime service.** The rows below are the *manual* review protocol — grep-recipe "dashboards" checked after deploys and when something feels off:

| Alert | Condition | Severity | Routes to |
|---|---|---|---|
| Run duration regression | `run_complete` p95 > 90 s in a day's logs | manual | Operator: grep recipe `run_complete` review (OBS6) |
| 5xx spike | any `code:"unavailable"`/`"error"` > 0 clustered | manual | Operator: grep `error` family + recent deploy diff |
| Provider down | `model_fail` terminal runs clustered | manual | Operator: provider status page + key quota check |
| Feed outage | one `feed_dead` dominates `partial_count` | manual | Operator: swap/retire the feed entry in the catalogue (fixed-catalogue advantage) |
| Rate-limit storm | 429 counts dominate `request` family | manual | Operator: review SEC5/6 caps |

Named upgrade trigger (not pre-authorized): a free-tier uptime check (e.g. cron-based ping) becomes a new decision the day the app has real users.

## SLIs / SLOs

| SLI | SLO target | Measurement window |
|---|---|---|
| Research run completes within 90 s | ≥ 95% of runs | Rolling 7 days, measured from `run_complete` lines (free-tier log retention) |
| First bytes reach the client ≤ 2.5 s | ≥ 95% of runs | Rolling 7 days (`model_stream` first-event timestamps) |
| API error rate (5xx envelopes) | ≤ 1% of requests | Rolling 7 days (`error` family counts) |
| PDF Short delivered ≤ 15 s | ≥ 95% of builds | Rolling 7 days (`pdf_build_ms`) |
| Partial-section rate | ≤ 10% of runs | Rolling 7 days (`partial_count`) |

SLIs are computed by grep/jq over the platform log window at review time — no SLO product, no burn-rate tooling (OBS6).

## Logs & Tracing

| Concern | Configuration |
|---|---|
| Format & destination | One JSON line per event on the function's stdout → platform function logs (free tier). Families: `request`, `run_start`, `run_complete`, `model_stream`, `error` (observability-design) |
| Correlation | `request_id` + `run_id` on every line (NFR5.1 path); no OpenTelemetry, no trace exporter, no APM agent (OBS7) — "tracing" is the id join across lines |
| Log payload rules | Durations/counters/envelope codes only — no report content, no user place strings beyond what the request log needs, never the key (constructed errors, security-design) |
| Dashboards | Named grep recipes in `observability-design` (run health, error envelope, feed health, rate limits) — bookmarked queries over platform logs, refreshed manually |
| Retention | Platform free-tier log window only; anything worth keeping longer is copied by hand. No log shipping, no aggregation service (zero budget) |
| Deploy health | Vercel deployment status + Actions run per git SHA (`cicd-pipeline.md`) |

## What is explicitly NOT monitored in MVP

Uptime pagers, RUM/APM, distributed tracing backends, session replay, custom metrics stores, alert routing (Slack/PagerDuty), status page, cost dashboards (cost is 0 by construction).
