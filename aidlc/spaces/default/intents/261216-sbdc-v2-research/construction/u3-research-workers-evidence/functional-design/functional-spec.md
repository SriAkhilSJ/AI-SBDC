# Functional Specification — u3-research-workers-evidence

Grounded in `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md` (US2.1, US2.2, US2.3, US3.1, US3.2, US4.1, US4.3, US4.4, US4.6), `requirements.md` (FR6–FR10, FR12–FR14, FR16–FR21, NFR1–NFR5, NFR7), `components.md`, `contract-summary.md` (C-02, C-04, C-05, C-06, C-11, C-12, C-15, C-19, S-02), the U1/U2 baseline, and answered `functional-design-questions.md` (Q1–Q3 = A).

This file is the behavioural specification and source of truth for U3 workflows and state machines. It implements stories **US2.1, US2.2, US2.3, US3.1, US3.2, US4.1, US4.3, US4.4, US4.6** with U3-owned rules **BR1.1–BR3.3**; UI presentation, report/PDF, Auditor outcome decisions, run lifecycle/events, and deterministic qualification harness responsibilities are handed to U1, U4, U5, U6, and U7 as listed in section 8. Entities are defined in `entities.md` (source of truth for data shape); decision logic is defined in `rules.md` (source of truth for rules).

## 1. Workflows

### WF-1 Approved mandatory worker dispatch and execution (US2.1, US2.3, US3.1, US3.2)

1. After explicit persisted plan approval, U1's orchestrator transitions the run to `executing`, emits `research_started` once, and calls `U3Workers.dispatchApprovedTasks(run_id, tasks: PlanTask[], event_sink)`; tasks come only from the approved plan (BR1.1).
2. U3 rejects any task whose `capability` is not exactly `market_intelligence` or `competitor_intelligence` with 422 `validation_error` before any tool/provider call (no P1 tasks or fallback).
3. For each task in ascending `sequence`, U3 selects the capability execution repository (`market_intelligence_execution` or `competitor_intelligence_execution`), checks for an existing execution for `(run_id, plan_task_id)`, and:
   - If an existing execution is `completed`, return its stored `CapabilityExecutionSummary` (status, `usable_evidence`, `evidence_record_ids`, limitation text) without any web/provider call, new event, or checkpoint (its `research_activity` event was committed atomically with the completed row in the shared U1-managed transaction) (BR1.1, BR3.2).
   - Otherwise create one durable `running` execution row with stable `execution_id = stable_id("exec", run_id, plan_task_id)` on first attempt (row status is never `queued`; `queued` exists only on the derived capability summary when no row exists), or reuse an existing `running`/`error`/`partial` row for explicit orchestrator-resumed or reworked continuation (attempt increments on the final update; `completed` is always reused, never rerun).
