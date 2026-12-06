# Security Design — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit `u2-research-api` (kind: service), Full mode. Summary confirmation OFF for this stage.
Answers: Q1 A, Q2 A, Q3 A, Q4 A (`FeedClient` is the named untrusted-content boundary).

## Inputs

Consumes for this stage: `nfr-requirements/security-requirements.md` (AUTH1, AUTHZ1–2, NFR3.1, SEC2–SEC6, NFR4.1–4.2, threat table), `tech-stack-decisions.md`, `functional-design/functional-spec.md` (W6), `inception/contract-design/contract-summary.md` (envelope, key safety), plus u3's NFR Design `security-design.md` decisions (TLS, headers, zod validation, abuse caps) which this unit inherits rather than re-decides.

## Authentication / Authorization architecture (AUTH1, AUTHZ1, AUTHZ2)

- **AUTH1 — no user authentication exists.** There are no accounts (project mandate); the first-party routes sit behind platform HTTPS. The only credential in the system is the provider key, used server-to-provider exclusively.
- **AUTHZ1 — key custody is one choke point.** Only `ModelGateway` reads the key environment variable. Route handlers receive gateway results, never the key; no other module, test fixture, or log path can reach it. In design terms `ModelGateway` is the sole principal holding the credential, and its interface exposes *streams and results*, not configuration.
- **AUTHZ2 — the attack surface is exactly the contract operations** (`POST /api/runs`, `GET /api/runs/{runId}/stream`, `POST /api/runs/{runId}/pdf`). Everything else 404s — no health route, no debug route, no env-dump, no admin surface (this is also why reliability-design carries no app-level health endpoint).

## Encryption design

**Transit-only (inherited from u3 NFR Design Q1 A):** TLS 1.2+ enforced by the platform (Vercel HTTPS, same-origin shell↔API). No application-level encryption exists to design: nothing is held at rest server-side (SEC2) — run state lives inside its own SSE response lifecycle, and the report is persisted only in the user's browser (u1). The key itself is never serialized, so there is no key material at rest to protect beyond the platform's environment store.

## Data protection (NFR3.1, SEC2–SEC4)

| ID | Design decision |
|----|-----------------|
| NFR3.1 | The key is read from the environment per outbound call inside `ModelGateway`, attached only to provider requests, and never logged, never returned, never placed in error objects. Error values are **constructed, not serialized**: every failure is built from the contract's fixed `{code, message, retryable}` copy table; provider error bodies and unknown exceptions never enter the message path (an unexpected exception maps to a generic `retryable` envelope). This makes "no key in `JSON.stringify`" structural rather than a scrubbing hope. |
| SEC2 | Zero persistence: no database, no cookies, no files, no analytics ids. Restart = clean state. |
| SEC3 | Log lines carry metadata only (observability-design OBS1/OBS2 field lists) — never user text, place text, sector payloads, or the key. Debugging is by request-id correlation, not content. |
| SEC4 | The privacy notice u1 shows before the first run states exactly this service's behaviour; u2's design matches the sentence literally (text is sent to generate the report and is not stored server-side). |

## Input validation strategy (inherited u3 Q2 A, operationalised here)

- zod (via `@sbdc/contracts` schemas) at **every first-party endpoint boundary**; whole-request rejection with `400 code: validation` before any work starts (NFR1.6).
- Caps enforced by schema: 4000-char text, 32 KB bodies, 32 KB section chunks (RES1), `place` never defaulted server-side (memory correction: the place comes from the user's input — no server default market).
- Structured fields only reach the prompt: `place`/sector text is ordinary prompt content — it can influence wording only. It never reaches shell/eval/exec, never selects sources, never alters the fixed sector set (BR1.1/BR3.1).

## Security headers (inherited u3 Q3 A)

The platform response layer carries the decided hardening set on every first-party response: `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, a restrictive `Content-Security-Policy` (first-party origins; the model API is reached server-side only), `X-Frame-Options: DENY`. u2 emits JSON/SSE/PDF bytes only — no markup — so the headers mainly guard the shell's same-origin surface.

## Secrets management

Env-only (`OPENAI`-compatible key via a Vercel environment variable, server-side only), read at call time inside `ModelGateway`, rotated by env update + redeploy, never in code/logs/git (construction Security rule). No other secret exists.

## Threat mitigations (from the security-requirements threat table, mapped to design seams)

| Threat | Design seam |
|--------|-------------|
| Key exfiltration | `ModelGateway` choke point (AUTHZ1) + constructed errors (NFR3.1) — the key cannot ride out on any envelope field |
| SSRF via user-supplied URLs | Structurally impossible: fetch targets come only from the fixed sector→endpoints catalogue validated in `FeedClient` (Q4 A) before any request (BR5.1) |
| Prompt injection via typed text | User text is prompt content only (BR1.1/BR3.1); it cannot select sources or change the sector set |
| Run flooding / scripted abuse | SEC5 caps (3 runs/min, 30 req/min per IP) enforced at `RouteEdge` before work; `429` envelope; single-flight is client-side, duplicates get `400 validation` |
| Poisoned feed content | `FeedClient` labels everything it returns **untrusted source material**; it flows through the same synthesis/render path as model text (BR6.3) and never executes server-side (JSON/SSE only) |
| Resource exhaustion | Schema caps before work (BR2.1) + 512 KB assembly ceiling (RES1) |
| Partial output mistaken for finished | Terminal-only completion: `complete` fires only with a valid `ReportPayload` (BR2.4/BR6.4) |

## Abuse controls (SEC5, SEC6)

Per-IP caps at `RouteEdge`: research runs ≤ 3/min, all other first-party requests ≤ 30/min; excess → `429` with the standard envelope (`code: validation`-shaped fixed enum, `retryable: false`). Counters are per-instance in memory (free tier, no shared store) — explicitly best-effort dampening, documented as not a hard security boundary (SCALE6).

## Compliance

No personal data collected or stored beyond transient request processing; no tracking cookies; plain-language privacy notice (u1 W6). GDPR-style deletion is moot for server data (there is none); browser history is under the user's own browser controls.
