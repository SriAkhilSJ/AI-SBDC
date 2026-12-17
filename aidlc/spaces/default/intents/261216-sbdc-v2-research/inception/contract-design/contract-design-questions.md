# Contract Design Questions

## Context and Scope

- **Inputs:** approved `unit-of-work.md` (7 capability Units U1–U7), `unit-of-work-dependency.md` (acyclic Unit DAG and integration points), `components.md` (12 logical components, 17 entities, ownership), and `requirements.md` (22 FR, 8 NFR).
- **Goal:** pin the formal contracts across every inter-Unit and public/external boundary before functional design and code: what data crosses each boundary, in what shape, over which protocol, who owns it, how versions/breaking changes work, and how errors/timeouts/retries behave.
- **Already decided upstream (not re-asked):** new versioned V2 HTTP/SSE contract through `RunGateway` (no V1 `/api/runs` compatibility); synchronous in-process orchestration with durable ordered `RunEvent` SSE/replay; PostgreSQL repository ports with one owner per entity and no direct cross-Unit table writes; existing Next.js/Vercel frontend and React PDF renderer preserved, with `PdfExportAdapter`/U5 owning a Vercel-side V2 endpoint/schema adapter; no silent provider fallback; opaque run IDs as bearer capability with no raw IDs/secrets in logs; no paid infrastructure.

## Q1. [architect] How should the opaque run capability travel on V2 requests?

Context: the MVP has no accounts/login, so a valid run ID is the bearer capability (FR2/FR19) and must never be logged in full. This pins URL shape, log redaction, and SSE client mechanics.

A. Run capability travels only in `Authorization: Bearer <runId>` on every run-scoped HTTP/SSE request; the client uses fetch/streaming because native EventSource cannot set headers; creation `POST /api/v2/runs` returns the capability once; run-scoped action URLs stay run-agnostic (`/api/v2/runs/{command}` or `/api/v2/runs/current/...`); it never appears in URLs, browser history, or referrer; server logs redact it. (Recommended)
B. Run capability appears as a URL path segment `/api/v2/runs/{runId}/...` on every request; server logs/telemetry redact the path segment; native EventSource is usable for SSE.
C. Hybrid: path segment for REST commands/reads, `Authorization` header for the SSE stream.
D. Run capability travels as a query parameter `run_id` on every request/stream URL; logs redact the query parameter.
X. Other (please specify)

[Answer]: A. Run capability travels only in `Authorization: Bearer <runId>` on every run-scoped HTTP/SSE request; creation returns it once; run-agnostic action-specific URLs; fetch streaming; never in URL, history, or referrer; logs redact it. [2026-12-17T09:00:02Z, **Mode:** chat]

## Q2. [architect] What versioning and breaking-change policy applies to the V2 API?

Context: U1 exposes the runtime API consumed by U6 on a separate deployment; both must evolve without silent breakage.

A. Major version in the URL prefix `/api/v2`; within v2 only backward-compatible additive changes (new optional fields, new event types/optional properties that consumers ignore); breaking changes require `/api/v3`, owner-authored spec update, coordinated U6 update, and a dual-serve or explicit cutover window; no content-negotiation headers. (Recommended)
B. Version in `Accept: application/vnd.sbdc.v2+json` and `X-API-Version` headers on stable `/api/runs` URLs.
C. Version in a query parameter `?api_version=2` on `/api/runs`.
D. No explicit versioning; U1 and U6 deploy together and update contracts in place.
X. Other (please specify)

[Answer]: A. Major version in URL prefix `/api/v2`; additive-only within v2; breaking changes require `/api/v3` with owner spec update, U6 coordination, and dual-serve or explicit cutover; no negotiation headers. [2026-12-17T09:00:02Z, **Mode:** chat]

## Q3. [architect] What is the SSE streaming and replay contract?

Context: FR13 requires progressive events with run ID, monotonic sequence, timestamp, and stable tool invocation ID, plus reconnect/replay without duplicate runs, cards, or tool work. Durable `RunEvent` is the source of truth and SSE is transport only.

