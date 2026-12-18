# Security Design — u3-research-workers-evidence

Grounded in `nfr-requirements/security-requirements.md` (NFR1.13–NFR1.17, NFR7.9–NFR7.13), `functional-spec.md` (WF-1–WF-7), `rules.md` (BR1.1–BR3.3), `contract-summary.md` (C-01/C-02/C-04/C-05/C-06/C-11/C-12/C-15/C-19, URL policy, error/redaction rules), `nfr-requirements/observability-requirements.md`, `tech-stack-decisions.md`, and `nfr-design-questions.md` (Q1 = A).

## Design Summary

U3 inherits U1/U2 single-owner bearer-capability security and adds no accounts/OAuth/RBAC/cookies/new trust boundaries. Its security design is defense in depth at five points: read-only public-web URL/SSRF/DNS-rebinding policy and untrusted-content handling in `ResearchTooling`; strict untrusted JSON parsing and bounded synthesis/rework in workers/EvidenceRegistry; deterministic provenance/dedup/independence/conflict/verification rules in `EvidenceRegistry`; server-side-only provider credentials/timeouts/no-fallback in `ProviderGateway`; and allowlisted safe logs/errors/events with no browser storage.

## Public-Web URL Policy, DNS Pinning, and Untrusted Content (NFR1.13)

- **URL policy pipeline (`ResearchTooling.fetch`):** reject non-string/empty/>2,048-char strings, control chars/spaces/fragments, non-http/https schemes, userinfo/password, missing hostname, non-80/443 explicit ports, blocked hostnames (`localhost`, `metadata`, `metadata.google.internal`, `metadata.azure.internal`, `instance-data`) and internal suffixes (`.localhost`, `.local`, `.internal`, `.lan`, `.home`, `.corp`, `.home.arpa`). Resolve hostname (literal IP or resolver) and require every returned address to be global/public per `is_public_ip` (block loopback/private/link-local/multicast/reserved/unspecified/non-global IPv4/IPv6 and IPv4-mapped private); mixed/empty/failing DNS blocks before any transport call.
- **DNS-rebinding protection:** `ResearchTooling.fetch` passes the vetted public `resolved_addresses` via the additive C-12 `WebTransport.fetch(url, timeout_ms, resolved_addresses)` parameter; the live transport connects to a vetted IP (pinning) or re-resolves and revalidates public addresses immediately at connect and rejects changed/private results. Tests simulate a resolver returning public at validation then private at connect and assert no private connection or blocking error.
- **Redirects:** every 3xx `Location` is resolved (`urljoin`) and revalidated through full URL + DNS policy before the next request; max 5 redirects; missing Location/more hops/private target -> `ToolCallError source_blocked` (non-retryable).
- **Read-only tools:** only `search`, `fetch`, `extract` exist; `WebTransport` exposes search/fetch only; no write-side/outreach/email/form-submit tools or credentials beyond approved transport configuration.
- **Untrusted content:** HTML `_TextExtractor` skips `script/style/noscript/head/svg`, unescapes entities, strips control characters, collapses whitespace, and caps extracted text at 20,000 chars; empty extraction -> `source_blocked`. Fetched/model content is never executed. Synthesis/rework prompts include a fixed system instruction marking excerpts as untrusted data and pass `untrusted_source_content: true`; strict JSON object parsing (`parse_json_object`) and caps/clamping reject malformed/oversized claims; no content can alter URL policy, tool selection, query limits, or credentials.
- **Extraction metadata:** additive C-12 `ExtractResult.canonical_url: str | None` captured from `<link rel="canonical" href>` or `Content-Location` header; workers pass it as metadata `canonical_source_url` for independence grouping.

## Evidence/Claim Integrity, Provenance, and Run Isolation (NFR1.14)

- **Single owner/run-scoped SQL:** only U3 repositories touch U3 tables with parameterized SQL and `run_id` scoping; no direct cross-Unit SQL. Every U3 row carries `run_id`; reads/deletes filter by authorized `run_id`.
- **Evidence provenance:** valid http/https URL with host required (else 422); deterministic `evidence_id = stable_id("ev", run_id, dedup_key)` where `dedup_key` is canonical post-redirect final URL hash (lowercase scheme/host, strip default port/fragment/trailing slash/tracking params `utm_*`/`fbclid`/`gclid`, sort query); excerpt ≤500, raw_excerpt ≤4,000, title ≤300, metadata optional, `source_type` classified (`primary` for first-party paths/PDF, `authoritative` for `.gov`/`.edu`/ac hosts, else `web`; invalid coerces web), `conflict_status` default none with allowed registration/contradiction write paths, `independence_key` resolved explicit/group/original-canonical host else publisher host (`www.` stripped).
- **Source quality/idempotency:** read views order evidence by rank primary(0)>authoritative(1)>secondary/reference(2)>web(3), then retrieved_at/evidence_id; claim support linking orders candidates by rank before independence assessment so preferred sources take the independent slot; no safe public source type is categorically excluded. Duplicate final URL upserts the same row and emits `evidence_discovered` once per task.
- **Claim/evidence links:** `propose_claim` filters evidence IDs to same-run evidence (foreign/unknown ignored, never linked); existing claim owned by another run -> 409 `validation_error`; classification unknown coerces unknown; non-verified gets `[Basis: ...]`; supports assessed `independent` first per dedup/independence key then `corroborating_copy`; contradicts links `conflicting` and set involved evidence `conflict_status=conflicting`; `verification_status` verified only with ≥1 independent support and zero contradictions; else partially_supported/unsupported; never persisted verified without evidence. Rework `applyReworkDecision`/`applyLinksExisting` update only same-run claim identity/links idempotently; missing/foreign claim returns None.
- **Deletion isolation:** `deleteByRun` deletes only U3 categories; foreign run rows untouched; tests seed two runs.

