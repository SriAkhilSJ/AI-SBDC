# Functional Design Questions — u3-contracts

Unit context: `u3-contracts` (kind: spec) — the OpenAPI/AsyncAPI contract between `u1-shell` and `u2-research-api`. Settled inputs carried forward without asking: payload shapes and error envelope (contract-summary), no-accounts/device-local history (requirements), streaming rules (FR2.2/NFR1), the four A-design choices. These are the open corners that need your judgement.

## Q1. [architecture] Stream transport drop (network blip mid-run)

- A. Capped automatic resume (SSE native reconnect with last-event position, ≤3 attempts) then manual Retry
- B. Manual Retry only — any drop counts as interrupted, no auto-resume
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q2. [architecture] Validation failure granularity

- A. Whole-request reject — one 400 with the standard envelope and a single plain message
- B. Field-by-field error list (which field failed and why, still no partial execution)
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q3. [architecture] Entity model depth for this spec unit

- A. Full field-level model in entities.md — every payload/event field with logical type, required/enum/constraints (codegen-friendly)
- B. Overview only — entity names and short descriptions
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Q4. [architecture] Section event size guard

- A. Cap each section event (~32 KB) with a continuation event for overflow — keeps streams small and resumable
- B. No explicit cap — rely on transport limits
- C. Not yet defined
- X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
