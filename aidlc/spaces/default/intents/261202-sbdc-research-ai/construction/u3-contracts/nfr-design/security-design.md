# Security Design — u3-contracts

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u3-contracts/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit `u3-contracts` (spec). Design-stage artifact: patterns and decisions, not implementation code (illustrative snippets ≤15 lines).

## Inputs

Consumes for this stage: `security-requirements.md`, `tech-stack-decisions.md`, `functional-spec.md`, `contract-summary.md`.

## Authentication and Authorization Architecture

- **End users:** none. No identities, no sessions, no login flow anywhere in the design (zero-accounts mandate). "Authentication" for the product surface is simply first-party same-origin HTTPS.
- **Outbound provider access:** the OpenAI-compatible key is read from the runtime environment by `ModelGateway` only — a single chokepoint component. Every other component receives an already-authenticated request context or nothing. Design rule: no other module may import or read the key variable (compile-time boundary by module ownership, enforced in code review and by the U3 contract).
- **Authorization model:** flat. All first-party endpoints are callable by anyone who can reach the site (public MVP); the only authorization decision the contract encodes is *origin* (same-origin HTTPS) and *rate budget* (SEC5/SEC6). Breaking changes remain atomic and versioned so an old client fails loudly rather than being silently mis-authorized.

## Encryption Design (Q1 A — transit only)

- **In transit:** TLS 1.2+ terminated by the platform (Vercel HTTPS) on every hop the design controls: browser → Next.js, Next.js → research feeds, `u2` → model provider. Same-origin policy keeps the browser's trust boundary tight; no mixed content is permitted (CSP below enforces it).
- **At rest:** none, by construction. The server persists nothing (SEC2); report history is browser `localStorage` on the user's own device — plaintext there is the user's local data, not ours. Application-level encryption of the history blob (Q1 B) was rejected: it adds a key-management problem on a device we don't control and protects nothing at rest on our side.
- **Key material:** the provider key exists only in `ModelGateway` memory + platform env vars; never in bundles, logs, responses, SSE events, or the report (NFR3.1).

## Input Validation Strategy (Q2 A)

- **Boundary schemas:** every first-party endpoint validates its full request body against a schema (e.g. `zod`) that mirrors the contract's request shapes *before* any work starts. Failure = whole-request rejection with the standard envelope `400 code: validation, retryable: false` — no partial parsing, no best-effort coercion (Q2 from Functional Design: whole-request reject).
- **XSS posture:** React's default escaping for all rendered output; an explicit project rule forbids `dangerouslySetInnerHTML` for report/source content. Source material from research feeds is treated as data (threat row in `security-requirements.md`): rendered inside the run's structure only, never as markup or instructions.
- **Body size:** query text capped at 32 KB at the edge (Q4 A), mirroring the section-chunk discipline (NFR1.1) and bounding parse cost before validation runs.

Illustrative boundary flow (pseudocode, ≤15 lines):

```ts
const parsed = schema.safeParse(await req.json());      // contract-shaped schema
if (!parsed.success || textTooLong(parsed.data)) {
  return envelope(400, { code: "validation", retryable: false });
}
if (!allow(ip, isRunRoute)) return envelope(429, { code: "validation", retryable: false });
return handler(parsed.data);                            // single-flight guard inside
```

## Security Headers (Q3 A)

Applied to every HTML and SSE response via platform/framework config:

| Header | Value | Purpose |
|--------|-------|---------|
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains` | Force HTTPS (HSTS) |
| `X-Content-Type-Options` | `nosniff` | Block MIME sniffing |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Limit referrer leakage |
| `Content-Security-Policy` | default-src 'self'; connect-src 'self' (+ provider only server-side); no inline script beyond framework nonce needs; frame-ancestors 'none' | XSS/mixed-content blast radius |
| `X-Frame-Options` | `DENY` | Clickjacking |

## Secrets Management

- Runtime environment variables only; loaded fresh per cold start (aligns with NFR5.1's tolerated cold starts).
- Rotation procedure: founder updates the platform env var — no downtime path needed because the key is read per call inside `ModelGateway`; exhaustion maps to `503 unavailable` (NFR4.1) rather than a crash.
- Never logged (SEC3): log lines are built from a fixed metadata field list, so a key cannot leak into them by accident.

## Abuse Controls Design

- **Rate limiting:** in-memory per-instance counters (SEC6), two budgets — research runs ≤ 3/min, other requests ≤ 30/min per IP. Over budget → `429` with envelope `code: validation, retryable: false` (fixed enum, no breaking change); the shell shows the inline hint and allows manual Retry only after the window.
- **Single-flight:** one active run per client session slot (contract) — double submit → `400 validation`, which also kills run-amplification abuse.
- **No CAPTCHA / no accounts** (Q4 A): rejected as account-bearing or paid; the 32 KB body cap plus minute caps are the chosen depth.
- **Daily budget** (Q4 B): rejected for MVP — revisit if abuse appears in logs (metadata shows per-IP run counts).

## Fail-Safe Rendering (NFR4.1 design)

The render state machine only enters `finished` on the terminal `done` SSE event. `error(interrupted|unavailable|retryable)` routes to explicit non-finished states; partial sections remain visibly partial. This closes the "partial result presented as complete" threat at the presentation layer, independent of transport retries (capped ≤3, then manual Retry — contract).

## Audit Logging

- One structured line per request: route, status, latency, request id, per-IP counter delta — never query/place text, never the key (SEC3).
- The request id doubles as the correlation id across shell → function → provider call, so a support question ("why did my run fail?") can be answered from metadata alone without content logging.

## Compliance Controls

- Privacy notice text in the shell (SEC4) is the control for typed-input transparency; no personal data store exists, so no deletion/export machinery is designed.
- Accessibility (NFR2) remains out of scope here — owned by `u1-shell`.

## Decisions Summary

| Decision | Choice | Source |
|----------|--------|--------|
| Encryption | Transit-only TLS; no app-level encryption | Q1 A |
| Validation | zod-style schema at every boundary, whole-request reject | Q2 A |
| Headers | Full hardening set (HSTS, nosniff, Referrer-Policy, CSP, DENY) | Q3 A |
| Abuse depth | 32 KB cap + single-flight + minute caps; no CAPTCHA, no daily budget | Q4 A |
| Secrets | Env-only, `ModelGateway` chokepoint, never logged | NFR3.1, SEC3 |
