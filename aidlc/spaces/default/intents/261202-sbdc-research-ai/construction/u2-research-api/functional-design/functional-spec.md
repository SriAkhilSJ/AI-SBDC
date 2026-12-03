# Functional Spec — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/functional-design/`
Date: 2026-12-03
Stage: Functional Design (unit 3 of 3), unit `u2-research-api` (kind: service), Full mode.
Answers: Q1 A (fixed catalogue, localized), Q2 A (server-fetched public feeds + model synthesis). Companion files: `entities.md`, `rules.md`.

## Inputs

Consumes for this stage: `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md`, `requirements.md`, `components.md`, `contract-summary.md`.

## Scope

The one small backend: ResearchOrchestrator, ModelGateway, ReportBuilder. Implements `@sbdc/contracts` in place — `POST /api/runs`, `GET /api/runs/{runId}/stream` (SSE), `POST /api/runs/{runId}/pdf`, Problem envelope. Owns key custody and all external calls. Persists **nothing** (client saves reports on `complete`). U2 traces 11 story rows (US2.1–2.4, US3.1–3.2, US4.1–4.2, US5.2, US6.2–6.3).

## Run state machine (ResearchRun)

```
POST /api/runs ──invalid──▶ 400 validation (no run)
        │valid
        ▼
     created ──202 {runId}──▶ streaming (SSE open; feeds + model pipeline)
                                 │
                 ┌───────────────┼──────────────────┐
                 ▼               ▼                  ▼
             complete        interrupted         failed
        (ReportPayload    (idle window /      (key missing/exhausted
         on `complete`)    client drop;         → unavailable;
                           error interrupted)    retryable exhausted)
                 │               │                  │
                 └──── terminal for this runId ─────┘
        Retry (client) ⇒ NEW run via POST — no resume, no auto re-open
```

## W1 — Start (US1.1 server side, BR1)

1. Validate whole body with `StartRunRequestSchema` → `400 validation` on any failure (no partial runs).
2. Rate bucket check (BR5.5) → over-cap `429`→`retryable` Problem.
3. Generate runId; ResearchRun `created`; respond `202 { runId }`.
4. Kick the pipeline asynchronously (feeds fetch → synthesis per sector) so the SSE endpoint attaches to an already-running job.

## W2 — Stream pipeline (US2.1–2.4, BR2–BR4)

1. Client opens `GET /api/runs/{runId}/stream`; server emits `seq`-ordered events.
2. `progress` events narrate stages: "shortlisting sectors", "checking sources for <sector>", "drafting section <title>" — safe copy only (BR4.3).
3. **Shortlist (Q1 A):** fixed 3–5 SectorSpec slice; place interpolated into queries.
4. **Sources (Q2 A):** per-sector public fetches, short timeouts; all-fail ⇒ section `partial: true` (⚠), partial content still synthesized; individual failures ⇒ progress note.
5. Synthesis via ModelGateway → `section`/`partial` events (32 KB cap enforced by schema; `continuation: more` chunks allowed).
6. Terminal: assembly validated → `complete` with ReportPayload; or idle window → `error interrupted`; or gateway fatal → `error unavailable|retryable`. Terminal event ⇒ server closes the stream (contract: no auto re-open).

## W3 — Report assembly (US3.1–3.2, US5.2, BR6)

- ReportBuilder fills recommendation {sector (catalogue name), trending, problemStatement}, contacts[] place-scoped (empty allowed — client shows explicit text), `savedAt` ISO.
- Validate against `ReportPayloadSchema` before emit — a payload that fails validation is a server bug → `error retryable`, never a malformed `complete`.
- Emission is the persistence handoff: U1 saves; U2 stores nothing (BR6.5).

## W4 — PDF (US4.1–4.2, BR7)

- `POST /api/runs/{runId}/pdf { depth }` → `@react-pdf/renderer` renders Short/Deep from the live run's draft (run still in memory) → raw `application/pdf` bytes, no share link.
- Dead runId → Problem; renderer crash → `retryable` Problem (never HTML).

## W5 — Error mapping & degradation (US6.2–6.3, BR5)

| Condition | Response |
|-----------|----------|
| Schema violation | `400 validation` (whole request) |
| Rate cap | `429` → envelope `retryable` |
| Key missing/exhausted | `503` envelope `unavailable` ("Research is temporarily unavailable" client-side) |
| Provider idle/cold-start timeout | `retryable` (client shows wake-up copy) |
| Mid-run provider drop | ≤3 jittered retries then `error retryable` event |
| Idle window / listener gone | `error interrupted` event, stream closes |
| Any failure | no `complete`, nothing persisted (BR2.3, BR6.5) |

Messages pass the envelope's forbidden-pattern schema (no key, no internals) — US6.3 server side.

## W6 — Security & limits (NFR3/4/5, BR5, BR8)

- Key: env at runtime, ModelGateway-only, never logged/returned (BR5.1–5.2).
- Same-origin HTTPS only (deployment: hybrid static+backend, free-hosting friendly).
- Caps: 4000-char text, 32 KB sections, 3–5 catalogue sectors, backoff ≤3, in-memory rate buckets.
- Statelessness: zero server storage — cold starts lose only in-flight runs (legal; client never saves failures).

## Non-goals

Accounts/billing, webhooks, resumable streams, paid sources, server-side report storage, share links, custom domains of the model API (conform to the external standard, don't re-specify).
