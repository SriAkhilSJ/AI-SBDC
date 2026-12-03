# Security Requirements — u2-research-api

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u2-research-api/nfr-requirements/`
Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), unit `u2-research-api` (kind: service). Summary confirmation OFF; targets inherited from inception NFR3/NFR4 and u3's contract security rows (SEC2–SEC6, NFR3.1, NFR4.1).

## Inputs

Consumes for this stage: `functional-design/functional-spec.md`, `rules.md` (BR4.x/BR5.x/BR7.x/BR8.x), `requirements.md`, `contract-summary.md`, `construction/u3-contracts/nfr-requirements/security-requirements.md` (contract-level SEC rows this service must honour).

## Scope

This unit is the **only** component that ever holds the provider key (story-map U3 note: "Key security (NFR3): U2 only; U1 never touches the key"). It exposes only the contract's first-party operations — no public API of our own, no admin surface.

## Authentication

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| AUTH1 | No user authentication exists (no accounts/billing — project.md Mandated). First-party routes are open to the internet behind HTTPS; the only credential in the system is the provider key, server-to-provider only. | zero-accounts scope, contract-summary |

## Authorization

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| AUTHZ1 | Only `ModelGateway` reads the key environment variable; no other module, route, or test fixture may access it (construction: key custody is a single choke point). Route handlers receive gateway results, never the key. | NFR3.1 (u3), BR4.1 |
| AUTHZ2 | The attack surface is exactly the contract operations (`start`/`stop`/`status`/`history`(none)/`generate PDF`); anything else 404s. No debug/env-dump routes ship. | contract-summary, construction Security |

## Data Protection

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| NFR3.1 | The key is loaded at runtime from the environment, attached only to outbound provider requests, and **never** logged, never returned in any response or SSE event, never written to any file, never included in error objects (`JSON.stringify` of errors is scrubbed). | NFR3, contract §key safety, BR4.2 |
| SEC2 | The server persists **nothing**: no database, no session cookies, no file storage, no analytics identifiers. Report history exists only in the browser's localStorage (u1). Restart = clean state. | FD decisions (no server persistence), zero-accounts scope |
| SEC3 | Logs contain request metadata only — route, status, latency, request id, per-IP counter deltas, outcome code — and never the user's typed text, the chosen place text, the sector payload, or the key. Ephemeral host output, no retention commitment. | NFR3, u3 SEC3, zero-budget |
| SEC4 | The privacy notice (rendered by u1 before the first run) states exactly what this service does: text is sent to generate the report and is not stored server-side. u2's behaviour matches that sentence literally. | NFR3, requirements Assumptions |

## Abuse Controls (rate limiting)

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| SEC5 | Per-IP caps at the function layer: research runs ≤ **3/minute**; all other first-party requests ≤ **30/minute** per IP. Excess → HTTP `429` with standard envelope `code: "validation"`, `retryable: false` (fixed enum — no breaking change); manual Retry allowed after the window. | u3 Q1 A (contract decision), contract error table, BR8.1 |
| SEC6 | Caps are counted **per instance in memory** (free tier, no shared store): best-effort control against scripted abuse, explicitly not a hard security boundary — documented so no implementation over-claims it. | u3 SEC6, free-hosting constraint, BR8.2 |

## Threat Considerations

| Threat | Mitigation |
|--------|-----------|
| Key exfiltration (response/log/error paths) | NFR3.1 — single choke point (ModelGateway), scrubbed errors, envelope fields only leave the server |
| SSRF via user-supplied URLs | Structurally impossible: sector sources are a **fixed server-side catalogue** (FD Q1 A) — user text never becomes a fetch target; feeds are validated against the catalogue before any request (BR5.1) |
| Prompt injection via typed place/sector text | User text is passed as ordinary prompt content to the provider — it can influence wording only; it never reaches shell/eval/exec, never selects sources, never alters the fixed sector set (BR1.1/BR3.1) |
| Run flooding / scripted abuse | SEC5/SEC6 caps + validation-before-provider (NFR1.6) + `429` envelope; single-flight is enforced client-side (u1), server tolerates duplicates with `400 validation` on double-submit |
| Poisoned feed content rendered as trusted | Feed-derived content is untrusted input: it is labelled as source material, flows through the same sanitized markdown path as model text (BR6.3), and never executes (no HTML injection server-side — JSON/SSE only) |
| Resource exhaustion via oversized input | `place`/`sector`/`text` validated against schema limits before any work (BR2.1); report assembly capped at 512 KB (RES1) |
| Partial output mistaken for finished result | Terminal-only completion semantics (BR2.4/BR6.4): `complete` fires only with a valid `ReportPayload`; failures emit `error` and nothing is ever persisted as a report |

## Fail-Safe Messaging

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| NFR4.1 | Key missing or provider-exhausted → `503 code: unavailable`, `retryable: false` (shell shows "Research is temporarily unavailable"); cold start / idle window → `503 code: retryable`, `retryable: true` with capped jittered backoff ≤ 3, then the shell's manual Retry; mid-run provider failure → `error(interrupted)` terminal event. A run is never marked complete without a valid `ReportPayload`. | NFR4, NFR5, contract error table, BR4.3/BR7.2 |
| NFR4.2 | Every error path returns the fixed envelope shape `{code, message, retryable}` with safe copy only — no stack traces, no provider error bodies, no internal ids in the message field. | contract-summary, construction Error Handling |

## Compliance

No personal data is collected or stored beyond transient request processing; no cookies set for tracking; the product targets a general audience with a plain-language privacy notice (u1 W6). GDPR-style deletion requests are moot for server data (there is none) — browser localStorage is cleared by the user's own browser controls.
