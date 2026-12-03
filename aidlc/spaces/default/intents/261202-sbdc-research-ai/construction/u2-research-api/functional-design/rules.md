# Rules — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/functional-design/`
Date: 2026-12-03
Stage: Functional Design (unit 3 of 3), unit `u2-research-api` (kind: service), Full mode.
Answers: Q1 A (fixed catalogue), Q2 A (server-fetched feeds + synthesis). Rules are the behavior contract U2's code and tests implement; each traces to an AC (traceability.json) or an upstream rule.

## Inputs

Consumes for this stage: `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md`, `requirements.md`, `components.md`, `contract-summary.md`.

## BR1 — Run start & validation

- **BR1.1** `POST /api/runs` validates the body against `StartRunRequestSchema` **whole-request**: any failure → `400 validation` Problem, no run created (contract). Non-empty after trim, ≤ 4000 chars, `place` present (never defaulted server-side — US1.2), `depth ∈ {short,deep}`.
- **BR1.2** On success the server generates `runId`, creates ResearchRun in `created`, returns `202 AcceptedRun { runId }` (AC1.1.1), and begins streaming on `GET /api/runs/{runId}/stream`.
- **BR1.3** Unknown client requests during a run are irrelevant to state: the run proceeds regardless of listener presence; a run with no connected listener still runs until terminal (client can reattach only by starting a new run — no resume, contract).

## BR2 — Streaming & sequence

- **BR2.1** Events are emitted in `seq` order starting at 1; `seq` is monotonic per run (contract §stream order).
- **BR2.2** The stream carries no fixed time cap while active (u3 NFR1.1); the hosting idle window (no event for the function maximum) terminates the run as `error interrupted` with `retryable` as the envelope says — **no automatic stream re-open; manual Retry restarts a new run** (contract, US2.3).
- **BR2.3** A run reaches `complete` (with a valid `ReportPayload`) **only** after all sections and the report assembly finish; interrupted/failed runs never emit `complete` (no-complete guarantee, US2.3 / AC2.3.x).
- **BR2.4** Unknown event types are never emitted (the contract union is closed on the producer side); clients ignore unknowns anyway (atomic-change rule).

## BR3 — Shortlist (Q1 A)

- **BR3.1** Every run researches the **fixed catalogue slice of 3–5 sectors** compiled into the service; the set of sectors is identical across runs — only queries/content localize to `place` (Q1 A, US2.1).
- **BR3.2** Sector display names in events/reports come from the catalogue, never invented by the model (predictability, AC2.1.x).

## BR4 — Sources & partial labeling (Q2 A)

- **BR4.1** For each sector the orchestrator fetches a small set of public endpoints (feed seeds from `SectorSpec.sourceHints`, e.g. public RSS/listings) with **short timeouts**; all fetches are best-effort.
- **BR4.2** A section whose source fetches all failed is emitted as `partial` (`partial: true`, ⚠ downstream) with whatever content the synthesis still produced; partial sections never fail the run (US2.4, AC2.4.x).
- **BR4.3** Source failures surface as `progress` narration (e.g. "sources slow — continuing with what we have"), never as raw errors (safe copy only).
- **BR4.4** Free/public sources only — no paid feeds, no credentials (implementation note U2).

## BR5 — ModelGateway (key custody & errors)

- **BR5.1** The OpenAI-compatible key loads from environment **at runtime only**; ModelGateway is the sole component that holds it in memory (NFR3.1 / US6.3, AC6.3.x).
- **BR5.2** The key never appears in logs, events, Problem messages, or responses — enforced by the envelope's forbidden-pattern schema plus gateway review (contract §key safety).
- **BR5.3** Provider failures map to the contract envelope: missing/exhausted key → `503 unavailable`; idle-window/cold-start timeouts → `retryable`; never an error page, never a raw provider body (US6.2, AC6.2.x).
- **BR5.4** Capped backoff ≤ 3 jittered attempts for retryable provider calls within a run, then surface `retryable` — never infinite loops (contract error table).
- **BR5.5** In-memory per-instance rate buckets: over-cap → `429` mapped to `retryable` Problem; best-effort only (SEC6).

## BR6 — Report assembly (US3, US4, US5)

- **BR6.1** ReportBuilder assembles `recommendation { sector, trending, problemStatement }`, `contacts[]` (place-scoped, may be empty — the client renders the explicit no-contacts text; AC3.2.2), validated against `ReportPayloadSchema` before emit.
- **BR6.2** `savedAt` in the emitted payload is an ISO timestamp (client re-stamps on persist — contract note).
- **BR6.3** `depth` from the request is honored in generation (Short = lighter synthesis, Deep = fuller) and in the PDF (US4.1, AC4.1.x).
- **BR6.4** Report language: English (MVP mandate).
- **BR6.5** On `complete` the payload is emitted for U1 to persist; **the server persists nothing** — no-save-on-failure is trivially true because there is no save at all (US5.2).

## BR7 — PDF (US4.2)

- **BR7.1** `POST /api/runs/{runId}/pdf { depth }` renders via `@react-pdf/renderer` inside the function and returns raw bytes with `application/pdf` (PDF_CONTENT_TYPE) — **no share link is ever produced** (AC4.2.x).
- **BR7.2** Unknown/expired runId → Problem per contract; depth mismatch from the run's request is allowed (the endpoint takes its own depth).

## BR8 — Single-flight & abuse

- **BR8.1** One active run per runId (trivially true — runs are created per POST); the client's single-flight is U1's guard (BR1 accepts only whole-valid bodies, so double-submits that reach the server are identical but distinct runs — client prevents them).
- **BR8.2** Request body cap 4000 chars (schema) and 32 KB section cap (schema) bound memory per run (Q4-A discipline from u3).

## Traceability seeds

Every rule above maps to U2's 11 story rows (US2.1–2.4, US3.1–3.2, US4.1–4.2, US5.2, US6.2–6.3) plus NFR3/NFR4/NFR5 — exact rows in `traceability.json`.
