# Tech Stack Decisions — u3-contracts

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u3-contracts/nfr-requirements/`
Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), unit `u3-contracts` (spec).
Scope rule: zero-paid-budget MVP (`project.md` Mandated) — free hosting, OpenAI-compatible key supplied by the founder, free research feeds, no accounts/billing. Every choice below is justified against that constraint. Answers: Q3 A (PDF), Q4 A (performance targets), Q2 A (no server persistence).

## Inputs

Consumes for this stage: `functional-spec.md`, `rules.md`, `requirements.md`, `contract-summary.md`.

## Technology Selections

| Area | Choice | Rationale |
|------|--------|-----------|
| Language | TypeScript (strict) | One language across shell, functions, and contract types; the generated contract types are importable by every unit. |
| Web framework | Next.js on Vercel free tier | Free hosting mandate; React rendering for the ChatGPT-style sidebar + streaming chat surface (project.md Mandated); API routes double as the first-party endpoints the contract describes. |
| Streaming | SSE over HTTPS (contract: `text/event-stream` events: `start`, `section`, `error`, `done`) | Chosen at Contract Design; fits Next.js response streaming on free hosting without websockets; supports the capped auto-resume design (≤3 attempts) and section chunking. |
| PDF generation | `@react-pdf/renderer` executed inside a Vercel Function, returned as a download (Q3 A) | Consistent, testable output independent of the browser; stays within free-tier function limits for the MVP's report sizes; the contract's `generate PDF` operation maps 1:1 to this function. |
| Report history | Browser `localStorage` only (Q2 A) | No server-side persistence anywhere (SEC2); the mandated left sidebar history needs no accounts. |
| Model access | Direct `fetch` to the OpenAI-compatible endpoint (chat-completions-style streaming) | Contract-design decision: conform to the external standard, do not re-specify it; no SDK dependency needed for MVP. |
| Rate limiting | In-memory per-function-instance counters (SEC6) | Free tier has no shared store; best-effort abuse control only, honestly documented as such. |
| Research feeds | Free public feeds/endpoints, fetched server-side | Free research feeds mandate; server-side fetch keeps feed credentials (if any) off the client. |

## Resource & Latency Constraints

| ID | Constraint | Source |
|----|------------|--------|
| NFR1.1 | The research stream carries no fixed time cap while active: SSE stays open for the run's duration; the idle window (no event for the hosting function's maximum) terminates it as `code: interrupted` with manual Retry restarting the run. Section chunks are ≤ 32 KB each. | NFR1, Q4 A, contract-summary |
| PERF1 | Performance targets recorded for later benchmarking: first page interactive ≤ 3 s; research stream time-to-first-token ≤ 10 s; PDF ready ≤ 15 s after run completion; section chunks ≤ 32 KB. | Q4 A |
| NFR5.1 | Free-tier cold starts are tolerated: requests exceeding the hosting idle window surface `503 code: retryable` (retryable: true) with capped automatic backoff ≤ 3 jittered attempts, then the shell's manual Retry — never an error page. | NFR5, contract-summary error table |

## Operational Constraints

| ID | Constraint | Source |
|----|------------|--------|
| OPS1 | Function execution time must cover a full research run's streaming window; the SSE response streams from the function rather than buffering, and the idle-window termination above is the safety valve. | NFR1.1, free-tier limits |
| OPS2 | Cold starts and free-tier pauses are first-class: any timeout the user can see maps to `retryable`/`interrupted` envelope codes (security-requirements NFR4.1 governs how they render). | NFR5.1, contract-summary |
| OPS3 | Logs are ephemeral, request-metadata-only (security-requirements SEC3); no APM/vendor lock-in beyond the hosting platform's own logs. | Q2 A |
| OBS1 | Observability for MVP: per-request log line (route, status, latency, request id) + the shell's own visible state; no distributed tracing until a paid tier justifies it. | Q2 A, free-budget constraint |

## Rejected Alternatives

- **Client-side print-to-PDF** (Q3 B): rejected — inconsistent output across browsers complicates the `generate PDF` contract guarantee.
- **Hosted database for history** (e.g. Supabase free): rejected for MVP — violates the no-accounts/no-server-persistence decision (Q2 A); revisit only if the person later asks for cross-device history.
- **WebSocket transport**: rejected at Contract Design (SSE chosen); would not fit free-tier serverless constraints.
- **External rate-limit service**: rejected — paid or account-bearing; in-memory counters only (SEC6).
