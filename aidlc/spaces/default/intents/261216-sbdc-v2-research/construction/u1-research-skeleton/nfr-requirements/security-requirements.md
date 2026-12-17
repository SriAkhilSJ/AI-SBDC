# Security Requirements — u1-research-skeleton

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (FR2, FR19, FR20, NFR1, NFR7), `contract-summary.md` (C-01/C-02/C-06/C-12/C-13–C-17 error/auth/cursor/secrets rules), and `technology-stack.md`.

## Requirement Summary

U1 enforces the MVP's minimum security controls: opaque bearer run capability authorization, strict per-run isolation, server-side input validation, safe read-only public-web tooling policy, credential isolation, safe logging/error redaction, and negative tests at every trust boundary. There are no user accounts/logins, no multi-tenant RBAC, and no compliance certification in the MVP.

## Security Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR1.1 | Credential storage and isolation | LLM/provider credentials load only from server-side environment variables or protected secret storage; never committed, logged, returned in API responses/events, stored in browser storage, or embedded in error text. Credentials are rotatable via server restart/config reload without code changes. | Static/config scan for hardcoded secrets; tests inspect logs/errors/events/API responses for seeded sentinel secret values; verify missing/invalid credentials fail explicitly with no silent fallback. |
| NFR1.2 | Server-side input validation and sanitization | Validate and sanitize every API input at the server boundary (trim/length limits, idea 1–4,000; objectives ≤1,000; constraints ≤2,000; place ≤200; nonblank place required; reject malformed JSON/unknown fields). Fetched web content and model output are treated as untrusted data, never instructions; untrusted content cannot change tool permissions/instructions. | Negative tests for empty/whitespace/over-limit/unknown fields, malformed JSON, prompt-injection payloads in fetched content/model output; assert safe errors and unchanged permissions. |
| NFR1.3 | Bearer run capability authorization and per-run isolation | Every run-scoped endpoint/stream requires valid 256-bit random base64url run capability in `Authorization: Bearer`; missing/malformed/unknown/foreign/deleted capability returns 401 `unauthorized_run` without distinguishing existence/no data; every read/write is scoped by `run_id`; cross-run repository/port isolation is tested separately from single-active-run HTTP guard. | Negative endpoint tests for missing/malformed/unknown/foreign/deleted capability on every run-scoped route/SSE; repository-port tests seed two runs and assert capability A cannot read/write B; assert no run data in 401 body/logs. |
| NFR1.4 | Safe read-only tool permissions and untrusted content handling | `ResearchTooling` permits only read-only http/https public-web search/fetch/extraction; blocks unsafe schemes (file, ftp, data, javascript, gopher, ws/wss, mailto) and private/local targets (localhost, loopback, private ranges, link-local, CGNAT, metadata IPs, internal DNS); revalidates every redirect (max 5); performs no external write actions/supplier outreach. | Negative tests for each blocked scheme/private/local target and redirect-to-private target; assert explicit limitation and no network request; test untrusted page content cannot alter instructions/permissions or trigger writes. |
| NFR1.5 | Secret and sensitive-data redaction | Logs, telemetry, error responses, event payloads, and browser storage exclude provider credentials, `Authorization` values, full run IDs, SSE cursors, raw personal/business input (idea/objectives/constraints/place), prompts/completions, and evidence excerpts; secrets are never stored in browser storage. | Seeded sentinel tests scan structured logs/errors/events and client storage; assert sentinel values and full run IDs/cursors are absent; log/error scrubbing tests pass deterministically. |
| NFR1.6 | Required secrets fail closed and cursor integrity | `SBDC_CURSOR_SECRET` is required at startup with no default; startup fails safely (names missing key, no value) if absent. Run-bound SSE cursors are HMAC-SHA256 over `run_id + ":" + sequence`; malformed/foreign/invalid cursor → 400 before streaming, ahead cursor → 409. PDF internal secret (`SBDC_PDF_ADAPTER_SECRET`/`X-SBDC-Internal-Token`) integration is handed to U5 with same no-log/no-client-exposure constraints. | Startup tests with missing secret fail closed; cursor tests cover valid, tampered, foreign-run, malformed, ahead-of-log cursors before stream opens; U5 handoff recorded in traceability. |
| NFR1.7 | Authorization negative-test coverage | Combined negative tests cover server-side input validation, authorization-by-run-ID, and safe tool-permission checks, alongside positive happy paths. | CI runs the negative security suite; test plan enumerates each endpoint/rule; no endpoint bypass/allow-all path. |

## Observability and Safe Error Requirements (NFR7)

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR7.1 | Structured allowlisted logs | Structured JSON logs carry only allowlisted fields: timestamp, level, event, keyed/hashed run reference (never raw full run ID), stage/step, state transition from→to, error_code, duration_ms, event_count, non-secret tool_invocation_id, method, route template, status. Never log bodies, idea/objectives/constraints/place text, prompts/completions, evidence excerpts/raw content, Authorization headers, SSE cursors, credentials, or stack traces. | Log capture tests with seeded sentinel idea/evidence/run ID/cursor/credential assert allowlisted fields only and zero forbidden values; static grep for banned log fields. |
| NFR7.2 | Safe user-facing errors and recovery | Errors use the V2 safe envelope with plain-language message, stable allowlisted code, retryable flag, optional recovery_action; never expose stack traces, internal paths, secrets, raw run IDs, or raw user input. | Error-path tests for validation/auth/provider/timeout/PDF/delete failure assert envelope shape, allowlisted code, no internals/sentinels. |
| NFR7.3 | In-process metrics and event counters | Maintain in-process counters/durations for state transitions, duration_ms, event_count, and error_code occurrences sufficient for demo verification; no third-party telemetry SaaS vendor required. | Tests assert counters increment for transitions/events/errors and duration recorded; no external telemetry calls in deterministic suite. |
| NFR7.4 | Configuration and startup diagnostics | Missing/invalid configuration (for example `SBDC_CURSOR_SECRET` or database URL) fails startup with a safe message naming the key and expected form, never printing its value. | Startup failure tests assert key name/expected form present, secret values absent, process exits non-zero. |

## Handoff

- NFR6 (accessibility/responsive UI) is N/A for backend-only U1; owned by U6 (`u6-research-desk-ui`) on relevant story rows. U1 preserves semantic, safe, screen-reader-friendly event/state text fields and never leaks raw IDs/secrets.
- U5 owns the Vercel-side PDF endpoint internal secret wiring; same credential/redaction constraints apply.

## Traceability

- NFR1 → NFR1.1, NFR1.2, NFR1.3, NFR1.4, NFR1.5, NFR1.6, NFR1.7.
- NFR7 → NFR7.1, NFR7.2, NFR7.3, NFR7.4.