A. One SSE endpoint accepting the run capability with `Accept: text/event-stream`; resume via standard `Last-Event-ID` header and/or `after_sequence` query (deliver persisted events after that cursor); each frame has `id: <sequence>`, `event: <event_type>`, and JSON `data` with `{ run_id, sequence, event_type, timestamp, payload, tool_invocation_id? }`; server replays persisted events after the cursor then continues live; client ignores duplicate `sequence`; stream closes after a terminal event; foreign/invalid cursor is rejected with a 4xx error before streaming; gap-free prefix guaranteed from the cursor. (Recommended)
B. WebSocket channel for live events plus a separate JSON replay endpoint.
C. Long-poll JSON event batches with `after_sequence`; no SSE.
D. SSE frames carry raw FR13 event payloads without the durable RunEvent envelope; reconnect uses a `?since=<timestamp>` query.
X. Other (please specify)

[Answer]: A. One SSE endpoint with `Accept: text/event-stream`; resume via `Last-Event-ID` and/or `after_sequence`; frames carry `id: <sequence>`, `event: <event_type>`, and JSON data `{ run_id, sequence, event_type, timestamp, payload, tool_invocation_id? }`; durable replay then live; duplicate sequences ignored; gaps trigger safe replay; stream closes after terminal event; invalid cursor 4xx; reconnecting to a terminal run still replays missing persisted events. [2026-12-17T09:00:02Z, **Mode:** chat]

## Q4. [architect] Which integration mechanisms and formal spec formats should each boundary use?

Context: boundaries include U6↔U1 HTTP/SSE, inter-Unit in-process interfaces, PostgreSQL repository ports, external LLM provider and public web tool ports, and the V2 PDF renderer endpoint. The stage asks for the actual spec inline in appropriate fenced blocks.

A. Versioned V2 HTTP/SSE boundary: OpenAPI 3.1 plus AsyncAPI 2.6 for the RunEvent channel; inter-Unit in-process interfaces and PostgreSQL repository ports: typed shared-schema YAML blocks naming entity ownership, methods, and deletion operations; external `ProviderGateway` LLM and `ResearchTooling` public-web ports: shared-schema YAML port contracts with timeout/retry/untrusted-content rules; V2 PDF Vercel endpoint: OpenAPI fragment; existing React PDF renderer input mapping documented as the adapter contract. (Recommended)
B. OpenAPI 3.1 only for every boundary, wrapping SSE as a long-lived HTTP response and repository ports as request/response paths.
C. Prose interface descriptions plus JSON examples only; no formal spec blocks.
D. AsyncAPI 2.6 only for every boundary, including commands and repository ports.
X. Other (please specify)

[Answer]: A. V2 HTTP/SSE boundary: OpenAPI 3.1 plus AsyncAPI 2.6 for the RunEvent channel; inter-Unit in-process interfaces and PostgreSQL repository ports: typed shared-schema YAML blocks naming entity ownership, methods, and deletion operations including partial-failure behavior; external `ProviderGateway` LLM and `ResearchTooling` public-web ports: shared-schema YAML port contracts with timeout/retry/untrusted-content rules; V2 PDF Vercel endpoint: OpenAPI fragment; existing React PDF renderer input mapping documented as the adapter contract. [2026-12-17T09:00:02Z, **Mode:** chat]

## Q5. [architect] Who owns each contract, and how are contract changes agreed?

Context: the Unit DAG gives each boundary a provider and consumer; single ownership avoids the same drift ADR-003 fixed for entities.