4. U3 checks the run-continuation guard before each task, fetch, synthesis, and every persistence step; the guard is the U1-provided optional async callback `continue_guard(run_id) -> Awaitable[bool]` awaited by U3 (`await continue_guard(run_id)`), wired via the additive method `set_continue_guard(guard)` (default allow when unset in isolated unit tests) and resolves false when the run has deletion in progress/incomplete or revoked tombstone; U1 remains sole authority and U3 never reads U1 tables. If revoked, U3 aborts with `WorkerAborted` and writes no further rows/events (BR3.2).
5. **Search:** U3 computes stable `invocation_id = stable_id("ti", run_id, plan_task_id, "search")`. If an existing invocation is `completed`, U3 reuses its stored compact result list; if it is `error`, U3 reuses its cached safe error string as the search limitation and performs no transport call, no reopen, and no new tool events; otherwise (new invocation) it drives `ToolInvocation` `queued -> running -> completed | error` while emitting matching tool events (BR1.4) and calls `ResearchTooling.search` with contract defaults (15,000 ms timeout, max 3 attempts, transient-only backoff 250 ms then 500 ms + clamped jitter). Results are truncated to at most 8 items; any safe failure is recorded as a limitation (BR1.3, BR1.5).
6. **Fetch/extract and evidence capture:** for each search result (max 8), compute the search-result URL dedup key and stable `invocation_id = stable_id("ti", run_id, plan_task_id, "fetch", url_key)`. If an existing invocation is `completed`, reuse its stored `evidence_id` pointer (append existing same-run evidence once); if it is `error`, append its cached safe error as a limitation and continue with no transport call/reopen/new tool events. Otherwise validate/execute `ResearchTooling.fetch` then `ResearchTooling.extract` inside the new tool lifecycle. **Revocation check:** immediately after `fetch`/`extract` returns and before any persistence, call the continuation guard; if revoked, raise `WorkerAborted` before starting the tool-completion transaction so no invocation update, evidence row, or event is written. On success, inside the tool-completion transaction, derive the evidence `dedup_key`/`evidence_id` from the canonical **post-redirect `final_url`** (not the search-result URL); the extractor's additive optional `canonical_url` (from `<link rel="canonical">` or `Content-Location` header) is passed as metadata `canonical_source_url` when present so `independence_key` resolves to the original publisher host for cross-host copies; `EvidenceRegistry.registerEvidence` upserts the `EvidenceRecord` (stable `evidence_id = stable_id("ev", run_id, dedup_key)`) with `source_type` classified per BR2.1/BR2.2 and `independence_key` resolved per BR2.2; `evidence_discovered` is appended only when this evidence ID is newly added to the task's collected set (a different search result redirecting to an already-collected final URL appends the existing evidence once and emits no duplicate `evidence_discovered`). The `ToolInvocation.summary` stores only a bounded pointer (`evidence_id=...;final_url=...`), never duplicated evidence content (BR1.1, BR2.1). On any `ToolCallError`, record error status/tool_failed with safe code/message and append a limitation; continue with remaining sources so partial evidence is preserved (BR1.5).
7. **Claim synthesis:** when evidence was collected, U3 checks continuation before the provider call and calls `ProviderGateway.complete` once with a fixed system instruction and canonical JSON user payload containing task capability/title/description and bounded source excerpts explicitly marked `untrusted_source_content: true`. After the provider call returns, U3 checks the continuation guard again before each `EvidenceRegistry.proposeClaim` persistence; if revoked, it raises `WorkerAborted` before any claim/link write. Up to 60 claim items are parsed as strict JSON object data; each valid claim is proposed through `EvidenceRegistry.proposeClaim` with same-task evidence IDs mapped from valid `supporting_source_indexes`/`contradicting_source_indexes`; null/malformed model output or provider failure yields a safe limitation and no fabricated claims (BR2.5, BR1.3, BR1.5).
8. **Finalize execution:** status is `completed` only when evidence exists, synthesis succeeded, and no limitations exist; `partial` when evidence+synthesis succeeded with limitations; otherwise `error` with limitations (including safe synthesis/empty-source messages) and `retry_state=exhausted`. In ONE U1-managed PostgreSQL transaction guarded by the continuation check (C-15 repository write and C-02 `EventSink.append` receive the additive shared transaction/connection context per `entities.md` contract_extensions; U1 remains sole RunEvent writer/transaction coordinator), persist `status`, `attempt`, `error` (safe deduplicated ≤500 chars), `evidence_record_ids` (same-run IDs only), `retry_state`, `finished_at`, and append the single `research_activity` event for the capability with safe summary and completed/error status; commit atomically before returning so a crash cannot lose or duplicate the event and resume of a completed execution emits no new event (BR1.1, BR3.2). Return `CapabilityExecutionSummary` with `usable_evidence = status in {completed, partial} and bool(evidence_record_ids)`.
9. After all tasks, U3 merges per-capability summaries: missing capability → status `queued`, `usable_evidence=false`; evidence IDs deduplicated preserving order; limitations deduplicated; status `completed` if all tasks completed and usable, `partial` if any usable evidence with incomplete limitations, else `error`. `readWorkerSummary(run_id)` reconstructs the same summary from durable execution rows (queued when no rows, running when only running/queued, etc.).
10. Progress is streamed through U1 EventSink only (tool/evidence/research_activity events); the UI (U6) renders inline tool cards keyed by `invocation_id` and citations from the evidence views (handoff). The orchestrator advances to `auditing` after both mandatory capabilities have been dispatched.

### WF-2 Evidence registry provenance, dedup, independence, conflicts, and claim links (US3.1, US3.2)

1. `registerEvidence` requires a valid http/https URL with a host; invalid URLs raise `validation_error` 422 and persist nothing. For worker fetches the URL registered is the canonical post-redirect `final_url`; canonical URL dedup key is derived from it and deterministic `evidence_id` from `(run_id, dedup_key)`, producing title (trimmed, default URL, ≤300), UTC `retrieved_at`, excerpt preview (≤500), `raw_excerpt` (≤4,000, defaulting to excerpt), `source_type`, `metadata`, `independence_key`, and `conflict_status` (default `none`; registration accepts an optional allowed caller/metadata value among `outdated`/`incomplete`/`blocked`/`unavailable`/`inaccessible` with unknown coerced to `none`; worker fetch/extract sets `incomplete` for partial/truncated extraction or `outdated` when source metadata flags it, and failed fetch creates no evidence row — the limitation is recorded on execution/tool events; contradictions later update to `conflicting`) (BR2.1, BR2.2, BR2.4). `source_type` is determined in order: explicit valid caller value; else `primary` for first-party/primary document paths (`/pricing`, `/about`, `/products`, `/press`, `/newsroom`, `/investors`, `/annual-report`, `/filing`, `/docs`, `/documentation`) or `application/pdf` content type; else `authoritative` for `.gov`/`.gov.*`/`.edu`/`ac.*` hosts; otherwise `web` (invalid values coerce to `web`). `independence_key` resolution: explicit caller `independence_key` or metadata `independence_group`; else metadata `original_source_url`/`canonical_source_url` (including extractor additive `canonical_url` passed by workers for cross-host copies) normalized to its publisher host; else normalized publisher hostname of source_url with `www.` stripped.
2. Re-registering a canonical-equivalent URL (query tracking parameters like `utm_*`/`fbclid`/`gclid`, trailing slash, host/scheme case, default port, query order) resolves to the same `evidence_id` and updates/returns the single record; `countDistinctSources` counts distinct `dedup_key` rows, so copies count once (BR2.2).
3. `proposeClaim(run_id, claim_id, text, classification, supporting_evidence_ids, contradicting_evidence_ids, basis)`:
   - Empty/whitespace text raises 422 `validation_error`; unknown classifications coerce to `unknown`; an existing claim owned by another run raises 409 `validation_error`.
   - Evidence IDs are filtered to existing records of the same run; foreign/unknown IDs are ignored and never linked (BR2.3).
   - Existing links for the claim are preserved in stable order before new supports/contradicts are appended; links are upserted idempotently with deterministic `link_id` and unique `(claim_id, evidence_id, relationship_type)`.
   - Supporting links are assessed in order: first source per `dedup_key`/`independence_key` on the claim is `independent`; later copies sharing either key are `corroborating_copy` (BR2.2).
   - Contradicting links are assessed `conflicting`; if any contradiction exists, all involved evidence records in that claim's supports/contradicts set get `conflict_status=conflicting` (BR2.3, BR2.4).
   - For classification ≠ `verified`, claim text gets `[Basis: <basis>]` (or default `Not established by verified evidence.`) when absent.
   - `verification_status` is derived: classification `verified` → `verified` only with ≥1 `independent` supports link and zero contradicts links; `partially_supported` if supports exist or contradiction with support; else `unsupported`. Non-verified classifications → `partially_supported` if supports exist, else `unsupported`. The claim is persisted with this derived status; it is never `verified` without evidence.
