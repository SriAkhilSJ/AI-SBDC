# NFR Design Questions — u3-contracts

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u3-contracts/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit u3-contracts (spec), mode Full.
Context: consumes `nfr-requirements/security-requirements.md` (NFR3.1, SEC2–SEC6, NFR4.1, threats), `nfr-requirements/tech-stack-decisions.md` (Next.js/Vercel free, SSE, localStorage, serverless PDF, in-memory caps), `functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md` (envelope, capped backoff ≤3, atomic changes). This unit's produced design artifact is `security-design.md` + `traceability.json` (engine-narrowed for the spec kind).

## Questions

### Q1: Encryption scope
The MVP stores nothing server-side, so "encryption at rest" is nearly moot. Propose: **A)** transit-only encryption — TLS 1.2+ enforced by the platform (Vercel HTTPS, same-origin), no application-level encryption because there is no server-held data at rest (browser history is the user's own device); **B)** additionally encrypt the browser history blob with a device key before storing; **C)** your own rule.

[Answer]: A — transit-only: TLS 1.2+ platform-enforced (Vercel HTTPS, same-origin); no app-level encryption, no server-held data at rest; browser history stays on the user's device.

### Q2: Input validation strategy
Where and how should requests be validated before they reach the contract's rules? Propose: **A)** schema validation at every first-party endpoint boundary (e.g. `zod` schemas generated from/checked against the contract shapes) — reject whole request with `400 validation` before any work starts, plus React's default escaping and an explicit no-`dangerouslySetInnerHTML` rule for rendered report content; **B)** lighter: manual checks per endpoint without a schema library; **C)** your own choice.

[Answer]: A — zod schema validation at every first-party endpoint boundary, whole-request 400 validation before work; React default escaping; explicit no dangerouslySetInnerHTML for report content.

### Q3: Security headers
Which header set should the design mandate? Propose: **A)** standard hardening set — HSTS, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, a restrictive Content-Security-Policy allowing only first-party origins + the model API from the server side, and `X-Frame-Options: DENY`; **B)** minimal: HSTS + nosniff only; **C)** your own list.

[Answer]: A — HSTS, nosniff, Referrer-Policy strict-origin-when-cross-origin, restrictive CSP (first-party origins; model API server-side only), X-Frame-Options DENY.

### Q4: Abuse and failure depth beyond rate limits
Anything more the threat model should mandate? Propose: **A)** request body size cap (e.g. 32 KB query text — matches the section cap discipline), single-flight per run (already in contract), and no CAPTCHA/accounts (free, no-accounts mandate); **B)** add a per-IP daily run budget (e.g. 50/day) on top of the minute caps; **C)** your own additions.

[Answer]: A — 32 KB query body cap (section-cap discipline), single-flight per run, no CAPTCHA/accounts.

## Consolidated Summary Confirmation

The artifacts listed above (security-design.md, traceability.json) are ready for your confirmation.

[Answer]: Looks correct