A. Each provider/owning Unit owns its spec: U1 owns the V2 HTTP/SSE `RunGateway` contract, `RunEvent` schema, `ResearchOrchestrator` lifecycle, and the single `ApprovalDecision` repository port; U2 owns `ResearchPlan`/`PlanTask` ports; U3 owns worker/tooling/`EvidenceRecord`/`Claim`/`ClaimEvidenceLink`/`ToolInvocation` ports plus `ProviderGateway`/`ResearchTooling` external contracts; U4 owns `AuditFinding`/`ReworkCycle` ports; U5 owns `Report`/`ReportSection`/`PdfExport` ports and the `PdfExportAdapter`/Vercel V2 PDF endpoint contract; U6 owns only its client-side view models and raises change requests; U7 consumes contracts for qualification. Breaking changes require owner spec update, consumer coordination, and version handling (Q2); additive optional changes stay safe. (Recommended)
B. U1 owns one shared schema document covering every boundary and all entities.
C. Each consumer defines the payload shape it needs; there is no owner sign-off.
D. Delivery Planning or QA owns every contract change.
X. Other (please specify)

[Answer]: A. Each provider/owning Unit owns its specs: U1 owns V2 HTTP/SSE `RunGateway`, `RunEvent` schema, `ResearchOrchestrator` lifecycle, and the single `ApprovalDecision` port; U2 owns `ResearchPlan`/`PlanTask` ports; U3 owns worker/tooling/`EvidenceRecord`/`Claim`/`ClaimEvidenceLink`/`ToolInvocation` ports plus `ProviderGateway`/`ResearchTooling` external contracts; U4 owns `AuditFinding`/`ReworkCycle` ports; U5 owns `Report`/`ReportSection`/`PdfExport` ports and the `PdfExportAdapter`/Vercel V2 PDF endpoint contract; U6 owns only client-side view models and raises change requests; U7 consumes contracts for qualification. Breaking changes require owner spec update, consumer coordination, and version handling; additive optional changes stay safe. [2026-12-17T09:00:02Z, **Mode:** chat]

## Q6. [engineering] What error envelope and failure semantics apply at HTTP/SSE boundaries?

Context: failures must be explicit, plain-language, safe, and recoverable (FR18, NFR7), with no stack traces, raw run IDs, secrets, or raw user input in errors or logs.

A. Safe V2 error envelope `{ "error": { "code": "<stable_enum>", "message": "<plain-language>", "retryable": true|false, "recovery_action": "<optional enum>" } }` with allowlisted codes (`validation_error`, `unauthorized_run`, `not_found`, `conflict`, `invalid_state`, `plan_failed`, `provider_unavailable`, `provider_timeout`, `rate_limited`, `source_blocked`, `source_timeout`, `pdf_unavailable`, `internal_error`); deterministic HTTP mapping (400/401/403/404/409/422/429/502/503/504); SSE terminal events (`run_failed`, `run_stopped`, `run_rejected`, `plan_failed`) carry the same safe error/reason structure. (Recommended)
B. Plain-text error bodies with HTTP status only.
C. Always HTTP 200 with `{ "ok": false, "error": "..." }` for domain errors.
D. Reuse V1 problem JSON codes unchanged (`validation`, `retryable`) for V2.
X. Other (please specify)

[Answer]: A. Safe V2 error envelope `{ "error": { "code", "message", "retryable", "recovery_action"? } }` with allowlisted codes (`validation_error`, `unauthorized_run`, `not_found`, `conflict`, `invalid_state`, `plan_failed`, `provider_unavailable`, `provider_timeout`, `rate_limited`, `source_blocked`, `source_timeout`, `pdf_unavailable`, `internal_error`), deterministic HTTP mappings (400/401/403/404/409/422/429/502/503/504), and SSE terminal events carrying the same safe reason structure; never include stack traces, raw run IDs, secrets, or raw user input in errors or logs. [2026-12-17T09:00:02Z, **Mode:** chat]

## Q7. [engineering] What are the idempotency, timeout, and bounded-retry defaults?

Context: FR17/NFR3 require duplicate-safe commands and explicit timeouts/bounded retries; the remaining open requirements question is exact timeout/retry values.