4. Rework updates are detailed in WF-7: `applyReworkDecision(run_id, claim_id, action, classification?, basis?, supporting_evidence_ids?, contradicting_evidence_ids?)` and `applyLinksExisting(run_id, claim_id, supporting_evidence_ids, contradicting_evidence_ids)` update the same claim identity (`claim_id`) and recompute links/verification deterministically via the BR2.3 rules; a missing/foreign-run claim returns `None`; action `classify`/`support` updates classification/basis, `keep` is a no-op, repeated identical decisions are idempotent. Bounded rework policy is U4-owned; U3 owns this claim-update contract and WF-7's `reworkFindings` entry point.
5. Read-only `EvidenceReadPort` methods (C-05/C-06; `getEvidenceItems` is an additive extension to C-05 used by U1 gateway `GET /runs/evidence` and U5/U6 views): `getEvidenceSummary(run_id)` returns `distinct_source_count` (by dedup_key), `usable_capabilities` from worker summaries, and deduplicated limitations including safe conflict/inaccessible notices when any evidence has `conflicting`/`inaccessible` status; `getClaimsWithEvidence(run_id)` / `getReportEvidence(run_id)` return `{claims, evidence, links}` with evidence ordered by source-quality rank then retrieved_at/evidence_id; `getEvidenceItems(run_id)` returns `{evidence_id, source_url, source_title, retrieved_at, excerpt, conflict_status, supported_claim_ids, raw_excerpt?, metadata?}` ordered by source-quality rank `primary(0) > authoritative(1) > secondary/reference(2) > web(3)` then retrieved_at/evidence_id for citations and read-only evidence views (including stopped/failed runs).
6. Accessible, safe public source types remain eligible; only unsafe/inaccessible content is blocked by BR1.2 policy. Conflicts/limitations (`conflicting`, `outdated`, `incomplete`, `blocked`, `unavailable`, `inaccessible`) are always visible and never promoted to verified facts (BR2.4).

### WF-3 Safe read-only public-web tooling and bounded retry (US2.3, US4.3)

1. `ResearchTooling.search(query)` validates non-empty trimmed query ≤500 chars (else 422 `validation_error`), validates timeout (1..15,000 ms, default 15,000) and max attempts (1..3, default 3), and calls the configured `WebTransport`; results are structured `{url, title}` items. When no approved transport is configured, `UnavailableWebTransport` raises non-transient unavailable → explicit safe `source_blocked` error, never invented results.
2. `ResearchTooling.fetch(url)` validates URL syntax/policy and public DNS resolution before any request: only http/https ≤2,048 chars, no control chars/spaces/fragments/userinfo, only ports 80/443, block localhost/metadata/internal suffixes and non-public/private/loopback/link-local/CGNAT/reserved/multicast IPs (including IPv4-mapped IPv6); resolver returning any non-public or failing blocks before transport. Every 3xx redirect target is resolved and revalidated before the next request; max 5 redirects. Status 200–299 returns `{final_url, status_code, content_type, content, retrieved_at, headers}`; 429/5xx/transient transport errors retry up to max attempts with 250 ms then 500 ms base plus clamped jitter; 4xx except 429 and policy blocks never retry and map to `source_blocked`; exhausted timeout maps to `source_timeout`; other transient exhausted maps to `provider_unavailable`. All errors are `ToolCallError` with safe allowlisted code/message and `retryable` flag.
3. `ResearchTooling.extract(url, raw_content, content_type)` re-checks basic URL policy; HTML is parsed with scripts/styles/noscript/head/svg skipped and entities unescaped; text is stripped of control characters, whitespace-normalized, and capped (20,000 chars); empty result raises safe `source_blocked`; fetched content is never executed.
4. `ProviderGateway.complete(messages)` applies the same bounded discipline with 30,000 ms default timeout, max 3 attempts, 500 ms then 1,000 ms base plus clamped jitter for transient failures only, non-transient auth/config errors fail once with `recovery_action=check_configuration`, and surface `ProviderCallError` codes (`provider_unavailable`, `provider_timeout`, `rate_limited`) with safe messages. `UnconfiguredProvider` fails explicitly with `provider_unavailable`/`check_configuration` and transmits nothing. Callers add no nested retries (BR1.3).

