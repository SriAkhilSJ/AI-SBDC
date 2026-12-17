# Security Design — u1-research-skeleton

Grounded in `nfr-requirements/security-requirements.md` (NFR1.1–NFR1.7), `nfr-requirements/observability-requirements.md` (NFR7.1–NFR7.4), `nfr-requirements/reliability-requirements.md` (NFR8.x), `functional-design/rules.md` (BR1.1–BR1.6, BR4.3, BR4.4, BR6.1), `functional-design/entities.md`, `contract-summary.md` (C-01/S-01, C-01/S-02, C-10, C-11, C-12, C-13), and `nfr-requirements/tech-stack-decisions.md`.

## Design Summary

U1 uses a single-owner bearer-capability model, strict server-side validation, safe read-only public-web tooling, secret isolation, fail-closed startup, and allowlisted logging/errors. It adds no user accounts, OAuth/RBAC, cookie sessions, or compliance certification. Contract-required authenticated SSE fields remain permitted for progressive delivery/replay; they are never copied into logs or error responses.

## Authentication and Authorization Architecture

- **Run capability format:** generated once on `POST /runs` and linked retry creation with `secrets.token_urlsafe(32)` (256 bits of CSPRNG randomness, 32 bytes, canonical 43-character base64url without padding). Validation requires exactly 43 `[A-Za-z0-9_-]` characters and successful canonical 32-byte base64url decoding. The capability is opaque and contains no idea/objectives/constraints/place or personal data.
- **Bearer-only transport:** every run-scoped endpoint and SSE stream accepts the capability only in `Authorization: Bearer <capability>`. It is never accepted from path, query, cookie, body, or referrer. `CreateRunResponse.run_id` and `RetryRunResponse.run_id` are the only responses that return it once.
- **Uniform authorization result:** a FastAPI authorization dependency runs on every run-scoped route and returns the same `401 unauthorized_run` error envelope with no run data for missing, malformed, unknown, foreign, or deleted capabilities. It does not distinguish which case occurred. The only special resolution path is `POST /runs/delete`: when the run row is already gone, it resolves the deletion tombstone by keyed capability digest to allow same-key replay of a completed deletion or cleanup retry for an incomplete deletion; all other operations remain `401`. During `deletion_state in_progress/incomplete`, non-delete run-scoped operations return `409 invalid_state` with no work performed.
- **Per-run isolation:** every repository port method and query is scoped by `run_id`, and every write validates ownership before mutation. Cross-run validation is tested at repository/port level as well as HTTP level because the HTTP guard allows multiple terminal runs and one active run.
- **No capability exposure:** the raw capability is never logged, placed in URLs/query/history/referrers/DOM text/sample data, or stored in browser storage by U1. Full-run-ID redaction and the explicit allowances for contract SSE payload fields (`RunEvent.run_id`, permitted progressive content) and U6's approved local capability history index remain as recorded in NFR1.5 and BR4.4.
- **Deletion digest:** `RunDeletionRecord.capability_digest` is `HMAC-SHA256(K_digest, capability)` encoded base64url, where `K_digest = HMAC-SHA256(SBDC_CURSOR_SECRET, "sbdc:v1:capability-digest")`. It is a one-way keyed digest; the raw capability is not stored in the deletion tombstone. `ResearchRun.run_id` remains the opaque repository key in PostgreSQL, as required by the contract.

## Encryption, Transport, and Storage