A. Mutating commands (`POST` create run, approve/reject plan, retry, delete, export PDF) accept an `Idempotency-Key` request header (client-generated UUID); duplicates within scope return the original result or a deterministic 409/idempotent replay without repeating side effects; server also enforces one active run per conversation and lifecycle-state idempotency. External calls: each LLM provider attempt times out at 30s with at most 2 retries (3 attempts) only for transient failures, exponential backoff 500ms then 1s plus jitter; each web search/fetch attempt times out at 15s with at most 2 retries (250ms then 500ms plus jitter), no retry for blocked URLs or 4xx; PDF render server-side timeout 120s within the existing 150s client abort; limits are configurable but these defaults are pinned in the contract and tested. (Recommended)
B. Natural idempotency via unique constraints and lifecycle-state checks only (no `Idempotency-Key` header); timeouts/retries remain per-call configuration with no contract-pinned defaults.
C. Unlimited retries with fixed 1s delay; no explicit timeout beyond client abort.
D. No retries and no idempotency key; any failure returns immediately and the user retries manually.
X. Other (please specify)

[Answer]: A. Mutating POSTs accept an `Idempotency-Key` header with scoped key uniqueness (command + run, or command + creation scope for create-run), retained results, replay-or-deterministic-409, and concurrent duplicate serialization; covers create, approve/reject, retry, delete, and export PDF; server also enforces one active run per conversation and lifecycle-state idempotency. External calls: LLM attempt timeout 30s with max 2 retries (3 attempts total, transient failures only, backoff 500ms then 1s + jitter); web search/fetch attempt timeout 15s with max 2 retries (250ms then 500ms + jitter), no retry for blocked URLs or 4xx; PDF render server-side timeout 120s within existing 150s client abort. Defaults are configurable, pinned in the contract, tested, and total workflow deadlines/nested retries cannot multiply into unbounded waits. [2026-12-17T09:00:02Z, **Mode:** chat]

## Q8. [architect] What V2 PDF export endpoint and request/response shape should U5 expose?

Context: the existing Vercel `/api/report/pdf` expects the existing report payload and cannot accept the V2 report unchanged. U5 owns both the Python `PdfExportAdapter` and the Vercel-side V2 endpoint/schema adapter on the path U6 Export PDF → U1 RunGateway → U5 → existing React PDF renderer → PDF returned to U6.

A. Add a new Vercel-side route `POST /api/v2/report/pdf` alongside the untouched existing `/api/report/pdf`; accepts a V2 payload (`run_id`, `report_id`, `outcome`, `generated_at`, `limitations_notice`, `sections[]` with `section_type`/`content`/`citation_evidence_ids`, `citations[]`, optional `depth`), validates it, maps it to the existing renderer input, returns `application/pdf` bytes with `Content-Disposition` or the V2 error envelope; U6 calls U1's export command, U1 invokes U5 `PdfExportAdapter`/persists `PdfExport`, U5 calls this endpoint, and PDF bytes return synchronously through U1 to U6; only eligible for `completed`/`completed_with_limitations`. (Recommended)
B. U6 posts the V2 payload directly to Vercel `POST /api/v2/report/pdf`, bypassing U1 RunGateway and the U5 flow.
C. Asynchronous export job: U6 requests export, polls RunGateway for `PdfExport` status, then downloads a stored PDF artifact (adds artifact storage/lifecycle).
D. Modify the existing `/api/report/pdf` in place to accept the V2 payload.
X. Other (please specify)

[Answer]: A. New Vercel-side `POST /api/v2/report/pdf` alongside the untouched existing `/api/report/pdf`; accepts and validates a V2 payload, maps it to the existing renderer input, and returns `application/pdf` bytes with `Content-Disposition` or the V2 error envelope; deterministic flow `U6 Export PDF -> U1 RunGateway -> U5 PdfExportAdapter/PdfExport -> U5 Vercel endpoint -> existing React PDF renderer -> PDF bytes returned synchronously to U6`; only `completed`/`completed_with_limitations` are eligible; `report_id` must belong to the authorized run; payload preserves four report sections, citations, evidence references, and limitations notice; no fabricated fields or false success. [2026-12-17T09:00:02Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