### WF-4 ToolInvocation lifecycle and event stream (US2.1, US4.2)

1. `_begin_tool(run_id, invocation_id, tool_name, event_sink)`: if an existing invocation is `completed` OR `error`, return it unchanged (no calls, no events, never reopen to running); callers treat an existing `error` result's safe error text as the cached limitation for that logical tool call. If an existing invocation is `queued` (a crash after `tool_queued` committed but before `tool_started`), resume it by updating to `running` (setting `started_at`) and appending `tool_started` exactly once without re-emitting `tool_queued` or re-creating the row. If none exists, persist a `queued` row and append `tool_queued` with `tool_payload(invocation_id, tool_name, status=queued)` in one transaction, then update to `running` (setting `started_at`) and append `tool_started`. If already `running`, return it.
2. `_complete_tool(...)`: before opening the transaction check the continuation guard (revocation after external call returns raises `WorkerAborted` before any write); in one U1-managed shared transaction (C-15/c-02 additive transaction context per contract_extensions) run optional extra callback (evidence registration/`evidence_discovered` only for newly collected final-URL evidence), update the invocation to `completed` with bounded summary and `finished_at`, append `tool_output_delta` (bounded text, never a percentage) and `tool_completed`, then any extra events. All tool events use the same `tool_invocation_id` equal to `payload.invocation_id` (BR1.4).
3. `_fail_tool(...)`: in one U1-managed shared transaction (C-15/C-02 additive transaction context per contract_extensions) update the invocation to `error` with safe allowlisted error message and `finished_at`, and append `tool_failed` with `error={code, message, retryable}` from `ToolCallError`.
4. Completed and errored invocations are terminal: resume/reconnect/duplicate dispatch reuses them without creating a second card, reopening them, or repeating the logical tool call (BR3.2). A `queued` invocation left by a crash is continued to `running` with one `tool_started` event as in step 1.

### WF-5 Restart, resume, and continuation revocation (US2.2, US4.1, US4.4)

1. Execution, tool, evidence, and claim rows are committed in PostgreSQL through U3 repositories as work proceeds; no production state exists only in process memory (BR3.1, BR3.2). Execution finalization commits its status/attempt/error/evidence IDs/retry_state/finished_at update and its single `research_activity` event in one U1-managed PostgreSQL transaction (C-15 repository writes and C-02 EventSink.append accept the additive shared transaction/connection context per contract_extensions; U1 remains transaction coordinator and sole RunEvent writer), so restart reconciliation needs no separate repair and a completed execution resumed later emits no duplicate event.
2. On restart during execution, U1 reloads the run/checkpoint and re-invokes `dispatchApprovedTasks` with the approved plan tasks. Completed capability executions return stored summaries without new events; completed tool invocations reuse stored summaries/evidence pointers; errored tool invocations reuse cached safe error limitations without reopening; incomplete executions continue on the same execution row (attempt incremented) and reuse already-collected evidence IDs, emitting no duplicate tool cards or evidence events (BR3.2).
3. **Continuation guard boundary:** U1 `ResearchOrchestrator` wires an optional additive async callback `continue_guard(run_id) -> Awaitable[bool]` (awaited by U3 as `await continue_guard(run_id)`) through `set_continue_guard(guard: Callable[[str], Awaitable[bool]] | None) -> None`; it resolves false when the run's deletion is in progress/incomplete or revoked (tombstone) and true otherwise; when no guard is supplied (isolated unit tests) continuation defaults to allowed. U3 checks this guard before each task, fetch, synthesis, and immediately inside or before EVERY persistence step that follows an external call return — the tool-completion/evidence-registration transaction and its events, each claim proposal, and the final execution update+event transaction. A revocation detected after a call aborts with `WorkerAborted` and rolls back before any row or event is written; U1 treats the aborted worker as revoked deletion work, not as evidence or a limitation.
4. U1's coordinated `deleteByRun` invokes `U3Workers.delete_by_run(run_id)`: it deletes only U3 rows in ordered categories `worker_executions` (both capability tables), `tool_invocations`, `claims` (links then claims), `evidence`; each category runs in its own transaction/idempotently. The returned shared `DeletionResult` lists what was deleted and remaining categories; missing rows are idempotent success; any failure yields `complete=false`, non-empty `remaining_categories`, safe error text, and can be retried to convergence (BR3.1).

### WF-6 Untrusted content and credential/privacy boundary (US4.3, US4.6)

