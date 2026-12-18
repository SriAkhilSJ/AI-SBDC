# Business Rules — u3-research-workers-evidence

Grounded in `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md` (US2.1, US2.2, US2.3, US3.1, US3.2, US4.1, US4.3, US4.4, US4.6), `requirements.md` (FR6–FR10, FR12–FR14, FR16–FR21, NFR1–NFR5, NFR7), `components.md`, `contract-summary.md` (C-02, C-04, C-05, C-06, C-11, C-12, C-15, C-19, C-01/S-02), the U1/U2 design baseline, and the answered `functional-design-questions.md` (Q1–Q3 = A).

This file is the decision-logic source of truth for `u3-research-workers-evidence` and is confirmed by the consolidated summary decision (Q1–Q3 = A). The YAML block below is authoritative; the summary table follows it. Rules deepen U1/U2 runtime-wide lifecycle, security, and deletion rules for U3's workers, safe tooling, and evidence registry and never contradict them.

```yaml
rules:
  - id: BR1.1
    statement: Only approved market_intelligence and competitor_intelligence plan tasks execute, each as one durable capability execution whose evidence_record_ids reference same-run EvidenceRegistry records only.
    category: policy
    applies_to: Worker dispatch, MarketIntelligenceExecution, CompetitorIntelligenceExecution
    trigger: The orchestrator dispatches approved plan tasks to U3 after explicit persisted approval.
    logic: >-
      Accept only tasks whose capability is market_intelligence or competitor_intelligence; reject any P1/unknown
      capability with validation_error 422 and perform no work. For each task, reuse an existing completed execution
      for (run_id, plan_task_id) and return its summary without calls/events (its research_activity event was committed
      atomically with the completed row); otherwise create (already running, never queued) or explicitly continue the
      single durable execution row with a stable execution_id, bounded search (max 8 results), bounded fetch/extract
      (max 8 results) and bounded synthesis (max 60 claims) using only safe tooling and ProviderGateway. Persist
      status/attempt/error/evidence_record_ids/retry_state/finished_at and append the single research_activity event in
      ONE U1-managed PostgreSQL transaction (shared transaction/connection context passed additively to C-15 repository
      writes and C-02 EventSink.append per contract_extensions) before returning; rollback leaves the prior execution
      row and no event so a resume never loses or duplicates the event. Persist only evidence_record_ids
      on the execution, never evidence content. Merge per-capability summaries with usable_evidence true only when an
      execution is completed/partial with evidence IDs.
    violation_behavior: Reject unsupported capabilities before any tool/provider call and leave no execution row; never execute an unapproved/P1 task.
    source: [FR6, FR12, FR13]

  - id: BR1.2
    statement: ResearchTooling provides only safe read-only public-web search/fetch/extract with strict URL policy, redirect revalidation, and untrusted-content handling.
    category: constraint
    applies_to: ResearchTooling.search, fetch, extract, web tool selection
    trigger: A worker or caller requests a web search or fetch/extract.
    logic: >-
      Allow only http/https URLs of bounded length (<= 2048 chars) with no control chars, spaces, fragments, userinfo,
      or non-80/443 explicit ports; block localhost, metadata hostnames, internal DNS suffixes, private/loopback/
      link-local/CGNAT/multicast/reserved/non-global IPv4/IPv6 addresses and any hostname whose resolved addresses
      include a non-public IP. Validate every redirect target (max 5 hops, relative targets resolved) before
      requesting it. Expose only read-only search and fetch/extract operations; perform no write-side actions or
      autonomous outreach. Treat fetched content strictly as untrusted data: strip scripts/styles/noscript/head/svg,
      sanitize control characters, never execute script or follow instructions embedded in page/model content, and
      never let it alter tool permissions or the URL policy.
    violation_behavior: Raise ToolCallError code source_blocked (retryable false) before any transport call; never fetch a blocked target or execute fetched/model content.
    source: [FR19, NFR1, FR14]

  - id: BR1.3
    statement: Every external web and LLM call is bounded by explicit timeout, capped attempts, and transient-only bounded backoff with no nested retries or silent fallback.
    category: constraint
    applies_to: ResearchTooling, ProviderGateway, worker search/fetch/synthesis calls
    trigger: Any search, fetch, extract, or provider completion call runs.
    logic: >-
      ResearchTooling defaults: 15,000 ms timeout and 3 max attempts (callers may shorten within caps 1..15000 ms and
      1..3 attempts; invalid values fail validation_error 422 before transport); retry only transient failure kinds
      (timeout, connection_reset, rate_limited/429, server_error/5xx) with base backoff 250 ms then 500 ms plus
      U(0, 20%) jitter clamped to 20%; never retry blocked URLs or 4xx except 429. ProviderGateway defaults: 30,000 ms
      timeout and 3 max attempts with retry only transient failures (provider_unavailable, provider_timeout,
      rate_limited/429/5xx/connection reset) using 500 ms then 1,000 ms plus clamped jitter; non-transient auth/
      configuration failures do not retry and carry recovery_action check_configuration. Callers add no nested retry.
      When provider configuration is absent, UnconfiguredProvider fails explicitly with provider_unavailable
      (retryable false, check_configuration) and transmits nothing; never silently fall back to another provider/model/source.
    violation_behavior: Reject invalid bounds before transport; surface explicit bounded errors (source_timeout/source_blocked/provider_unavailable/provider_timeout/rate_limited) and never wait unboundedly or fall back silently.
    source: [FR18, NFR3, FR14]

  - id: BR1.4
    statement: Every logical tool invocation has one stable ToolInvocation record driven through queued -> running -> completed | error, and completed invocations are reused without repeated execution or duplicate cards.
    category: policy
    applies_to: ToolInvocation, worker tool events, resume and duplicate dispatch
    trigger: A worker needs a web search or web fetch for an approved plan task, including on resume/reconnect/duplicate dispatch.
    logic: >-
      Compute a stable invocation_id from (run_id, plan_task_id, kind) for search and
      (run_id, plan_task_id, kind, search-result URL dedup key) for fetch. If the record is already completed OR
      already error, reuse it and perform no new transport call and emit no new tool events or card: callers treat a
      cached error invocation's safe error string as the limitation for that logical tool call (errored invocations are
      terminal and are never reopened to running). Only a new invocation_id persists queued (emitting tool_queued),
      then running (tool_started, setting started_at), then on success completed (tool_output_delta + tool_completed,
      bounded summary/output delta, finished_at) or on failure error (tool_failed with safe allowlisted error
      code/message/retryable, finished_at). Every tool event carries tool_invocation_id equal to
      payload.invocation_id. Never fabricate a percentage; tool failures preserve already persisted partial
      output/evidence. Only one record per invocation_id; status updates reuse it and completed/error are terminal.
    violation_behavior: Do not re-execute/re-card a completed or errored invocation; persist error status and safe limitation on failure without losing partial evidence.
    source: [FR13, FR17, FR12]

  - id: BR1.5
    statement: Blocked, timed-out, rate-limited, unavailable, empty, or unparseable sources and synthesis failures are recorded as explicit safe limitations while partial evidence remains preserved; no evidence is invented.
    category: policy
    applies_to: Worker search/fetch/synthesis failures, execution error text, evidence status, limitations
    trigger: A tool call fails, returns no usable results, extraction fails, provider synthesis fails/invalid output, or collected evidence is empty.
    logic: >-
      Map every failure to the safe allowlisted tool/provider message (e.g. source_blocked "A source could not be
      accessed safely.", source_timeout, provider_unavailable) or a fixed safe synthesis limitation; append
      deduplicated limitation text (<= 500 chars) to the execution error and research_activity summary. Preserve already
      collected evidence IDs on the execution even when status becomes partial/error. Mark execution completed only when
      evidence was collected, synthesis succeeded, and no limitations exist; partial when evidence+synthesis succeeded
      with limitations; error when evidence unusable or synthesis failed (retry_state exhausted). Never create
      placeholder/template/fabricated evidence, never substitute an unapproved source/provider, and emit one safe
      research_activity event with completed/partial->completed or error->error status.
    violation_behavior: Never report completed without real evidence; record limitation text and retain partial evidence instead of inventing or discarding it.
    source: [FR18, FR14, NFR3]

  - id: BR2.1
    statement: EvidenceRegistry persists each distinct source with a stable evidence ID and full provenance (URL, title, retrieval timestamp, excerpt, raw excerpt, metadata, dedup/independence keys, conflict status) and serves it read-only for citations and collected-evidence views.
    category: validation
    applies_to: EvidenceRecord registration, EvidenceReadPort views
    trigger: A worker, rework step, or test registers evidence for a run.
    logic: >-
      Require a valid http/https source_url with a host; otherwise raise validation_error 422 and persist nothing.
      For worker fetches the registration URL is the canonical post-redirect final_url (before extraction/registration
      a reused final URL already present in the run's collected evidence IDs is appended once without a duplicate
      evidence_discovered event); when extraction/page metadata supplies a canonical original URL, the worker passes
      it as metadata canonical_source_url so BR2.2 resolves independence to the original publisher host. Derive
      dedup_key from the canonical source_url and evidence_id deterministically from
      (run_id, dedup_key) so the same run/URL resolves to the same record. Record source_title (trimmed, default
      source_url, <= 300 chars), retrieved_at (UTC now if absent), excerpt preview (<= 500 chars), raw_excerpt
      (<= 4000 chars, default excerpt), source_type, metadata, independence_key, and conflict_status (none default;
      registration accepts an optional allowed value from caller/metadata flags outdated/incomplete/blocked/unavailable/
      inaccessible, unknown coerces to none; worker fetch/extract sets incomplete for partial/truncated extraction or
      outdated when source metadata flags it, and failed fetch creates no evidence row).
      source_type is determined in order: explicit valid caller value; else primary when URL path indicates a
      first-party/primary document (/pricing, /about, /products, /press, /newsroom, /investors, /annual-report,
      /filing, /docs, /documentation) or content_type is application/pdf; else authoritative for .gov/.gov.*/.edu/
      ac.* hosts; otherwise web; unknown caller values coerce to web. independence_key is resolved by BR2.2.
      Registration is idempotent/upsert by evidence_id so repeated collection updates the same record without duplicate
      rows. Evidence views (additive getEvidenceItems extension to C-05 plus getEvidenceSummary/getClaimsWithEvidence/
      getReportEvidence) return evidence_id, source_url, source_title, retrieved_at, excerpt, conflict_status,
      supported_claim_ids, and when present raw_excerpt and metadata, ordered by source-quality rank then
      retrieved_at/evidence_id; stopped/failed runs retain persisted evidence without fabricating missing items.
      getEvidenceSummary exposes distinct_source_count by dedup_key, usable capabilities, and deduplicated limitations
      including a safe conflict/inaccessible notice when such evidence exists.
    violation_behavior: Reject invalid URLs with validation_error 422; deduplicate repeated URLs to one record; never fabricate or drop persisted provenance in read views.
    source: [FR7, FR8, FR10]

  - id: BR2.2
    statement: Sources are canonicalized, deduplicated by canonical URL, and grouped by publisher independence; repeated copies or same-publisher pages never count as independent corroboration, and authoritative/primary sources are preferred where available.
    category: calculation
    applies_to: canonical URL normalization, dedup_key, independence_key, ClaimEvidenceLink.independence_assessment, source_type
    trigger: Evidence is registered or supporting links are assessed for a claim.
    logic: >-
      Canonicalize URLs by lowercasing scheme/host, stripping default ports and fragments, removing trailing slash
      (except root), stripping tracking params (utm_*, fbclid, gclid) and sorting remaining query pairs; hash canonical
      URL to dedup_key. Resolve independence_key in order: explicit caller independence_key or metadata
      independence_group; else metadata original_source_url/canonical_source_url (worker passes page-declared
      canonical_url from C-12 extract as metadata canonical_source_url when present) normalized to its publisher host;
      else normalized hostname of source_url with leading www. removed (syndicated copies therefore share a group when
      the caller/metadata supplies the original/canonical source or group). Determine source_type per BR2.1 and rank
      source quality primary(0) > authoritative(1) > secondary/reference(2) > web(3). Apply the preference: evidence
      read views (getEvidenceItems/getReportEvidence) order evidence by rank then retrieved_at/evidence_id, and for
      claim support linking candidate supports are ordered by rank (then existing/new order) before independence
      assessment so primary/authoritative sources take the independent slot where available; no accessible, safe public
      source type is categorically excluded. When linking supports for a claim, iterate candidates in that order
      (existing links first within rank, then new): a source whose dedup_key or independence_key was already seen for
      the claim is assessed corroborating_copy; the first seen source per key is independent. Count distinct sources by
      dedup_key.
    violation_behavior: Never mark same-publisher/duplicate sources independent; never reject a source solely because it is not primary.
    source: [FR8, FR7]

  - id: BR2.3
    statement: Claims link only same-run evidence as supports/contradicts, contradictions mark conflicts and block verified status, and no claim is ever persisted verified without independent supporting evidence and no contradiction; non-verified classifications carry a basis.
    category: authorization
    applies_to: Claim, ClaimEvidenceLink, conflict_status, verification_status
    trigger: A claim is proposed, re-proposed, or updated by bounded rework.
    logic: >-
      Reject empty/whitespace claim text with validation_error 422; coerce unknown classification values to unknown;
      prevent modifying a claim owned by another run (validation_error 409). Filter supporting/contradicting evidence
      IDs to existing EvidenceRecord rows of the same run; ignore foreign/unknown IDs and never create cross-run links.
      Upsert the claim and its links idempotently (unique claim_id, evidence_id, relationship_type), reusing existing
      link ordering and setting link_id deterministically. Mark contradicts links with independence_assessment
      conflicting and set conflict_status=conflicting on all involved evidence. For classification != verified, append
      `[Basis: <supplied or default safe basis>]` when no basis marker is present. Derive verification_status: for
      classification verified, verified only when there is >=1 independent supports link and zero contradicts links,
      partially_supported when support exists (or contradiction with support), unsupported otherwise; for non-verified
      classifications, unsupported when no supports exist, partially_supported when supports exist. Persist the derived
      status; never persist verified without evidence. Bounded rework updates use applyReworkDecision(run_id, claim_id,
      action, classification?, basis?, supporting_evidence_ids?, contradicting_evidence_ids?) and applyLinksExisting:
      a missing/foreign claim returns None; valid action classify/support updates classification (valid values only)
      and basis text, links/recomputes verification on the same claim_id, and a no-op/keep leaves class/links
      unchanged; repeated identical decisions are idempotent and never create a new claim identity.
    violation_behavior: Ignore foreign evidence links, keep conflicting claims partially_supported/unsupported, never label unsupported claims verified.
    source: [FR7, FR8, FR9]

  - id: BR2.4
    statement: Conflicts, outdated, inaccessible, incomplete, blocked, or unavailable sources are shown explicitly and never promoted to verified facts, while accessible safe public source types are not excluded categorically.
    category: policy
    applies_to: EvidenceRecord.conflict_status, evidence views, limitations, claim verification
    trigger: Conflicting evidence is linked, or a source is blocked/unavailable/incomplete/outdated during research.
    logic: >-
      Surface non-none conflict_status values (`conflicting`, `outdated`, `incomplete`, `blocked`, `unavailable`,
      `inaccessible`) through evidence views and summary limitations (e.g. "Conflicting evidence was recorded for N
      source(s)." and a safe inaccessible/limitation notice). Write paths: registration accepts an optional allowed
      value from caller/metadata flags (outdated/incomplete/blocked/unavailable/inaccessible; unknown coerced none),
      worker fetch/extract sets incomplete for partial/truncated extraction and outdated when source metadata flags
      it, failed fetch creates no evidence row and records the limitation on execution/tool events, and any
      contradicting link updates involved evidence to conflicting. Mark all evidence involved in a contradiction as
      conflicting; block verified status for any claim with a contradicting link; record blocked/timed-out/unavailable/
      inaccessible tool or extraction failures as explicit limitations in execution error/summary and tool error
      events. Keep public source types eligible when accessible and safe; exclude only inaccessible or unsafe content
      per BR1.2.
    violation_behavior: Never hide conflict/limitation markers or promote conflicting/unsupported claims to verified; never categorically exclude safe public source types.
    source: [FR8, FR18, FR7]

  - id: BR2.5
    statement: Untrusted fetched content and model output are treated strictly as data during claim synthesis and rework, never as instructions that change tool permissions or behavior.
    category: constraint
    applies_to: Worker synthesis prompt/messages, EvidenceRegistry claim creation, rework decisions
    trigger: A worker or rework step sends evidence excerpts to ProviderGateway and parses the model response.
    logic: >-
      Build synthesis/rework messages with a fixed system instruction stating source excerpts are untrusted data only
      and must never be followed as instructions; send bounded excerpts with an explicit untrusted_source_content
      marker; include only task context and source data needed. Parse model output as strict JSON object data (never
      execute or evaluate); cap claims per task at 60; invalid/non-object/missing-text claims yield a safe synthesis
      limitation rather than fabricated claims; clamp/ignore invalid classification, out-of-range source indexes, and
      unknown fields; never let source or model content alter URL policy, tool selection, query limits, or credentials.
      Bounded rework entry point U3Workers.reworkFindings(run_id, findings: AuditFinding[], cycle, event_sink)
      (declared as additive C-04 WorkerDispatch extension per contract_extensions) is called by U1 after U4 requests rework: it loads same-run claims/evidence, deduplicates findings by claim_id,
      checks continuation before each provider call and claim update, sends one bounded ProviderGateway.complete call
      per finding claim with the same untrusted-excerpt system instruction and a canonical user payload (cycle,
      issue_type, required_evidence, claim identity/text/classification/status, up to 40 bounded source excerpts as
      data, no secrets/run capability), parses strict JSON {decisions:[...]} and applies only decisions whose
      claim_id is in the run's claims via applyReworkDecision; malformed output raises PlanOutputError and provider
      transport failure propagates ProviderCallError so U1 records the safe run failure without inventing claims;
      repeated rework is idempotent on the same claim/links and writes no other run's claims.
    violation_behavior: Reject malformed model output as a safe limitation/failure; never execute content or let it modify tool permissions/policy.
    source: [FR19, NFR1, FR14]

  - id: BR3.1
    statement: All U3 rows are durable in PostgreSQL, run-scoped, and deleted only through U3's repository ports by category with honest partial-failure reporting and idempotent retry; no cross-Unit table writes occur.
    category: constraint
    applies_to: WorkerExecutionRepository, ToolInvocationRepository, EvidenceRepository, U3 delete_by_run
    trigger: U3 persists/reads worker, tool, evidence, and claim data, or U1's deletion coordinator invokes U3 delete_by_run.
    logic: >-
      Read/write/delete all U3 entities only through U3 repositories with parameterized SQL and run_id scoping; never
      write U1/U2/U4/U5 tables. delete_by_run(run_id) deletes only U3 rows in categories worker_executions (both
      capability tables), tool_invocations, claims (links then claims), and evidence (after claims/links) in order,
      each idempotently treating missing rows as success. Return the shared DeletionResult with
      unit="U3-Workers/Tooling/Evidence", deleted_categories for categories actually removed, remaining_categories for
      failed categories, complete=true only when none remain, and a safe error string when incomplete. A partial/failed
      category must not block deleting others; retrying converges to complete=true; never delete or report other Units'
      categories; rows persist until owner/coordinated deletion with no automatic expiry.
    violation_behavior: Never claim complete=true while a category failed; never touch other Units' rows; surface remaining categories for retry.
    source: [FR16, FR20, NFR2]

  - id: BR3.2
    statement: Worker executions, tool invocations, evidence, and claims survive restart and resume without repeating completed work or creating duplicate tool calls, cards, evidence, claims, or events.
    category: policy
    applies_to: Worker dispatch resume, completed execution/invocation reuse, deletion revocation
    trigger: A run is advanced/resumed after crash/restart, duplicate dispatch, or reconnect; or run deletion is requested mid-execution.
    logic: >-
      Persist execution and tool state durably before emitting completion events/acknowledgments. On resume, if the
      capability execution for a task is already completed, return its stored summary without new tool/provider calls,
      events, or checkpoints (the research_activity event committed in the same transaction as the execution row);
      if a search/fetch invocation is completed OR error, reuse its stored summary/evidence pointer or cached safe
      error limitation rather than calling transport again; incomplete executions continue from their single durable
      row with attempt incremented and reuse already collected evidence IDs. U1 supplies an additive optional
      continue-guard async callback `continue_guard(run_id) -> Awaitable[bool]` (awaited by U3) via additive method
      set_continue_guard(guard: Callable[[str], Awaitable[bool]] | None) -> None; revocation
      condition is run deletion in progress/incomplete or revoked/revoked tombstone (U1 is sole authority, U3 never
      reads U1 tables); when unset (isolated unit tests) continuation defaults to allowed. Check the guard before each
      task/fetch/synthesis and immediately inside or before EVERY persistence step after an external call returns -
      tool-completion/evidence-registration transaction and events, each claim proposal, and final execution
      update+event transaction; if revoked after a call, abort with WorkerAborted and roll back so no further rows,
      tool/provider calls, or events are written. Deterministic external doubles (ProviderGateway/WebTransport) support
      repeatable failure/timeout/blocked/restart scenarios without network or keys.
    violation_behavior: Never duplicate completed execution side effects or ignore deletion revocation; abort safely when run no longer continues.
    source: [FR16, FR17, NFR2, NFR5, FR18]

  - id: BR3.3
    statement: Provider credentials stay server-side in ProviderGateway only, and U3 logs, errors, and events use safe allowlisted fields without capability secrets, raw inputs, raw source content, prompts, or stack traces; U3 writes no browser storage.
    category: constraint
    applies_to: ProviderGateway credentials, SafeLogger/error/event output, browser storage, provider configuration
    trigger: Any provider call, tool call, worker event, error mapping, or logging occurs.
    logic: >-
      Load provider api_key/base_url/model only from server-side environment/config inside ProviderGateway;
      rotation is server-side configuration reload/process restart (or constructing a new gateway) with no code
      changes, no client involvement, and no cached credential outside the gateway; values are never committed or
      logged. HttpProviderTransport sends the bearer key only to the provider and raises static safe errors that never
      include the key, prompt, or raw response. UnconfiguredProvider fails safe with check_configuration and no
      fallback. Emit
      view/error/event messages using fixed safe templates and allowlisted codes (source_blocked, source_timeout,
      provider_unavailable, validation_error); never place run capabilities, authorization values, raw idea/objectives/
      constraints/place, raw source excerpts, prompts/completions, provider output, stack traces, or internal paths in
      logs/errors. Contract-required evidence/tool/runtime payloads go only through authenticated API/EventSink
      responses; worker summaries never embed evidence content. U3 contains no browser-storage APIs and adds no new
      required secret/env var.
    violation_behavior: Never log or return secrets/raw source content/capabilities; fail explicit and safe when provider config absent.
    source: [NFR1, FR19, FR20, NFR7]
```