- **In transit:** deployed traffic is HTTPS through the hosting/reverse-proxy TLS termination; U1 does not implement TLS itself. Local loopback test/demo execution may be plain loopback only and is never exposed as a production endpoint. No credentials or capabilities are accepted over a non-loopback plaintext listener.
- **At rest:** U1 performs no application-level field encryption for the local/free-tier demo; it relies on host/volume disk encryption when available and documents this as a demo limitation. Provider credentials and cursor/capability secret material are never persisted in the database. The database necessarily stores opaque run capabilities (as repository keys and create-idempotency replay data) and user inputs to provide the contracted functionality; database access is limited to the runtime service and protected by deployment credentials.
- **Secrets:** `SBDC_CURSOR_SECRET` is required at startup, loaded only from environment or protected secret storage, has no default and no committed value, and must contain at least 32 random bytes (256 bits of entropy). Missing or invalid configuration fails startup closed with a safe diagnostic naming the key and expected form but never its value. Provider credentials load only through `ProviderGateway` from environment/secret storage; rotation occurs by server restart/config reload without code changes. No secrets are returned in API responses, SSE events, logs, error envelopes, or browser storage.
- **Derived subkeys:** `K_cursor = SBDC_CURSOR_SECRET` directly for cursor HMAC per contract; `K_digest = HMAC-SHA256(SBDC_CURSOR_SECRET, "sbdc:v1:capability-digest")`; `K_runref = HMAC-SHA256(SBDC_CURSOR_SECRET, "sbdc:v1:log-run-ref")` for log correlation. Domain separation prevents cross-use of a digest as a cursor or log reference.

## Input Validation and Sanitization

- Strict Pydantic v2 request models use `extra="forbid"`, explicit string limits, and boundary trimming. `idea` must be 1–4,000 characters after trimming; `objectives` <= 1,000; `constraints` <= 2,000; `place` is required, trimmed, nonblank, and <= 200. Missing/blank `place` returns `422 validation_error` with `fields[]` containing `field=place` and `code=place_required`; no run is created.
- Malformed JSON, missing/malformed required headers (`Idempotency-Key`, `Content-Type`), or unknown fields return the safe `400`/`422` validation envelope with field names/codes only. Error messages never echo raw input, headers, credentials, paths, or stack traces. Request parsing is bounded (64 KiB) and over-limit requests are rejected safely without creating a run.
- Fetched web content and model output are untrusted data: they are never executed as code, never treated as system/developer instructions, and cannot change tool permissions, credentials, or provider configuration. They are stored/summarized only as source data under the contract's evidence fields and safe payload summaries.

## Safe Read-Only Public-Web Tooling

- `ResearchTooling` is the only outbound public-web boundary. It permits only `http`/`https` read-only search, fetch, and extraction calls; performs no POST/PUT/PATCH/DELETE, supplier outreach, purchase, or other external write action.
- URL validation rejects unsafe schemes (`file`, `ftp`, `data`, `javascript`, `gopher`, `ws`, `wss`, `mailto`, and any scheme not in `http`/`https`) and rejects userinfo/fragment abuse that obscures the target. Hostnames are resolved; every resolved address must be public (not loopback, RFC1918 private, shared/CGNAT, link-local, metadata, multicast, unspecified, unique-local, or internal DNS). Connections use the validated resolved public address with the original Host/SNI; redirects up to a maximum of 5 are revalidated from scratch with the same checks.
- A blocked or invalid target becomes an explicit safe limitation/error with no network request to the blocked target and no fabricated evidence. Each logical tool invocation has a stable persisted `invocation_id`; retries reuse the same identity and never create a duplicate tool card. Tool outputs preserve partial results and never display fabricated progress percentages.

## Authorization and Negative Test Design (NFR1.7)

- Every run-scoped route and SSE stream shares the same authorization dependency; there is no allow-all path or bypass flag. Tests enumerate each route with missing, malformed, unknown, foreign, and deleted capabilities and assert uniform `401 unauthorized_run` plus zero run data in body/logs.
- Repository-port tests seed two runs (one terminal, one active or via repository-level aggregates) and assert capability/run scoping prevents cross-run read or write even when the HTTP one-active-run guard is not involved.
- Tooling negative tests cover each unsafe scheme, private/loopback/link-local/metadata/CGNAT/IPv6-local target, redirect-to-private target, redirect over 5 hops, untrusted-content prompt injection, and attempted external write; success paths cover allowed public `http`/`https` retrieval, redirects within 5 hops, and explicit limitation on blocked/failed sources.
- Startup tests cover missing `SBDC_CURSOR_SECRET`, malformed config, missing provider credentials, and database unavailability, asserting fail-closed behavior, safe key-name diagnostics, and no secret values.

## Cursor Integrity and SSE Authorization