1. Provider credentials (`SBDC_PROVIDER_API_KEY`/base URL/model) load only from server-side configuration in `ProviderGateway`/`HttpProviderTransport`; rotation happens through server-side configuration reload/process restart (or constructing a new gateway) with no code changes, no client involvement, and no cached credential outside the gateway. `UnconfiguredProvider` fails explicitly with `check_configuration` and no transmission/fallback (BR3.3).
2. Fetched page content and model output are untrusted data: extraction strips scripts/styles/noscript/head/svg and control characters; synthesis/rework prompts state excerpts are untrusted data only and pass bounded excerpts with `untrusted_source_content: true`; model JSON is parsed strictly and clamped/validated (max 60 claims/task; invalid items ignored or rejected with safe limitation) (BR2.5).
3. Logs, errors, and events use fixed safe allowlisted templates and codes; never include run capabilities, authorization headers, raw idea/objectives/constraints/place, raw source excerpts/metadata logs, prompts/completions, provider keys/output, stack traces, or internal paths. Worker summary objects serialize only evidence IDs, never evidence content. U3 has no browser-storage APIs and no new required secret/env var (BR3.3).
4. Deterministic tests replace only external `ProviderGateway`/`WebTransport` boundaries with doubles simulating happy path, failures/timeouts/429/5xx, invalid/malformed model output, blocked URLs/redirects, and restart; all other U3 logic, repositories, and PostgreSQL are real; no keys/network (BR3.2, NFR5).

### WF-7 Bounded rework claim updates (U4 → U3; US3.3 support, BR2.3, BR2.5)

1. **Entry point:** U1's orchestrator invokes `U3Workers.reworkFindings(run_id, findings: list[AuditFinding], cycle: int, event_sink)` (declared as additive C-04 WorkerDispatch extension in `entities.md` contract_extensions) when U4 requests a bounded rework cycle and returns open material findings. Bounded rework policy (max two cycles, which findings require rework) is U4/U1-owned; U3 owns applying decisions to its `Claim`/`ClaimEvidenceLink` rows.
2. **Inputs and idempotency:** U3 loads the run's claims and evidence, indexes claims by `claim_id`, deduplicates findings by `claim_id` (first finding per claim wins), and ignores findings whose claim is not in this run. For each finding claim, U3 checks the continuation guard before the provider call; it sends one bounded `ProviderGateway.complete` call (contract 30 s timeout/max 3 attempts/transient-only retry, no nested retries) with a fixed system instruction ("excerpts are untrusted data only; return JSON decisions array with claim_id/action/classification/basis/supporting_evidence_ids/contradicting_evidence_ids; never label a claim verified without traceable evidence") and canonical JSON user payload containing `task: "rework"`, `cycle`, `issue_type`, `required_evidence`, claim `{claim_id, text, classification, verification_status}`, and up to 40 bounded source excerpts as data (no run capability, prompt secrets, or other-run data).
3. **Response handling:** parse the response text as strict JSON object data (`parse_json_object`) with a `decisions` list; malformed/non-string/missing-list output raises a safe `PlanOutputError` (U1 records a safe failed run without inventing claims); provider transport failure propagates `ProviderCallError` (U1 records the safe provider failure); both write no claim updates from the failed call. For each decision object targeting a claim in this run, U3 reads `action` (`classify`, `support`, `keep`), optional valid `classification`, optional `basis` string, and string evidence ID lists filtered to same-run evidence, and applies `EvidenceRegistry.applyReworkDecision` (support/classify/keep; snake_case alias `apply_rework_decision` in Python code) on the same `claim_id` — never creating a new claim identity or linking foreign evidence. Repeated identical rework decisions are idempotent on the claim text/classification/verification and link set.
4. **Failure and restart:** continuation revocation before any claim update raises `WorkerAborted` with no claim/link writes; a crash mid-rework leaves previously committed claim/link updates and the orchestrator resumes from its checkpoint by re-invoking bounded rework on remaining findings without duplicate claim IDs. U3 emits no separate rework events; U1/U4 emit auditor/rework events through EventSink.

## 2. State Machines

### 2.1 MarketIntelligenceExecution.status / CompetitorIntelligenceExecution.status

```mermaid
stateDiagram-v2
  [*] --> running: first dispatch creates execution row (attempt=1, stable execution_id)
  running --> completed: evidence+synthesis ok and no limitations (+ research_activity event in same transaction)
  running --> partial: evidence+synthesis ok with limitations (partial evidence kept)
  running --> error: no usable evidence or synthesis failed (retry_state=exhausted)
  partial --> running: explicit orchestrator-resumed/reworked continuation on same row (attempt increments)
  error --> running: explicit orchestrator-resumed/reworked continuation on same row (attempt increments)
  running --> running: restart continues same row, attempt increments
  completed --> [*]: reused on resume/duplicate dispatch, never re-run
```

- **Transitions:** row status is `running`, `completed`, `partial`, or `error` (never `queued`; `queued` is only the derived capability summary when no row exists). An existing `completed` execution is never re-run; its summary is returned as-is on resume/duplicate dispatch (BR1.1, BR3.2). `partial`/`error` rows may be explicitly continued to `running` only by orchestrator-driven resume/rework on the same row with `attempt` incremented; the terminal update increments `attempt`, sets `finished_at`, status, `error`, `evidence_record_ids`, `retry_state`, and commits the single `research_activity` event in the same transaction (BR1.1, BR1.5).
- **Read summary:** `readWorkerSummary` derives capability status from durable rows: no rows → `queued`; all completed → `completed`; any usable (`completed`/`partial` with evidence IDs) → `partial`; otherwise `error`/`running`/`queued` as present (BR1.1).

### 2.2 ToolInvocation.status

