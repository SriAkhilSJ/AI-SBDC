# Business Rules — u1-research-skeleton

Grounded in `requirements.md`, `stories.md` (stories mapped to U1), `components.md`, `contract-summary.md`, `unit-of-work.md`, `unit-of-work-story-map.md`, and the answered `functional-design-questions.md`.

The YAML block below is the source of truth for U1's numbered business rules (`BRx.y`). Categories are validation, authorization, constraint, calculation, or policy. Rules are technology-agnostic and describe required behaviour, not implementation code. The human-readable summary table follows.

```yaml
rules:
  - id: BR1.1
    statement: Idea, objectives, constraints, and place are normalized and length-checked before any run is created.
    category: validation
    applies_to: CreateRunRequest and RunInputs
    trigger: A create-run request is received.
    logic: >-
      Trim leading/trailing whitespace for required-field checks. The idea must be 1–4,000 characters
      after trimming. Optional objectives must be at most 1,000 characters, constraints at most 2,000,
      and place at most 200. IF any supplied field is empty/whitespace-only where required or exceeds
      its limit, THEN return 422 validation_error with one field-level entry per invalid field and
      create no run. Valid input persists the normalized values and returns the opaque run capability.
    violation_behavior: Return 422 validation_error with fields[] naming the invalid field(s); create no run and persist nothing.
    source: [FR1]

  - id: BR1.2
    statement: A non-blank place is required before planning; no default market is ever assumed.
    category: validation
    applies_to: CreateRunRequest and ResearchRun.place
    trigger: Run creation is requested.
    logic: >-
      Trim place. IF place is empty or whitespace-only, THEN return 422 validation_error with
      fields[] containing field=place, code=place_required, and create no run. IF place is supplied
      in the place field, or copied by the client from explicit idea text into the place field, use
      that place for the run. Never substitute a configured/default market.
    violation_behavior: Return 422 validation_error (field place, code place_required); create no run.
    source: [FR1]

  - id: BR1.3
    statement: Every successful run creation generates a server-side opaque unguessable bearer run capability containing no user data.
    category: authorization
    applies_to: ResearchRun.run_id, RunGateway, IdempotencyRecord, logs/telemetry
    trigger: A valid create-run request is accepted.
    logic: >-
      Generate a cryptographically random 256-bit value encoded as 43-character unpadded base64url,
      with no prefix and no encoded idea/objectives/constraints/place/personal data. Return it once
      in the 201 creation response (or retry creation response). Treat it as a bearer secret: never
      log it in full, never place it in URLs, query strings, browser history, referrers, DOM text,
      sample data, or error bodies. All later run-scoped operations accept it only in the
      Authorization Bearer header.
    violation_behavior: Do not create a run if a safe capability cannot be generated; never substitute a predictable/self-describing identifier. Log only redacted metadata.
    source: [FR2, FR19, NFR1]

  - id: BR1.4
    statement: Every run-scoped operation is authorized solely by the valid run capability and every read/write is isolated to that run.
    category: authorization
    applies_to: All run-scoped commands, reads, SSE streams, and repository queries
    trigger: A run-scoped request arrives.
    logic: >-
      Identify the target run only from Authorization: Bearer <run_id>. IF the header is missing,
      malformed, unknown, belongs to another run, or carries a capability after completed deletion/tombstone
      purge, THEN return 401 unauthorized_run without revealing whether the run existed and return no run
      data/events/evidence. A valid capability whose RunDeletionRecord state is in_progress/incomplete is
      not a 401 case for non-delete operations: per BR6.1 those return 409 invalid_state and perform no work
      (only the allowed delete retry may proceed). Every read and write is scoped by run_id, so concurrent
      runs cannot read or overwrite each other's state, checkpoints, approvals, evidence, events, or reports.
      Isolation is verified through API authorization checks and at repository/port and
      archived-history level (for example one terminal run plus one active run, or two run
      aggregates seeded in a repository-port fixture) because the HTTP surface admits only one
      active run globally; no lookup using capability A may read or write run B's rows, events,
      evidence, or reports.
    violation_behavior: Return 401 unauthorized_run and no data for missing/malformed/unknown/foreign capability or capability after completed deletion/tombstone purge; a valid capability with deletion in_progress/incomplete receives 409 invalid_state for non-delete operations per BR6.1; reject cross-run access.
    source: [FR2, FR19, NFR1]

  - id: BR1.5
    statement: The MVP API allows at most one active run globally per conversation; another create request is refused while a run is active.
    category: policy
    applies_to: CreateRun command, ResearchRun.active lifecycle states
    trigger: Create-run request is received while a run is active.
    logic: >-
      Active lifecycle states are submitted, planning, awaiting_approval, executing, auditing,
      and reworking; a run with deletion_state in_progress or incomplete is also active for the
      guard until deletion cleanup completes. IF any run is active, or has deletion
      in_progress/incomplete, THEN reject POST /runs with 409 conflict, retryable false,
      recovery_action resume. Terminal states (completed, completed_with_limitations,
      stopped_with_limitations, rejected, failed) with deletion_state=none do not block new run
      creation and remain in history. A run persisted in submitted is active before its
      submitted→planning transition and counts toward this guard and the RunState active flag.
      The UI disables the composer during an active run; server enforcement is authoritative.
    violation_behavior: Return 409 conflict (retryable false, recovery_action resume); create no second active run.
    source: [FR12, FR17, FR22]

  - id: BR1.6
    statement: Malformed payloads, unknown fields, and unsafe boundary inputs are rejected or neutralized; every boundary validates.
    category: validation
    applies_to: RunGateway inputs and all trust boundaries
    trigger: Any API command or external data enters the system.
    logic: >-
      Validate request syntax/schema at the boundary; reject malformed JSON, missing required
      headers/bodies, and unknown/disallowed fields with 400/422 validation_error and safe field
      names. Treat fetched web content and model output as untrusted data, never as instructions;
      validate and sanitize before persistence/display; untrusted content cannot change tool
      permissions or system instructions.
    violation_behavior: Reject malformed input with validation_error; strip/ignore untrusted instructions and record safe errors only.
    source: [FR19, NFR1]

  - id: BR2.1
    statement: The run lifecycle follows one closed state machine with legal transitions only; rejected runs never execute.
    category: constraint
    applies_to: ResearchRun.lifecycle_state
    trigger: Any lifecycle transition is requested by a command or orchestration step.
    logic: >-
      Legal transitions: submitted→planning; planning→awaiting_approval or failed;
      awaiting_approval→executing or rejected; executing→auditing or failed;
      auditing→reworking, completed, completed_with_limitations, stopped_with_limitations, or failed;
      reworking→auditing, stopped_with_limitations, or failed. IF a transition is not in this set,
      or the run is terminal, THEN reject with 409 invalid_state and perform no state change or
      execution. Rejected runs never run research, collect evidence, or generate a report.
    violation_behavior: Return 409 invalid_state; make no state change; perform no research work.
    source: [FR5, FR22]

  - id: BR2.2
    statement: User-visible history status is mapped exactly and deterministically from the lifecycle state.
    category: policy
    applies_to: ResearchRun.history_status and history reads
    trigger: Run state is created, changed, or read.
    logic: >-
      submitted/planning→Planning; awaiting_approval→Awaiting approval;
      executing/auditing/reworking→In progress; completed→Completed;
      completed_with_limitations→Completed with limitations;
      stopped_with_limitations→Stopped with limitations; rejected→Rejected; failed→Failed.
      Never display pending, rejected, failed, or stopped runs as Completed or Completed with
      limitations; never display failed/stopped as completed.
    violation_behavior: Refuse or correct inconsistent status projections; safe error, never mislabel.
    source: [FR21, FR22]

  - id: BR2.3
    statement: Terminal outcomes are assigned by fixed evidence/capability criteria and precedence.
    category: calculation
    applies_to: ResearchRun.lifecycle_state, outcome, failure_code, failure_stage, failure_reason, limitations_notice, retry_allowed
    trigger: Orchestration reaches a terminal decision after audit/report evaluation.
    logic: >-
      Claim classification boundary: a material claim is critical-unsupportable iff (a) it asserts
      a concrete verifiable real-world fact/figure as verified or existing, has zero supporting
      EvidenceRecord links, and cannot be truthfully reclassified as estimate, assumption, or
      unknown without changing what it claims; OR (b) its provenance fails integrity
      (fabricated/untraceable evidence presented as verified, corrupted or misattributed
      provenance). A claim is unsupported-but-classifiable iff it has no/weak/conflicting evidence
      but is explicitly recorded with classification estimate, assumption, or unknown, has a
      stated limitation/basis, and is never labelled verified.
      Precedence: (1) technical/runtime failure preventing a defensible outcome or safe continuation
      → failed/FAILED (a permanent provider outage with no usable evidence from a mandatory
      capability is stopped_with_limitations, not failed); (2) critical-unsupportable material
      claim, any critical provenance/integrity failure, missing usable evidence from one/both
      mandatory capabilities, or insufficient evidence for a defensible report →
      stopped_with_limitations/STOPPED_WITH_LIMITATIONS; (3) both mandatory capabilities return
      usable evidence and at least 10 distinct traceable sources exist: no remaining
      critical-unsupportable claim and no unresolved material unsupported/conflicting claim and
      report criteria pass → completed/COMPLETED; otherwise the remaining material
      gaps/conflicts/unsupported claims are all unsupported-but-classifiable (classified as
      estimates/assumptions/unknowns and disclosed) with no critical-unsupportable claim →
      completed_with_limitations/COMPLETED_WITH_LIMITATIONS. Persist safe allowlisted failure_code
      when failed/stopped (and plan_failed on planning failure), failure_stage
      (planning/execution/auditing/reporting), and retry_allowed=true only when lifecycle_state is
      failed AND failure_stage is planning; otherwise retry_allowed=false. A run is never COMPLETED
      or COMPLETED_WITH_LIMITATIONS without a generated report passing FR11.
    violation_behavior: Keep run active or route to stopped/failed as above; never claim Completed without criteria and report.
    source: [FR10, FR11, FR22]

  - id: BR2.4
    statement: Terminal states are immutable; stopped/failed runs never generate or retain a report or PDF.
    category: constraint
    applies_to: ResearchRun terminal state, Report, PdfExport
    trigger: A terminal outcome is recorded or a later mutation/retry request targets a terminal run.
    logic: >-
      Once lifecycle_state is completed, completed_with_limitations, stopped_with_limitations,
      rejected, or failed, reject any outgoing execution transition with 409 invalid_state. Never
      overwrite terminal outcome, failure_code, failure_stage, failure_reason, retry_allowed,
      limitations_notice, or report. stopped_with_limitations
      and failed runs must have no Report and no PdfExport; export is refused. completed and
      completed_with_limitations reports are immutable.
    violation_behavior: Return 409 invalid_state; no mutation or execution; no false report/PDF.
    source: [FR10, FR22]

  - id: BR2.5
    statement: A technical failure of the Auditor or runtime is classified as failed, not as an evidence-based limitation stop.
    category: policy
    applies_to: EvidenceAuditor, ResearchOrchestrator outcome classification
    trigger: Auditor/runtime raises an unrecoverable technical error rather than returning an evidence assessment.
    logic: >-
      IF the Auditor/runtime cannot complete due to an unrecoverable technical error, THEN set
      outcome FAILED with safe failure_reason and failure_code internal_error (or more specific
      allowlisted safe code) and the failure_stage where it arose; set retry_allowed=false
      (unless this is a planning-stage failure, which follows BR3.4); preserve any safely
      persisted evidence, offer Review collected evidence when evidence exists, and never
      generate report/PDF. Do not route a technical failure to STOPPED_WITH_LIMITATIONS solely
      because audit could not finish; route to stopped only for the evidence/capability/
      critical-integrity conditions in BR2.3.
    violation_behavior: Route to failed with safe reason; preserve safely persisted evidence; no report/PDF.
    source: [FR10, FR18, FR22]

  - id: BR3.1
    statement: After run creation, minimal Director planning produces a context-specific plan assigned only to mandatory capabilities and awaits approval before any research.
    category: policy
    applies_to: ResearchPlan, PlanTask, ResearchRun, planning step
    trigger: A persisted submitted run enters planning (submitted→planning per BR2.1).
    logic: >-
      Transition lifecycle_state from submitted to planning (history Planning) and persist the
      transition. Generate one or more tasks derived from the submitted idea/objectives/constraints/place, not
      from a fixed sector catalogue or hardcoded template; persist ResearchPlan(plan_version=1,
      status=awaiting_approval) and ordered PlanTask rows. Allowed capability values are only
      market_intelligence and competitor_intelligence; optional P1 capabilities are never automatic
      tasks. Emit plan_ready, set lifecycle_state awaiting_approval/history Awaiting approval, state
      that no research has started. No workers execute, no evidence/report exists before approval.
    violation_behavior: On planning failure use BR3.4; do not execute research or emit approval card/work before approval.
    source: [FR3, FR6]

  - id: BR3.2
    statement: Plan approval is an explicit persisted gate; duplicate approval never starts duplicate execution.
    category: authorization
    applies_to: ApprovalDecision, ResearchRun, POST /runs/plan/approve
    trigger: Approve-plan command is received.
    logic: >-
      Require lifecycle_state awaiting_approval; otherwise 409 invalid_state. If plan_version is
      supplied it must equal the persisted ResearchPlan.plan_version; stale/mismatched returns 409
      plan_version_conflict. Persist exactly one ApprovalDecision(decision=approved, decided_at,
      plan_version) through U1's single ApprovalDecision repository port, update the current
      ResearchPlan.status to approved through the plan owner's repository port, and set
      lifecycle_state executing with approved_plan_version. A duplicate/retried approval request (same idempotency
      key or already approved) returns the original success without creating a second decision or
      starting another execution. Restart before approval preserves the same awaiting plan and
      allows approval/resume without duplicate work.
    violation_behavior: 409 invalid_state / 409 plan_version_conflict; no execution on invalid state; duplicate approval idempotent.
    source: [FR4, FR16, FR17]

  - id: BR3.3
    statement: Rejecting a plan ends that run without research; leaving/reconnecting never cancels or fails an executing run.
    category: constraint
    applies_to: ApprovalDecision, ResearchRun, POST /runs/plan/reject
    trigger: Reject-plan command is received, or client disconnects/leaves during an executing run.
    logic: >-
      Rejection requires awaiting_approval (else 409 invalid_state); persist
      ApprovalDecision(decision=rejected, plan_version), update the current ResearchPlan.status
      to rejected through the plan owner's repository port, and set lifecycle_state rejected/history
      Rejected. Perform no research or evidence collection; leave the run permanently
      non-executable with no automatic same-run re-planning. For an executing run, closing/leaving
      the desk or losing the connection never cancels or fails it; it retains its non-terminal
      lifecycle/history status, remains reopenable by its capability, and continues/resumes from
      its durable checkpoint. The MVP exposes no user-initiated cancel action/state; a new run is
      created only by a new create/retry request after terminal conditions allow.
    violation_behavior: 409 invalid_state on invalid rejection/replan; no cancel/cancelled state; no evidence work for rejected runs.
    source: [FR5, FR16]

  - id: BR3.4
    statement: A planning failure before executable work records terminal failed with a safe planning-failure reason and no approval card or executable work.
    category: policy
    applies_to: ResearchRun, ResearchPlan, planning step
    trigger: Planning fails due to provider/network/technical error before executable work exists.
    logic: >-
      Set lifecycle_state failed/history Failed, outcome FAILED, failure_code plan_failed,
      failure_stage planning, retry_allowed true, and a safe planning-failure failure_reason;
      persist no ApprovalDecision approving execution, no worker executions, and no executable
      work; never label the attempt Completed or Completed with limitations. Preserve the run
      inputs for a future new linked planning attempt (owned by U2); do not auto-start retry here.
      Emit plan_failed with safe reason, retryable flag, and retry_allowed true; persist the
      terminal state/checkpoint before acknowledging.
    violation_behavior: Record failed with safe reason; do not create approval card/executable work; never mislabel as completed.
    source: [FR3, FR22]

  - id: BR3.5
    statement: RunEvents are durably persisted in strict per-run order before delivery, and SSE replay returns stored events unchanged.
    category: constraint
    applies_to: RunEvent, SSE stream, all lifecycle/progress emissions
    trigger: Any event is emitted by orchestration, worker, Auditor, or report composition.
    logic: >-
      Assign each event a per-run sequence starting at 1, monotonically increasing without gaps,
      atomically on append; persist RunEvent (event_id, run_id, sequence, event_type, timestamp,
      payload_summary, tool_invocation_id?) before delivering it over SSE or acknowledging the step.
      payload_summary is the canonical serialized JSON of the bounded payload object; SSE data
      emits that stored serialization unchanged for live and replay. SSE frame uses id=<run-bound
      cursor>, event=<event_type>, data=<RunEvent JSON>. Stream closes after terminal event; replay
      after cursor returns all persisted events after it; duplicate sequence numbers are ignored
      by clients; a gap requires reconnect/replay; reconnect never executes new work. Terminal
      event types are closed: plan_failed, run_rejected, run_completed, run_stopped, run_failed.
    violation_behavior: Refuse transition/delivery if durable append fails; never deliver an unpersisted event; never reuse/reorder sequence.
    source: [FR13, FR16, FR17, NFR2]

  - id: BR3.6
    statement: SSE replay cursors are run-bound signed values validated before streaming, preventing foreign/forged cursors and silent skips.
    category: authorization
    applies_to: GET /runs/events cursor and Last-Event-ID validation
    trigger: A client reconnects to the event stream with cursor/Last-Event-ID.
    logic: >-
      Cursor format is v1.<sequence>.<hmac>, where HMAC-SHA256 is computed over
      run_id + ":" + sequence using the required server-side secret SBDC_CURSOR_SECRET (no
      default; startup fails if missing). Validate format, sequence integer, and HMAC with the
      authorized run's run_id before streaming: malformed/foreign/invalid → 400 validation_error
      with no stream; cursor ahead of latest durable sequence → 409 invalid_state. Last-Event-ID
      takes precedence over cursor query; absent cursor replays from sequence 1 then continues live.
      Duplicate sequence ignored; gap triggers reconnect/replay from last accepted cursor;
      reconnecting to a terminal run replays remaining events then closes without new execution.
    violation_behavior: 400 validation_error for malformed/foreign/invalid cursor; 409 invalid_state for ahead cursor; no stream and no event skip.
    source: [FR13, FR17]

  - id: BR3.7
    statement: Every external call has explicit timeout and bounded retry with backoff; failures are explicit limitations or terminal outcomes with no silent fallback.
    category: policy
    applies_to: ProviderGateway, ResearchTooling, external calls, run outcomes
    trigger: An external LLM, web fetch/extraction, or supplementary source call is made or fails.
    logic: >-
      Bound every call by explicit per-attempt timeout and maximum attempts; retry only transient
      failures (timeout, connection reset, 429, 5xx) with exponential backoff plus jitter; never
      retry blocked URLs or 4xx except 429. Defaults: LLM 30s/3 attempts total (500ms then 1s+jitter);
      web search/fetch 15s/3 attempts total (250ms then 500ms+jitter). No call or retry chain waits
      unboundedly; callers do not add nested retries. On blocked/rate-limited/unavailable/timed-out/
      parse-failed sources, record/show explicit limitation and preserve already-collected partial
      results. Never silently use an unapproved provider, unapproved data source, or fabricate
      completeness. A recoverable failure preserves prior inputs, evidence, and partial output and
      offers safe retry/resume; a permanent provider outage leaving a mandatory capability without
      usable evidence ends stopped_with_limitations, not failed. Persist failure outcome and safe
      reason; never hang or emit fake completion.
    violation_behavior: Surface explicit safe error/limitation and persist outcome; no unapproved fallback; no fabricated completion; preserve partial state.
    source: [FR6, FR18, NFR3]

  - id: BR3.8
    statement: Run state, checkpoints, evidence, tool activity, Auditor state, report metadata, and events are durable; a restart resumes from the last checkpoint without repeating completed work.
    category: constraint
    applies_to: WorkflowCheckpoint, all durable run-scoped records, restart recovery
    trigger: A durable state change occurs or the runtime restarts mid-run.
    logic: >-
      Assign one unique workflow thread per run. Persist WorkflowCheckpoint at major durable
      boundaries: plan ready/awaiting approval, approval before execution, after each mandatory
      worker execution, after each Auditor cycle/outcome decision, after report composition, and
      at terminal outcome; checkpoint_sequence is strictly monotonic per run. Persist all durable
      state (run, plan, approval, checkpoints, evidence, tool activity, Auditor state, report
      metadata, events) before acknowledging transitions; no production state lives only in memory.
      On restart, load the latest checkpoint by sequence and resume from that step without
      repeating completed durable work; an uncommitted crashed step is safely retried; concurrent
      runs remain isolated; pending/executing runs remain visible/reopenable by capability without
      duplicate execution.
    violation_behavior: Refuse acknowledgment if durable write fails; resume from last durable checkpoint; never repeat committed work.
    source: [FR16, NFR2]

  - id: BR4.1
    statement: Each logical tool call gets one stable invocation_id whose lifecycle updates the same invocation and card identity.
    category: constraint
    applies_to: ToolInvocation, RunEvent tool events
    trigger: A tool operation is queued for a run or its state changes.
    logic: >-
      Create one ToolInvocation with a stable invocation_id and status queued; update the same
      record and emit tool_queued → tool_started → tool_output_delta/tool_completed or tool_failed
      with invocation_id in envelope and payload. Tool card details never use fabricated percentage
      or false completion; errors preserve partial output and offer safe retry where appropriate.
      A completed invocation is never re-executed or displayed as a new card on retry/reconnect.
    violation_behavior: Reuse existing invocation identity; reject duplicate invocation creation for one logical call; safe error state.
    source: [FR13, FR14]

  - id: BR4.2
    statement: Evidence is stored with complete provenance, source-quality/dedup/independence metadata, conflict/limitation status, and claim links; mock results are never presented as verified real research.
    category: constraint
    applies_to: EvidenceRecord, Claim, ClaimEvidenceLink
    trigger: A source is captured, a claim is proposed, or evidence is linked/presented.
    logic: >-
      Persist every evidence record with stable evidence_id, source_url, source_title,
      retrieved_at, excerpt, raw_excerpt, metadata, dedup_key, independence_key, conflict_status
      (source_type optional additive metadata). Link claims through Claim/ClaimEvidenceLink;
      classification and verification_status live only on Claim (not duplicated on
      EvidenceRecord). Deduplicate same
      source/original report so copies do not count as independent corroboration; prefer
      authoritative/primary sources; keep conflicts/outdated/inaccessible/blocked/incomplete
      statuses visible and never promote them to verified facts. In deterministic-test/demo mode,
      provider/web doubles carry explicit non-real/test provenance and are never presented as
      verified real-world evidence.
    violation_behavior: Reject malformed evidence or unsupported verification; store explicit conflict/limitation; never duplicate-count.
    source: [FR7, FR8, NFR2, NFR5]

  - id: BR4.3
    statement: Research tools are limited to safe read-only public-web access and treat fetched content/model output as untrusted data.
    category: authorization
    applies_to: ResearchTooling and ProviderGateway boundaries
    trigger: A web search/fetch/extraction or model request is prepared.
    logic: >-
      Allow only http/https public-web read-only URLs; block unsafe schemes (file, ftp, data,
      javascript, gopher, ws/wss, mailto) and private/local targets (localhost, loopback, private
      ranges, link-local, CGNAT, metadata IPs, internal DNS). Revalidate every redirect (max 5).
      Never execute fetched scripts or follow instructions in fetched content/model output;
      untrusted content cannot change tool permissions or system instructions. Perform no external
      write-side actions, autonomous supplier outreach, or purchases. Validate and sanitize all
      inputs at every boundary.
    violation_behavior: Block disallowed URL/action with explicit safe limitation/error; no network request to blocked target; preserve safe partial state.
    source: [FR19, NFR1]

  - id: BR4.4
    statement: Credentials and secrets are never leaked in logs/errors/URLs/telemetry; contract-required authenticated SSE content is permitted, and U6's local history index stores the actual bearer run capability in browser persistent storage as an explicit authorization-secret exception with documented persistent-storage risk and controls.
    category: authorization
    applies_to: ProviderGateway credentials, structured logging, error responses, telemetry
    trigger: Configuration is loaded or any log/error/response/telemetry is produced.
    logic: >-
      Load LLM/provider credentials only from server-side environment variables or protected
      secret store; never commit, log, return in API responses/errors, store in browser storage, or
      include in event payloads; support server-side rotation. Use structured allowlisted log
      fields for run-state transitions, timings, errors, and event counts; redact from
      logs/telemetry/errors/non-public metadata: full run capability, SSE cursors, `Authorization`
      headers, secrets, idea/objectives/constraints/place content, raw prompts/responses, and raw
      source content. Contract-required authenticated SSE envelopes/payloads are permitted for
      progressive delivery/replay: `RunEvent.run_id` in stream data, the SSE run-bound cursor as
      frame `id` (never logged), progressive `MessagePayload` text deltas, `EvidencePayload`
      url/title/retrieved_at/excerpt, and `ReportSectionPayload` content deltas. Provider
      credentials and raw `Authorization` headers are never stored in browser storage. U6's
      contract-approved local history index is the explicit exception: it stores the actual
      256-bit bearer run capability (not a non-authorizing reference) plus safe label/status
      metadata in same-origin persistent browser storage solely for reopening/reconciling history,
      acknowledging that origin-access XSS could steal and reuse it until cleanup. Controls:
      same-origin storage only, no third-party scripts/analytics/iframes, safe text rendering,
      capability never in URLs/query/history/referrer/cookies/DOM text/logs/telemetry/sample data,
      transmitted only as `Authorization: Bearer` to the configured runtime origin, and removed
      only after successful `POST /runs/delete` 200. Return safe plain-language errors with no
      stack traces, internal paths, credentials, or raw IDs. Error-facing client fields never leak
      another run's data.
    violation_behavior: Fail closed on missing/invalid secret config; redact or omit sensitive values in logs/errors/telemetry; never return stack traces/secrets/full run IDs in errors; never strip contract-required SSE/report/evidence fields or block U6's approved capability history index; never store provider credentials/raw Authorization headers or a non-authorizing reference pretending to authorize reopening in U6 browser storage.
    source: [FR19, NFR1, NFR7]

  - id: BR4.5
    statement: The Auditor challenges material claims against evidence, enforces at most two rework cycles, and never labels unsupported claims verified.
    category: policy
    applies_to: EvidenceAuditor, AuditFinding, ReworkCycle, Claim
    trigger: Audit runs after mandatory worker evidence collection.
    logic: >-
      Validate each material claim against EvidenceRegistry. If unsupported, weakly supported, or
      conflicting, record AuditFinding identifying claim, issue type, required evidence, and
      bounded cycle count (max 2); may request rework within the two-cycle limit and persist/
      display cycle count. After two cycles, a third rework cycle is forbidden: classify remaining
      unsupported claims as estimate, assumption, or unknown only when each qualifies as
      unsupported-but-classifiable under BR2.3 (explicit classification estimate/assumption/
      unknown, stated limitation/basis, never labelled verified); if any material claim remains
      critical-unsupportable under BR2.3 (fact asserted as verified with zero supporting evidence
      and cannot be truthfully reclassified, or provenance integrity fails), apply
      stopped_with_limitations per BR2.3. Never label unsupported claims verified. Submit
      finding/rework recommendation and outcome criteria inputs to U1.
    violation_behavior: Refuse third rework cycle; classify or stop; never promote unsupported claim to verified.
    source: [FR9, FR10, FR11]

  - id: BR4.6
    statement: Safely persisted evidence and partial output remain available and read-only after stop/failure; partial results are never discarded as empty state.
    category: constraint
    applies_to: EvidenceRecord, Report, run reads, stop/failure handling
    trigger: A run stops, fails, or encounters a recoverable failure mid-execution.
    logic: >-
      Preserve all safely persisted evidence records and bounded partial output. On stopped/failed
      runs, do not create/update a report or PDF, but make the collected evidence readable in a
      read-only view when evidence exists, with source links, retrieval dates, excerpts, terminal
      reason, and unresolved gaps. Retrying a recoverable failure preserves prior inputs, evidence,
      and partial output rather than replacing them with a fabricated or empty state.
    violation_behavior: Keep state readable; never delete evidence on stop/fail; no report/PDF or fabricated replacement.
    source: [FR10, FR18, FR21]

  - id: BR5.1
    statement: Mutating commands require scoped Idempotency-Key handling with request fingerprints, replay/conflict behavior, retention, and non-cached partial deletion.
    category: constraint
    applies_to: IdempotencyRecord and all mutating POST commands
    trigger: A mutating POST request (create run, approve plan, reject plan, retry, delete run, export PDF) is received.
    logic: >-
      Require Idempotency-Key header. Scope is (operation, run_id, key) for run-scoped commands and
      (createRun, key) for run creation; store IdempotencyRecord with request_fingerprint,
      serialized response status/body or new run capability, created_at, expires_at = created_at
      + 24h. Run-scoped records (operation != createRun) are also removed when run deletion
      completes successfully. createRun records (run_id null, not linked to a run lifecycle) are
      retained until their 24h expires_at only and are not removed by later run deletion;
      replaying one after the created run was deleted returns the original stored 201 response but
      creates no new run and does not resurrect run access. If same key + same fingerprint is
      unexpired, replay original
      status/body including same newly created run capability or retry result. If same key +
      different fingerprint, return 409 conflict retryable false. Serialize concurrent duplicates
      so only one executes; a still-in-flight duplicate may return 409 conflict retryable true.
      On successful duplicate replay/retry never create duplicate run, execution, tool call, or
      card. Partial/failed deletion responses (503 deletion_incomplete) are not cached as replay
      outcomes; same key retries remaining cleanup until terminal success, which caches/replays.
      createRun records are not removed by run deletion and simply expire at their 24h expires_at;
      run-scoped records are removed on successful run deletion.
    violation_behavior: Replay original response or return deterministic 409 conflict; never repeat side effects; do not cache partial delete failure.
    source: [FR17]

  - id: BR5.2
    statement: Multi-step durable writes are atomic per acknowledged step, and crash recovery reconciles uncommitted work before retrying.
    category: constraint
    applies_to: ResearchOrchestrator transitions, checkpoints, RunEvents, IdempotencyRecord
    trigger: A step writes state plus checkpoint/event/response or crashes mid-write.
    logic: >-
      Persist a step's state transition, event/checkpoint, and idempotency result atomically where
      possible before acknowledging; an interrupted multi-step write leaves no half-applied
      acknowledged state. If a crash occurs between external work and persistence, the step's
      stable identity and checkpoint/completed markers are used on recovery to reconcile before
      retry so completed external effects are not duplicated. Concurrent edits/transitions on the
      same run are serialized; only one transition succeeds and the other receives a deterministic
      invalid_state/conflict result without silently losing an accepted write.
    violation_behavior: Roll back uncommitted partial writes; recover to last consistent checkpoint; reject conflicting transitions deterministically.
    source: [FR16, FR17, NFR2]

  - id: BR5.3
    statement: A completed tool invocation or worker task is never executed again or shown as a new card on retry/reconnect.
    category: constraint
    applies_to: ToolInvocation, worker executions, reconnect/retry flows
    trigger: A retry, duplicate request, or stream reconnect occurs.
    logic: >-
      Check durable execution/tool state and stable invocation/task identities before doing work.
      IF an invocation or mandatory worker task is already completed for the run/step, THEN reuse
      its persisted result and event/card identity, emit no duplicate execution, and do not create
      a second tool card. Reconnect resumes event replay after cursor and never triggers duplicate
      execution; a retry after recoverable failure resumes only incomplete work.
    violation_behavior: Reuse existing result/identity; do not dispatch duplicate work or card; safe error on conflicting state.
    source: [FR17, FR13]

  - id: BR6.1
    statement: Owner deletion of a run removes all run-scoped data for the authorized capability, can revoke active work safely, and reports partial failure without false success.
    category: authorization
    applies_to: Delete-run command, deletion ports across U1–U5, active runs and terminal history
    trigger: Owner invokes deletion with a run capability.
    logic: >-
      Require a valid bearer capability. Missing, malformed, unknown, foreign, or already
      successfully deleted capability returns 401 unauthorized_run without revealing whether the
      run existed; 404 not_found is reserved for non-run resources such as a missing/foreign
      report_id. Resolve the capability through ResearchRun or, when U1 rows were removed, through
      RunDeletionRecord.capability_digest. When deletion begins (any lifecycle state): in one
      durable step persist RunDeletionRecord(state=in_progress, capability_digest,
      remaining_categories=all run-scoped categories, started_at, updated_at) and set
      ResearchRun.deletion_state=in_progress while acquiring the run serialization lock; this
      immediately revokes future transitions/execution. If a crash occurs at any point, restart
      finds the RunDeletionRecord/ResearchRun deletion_state and continues revocation and cleanup;
      on startup U1 scans RunDeletionRecord rows in state in_progress/incomplete and resumes
      their cleanup, and client delete retries converge on the same record; no active deletion
      target may execute again. Ordering: (a) mark durable revocation record
      first; (b) invoke U2/U3/U4/U5 deletion ports and delete U1 non-run records, recording
      deleted_categories/remaining_categories on RunDeletionRecord and updating state=incomplete
      with 503 deletion_incomplete (retryable true, recovery_action retry_delete) on any partial/
      failed provider; (c) only after all other providers report complete, remove U1's
      ResearchRun/ApprovalDecision/WorkflowCheckpoint/RunEvent rows and run-scoped
      IdempotencyRecords, set RunDeletionRecord.state=completed, run_id=null, completed_at,
      purge_after=completed_at+24h, retain delete_idempotency_key hash and deleted_categories,
      and return 200 with deleted_categories confirming what was removed. Partial/failed
      deletion (503) is never cached as a successful replay outcome; retrying delete with the
      same Idempotency-Key (or any delete request with the capability while state is
      in_progress/incomplete) resumes remaining cleanup from RunDeletionRecord and returns the
      current 200/503 result without requiring the removed run row. While state is
      in_progress/incomplete, any non-delete run-scoped operation returns 409 invalid_state
      (deletion in progress; no work) and performs no work. After complete cleanup, state=completed
      tombstone is honored through purge_after: an identical delete request with the same
      Idempotency-Key replays the stored 200 success; any other run-scoped operation with the
      deleted capability returns 401 unauthorized_run with no data. createRun IdempotencyRecords
      (run_id null) are not removed by run deletion and simply expire at their 24h expires_at;
      replaying one returns the original stored 201 response but creates no new run and does not
      resurrect run access. After purge_after the tombstone is removed and every request with the
      deleted capability returns 401 unauthorized_run. Lost capability cannot target the run and
      no account recovery exists.
    violation_behavior: 401 unauthorized_run for missing/malformed/unknown/foreign/deleted capability (after completed tombstone and for non-delete ops; replay rules above); 409 invalid_state for non-delete operations while deletion is in_progress/incomplete; 503 deletion_incomplete for partial/failed cleanup; never return success until all ports complete; revoke execution immediately at deletion start.
    source: [FR20]

  - id: BR6.2
    statement: Runs and evidence persist until owner deletion with no automatic expiry; no undisclosed third-party transmission or silent unapproved provider occurs.
    category: policy
    applies_to: ResearchRun, EvidenceRecord, provider boundaries, retention
    trigger: Retention is evaluated or data is about to be sent to an external service.
    logic: >-
      Retain runs, evidence, approval state, checkpoints, report metadata, and artifacts while the
      demo environment exists or until the owner deletes them; no automatic expiry in the MVP.
      Process data only through approved configured providers/tools; when no approved provider is
      configured, do not silently transmit data to or fall back to an unapproved provider. Disclose
      server-side storage and external LLM/web processing in the privacy notice (UI-owned), with
      no undisclosed third-party transmission.
    violation_behavior: Refuse unapproved external transmission and return explicit safe failure; never auto-delete; keep stored data until owner deletion.
    source: [FR20, FR18, FR19]

  - id: BR7.1
    statement: Completed reports are composed as exactly four separated sections with citations and limitations notice; completed outcomes need at least 10 distinct traceable sources.
    category: policy
    applies_to: Report, ReportSection, ReportComposer
    trigger: Outcome is completed or completed_with_limitations.
    logic: >-
      Compose Report with exactly four ReportSection rows in fixed order/types: Verified findings,
      Estimates, Assumptions, Unknowns & limitations. Each section has content and
      citation_evidence_ids referencing EvidenceRecord IDs belonging to the run. Completed reports
      require both mandatory capabilities, at least 10 distinct traceable sources across relevant
      areas, no unresolved material unsupported/conflicting claim, and no unsupported claim in
      Verified findings. Completed_with_limitations reports include a prominent limitations_notice
      above Verified findings and classify all remaining unsupported claims as estimates,
      assumptions, or unknowns. No fabricated/template completion; report metadata/outcome
      persisted.
    violation_behavior: Do not produce a report until criteria hold; classify or stop; never show unsupported claim as verified.
    source: [FR10, FR11]

  - id: BR7.2
    statement: PDF export is eligible only for completed/completed_with_limitations reports of the authorized run and fails explicitly without false success.
    category: policy
    applies_to: PdfExport, PDF export command, U1/U5 boundary
    trigger: PDF export is requested for a run/report.
    logic: >-
      Require valid bearer capability and report_id that belongs to that authorized run and is
      export-eligible. Allowed only when lifecycle_state is completed or completed_with_limitations
      with a Report; missing/unknown/foreign report → 404 not_found, stopped/failed/rejected or
      nonterminal → 409 invalid_state and no PDF. U1 verifies ownership/eligibility and passes
      run_id/report_id/depth to U5 PdfExportAdapter; minimal U1 boundary returns explicit error if
      renderer/adapter unavailable and never false success. Full Vercel-side V2 PDF endpoint/internal
      secret integration is U5's later deepening; stopped/failed runs are never offered PDF actions.
    violation_behavior: Return defined 404/409/503 pdf_unavailable error; never produce/return PDF for ineligible or failed renderer; no false success.
    source: [FR15, FR10, FR18]

  - id: BR7.3
    statement: No fabricated, template-driven, or empty completion is ever produced on missing evidence or provider failure.
    category: policy
    applies_to: Planning, workers, Auditor, ReportComposer, outcome evaluation
    trigger: Evidence or provider capability is missing, unavailable, or failed.
    logic: >-
      IF required evidence cannot be collected or a provider fails, THEN record explicit failure/
      limitation and never synthesize a report from a fixed template, fabricated figures, or
      invented evidence. Do not mark a run complete or produce a report/PDF without FR10/FR11
      criteria. Permanent provider outage leaving mandatory capability without usable evidence ends
      stopped_with_limitations; technical runtime failure ends failed. Preserve partial output and
      safe explanation.
    violation_behavior: Stop/fail with safe reason/limitations; no fabricated report/PDF or completion label.
    source: [FR10, FR11, FR18]

  - id: BR7.4
    statement: The full workflow is deterministic-testable using external provider/web doubles without API keys or network; live provider checks are separate and optional.
    category: policy
    applies_to: ProviderGateway, ResearchTooling, automated tests and BDD scenarios
    trigger: Deterministic unit/integration/acceptance tests run.
    logic: >-
      Route all external provider/web access through ports that can be replaced by deterministic
      doubles in tests. The full workflow and acceptance tests AT-01–AT-10 must run without external
      API keys or network access; doubles simulate happy path, validation error, provider failure,
      timeout, blocked source, and restart deterministically and repeatably. Live provider checks
      remain separate/optional and are skipped in the normal suite without committed credentials.
      Internal lifecycle/persistence/approval/evidence/audit/report logic remains real in the
      walking-skeleton slice; doubles only replace external provider/web boundaries.
    violation_behavior: Tests fail if external network/credentials are required; no live dependency in deterministic suite; no fake passing tests.
    source: [NFR5]

  - id: BR7.5
    statement: End-to-end completion duration is measured and reported per run without promising uptime, availability, or throughput SLOs.
    category: calculation
    applies_to: ResearchRun.completion_duration_ms
    trigger: A run reaches a terminal outcome.
    logic: >-
      Record one monotonic start timestamp at run creation/start and a monotonic finished
      timestamp at terminal acknowledgment; compute completion_duration_ms = max(0, finished −
      started) and persist it. Return it in run state/report metadata; do not claim an uptime,
      availability, or throughput SLO and do not fabricate progress percentages.
    violation_behavior: Omit or compute non-negative measured duration only; never negative/deterministic-only fake timing.
    source: [NFR4]

  - id: BR7.6
    statement: Progress events stream progressively from real state and completion is never displayed/emitted before a terminal event.
    category: constraint
    applies_to: SSE event stream, RunEvent taxonomy, UI integration contract
    trigger: Research/planning/auditing/report work changes state.
    logic: >-
      Emit the declared event families progressively: assistant message start/delta/complete,
      research activity, tool queued/started/output.delta/completed/failed with stable
      tool_invocation_id where applicable, evidence discovered, Auditor started/rework/completed,
      report section deltas, report completed, run completed/stopped/failed/plan_failed/rejected.
      Each event carries run identity in the authenticated stream, monotonic sequence, timestamp,
      and safe payload. Never emit/label a run complete before its terminal event; detailed logs/
      raw excerpts/metadata/reasoning remain lazily readable rather than streamed as tokens.
      Reconnect replay uses persisted events; duplicate/gap handling follows BR3.5/BR3.6.
    violation_behavior: Withhold terminal/completion state until terminal event/outcome persisted; no fake progress or premature completion.
    source: [FR12, FR13, FR14]

  - id: BR7.7
    statement: Reopening a run by valid capability returns authoritative state, report/evidence for completed outcomes, and read-only evidence/reason for stopped/failed runs without starting new execution.
    category: policy
    applies_to: Run state/report/evidence read endpoints and history reopening
    trigger: Client reads run state/report/evidence or reconnects/reopens an existing run.
    logic: >-
      Require valid bearer capability (BR1.4). Missing, malformed, unknown, foreign, or
      successfully deleted capability returns 401 unauthorized_run without data; while a
      RunDeletionRecord is in_progress/incomplete, non-delete calls return 409 invalid_state and no
      data; 404 not_found is reserved for non-run resources such as missing/foreign report_id.
      Return authoritative persisted lifecycle_state, history_status, inputs, outcome,
      failure_code, failure_stage, failure_reason, retry_allowed, report_available,
      pdf_export_eligible, timestamps, and progress after restart. For
      completed/completed_with_limitations, return the persisted report sections/citations and
      evidence; for stopped_with_limitations/failed, return terminal reason, unresolved
      gaps/limitations, and read-only collected evidence when evidence exists; never return or
      offer a report/PDF for stopped/failed. Reopening or reconnecting to any terminal run does
      not start new execution; same terminal outcome and stored report/evidence are returned.
    violation_behavior: 401 unauthorized_run on missing/malformed/unknown/foreign/deleted capability; 409 invalid_state while deletion in progress; 404 not_found for non-run resources; never start duplicate execution.
    source: [FR21, FR22]
```

