# Memory — nfr-requirements (u3-contracts)

Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), construction, unit u3-contracts (kind: spec), lead aidlc-architect-agent, inline, Full mode.

Context consumed: `functional-design/functional-spec.md`, `functional-design/rules.md`, `inception/requirements-analysis/requirements.md` (NFR1–NFR5 at lines 50–54), `inception/contract-design/contract-summary.md` (envelope, capped backoff ≤3, idle-window retryable, interrupted → manual Retry, key only in ModelGateway, no public API).
Engine directive produces: `security-requirements.md`, `tech-stack-decisions.md`, `traceability.json` (kinds for this unit narrowed by engine).
Ceremony: summary confirmation on; plan approval on; sensors on; review = aidlc-architecture-reviewer-agent, review_artifact security-requirements, max 2 iterations; human_completion_required FALSE (no routine completion question — report awaiting-approval → approved without --user-input at stage end).

NFR applicability for u3 (derived NFRx.y):
- NFR1 (streaming, no time cap) → applies at contract level: SSE event contract, idle-window definitions → NFR1.1 (and NFR1.2 if split).
- NFR2 (accessibility) → N/A for u3: UI concern owned by u1-shell.
- NFR3 (key never logged/shown) → applies: u3 enforces the boundary (story-map U3 note: "Key security (NFR3): U2 only; U1 never touches the key — enforced by the U3 boundary") → NFR3.1.
- NFR4 (unavailable message, no partial-as-finished) → applies: `unavailable` envelope + shell message + finished-flag rule → NFR4.1.
- NFR5 (cold start → retryable) → applies: `retryable` envelope + capped backoff → NFR5.1.

Questions file: `nfr-requirements-questions.md` (Q1 rate limits, Q2 storage/log footprint, Q3 PDF approach, Q4 performance targets). Awaiting person's answers (relay, then answer with message id, same pattern as functional-design).