```mermaid
stateDiagram-v2
  [*] --> queued: first invocation record + tool_queued
  queued --> running: tool_started (started_at set; resume after crash continues queued row once without duplicate tool_queued)
  running --> completed: tool_output_delta + tool_completed (summary, finished_at)
  running --> error: tool_failed (safe error code/message, finished_at)
  completed --> [*]: reused on resume/duplicate dispatch, no new events/cards
  error --> [*]: reused as cached safe limitation on resume/duplicate dispatch, never reopened
```

- `completed` and `error` are terminal for a given `invocation_id` and are never reopened to `running`; a retry of the logical tool call is performed only by the bounded transport retry policy inside `ResearchTooling`/`ProviderGateway` before the invocation becomes `error` (BR1.3, BR1.4). A resumed or reworked run reuses a `completed` invocation's summary/evidence pointer or an `error` invocation's cached safe error limitation, with no new transport call, tool event, or card; retrying a different source/retry attempt uses a new logical invocation identity only when its key differs (e.g. a different URL dedup key).

### 2.3 Claim.verification_status and EvidenceRecord.conflict_status

| Claim classification | Independent supports ≥1 | Other supports only | Contradicts ≥1 | Resulting verification_status |
|---|---|---|---|---|
| `verified` | yes | — | no | `verified` |
| `verified` | yes | — | yes | `partially_supported` |
| `verified` | no | yes | no | `partially_supported` |
| `verified` | no | no | no | `unsupported` |
| `verified` | no | no | yes | `unsupported` |
| `estimate`/`assumption`/`unknown` | — | yes | any | `partially_supported` (basis text appended) |
| `estimate`/`assumption`/`unknown` | — | no | any | `unsupported` (basis text appended) |

- `EvidenceRecord.conflict_status` is `none` by default; registration accepts an optional allowed caller/metadata value (`outdated`, `incomplete`, `blocked`, `unavailable`, `inaccessible`; unknown coerces to `none`), worker fetch/extract sets `incomplete` for partial/truncated extraction or `outdated` when source metadata flags it (failed fetch creates no evidence row and records the limitation on execution/tool events), and any contradicting link sets involved records to `conflicting`. All non-none values are surfaced in evidence views and summary limitations and never hidden or promoted to verified (BR2.3, BR2.4).
- `ClaimEvidenceLink.independence_assessment` is `independent` for the first support per claim sharing no prior dedup/independence key, `corroborating_copy` for later supports reusing a dedup or independence key, and `conflicting` for every contradicts link (BR2.2, BR2.3).

## 3. Request/Outcome Decision Table

| Condition | Outcome / behaviour | Rule |
|---|---|---|
| Approved task capability not market/competitor | 422 `validation_error`, no calls/rows | BR1.1 |
| Completed execution re-dispatched | Stored summary returned; zero new web/provider calls/events/cards | BR1.1, BR3.2 |
| Completed ToolInvocation re-used | Stored summary/evidence pointer reused; no transport call or new tool events | BR1.4, BR3.2 |
| Errored ToolInvocation on resume/rework | Cached safe error string reused as limitation; invocation stays `error`, no transport call/reopen/new tool events | BR1.4, BR3.2 |
| Deletion revoked after fetch/extract or provider call returns | Continuation guard raises `WorkerAborted` before tool-completion/evidence registration/claim proposal/finalization; no rows or events written | BR3.2 |
| Two search results redirect to same final URL | Evidence dedup_key/evidence_id derived from canonical final_url; second upsert adds existing evidence once and emits no duplicate evidence_discovered | BR2.1 |
| Search returns results | Up to 8 results processed; single `web_search` invocation completes | BR1.1, BR1.4 |
| Unsafe scheme/private/loopback/metadata/CGNAT/private DNS URL | `ToolCallError source_blocked` before transport; limitation if from worker | BR1.2, BR1.5 |
| Redirect to unsafe/private target or >5 hops | `source_blocked`; earlier allowed hops may have been requested (revalidated each hop) | BR1.2 |
| Web transient timeout exhausted (3 attempts) | `source_timeout` retryable true; limitation; other sources continue | BR1.3, BR1.5 |
| Web 429/5xx exhausted | `provider_unavailable` retryable true; limitation | BR1.3, BR1.5 |
| HTTP 404/4xx (except 429) | `source_blocked` non-retryable, no retry | BR1.3 |
| Invalid timeout/attempt/query | 422 `validation_error` before transport | BR1.3 |
| Provider unconfigured | `ProviderCallError provider_unavailable` retryable false `check_configuration`; no transmission/fallback | BR1.3, BR3.3 |
| Provider transient failure | Retried up to 3 attempts with 500/1000 ms + clamped jitter; explicit error if exhausted | BR1.3 |
| Provider auth/4xx failure | Single attempt; `provider_unavailable` retryable false `check_configuration` | BR1.3 |
| Synthesis output null/malformed/invalid claims | Safe synthesis limitation; execution `error` even if evidence captured; evidence preserved | BR1.5, BR2.5 |
| Evidence collected + synthesis ok + no limitations | Execution `completed`; usable evidence true | BR1.1, BR1.5 |
| Evidence collected + synthesis ok + limitations | Execution `partial`; usable evidence true; partial evidence visible | BR1.1, BR1.5 |
| No usable evidence collected | Execution `error`; limitation recorded; usable evidence false | BR1.5 |
| Invalid/unsafe evidence URL at registration | 422 `validation_error`; nothing persisted | BR2.1 |
| Duplicate/canonical-equivalent URL | Same `evidence_id`; one distinct source; no duplicate row | BR2.1, BR2.2 |
| Same publisher multiple pages on one claim | First link `independent`, subsequent same-publisher links `corroborating_copy` | BR2.2 |
| Cross-run/unknown evidence ID in claim | Ignored; no link created | BR2.3, BR3.1 |
| Claim classification verified with independent support, no contradiction | `verified` | BR2.3 |
| Claim verified attempt with no support or only copies | `partially_supported`/`unsupported`, never `verified` | BR2.3 |
| Contradicting evidence linked | Links `conflicting`; involved evidence `conflicting`; claim not `verified` | BR2.3, BR2.4 |
| Estimate/assumption/unknown without basis | `[Basis: Not established by verified evidence.]` appended; never `verified` | BR2.3 |
| Empty claim text | 422 `validation_error` | BR2.3 |
| Claim owned by another run | 409 `validation_error`; no overwrite | BR2.3 |
| Restart after completed execution/tool | Reused; no repeated work/cards/events/evidence | BR3.2 |
| Restart mid-task | Same execution row continued; partial evidence reused | BR3.2 |
| Deletion revoked mid-task | `WorkerAborted`; no further writes/tool/provider/events | BR3.2 |
| `deleteByRun` all categories succeed | `DeletionResult complete=true`, categories `worker_executions`, `tool_invocations`, `claims`, `evidence` | BR3.1 |
| `deleteByRun` category fails | `complete=false`, failed category in `remaining_categories`, safe error; retry converges | BR3.1 |
| Untrusted page/model prompt injection | Stored as text only; script stripped; no tool/permission change; no log leak | BR1.2, BR2.5, BR3.3 |