- Cursor format is `v1.<sequence>.<hmac>`: `sequence` is a canonical positive decimal integer with no leading zeros; `hmac` is base64url (no padding) `HMAC-SHA256(K_cursor, run_id + ":" + sequence)`. Verification parses the exact three-part format, recomputes the HMAC, and compares in constant time before any stream opens.
- Malformed, tampered, foreign-run, or invalid-MAC cursors return `400 validation_error`; a valid-MAC cursor for the authorized run whose sequence is ahead of the latest durable `RunEvent.sequence` returns `409 invalid_state`; neither opens a stream. `Last-Event-ID` takes precedence over the `cursor` query parameter when both are present. Reconnect never re-executes work; it replays persisted events after the cursor and resumes live delivery.

## CSRF, XSS, Headers, and CORS

- Bearer capabilities are sent explicitly in the `Authorization` header and no cookie session exists, so cookie-based CSRF is not an authentication path. The API never sets authentication cookies and requires `Idempotency-Key` on mutating POSTs.
- Responses are JSON (`application/json`) or contract PDF bytes (`application/pdf` with `Content-Disposition: attachment`); no HTML is rendered by U1, and the UI (U6) is responsible for safe text rendering. `X-Content-Type-Options: nosniff` is set. `Cache-Control: no-store` is set on **every response that can carry a raw run capability or run data**, including `POST /runs` and `POST /runs/retry` responses, their idempotent replays, all run-scoped JSON responses, errors, and PDF exports. CORS is not wildcard; if the separate frontend origin requires CORS, only an explicit configured origin without credentials is permitted; default is no cross-origin access.

## Logging, Errors, and Redaction

- Structured logs use an allowlisted typed event schema with only: timestamp, level, event, keyed hashed run_ref (`HMAC-SHA256(K_runref, run_id)` encoded/truncated consistently, never raw run_id), stage/step, state transition from/to, error_code, duration_ms, event_count, non-secret tool_invocation_id, method, route template, and status. Guards reject or strip unknown fields before serialization.
- Logs never contain request/response bodies, raw idea/objectives/constraints/place text, prompts or completions, evidence excerpts/raw content, `Authorization` values, SSE cursors, provider credentials, capability values, or stack traces. `RunEvent` SSE payloads are emitted over the authorized stream as required by the contract but are excluded from diagnostic logs and error text.
- Central exception/error handling maps every failure to the V2 safe error envelope: allowlisted `code`, plain-language `message`, `retryable` flag, optional `recovery_action`, and field names/codes for validation only. Stack traces, exception strings, file paths, SQL, secrets, and raw IDs never appear in user-facing errors. Database and provider exceptions are caught at integration boundaries and classified into allowlisted error codes.

## Security Handoff and Verification

- U5 owns the Vercel-side PDF endpoint and `SBDC_PDF_ADAPTER_SECRET`/`X-SBDC-Internal-Token` integration with the same no-log/no-client-exposure/fail-closed constraints; U1 keeps only the declared `PdfExportAdapter` boundary and never returns the internal secret to clients or logs.
- Security tests are part of the deterministic, network-free suite (provider/web doubles) and include seeded sentinel tests for raw run IDs, capabilities, cursors, provider keys, raw input, evidence excerpts, and stack-trace/path leakage across logs, errors, events, and browser-storage-facing responses. Contract-required SSE fields and U6's approved capability history index are tested as permitted rather than treated as leakage.

## Traceability

- NFR1.1 -> Secrets; Authorization and Authorization Test Design
- NFR1.2 -> Input Validation and Sanitization
- NFR1.3 -> Authentication and Authorization Architecture; Authorization and Negative Test Design
- NFR1.4 -> Safe Read-Only Public-Web Tooling; Input Validation and Sanitization
- NFR1.5 -> Logging, Errors, and Redaction; Encryption, Transport, and Storage
- NFR1.6 -> Encryption, Transport, and Storage; Cursor Integrity and SSE Authorization
- NFR1.7 -> Authorization and Negative Test Design; Security Handoff and Verification
- NFR7.1 -> Logging, Errors, and Redaction
- NFR7.2 -> Logging, Errors, and Redaction
- NFR7.4 -> Encryption, Transport, and Storage; Security Handoff and Verification
