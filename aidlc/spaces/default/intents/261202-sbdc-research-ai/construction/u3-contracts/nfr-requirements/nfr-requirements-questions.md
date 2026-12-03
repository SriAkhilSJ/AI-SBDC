# NFR Requirements Questions — u3-contracts

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u3-contracts/nfr-requirements/`
Date: 2026-12-03
Stage: nfr-requirements (stage 14 of 19), unit u3-contracts (contract/spec), mode Full.
Context: 5 inception NFRs (NFR1 streaming duration, NFR2 accessibility, NFR3 key privacy, NFR4 unavailable messaging, NFR5 cold-start retry). u3 owns the contract-level obligations of NFR1/NFR3/NFR4/NFR5 (NFR2 is u1-shell). Contract summary fixes: SSE + REST/JSON, standard error envelope, capped backoff ≤3 + manual Retry, no public API of our own, atomic breaking changes.
Unit-kind produces for this unit (engine directive): `security-requirements.md`, `tech-stack-decisions.md`, `traceability.json`.

## Questions

### Q1: Per-IP rate limits for the free tier
What quantitative request/run caps should the contract specify (they become `429`/envelope behaviour and the security-requirements rows)? Propose: **A)** research runs ≤ 3/minute and all other requests ≤ 30/minute per IP, excess → `429` with `code: retryable: false`, manual Retry after the window; **B)** looser: runs ≤ 10/minute, requests ≤ 60/minute; **C)** single cap only: 20 requests/minute per IP (runs count as one request); **D)** your own numbers.

[Answer]: A — runs ≤ 3/minute, other requests ≤ 30/minute per IP; excess → 429 with `retryable: false`, manual Retry after the window.

### Q2: Server-side storage and log contents
Confirm the data footprint the security requirements must state. Propose: **A)** no server-side persistence at all (no database, no accounts); report history lives in the browser only; logs hold request metadata only — no query text, no place text, never the key — and are ephemeral (host log drain only, no retention commitment); **B)** same but allow logging the query text for debugging (short retention); **C)** your own rule.

[Answer]: A — no server-side persistence; browser-only report history; request-metadata-only logs (no query/place text, never the key); ephemeral host logs, no retention commitment.

### Q3: PDF generation approach
The contract exposes "Generate report PDF" at Short/Deep depth. Which technology decision should `tech-stack-decisions.md` record? **A)** serverless function renders the PDF (e.g. `@react-pdf/renderer` on a Vercel Function) and returns it as a download — consistent, testable, but uses function time; **B)** client-side: browser prints/renders the report to PDF (zero server cost, but layout varies by browser); **C)** your own choice.

[Answer]: A — serverless PDF (`@react-pdf/renderer` on a Vercel Function) returned as a download.

### Q4: Quantified performance targets
Which targets should the artifacts record (used later by NFR Design benchmarks)? Propose: **A)** first page interactive ≤ 3 s on free hosting; research stream time-to-first-token ≤ 10 s (model + sources); section chunks ≤ 32 KB each; PDF ready ≤ 15 s after the run finishes; **B)** looser: page ≤ 5 s, TTFT ≤ 20 s, PDF ≤ 30 s; **C)** your own numbers.

[Answer]: A — first page interactive ≤ 3 s; TTFT ≤ 10 s; section chunks ≤ 32 KB; PDF ready ≤ 15 s after the run.

## Consolidated Summary Confirmation

The artifacts listed above (security-requirements.md, tech-stack-decisions.md, traceability.json) are ready for your confirmation.

[Answer]: Looks correct