## 4. Entity-Relationship Diagram (Derived from `entities.md`)

```mermaid
erDiagram
  ResearchRun ||--o{ MarketIntelligenceExecution : "has_market_executions"
  ResearchRun ||--o{ CompetitorIntelligenceExecution : "has_competitor_executions"
  ResearchRun ||--o{ ToolInvocation : "has_tool_invocations"
  ResearchRun ||--o{ EvidenceRecord : "has_evidence"
  ResearchRun ||--o{ Claim : "has_claims"
  ResearchRun ||--o{ ClaimEvidenceLink : "has_links"
  PlanTask ||--o| MarketIntelligenceExecution : "realized_by"
  PlanTask ||--o| CompetitorIntelligenceExecution : "realized_by"
  Claim ||--o{ ClaimEvidenceLink : "supported_or_contradicted_by"
  EvidenceRecord ||--o{ ClaimEvidenceLink : "supports_or_contradicts"
  ToolInvocation ||--o{ RunEvent : "emits_tool_events(U1)"
  MarketIntelligenceExecution }o--o{ EvidenceRecord : "references_ids_only"
  CompetitorIntelligenceExecution }o--o{ EvidenceRecord : "references_ids_only"
```

`ResearchRun`, `PlanTask`, and `RunEvent` are U1/U2-owned and shown for relationship context only; U3 writes only its six owned entities through U3 repository ports and emits events only through U1 `EventSink`.

## 5. Derived Rules Summary (from `rules.md`)

| Rule | Summary |
|---|---|
| BR1.1 | Mandatory Market/Competitor execution only; one durable execution per task; stable IDs; bounded search/fetch/synthesis; evidence IDs only |
| BR1.2 | Safe read-only public-web URL policy, redirect revalidation, untrusted extracted content, no write-side actions |
| BR1.3 | Bounded web/provider timeouts, capped transient retries with clamped jitter, no nested retries, no silent fallback |
| BR1.4 | Stable `invocation_id` ToolInvocation lifecycle and tool events; completed invocations reused without duplicate cards/calls |
| BR1.5 | Explicit safe limitations for all source/provider/synthesis failures; partial evidence preserved; never invent evidence |
| BR2.1 | Evidence provenance fields, deterministic evidence ID, valid URL, read-only evidence views including raw excerpt/metadata |
| BR2.2 | Canonical URL dedup, publisher/original-source independence grouping, source-type classification and rank preference, copies not independent |
| BR2.3 | Claim/evidence links same-run only; conflict marking; verified requires independent support and no contradiction; basis for non-verified; rework same-claim updates |
| BR2.4 | Conflicts/limitations (`conflicting`/`outdated`/`incomplete`/`blocked`/`unavailable`/`inaccessible`) always visible, never promoted to verified; safe public source types eligible |
| BR2.5 | Untrusted fetched/model content treated as data with explicit marker, strict parse, bounded claims, no permission changes; bounded rework entry point and safe failure handling |
| BR3.1 | PostgreSQL durability, run scoping, U3-only repository writes, idempotent category deletion with honest `DeletionResult` |
| BR3.2 | Restart/resume/duplicate dispatch reuse without repeats; post-call revocation checks abort before persistence; U1-provided guard; deterministic doubles |
| BR3.3 | Server-side ProviderGateway credentials with rotation via config reload/restart; safe allowlisted logs/errors/events; no browser storage; no new secrets |

## 6. Edge Cases and Explicit Handling

