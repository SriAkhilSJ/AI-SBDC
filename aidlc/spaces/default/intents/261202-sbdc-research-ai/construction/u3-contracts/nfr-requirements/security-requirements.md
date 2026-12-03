# Security Requirements — u3-contracts

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u3-contracts/nfr-requirements/`
Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), unit `u3-contracts` (spec).
Inherits: NFR3 (key privacy), NFR4 (unavailable messaging) from `inception/requirements-analysis/requirements.md`; answers from `nfr-requirements-questions.md` (Q1 A, Q2 A); contract obligations from `inception/contract-design/contract-summary.md`.

## Inputs

Consumes for this stage: `functional-spec.md`, `rules.md`, `requirements.md`, `contract-summary.md`.

## Scope

The MVP exposes no public API of its own (contract-design decision): the browser talks to first-party serverless endpoints only, which call the external OpenAI-compatible provider. There are no user accounts, no sessions, and no server-side persistence. This unit specifies the security obligations the contract places on every implementation of those endpoints and on the shell that renders their results.

## Authentication

- No end-user authentication exists in the MVP (zero-accounts scope, `project.md` Mandated: no accounts/billing).
- Provider access is authentication on our outbound side only: the OpenAI-compatible key authenticates `u2-research-api`'s calls to the provider. It is attached exclusively by `ModelGateway` (contract-design §integration boundary).

## Authorization

- No user-level authorization applies (no identities).
- Endpoint authorization is first-party origin only: same-origin HTTPS (delivery-planning decision), no third-party API surface to protect.
- The contract's atomic-breaking-change rule (contract-summary) prevents an older client from being silently authorized against newer semantics; breaking changes ship as versioned atomic updates.

## Data Protection

| ID | Requirement | Source |
|----|-------------|--------|
| NFR3.1 | The provider key is loaded at runtime from the environment, never written to logs, never returned in any response or SSE event, and never shown in the interface or the generated report. `ModelGateway` is the only component that may hold it in memory; no other unit may read it (enforced by the u3 boundary — story-map U3 note). | NFR3, contract-summary §integration boundary |
| SEC2 | Report history lives only in the browser (Q2 A). The server persists nothing: no database, no cookies beyond what the hosting platform sets for its own operation, no account records. | Q2 A, zero-accounts scope |
| SEC3 | Server logs contain request metadata only — route, status, latency, request id, per-IP counter state — and never the user's query text, the chosen place text, or the key. Logs are ephemeral host output with no retention commitment (Q2 A). | Q2 A, NFR3 |
| SEC4 | The privacy notice shown in the shell states plainly what users type is sent to generate the report and is not stored server-side (requirements NFR3, Assumptions). | NFR3 |

## Abuse Controls (rate limiting)

| ID | Requirement | Source |
|----|-------------|--------|
| SEC5 | Per-IP caps enforced at the edge/function layer: research runs ≤ 3/minute; all other first-party requests ≤ 30/minute per IP. Excess → HTTP `429` with the standard envelope `code: "validation"`, `retryable: false` (the fixed enum has no separate rate-limit code — no breaking change), and the shell shows the inline hint; manual Retry is allowed only after the window elapses. | Q1 A, contract-summary error table |
| SEC6 | Caps are counted per instance (free-tier, no external store) — a best-effort control against scripted abuse, not a hard security boundary; the contract states this limitation so no implementation over-claims it. | Q2 A, free-hosting constraint |

## Threat Considerations

| Threat | Mitigation in contract |
|--------|------------------------|
| Key exfiltration via logs/responses | NFR3.1 + SEC3: key never leaves `ModelGateway`; serialization of errors uses the fixed envelope field set only. |
| Abuse of free compute (scripted runs) | SEC5/SEC6 rate caps; single-flight per run (contract: double-submit rejected `400 validation`). |
| Partial results presented as complete | NFR4.1 (below): a run only ever renders as finished when the terminal SSE event arrives; interrupted/unavailable states render explicitly. |
| Prompt-injected source content steering the report | Content is treated as data: the report renders sources with the run's structure only; no tool execution or navigation results from generated text (MVP has no agentic actions). |
| Downgrade/breaking-change confusion | Atomic breaking changes only (contract-design); versioned envelope keeps old clients failing loudly, not silently. |

## Fail-Safe Messaging

| ID | Requirement | Source |
|----|-------------|--------|
| NFR4.1 | When the model key is missing or exhausted, every surface shows `503 code: unavailable` semantics as "Research is temporarily unavailable" (shell), and a run is never rendered as finished unless the terminal success event arrived — partial output stays visibly partial. | NFR4, contract-summary error table |

## Compliance

- No personal data is collected or stored beyond transient request metadata (SEC3), so no account deletion/export machinery exists to build.
- The privacy notice (SEC4) is the compliance surface for typed input; English-only MVP (`project.md` Mandated) keeps notice obligations simple.
- Accessibility level for the UI remains open (NFR2, Assumptions) and is owned by `u1-shell`, not this unit.
