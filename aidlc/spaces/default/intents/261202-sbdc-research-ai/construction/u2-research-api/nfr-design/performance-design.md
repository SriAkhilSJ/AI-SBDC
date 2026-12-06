# Performance Design — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit `u2-research-api` (kind: service), Full mode. Summary confirmation OFF for this stage.
Answers: Q1 A (parallel per-sector feeds, 5 s timeout), Q2 A (pipeline-owned provider retries, single-attempt feeds), Q3 A (per-phase durations on `run_complete`), Q4 A (`FeedClient` boundary).

## Inputs

Consumes for this stage: `nfr-requirements/performance-requirements.md` (NFR1.1–1.6, RES1–4), `scalability-requirements.md`, `reliability-requirements.md`, `observability-requirements.md`, `security-requirements.md`, `tech-stack-decisions.md`, `functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md`.

## Performance budgets (the contract of this design)

| ID | Budget | Where it is enforced |
|----|--------|----------------------|
| NFR1.1 | First stream event ≤ **2 s** warm | W1 kick-off pipeline (below) |
| NFR1.2 | First `section` ≤ **10 s** typical | Source-stage budget (Q1 A) + synthesis pass-through |
| NFR1.3 | `section` chunk ≤ **32 KB**, flushed on assembly | ReportBuilder chunk cap + write-through SSE |
| NFR1.4 | PDF ≤ **15 s** Short (≤ 25 s Deep) | In-function render, stream bytes back |
| NFR1.5 | Model delta → SSE flush ≤ **250 ms** | Buffered-flush writer (below) |
| NFR1.6 | Validation answer ≤ **100 ms** | zod whole-request gate before any work |

## NFR1.1 — Warm-path first event (mechanism)

`POST /api/runs` answers `202 {runId}` after validation (NFR1.6), rate-bucket check, and run creation only — then the pipeline is kicked **asynchronously before the response returns** (W1.4), so `GET /stream` attaches to an already-running job. The first `progress` event ("shortlisting sectors") is emitted from the pipeline's first step, not from the stream endpoint — warm first-event cost is one queue tick, not one pipeline start. Cold starts are not optimized away; they map to `retryable` honestly (NFR5.1, reliability-design).

## NFR1.2 — Source stage budget (Q1 A)

Per sector, all catalogue feeds are fetched **in parallel** (`Promise.allSettled`) with a **5 s hard connect+read ceiling per feed**. A sector's source stage is therefore bounded by its slowest feed (≤ 5 s), not its sum; the whole source stage is budgeted ≤ **~6 s typical** across the 3–5 sector shortlist (sectors processed in shortlist order, each narrated by a `progress` event so the gap is never silent). A feed that misses the window contributes nothing and marks the section `partial: true` (DEGR1) — the synthesis pass still starts on time. No response caching exists or is needed: every run is unique (zero persistence, SEC2), and the sector catalogue is a code constant (module scope, zero lookup cost).

## NFR1.5 — Streaming writer (mechanism)

The SSE writer is write-through (NFR1.3: never accumulate-then-send): each provider delta is appended to the current section buffer and the buffer is flushed on a **~animation-frame-equivalent tick (≤ 250 ms)** — one `controller.enqueue` per tick per stream, no `await` per token. A 32 KB section chunk (contract cap) is flushed the moment it assembles; `continuation: more` chunks (FD W2.5) are the overflow valve. Backpressure is delegated to the platform's stream runtime — the design adds no queue between buffer and socket, so a slow consumer slows the pipeline instead of growing memory (RES1).

## RES1 / RES3 — Memory & concurrency envelope (mechanism)

- Per-run state = run record + current section buffer only; the assembled report is capped at **512 KB** (sections × 32 KB) — exceeding it fails the run `interrupted` with a clear message instead of OOM-ing the function (RES1).
- Target ≥ **5 simultaneous SSE streams per instance** (RES3) with no cross-request state beyond per-IP counters (SCALE3); beyond that the platform scales instances out (scalability-design). Nothing is written to disk/tmp (RES4) — PDF bytes are produced and returned in-flight.
- No connection pooling layer is designed: `fetch` uses the runtime's built-in keep-alive per instance, and the call rate (≤ 3 runs/min per IP) cannot exhaust it. A custom pool would be dead weight on the free tier.

## NFR1.6 — Validation gate (mechanism)

Every first-party route validates the **whole request** with the `@sbdc/contracts` zod schema before any work; on failure it answers `400 code: validation` (envelope) without touching the provider, feeds, or the rate bucket's run counter. Validation is synchronous schema checking — well inside the 100 ms budget at the contract's caps (4000-char text, 32 KB bodies).

## NFR1.4 — PDF path (mechanism)

`POST /api/runs/{runId}/pdf` renders Short/Deep with `@react-pdf/renderer` **inside the route handler** from the run's in-memory draft and streams raw bytes back (W4). The render never touches the research stream (it runs after `complete` or against a still-live draft without stalling it), and a renderer failure returns a `retryable` envelope (FAULT4) — the research result is unaffected and re-requesting the PDF is free (nothing was consumed).

## Tradeoffs recorded

- Q1 A trades per-feed thoroughness (5 s ceiling) for the NFR1.2 budget; slow-but-useful feeds become `partial` sections rather than delaying the run (matches DEGR1's "content blemish, not a run failure").
- No caching tier anywhere (cache placement matrix of the NFR guide is N/A): zero persistence (SEC2) and unique-per-run data make every cache a staleness risk with no hit rate. The only "cache" is the sector catalogue constant in code.