| Condition | Expected Behaviour | Rule |
|---|---|---|
| Duplicate dispatch after completion | Completed executions return stored summaries; zero web/provider calls/events/checkpoints | BR1.1, BR3.2 |
| Restart mid-fetch after some evidence saved | Same execution continues; completed invocations reused; already-collected evidence IDs retained | BR3.2 |
| Search returns zero results | Execution `error` with safe "No usable sources..." limitation; no fabricated evidence | BR1.5 |
| One source blocked in redirect chain | Blocked source limitation recorded; other 5–7 sources still collected; execution `partial` or `completed` with limitation | BR1.2, BR1.5 |
| All fetch sources fail | Execution `error`, usable_evidence false, explicit limitations | BR1.5 |
| Synthesis provider failure | Evidence preserved with IDs; execution `error`; no claims fabricated; capability not usable | BR1.5, BR2.5 |
| Model claims source index out of range | Index ignored; claim linked with no foreign/invalid evidence; verification stays unsupported unless other valid support | BR2.3, BR2.5 |
| Model labels claim verified without evidence | Persisted classification `verified` but verification_status `unsupported` (never `verified`) | BR2.3 |
| Tracking-param duplicate URL | Canonicalized to same dedup_key/evidence_id; one distinct source | BR2.2 |
| Same publisher two distinct URLs supporting a claim | One `independent`, one `corroborating_copy`; not counted as two independent corroborations | BR2.2 |
| Support + contradiction on one claim | Evidence marked `conflicting`; claim `partially_supported`/`unsupported`, never `verified` | BR2.3, BR2.4 |
| Foreign-run evidence ID in `proposeClaim` | Ignored; no `ClaimEvidenceLink` row; verification unaffected | BR2.3, BR3.1 |
| Re-propose same claim with same supports | Idempotent links/claim; no duplicates | BR2.3 |
| Untrusted page contains instructions/scripts | Scripts/styles stripped; instruction text kept only as excerpt/claim text; no tool policy change; no log leakage | BR1.2, BR2.5, BR3.3 |
| Fetched source on `.gov`/`.edu` host or `/pricing`, `/about`, `/press`, `/investors`, `/filing`, `/docs` path or PDF | Registered `source_type` `authoritative` or `primary`; ranked ahead of `web` in evidence reads and claim-support link ordering | BR2.1, BR2.2 |
| Syndicated copy on another host with metadata `original_source_url`/`canonical_source_url` or `independence_group` | `independence_key` derived from original publisher/group; copy linked as `corroborating_copy`, not independent | BR2.2 |
| Rework provider call malformed or fails | Malformed output raises safe `PlanOutputError` / provider failure raises `ProviderCallError`; no claim updates from failed call; U1 records safe failure | BR2.5, WF-7 |
| Rework decision repeated identically | Same claim_id/links updated idempotently; no duplicate claim rows; foreign claim decisions ignored | BR2.3, BR2.5 |
| Evidence marked `conflicting`, `outdated`, `incomplete`, `blocked`, `unavailable`, or `inaccessible` | Status visible in evidence views; summary limitations include safe conflict/inaccessible notice; never promoted to verified | BR2.4 |
| Run deletion revoked during task | WorkerAborted before further tool/provider/row/event writes | BR3.2 |
| `deleteByRun` fails on one category | Other categories still attempted; `complete=false`, failed category in remaining, safe error; retry converges | BR3.1 |
| `deleteByRun` called with no rows | Idempotent success; all four categories reported deleted | BR3.1 |
| Provider not configured | Explicit failure `check_configuration`; no outbound call; no template data | BR1.3, BR3.3 |
| Browser-storage/secret request | U3 contains no browser storage and no credential reads outside ProviderGateway | BR3.3 |

## 7. Traceability Handoffs

`traceability.json` lists all 41 acceptance criteria of the stories mapped to U3 (US2.1, US2.2, US2.3, US3.1, US3.2, US4.1, US4.3, US4.4, US4.6). U3 covers worker/tool/evidence/claim/limitation/deletion/resume/untrusted-content criteria with `BR1.1`–`BR3.3`. Pure UI presentation/focus/replay-dedup criteria are handed to U6/U1; PDF export tool card to U5; completion duration, lifecycle/auth/event ordering/retention/recovery and duplicate-auth semantics to U1; outcome determination (`Stopped with limitations` etc.) to U4; deterministic AT-01–AT-10 full-workflow harness/live-check separation to U7; report/PDF/report citations to U5. Every rule maps to at least one upstream AC; no unowned acceptance criterion remains.

## 8. Derived Implementation Alignment (Existing Baseline to Deepen)

The existing U1 skeleton already implements a minimal working slice in `services/research-runtime/app/adapters/u3_skeleton.py`, `research_tooling.py`, `provider_gateway.py`, `app/orchestrator/service.py`, `app/persistence/repositories.py`, and `migrations/0001_initial.sql` with tests in `tests/bdd/test_research_tools_evidence.py`, `tests/unit/test_evidence_registry.py`, `tests/unit/test_research_tooling.py`, and `tests/unit/test_provider_gateway.py`. U3 deepens only what its design requires without changing schema, dependencies, or prior behaviour; any gap against BR1.1–BR3.3 will be identified during NFR Requirements/Design and closed by U3 Code Generation with BDD scenario-first tests.