## Credentials, Provider Boundary, and Bounded Retries (NFR1.15)

- **ProviderGateway exclusive boundary:** `ProviderGateway`/`HttpProviderTransport` read `api_key`/base_url/model only from server-side config; header `Authorization: Bearer <key>` sent only to configured provider; static safe exception messages never include key/prompt/response. Rotation via server-side config reload/process restart/new gateway; no client involvement or credential cache outside gateway.
- **No silent fallback/unconfigured:** `UnconfiguredProvider.complete` raises `ProviderCallError(provider_unavailable, retryable=false, recovery_action=check_configuration, attempts=0)` and transmits nothing; partial config also yields UnconfiguredProvider.
- **Bounded policies:** web 15,000 ms timeout (cap 15,000)/3 attempts (cap 3)/transient-only 250+500 ms base + clamped jitter; LLM 30,000 ms/3 attempts/transient-only 500+1,000 ms + clamped jitter; invalid bounds rejected 422 before transport; no nested retries in workers; `ProviderGateway.search/fetch/extract` callers (workers) rely solely on boundary retries.
- **Additive transaction/guard/rework contracts:** exact C-02/C-15/C-04/C-12/C-19 extensions per `nfr-requirements/reliability-requirements.md` and `functional-design/entities.md` (`EventSink.append(..., conn=None)`, C-15 repository `conn=None`, `set_continue_guard(async guard)`, `reworkFindings(...)`, `deleteByRun(...)`, `ExtractResult.canonical_url`, `WebTransport.fetch(..., resolved_addresses=None)`) are implemented by U3 and honored by U1/U4/U5; no existing signature breaks.

## Safe Logs, Errors, Events, and Redaction (NFR1.16, NFR7.9, NFR7.10, NFR7.13)

- **Allowlisted logging:** reuse U1 SafeLogger/error helpers; U3 logs only timestamp/level/event/stage/capability/tool_name/status/counts/error_code/duration_ms/hashed run_ref/route template; never raw inputs/prompts/excerpts/page content/provider output/capabilities/cursors/keys/stack traces/internal paths.
- **Safe errors/limitations:** fixed safe messages/codes (`source_blocked`, `source_timeout`, `provider_unavailable`, `provider_timeout`, `rate_limited`, `validation_error`, `internal_error`); ToolCallError exposes only code/retryable/attempts/recovery_action/safe_message; execution error deduplicated ≤500 chars; private target URLs never leak; provider keys never in errors; rework malformed/provider failures raise `PlanOutputError`/`ProviderCallError` with safe text.
- **Contract payload boundary:** only authenticated C-01/S-02 EventSink payloads (`evidence_discovered` EvidencePayload with permitted `source_url`/`source_title`/`excerpt`, ToolPayload fields) and evidence read API views may carry evidence/tool content; logs/errors/metrics/telemetry/non-contract metadata never copy it; worker summary serialization includes evidence IDs only; ToolInvocation summary stores bounded pointer/compact search list only.

## Security Negative-Test Design (NFR1.17)

- Enumerate and test every negative path alongside happy paths: all unsafe schemes/private/loopback/link-local/CGNAT/metadata/IPv6-mapped/malformed URLs, mixed/private/failing DNS, DNS rebinding, redirect-to-private/redirect loop/>5 hops, script/style/injection stripping, no transport call before block, invalid timeout/attempt/query 422; foreign-run evidence/claim link attempt, conflicting/unsupported verified attempt, duplicate/same-publisher/syndicated/no-metadata fallback cases, missing/foreign claim rework; unconfigured/partial provider no transmission/fallback, rotation via new config, retry/backoff/no-retry-on-4xx/auth bounds; seeded sentinel capability/cursor/API key/raw input/source excerpt/page injection zero leakage in logs/errors/tool summaries/worker summary/execution error; source/repository checks no cross-Unit SQL, no browser-storage APIs, no hardcoded secrets.
- CI runs the U3 negative suite; static scan maps rules to tests; no bypass/allow-all URL policy or alternate writer exists.

## Security Handoff and Verification

- U1 owns bearer auth middleware, idempotency, checkpoints/events, transaction coordinator, deletion coordination; U2 owns plan/approval; U3 owns workers/tooling/evidence/claims/ProviderGateway; U4 owns audit/rework policy/outcome; U5 owns report/PDF; U6 owns UI/browser storage/CSP/XSS; U7 consumes contracts/tests for qualification. No new runtime API added.

## Traceability

- NFR1.13 → URL/SSRF/DNS-pinning/untrusted-content design.
- NFR1.14 → provenance/dedup/independence/conflict/claim/run-isolation design.
- NFR1.15 → provider credentials/bounds/no-fallback and additive contract extensions.
- NFR1.16 → safe logs/errors/events/limitations and sentinel redaction.
- NFR1.17 → negative-test design/no bypass.
- NFR7.9/NFR7.10/NFR7.13 → allowlisted logs/safe errors/contract payload boundary (see `observability-design.md`).