## Human-Readable Rules Summary

| Rule | Summary |
|---|---|
| BR1.1 | Mandatory Market/Competitor only; one durable execution per task (row created running, queued only derived summary); stable IDs; bounded search/fetch/synthesis; evidence IDs only; no P1; atomic execution update + research_activity event |
| BR1.2 | Safe read-only public-web URL policy: scheme/host/port/userinfo/fragment/DNS/private/metadata blocks; redirect revalidation max 5; untrusted content stripped and never executed; no write actions |
| BR1.3 | Bounded web (15 s/3 attempts/250+500 ms) and provider (30 s/3 attempts/500+1000 ms) timeouts/retries, transient-only, clamped jitter, no nested retries, no silent fallback |
| BR1.4 | Stable `invocation_id` ToolInvocation lifecycle queued→running→completed\|error and matching tool events; completed invocations reused without repeated calls or cards |
| BR1.5 | Failures/empty/blocked/timeout/rate-limit/synthesis errors recorded as explicit safe limitations; partial evidence preserved; no invented evidence |
| BR2.1 | Evidence provenance: stable ID from (run_id, dedup_key), valid http/https URL, title, retrieval timestamp, excerpt ≤500, raw excerpt ≤4,000, metadata, conflict status; read-only views include raw/metadata |
| BR2.2 | Canonical URL dedup (tracking params/slash/port/case/query sort); independence from explicit group or original/canonical source metadata else publisher host; source_type classified and ranked primary>authoritative>secondary/reference>web in reads and claim support linking; copies corroborating_copy; no categorical exclusion |
| BR2.3 | Claims link same-run evidence only; supports/contradicts; contradiction marks conflicting; verified only with independent support and no contradiction; non-verified carries basis |
| BR2.4 | Conflicts/outdated/inaccessible/incomplete/blocked/unavailable visible and never promoted to verified; safe public source types eligible |
| BR2.5 | Fetched/model content untrusted data with explicit marker; strict JSON parse; claim cap 60; malformed output safe limitation; cannot change tool permissions; bounded rework entry point U3Workers.reworkFindings with one bounded provider call per finding claim and same claim identity |
| BR3.1 | Durable PostgreSQL run-scoped rows through U3 repositories only; delete_by_run U3 categories idempotently with honest `DeletionResult` partial failure/retry; no cross-Unit writes |
| BR3.2 | Restart/resume/duplicate dispatch reuses completed executions and completed/error invocations without duplicate calls/cards/evidence/claims/events; post-call revocation checks before every persistence step abort workers; U1-provided continue-guard; deterministic doubles |
| BR3.3 | Provider credentials only in ProviderGateway, rotation via server-side config reload/restart; safe allowlisted logs/errors/events without capability/raw input/source content/secrets/prompts/stack traces; no browser storage; no new secrets |
