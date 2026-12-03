# Contract Design Questions

Contract-plan questions. Boundaries in play: the inter-unit edge u1-shell ⇄ u2-research-api (through u3-contracts), plus any externally consumed API. Context: website only, hybrid deployment, same-origin HTTPS streaming already chosen.

## Q1. [architecture] Public/external API surface

- A. None exposed by us — website only; the outbound model call conforms to the standard OpenAI-compatible API (not re-specified here)
- B. Also expose a public API for third parties (say what, in X)
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q2. [architecture] Integration mechanism (u1-shell ⇄ u2-research-api)

- A. Server-sent events (SSE) for the research stream + ordinary REST/JSON for the other calls
- B. WebSocket for everything bidirectional
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q3. [architecture] Contract ownership

- A. u3-contracts owns the spec — both units implement it; changes land there first
- B. u2-research-api owns it as the provider (spec lives with the server)
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q4. [architecture] Versioning / breaking-change policy

- A. Atomic contract changes — breaking edits update spec and both consumers together (solo team); additive changes safe because consumers ignore unknown fields
- B. Explicit versioning (v1/v2 headers or paths) with both versions served during migration
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q5. [architecture] Errors, timeouts, retries at the boundary

- A. One standard error envelope (codes: unavailable, retryable, interrupted) + capped automatic backoff for transient failures, manual Retry button as the floor
- B. Manual Retry only — no automatic retries anywhere
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