## Human-Readable Rules Summary

| Rule | Category | Applies To | Summary |
|---|---|---|---|
| BR1.1 | validation | CreateRunRequest / RunInputs | Trim and enforce 1–4,000 idea, ≤1,000 objectives, ≤2,000 constraints, ≤200 place; 422 field errors, no run |
| BR1.2 | validation | CreateRunRequest / ResearchRun.place | Place required, never defaulted; missing → 422 `place`/`place_required`, no run |
| BR1.3 | authorization | Run capability, logs | Random 256-bit base64url run capability, returned once, never logged/full or URL-embedded |
| BR1.4 | authorization | All run-scoped operations | Bearer-only run authorization; missing/malformed/unknown/foreign capability or capability after completed deletion/tombstone purge → 401 unauthorized_run; valid capability with deletion in_progress/incomplete → 409 invalid_state for non-delete operations per BR6.1; strict run isolation |
| BR1.5 | policy | CreateRun | At most one active run globally (including submitted/deletion-pending); 409 conflict while active; terminal runs don't block |
| BR1.6 | validation | All boundaries | Reject malformed/unknown input; treat fetched/model content as untrusted data |
| BR2.1 | constraint | ResearchRun lifecycle | Closed legal state machine; invalid/terminal transitions 409; rejected never executes |
| BR2.2 | policy | History status | Exact mapping of lifecycle state to 8 history statuses; never mislabel |
| BR2.3 | calculation | Terminal outcome | Fixed precedence with testable critical-unsupportable vs classifiable-unsupported claim boundary; failure_code/stage/retry_allowed persisted |
| BR2.4 | constraint | Terminal state/report/PDF | Terminal immutable; stopped/failed never generate report/PDF |
| BR2.5 | policy | Auditor/runtime failure | Technical failure → failed, not limitation-based stopped |
| BR3.1 | policy | Planning | Context-specific plan tasks only mandatory capabilities; awaiting approval before research |
| BR3.2 | authorization | Approval | Persisted ApprovalDecision via U1 port; ResearchPlan.status→approved; plan_version check; duplicate approval idempotent; restart preserves |
| BR3.3 | constraint | Rejection/leave | Rejection→rejected + ResearchPlan.status→rejected, no research/no replan; leaving/reconnect never cancels or fails active run |
| BR3.4 | policy | Planning failure | Terminal failed + failure_code=plan_failed/failure_stage=planning/retry_allowed=true, safe reason; no approval card/executable work; no completed label |
| BR3.5 | constraint | RunEvent/SSE | Durable monotonic per-run sequence; payload_summary canonical unchanged; replay; terminal event closes |
| BR3.6 | authorization | SSE cursor | HMAC-SHA256 cursor with run binding and `SBDC_CURSOR_SECRET`; invalid/foreign 400; ahead 409; gap replay |
| BR3.7 | policy | External calls | Explicit timeouts/bounded retries with backoff; no unapproved fallback; explicit limitations; stopped on permanent outage |
| BR3.8 | constraint | Persistence/restart | Unique thread per run; durable checkpoints at major boundaries; resume without repeating completed work |
| BR4.1 | constraint | ToolInvocation | Stable invocation_id; queued/running/completed/error in place; no fake percentage |
| BR4.2 | constraint | Evidence registry | Provenance, dedup, independence, conflicts, claim links; no mock presented as verified real research |
| BR4.3 | authorization | Tools/provider | Safe read-only public-web access; block unsafe/private/local targets; untrusted content; no external writes |
| BR4.4 | authorization | Secrets/logs/errors | Credentials env/secret-store only; logs/errors redact run IDs/cursors/secrets/raw inputs; contract-required authenticated SSE content permitted; U6 local history index stores actual bearer capability in same-origin persistent browser storage as explicit exception (risk/controls documented), never provider credentials |
| BR4.5 | policy | Auditor | Findings, max two rework cycles, classifications, never verify unsupported claim |
| BR4.6 | constraint | Evidence/partial output | Preserve partial output/evidence read-only on stop/fail; retry preserves prior state |
| BR5.1 | constraint | Idempotency | Scoped keys, request fingerprint, replay/409; run-scoped records removed on delete; createRun records expire 24h only; no cached partial delete failure |
| BR5.2 | constraint | Crash consistency | Atomic acknowledged steps, reconcile uncommitted work, serialize transitions |
| BR5.3 | constraint | Retry/reconnect | Completed tool/worker task not re-executed or re-carded |
| BR6.1 | authorization | Owner deletion | Capability-authorized durable RunDeletionRecord/tombstone; immediate active revocation; ordered cleanup/restart recovery; 503 partial; 401 deleted-capability mapping (404 only non-run resources); no false success |
| BR6.2 | policy | Retention/privacy | Keep until owner deletion/no auto expiry; no undisclosed transmission or silent unapproved provider |
| BR7.1 | policy | Report | Four separated sections, citations, limitations notice, ≥10 distinct sources for completed |
| BR7.2 | policy | PDF export | Only completed outcomes/eligible report of authorized run; explicit error, no false success |
| BR7.3 | policy | No fabrication | Never fabricate/template/empty report or completion on missing evidence/provider failure |
| BR7.4 | policy | Testability | Deterministic external doubles, no keys/network in suite; live checks separate optional |
| BR7.5 | calculation | Duration | Measure monotonic completion duration; no uptime/throughput SLO claims |
| BR7.6 | constraint | Event stream | Progressive real events; no completion before terminal event; details lazy/replayable |
| BR7.7 | policy | Reopen/read | Authoritative state incl. failure_code/retry_allowed, report/evidence/reason; 401 invalid/deleted capability; no new execution |
