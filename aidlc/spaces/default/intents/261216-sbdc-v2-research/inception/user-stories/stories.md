# User Stories

All stories are written for the single primary persona, **Asha — Founder/Entrepreneur and Sole Project Owner** (`personas.md`). Every story is `Must Have`; optional P1 capabilities are `Won't Have (this version)` and are not included as stories. Acceptance criteria use observable Given/When/Then form.

## Group 1 — Plan and Approve

### US1.1 — Submit and validate a business idea

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder evaluating an unfamiliar business idea, I want to enter my idea, objectives, constraints, and place and have invalid input explained clearly, so that I can start research with accurate context.
- **Priority:** Must Have
- **Requirements:** FR1
- **Dependencies:** None
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC1.1.1:** Given I am on the new research screen, When I enter a 1–4,000-character idea and select Send, Then a business idea is accepted for planning and the captured context is shown in the conversation.
  - **AC1.1.2:** Given I am on the composer, When I select Send with an empty, whitespace-only, or 4,001-character idea, Then a field-level error naming the idea field appears, all typed content remains in the composer, and no run is created.
  - **AC1.1.3:** Given I supply optional objectives (up to 1,000 characters), constraints (up to 2,000 characters), or a place (up to 200 characters), When any supplied field exceeds its limit, Then a field-level error names that field, all typed content is preserved, and no run is created.
  - **AC1.1.4:** Given I have not supplied a place and it is needed, When I submit the idea, Then the system asks me for the place instead of assuming a default market; when I supply a place in text or the place field, that place is used.

### US1.2 — Receive an opaque run ID that protects run access

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder working without an account login, I want each research run identified by an unguessable opaque ID, so that my run is reachable only through its own secret capability and cannot be guessed or mixed with another run.
- **Priority:** Must Have
- **Requirements:** FR2
- **Dependencies:** US1.1
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC1.2.1:** Given a valid business idea request, When a run is created, Then the returned run ID is server-generated and unguessable and contains no idea text, objectives, constraints, place, or personal data in encoded or readable form.
  - **AC1.2.2:** Given a run exists with ID R, When a request supplies valid ID R, Then it can read, approve, delete, or stream that run; when the request omits R or supplies a different or malformed ID, Then it receives a not-found/unauthorized response and no run data.
  - **AC1.2.3:** Given runs R1 and R2 are executing concurrently, When a caller uses R1's ID, Then the caller can access only R1's state, evidence, approval state, and events, never R2's.
  - **AC1.2.4:** Given a run ID is logged or returned in telemetry, When logs are inspected, Then the full run ID is never written in plaintext; losing the ID prevents reopening that run because no account recovery exists in the MVP, and sharing the ID grants access to that run only.

### US1.3 — Get a dynamic research plan from the Director

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want the Director to build a research plan specific to my idea and context, so that I can see exactly what will be investigated rather than receiving a generic sector template.
- **Priority:** Must Have
- **Requirements:** FR3
- **Dependencies:** US1.1
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC1.3.1:** Given my submitted idea, objectives, constraints, and place, When planning succeeds, Then the plan lists research tasks derived from that context and not from a fixed sector catalogue or hardcoded template.
  - **AC1.3.2:** Given the plan is generated, When I read it, Then it identifies the areas and evidence gaps to investigate using the P0 Market Intelligence and Competitor Intelligence capabilities, and optional P1 areas are not automatically included as tasks.
  - **AC1.3.3:** Given the plan is displayed, When it first appears, Then its status is `Plan awaiting approval`, the message states that no research has started, and no evidence or research findings appear before approval.

### US1.4 — Recover from a planning failure and retry safely

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want a clear error and safe retry when the Director cannot generate a plan, so that my typed context is preserved and I can try again without creating a half-started research run.
- **Priority:** Must Have
- **Requirements:** FR3, FR22
- **Dependencies:** US1.3
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC1.4.1:** Given a provider or network failure during planning, When plan generation fails, Then a plain-language error and safe retry action appear while all of my idea, objectives, constraints, and place inputs remain preserved.
  - **AC1.4.2:** Given a planning failure occurs before executable work is created, When the failure is recorded, Then the planning run transitions to terminal lifecycle state `failed` with a planning-failure reason and appears in history as `Failed` with the error and safe retry action.
  - **AC1.4.3:** Given a planning failure is recorded, When I inspect the conversation and history, Then no approval card and no executable research work exist for that failed attempt, and the attempt is never shown as `Completed` or `Completed with limitations`.
  - **AC1.4.4:** Given a failed planning attempt, When I select safe retry, Then a new planning attempt is created and linked to the failed planning attempt, and my preserved inputs are used for the new attempt.

### US1.5 — Approve the research plan before execution

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want to review and explicitly approve the plan before any research starts, and have that approval survive a restart, so that I stay in control of what gets researched and can resume safely.
- **Priority:** Must Have
- **Requirements:** FR4
- **Dependencies:** US1.3
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC1.5.1:** Given a plan awaiting approval, When I have not selected Approve, Then no research workers execute, no evidence is collected, and no report is generated.
  - **AC1.5.2:** Given a plan awaiting approval, When I select Approve, Then the approval decision is persisted with the run and the run moves from `awaiting_approval` to `executing`.
  - **AC1.5.3:** Given a plan is awaiting approval, When the runtime restarts before I respond, Then after restart I see the same plan awaiting approval, can approve it, and the workflow resumes without duplicate execution.
  - **AC1.5.4:** Given approval has already been recorded or is in flight, When a duplicate approval request arrives, Then only one execution starts for the run.

### US1.6 — Reject a plan and start a new research run without cancellation

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want to reject a plan and revise my idea into a new run, while leaving an executing run does not secretly cancel it, so that I can change direction without duplicate or accidentally cancelled work.
- **Priority:** Must Have
- **Requirements:** FR5, FR16
- **Dependencies:** US1.3, US1.5
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC1.6.1:** Given a plan awaiting approval, When I select Reject plan / Revise idea, Then the plan/run becomes `Rejected`, no research or evidence collection occurs for it, focus returns to the composer, and the run is never made executable.
  - **AC1.6.2:** Given a rejected plan, When I revise my idea or constraints and submit from the composer, Then a new research run is created for Director planning, and the MVP performs no automatic same-run re-planning of the rejected run.
  - **AC1.6.3:** Given a run is executing, When I inspect the UI, Then there is no user-initiated cancellation action or cancellation UI for that run.
  - **AC1.6.4:** Given a run is executing and I close or leave the Research Desk, When I return while the runtime is available, Then the run is not marked `Cancelled` or `Failed`, retains its current non-terminal status in history, remains reopenable by its valid run ID, and continues or resumes from its durable checkpoint.

## Group 2 — Research Progress and Resilience

### US2.1 — Watch real research progress and inline tool activity stream

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want to see real progress, tool activity, and evidence appear progressively in the conversation, so that I can tell what is happening now versus what is genuinely complete.
- **Priority:** Must Have
- **Requirements:** FR6, FR12, FR13, FR14, NFR4
- **Dependencies:** US1.5
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC2.1.1:** Given an approved plan and available providers, When research executes, Then assistant text, research activity, evidence discovery, Auditor status, and report section events stream progressively into the same conversation, and the UI never shows the research as complete before a terminal event arrives.
  - **AC2.1.2:** Given a tool is invoked (such as Web Search or Evidence Extraction), When its lifecycle changes, Then one inline tool card keyed by a stable `invocation_id` updates in place through `queued` → `running` → `completed` or `error`, and remains visible with its result after completion.
  - **AC2.1.3:** Given a PDF writing/export tool is shown, When real progress events do not exist, Then the card shows discrete preparation/writing/completion stages and never displays a fabricated percentage; tool errors preserve partial output and offer safe retry where appropriate.
  - **AC2.1.4:** Given a run finishes or ends, When its outcome is recorded, Then the end-to-end completion duration is measured and reported, without claiming an uptime, availability, or throughput SLO.
  - **AC2.1.5:** Given research activity contains details, When I view the conversation by default, Then detailed logs, full raw excerpts, technical metadata, and Auditor reasoning details are collapsed and become reachable by keyboard through native expandable controls.
  - **AC2.1.6:** Given a plan has been approved, When the Director dispatches research tasks, Then each task is assigned to the mandatory Market Intelligence or Competitor Intelligence capability as appropriate, and no optional P1 capability is required or silently introduced as a dependency.

### US2.2 — Reconnect to a running research session without duplicates

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want a dropped connection or reload to resume the existing run from the last acknowledged event, so that I do not lose progress or create duplicate runs, cards, or tool calls.
- **Priority:** Must Have
- **Requirements:** FR5, FR13, FR16, FR17
- **Dependencies:** US2.1
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC2.2.1:** Given a stream connection drops during research, When the client reconnects to the same run, Then it resumes from the last acknowledged event/sequence and creates no duplicate run, duplicate tool card, or repeated tool execution.
  - **AC2.2.2:** Given the backend replays an event already received, When the UI processes the replay, Then the duplicate event is ignored without double-adding evidence, sections, or cards.
  - **AC2.2.3:** Given an executing or awaiting-approval run exists, When I reload or reopen by its run ID after restart, Then the run remains visible in history with its current status and stage, is reopenable, and continues or resumes from its last durable checkpoint.
  - **AC2.2.4:** Given a run has already reached a terminal outcome, When I reconnect to it, Then the same terminal outcome and stored report/evidence are shown and no new execution is started.
  - **AC2.2.5:** Given a run is being planned, interrupted, or reconnecting, When I view the Research Desk, Then it displays the correct Director planning/loading or interrupted/reconnecting state, retains prior output where available, and provides a safe reconnect or resume action without implying research has completed.

### US2.3 — Handle provider, network, rate-limit, and blocked-source failures

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want external failures handled honestly with clear errors, limits, and preserved partial output, so that I never receive fabricated evidence or an unapproved fallback.
- **Priority:** Must Have
- **Requirements:** FR6, FR18, NFR3
- **Dependencies:** US2.1
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC2.3.1:** Given any external LLM, web-fetch, extraction, or supplementary source call, When it runs, Then it is bounded by an explicit timeout and a bounded retry limit with backoff, and no call or retry chain waits unboundedly.
  - **AC2.3.2:** Given a source is blocked, rate-limited, unavailable, timed out, or fails parsing, When research continues, Then the gap is recorded and shown as a limitation while already-collected partial results remain visible.
  - **AC2.3.3:** Given the LLM provider is unauthenticated, rate-limited, or persistently unavailable, When research encounters the failure, Then the system surfaces a plain-language error or limitation, uses no unapproved provider or fabricated/template completeness fallback, and a permanent outage leaving a mandatory capability without usable evidence ends as `Stopped with limitations`, not `Failed`.
  - **AC2.3.4:** Given a recoverable provider or network error occurs, When I select safe retry/resume, Then prior inputs, evidence, and partial output are preserved and the workflow resumes without starting a fabricated or empty report.
  - **AC2.3.5:** Given failures exceed the configured timeout/retry bounds, When the failure is recorded, Then the run's outcome and error reason are persisted and visible rather than hanging indefinitely.

## Group 3 — Evidence, Audit, and Report

### US3.1 — Trust evidence citations with URL, retrieval date, excerpt, and claim links

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want every evidence record tied to its source URL, retrieval date, excerpt, and the claim it supports, so that I can check every important claim myself.
- **Priority:** Must Have
- **Requirements:** FR7
- **Dependencies:** US2.1
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC3.1.1:** Given a source is collected, When it is registered, Then PostgreSQL stores a stable evidence ID, clickable source URL, retrieval timestamp, supporting excerpt, and the claim(s) it supports.
  - **AC3.1.2:** Given a finding cites evidence, When I view the conversation, Then compact citation markers appear beside the finding and source links, retrieval dates, and excerpt previews are reachable from them.
  - **AC3.1.3:** Given I open an evidence record, When I activate its expandable details, Then the full raw excerpt and technical metadata become available while remaining collapsed by default and keyboard-operable.
  - **AC3.1.4:** Given a run stops or fails after collecting evidence, When I open its read-only collected-evidence view, Then all safely persisted evidence records with source links, retrieval dates, and excerpts remain available without fabricating missing evidence.

### US3.2 — Register quality sources with deduplication, independence, and visible conflicts

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want the evidence registry to prefer credible independent sources and surface conflicts, so that repeated copies of one claim are not mistaken for strong corroboration.
- **Priority:** Must Have
- **Requirements:** FR8
- **Dependencies:** US3.1
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC3.2.1:** Given public web search/extraction returns sources, When evidence is registered, Then authoritative or primary sources are preferred where available and material claims record independent corroboration where feasible.
  - **AC3.2.2:** Given the same source URL or multiple copies of one original report are collected, When the registry evaluates them, Then they are deduplicated or linked as one source and do not count as independent corroboration.
  - **AC3.2.3:** Given sources conflict or are outdated, inaccessible, incomplete, blocked, or unavailable, When evidence is presented, Then the conflict or limitation is shown explicitly and is not promoted to a verified fact.
  - **AC3.2.4:** Given a public source type is accessible and safe, When research considers it, Then it is not excluded categorically; exclusions apply only to inaccessible or unsafe content.

### US3.3 — Track the Evidence Auditor's bounded rework

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want the Evidence Auditor to challenge unsupported claims and request bounded rework up to two cycles, so that I can see what is being strengthened and never see unsupported claims presented as verified.
- **Priority:** Must Have
- **Requirements:** FR9
- **Dependencies:** US3.1, US3.2
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC3.3.1:** Given the Auditor checks material claims against evidence, When a claim is unsupported, weakly supported, or conflicting, Then the Auditor identifies the claim and the specific evidence gap in the conversation.
  - **AC3.3.2:** Given an unsupported claim needs strengthening, When the Auditor requests rework, Then the run enters bounded rework with a persisted and displayed cycle count, and at most two rework cycles are permitted per run.
  - **AC3.3.3:** Given two rework cycles have completed, When the Auditor evaluates the run again, Then it cannot request a third cycle and must either classify remaining unsupported claims as estimates, assumptions, or unknowns or apply the `Stopped with limitations` outcome per FR10.
  - **AC3.3.4:** Given a claim remains unsupported after any cycle, When it is displayed in the UI or report, Then it is never labelled `Verified`.
  - **AC3.3.5:** Given the Auditor provides reasoning, When I view it, Then a visible summary appears and detailed reasoning is available in an expandable region.

### US3.4 — Understand Completed, Completed with limitations, Stopped with limitations, and Failed outcomes

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want distinct, honestly named terminal outcomes with the right actions, so that I always know whether a report exists, whether limitations remain, and what happened if the run could not complete.
- **Priority:** Must Have
- **Requirements:** FR10, FR21, FR22
- **Dependencies:** US3.3
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC3.4.1:** Given both mandatory research capabilities returned usable evidence, at least 10 distinct traceable sources exist across relevant areas, and no unresolved material unsupported or conflicting claim remains, When the Auditor completes the run, Then the outcome is `COMPLETED`, history status is `Completed`, the report is generated, and PDF export is allowed.
  - **AC3.4.2:** Given both mandatory capabilities returned usable evidence and at least 10 distinct traceable sources exist, but non-critical gaps, blocked or unavailable sources, conflicts, or unsupported claims remain fully classified and disclosed with no critical evidence-integrity failure, When the run completes, Then the outcome is `COMPLETED WITH LIMITATIONS`, history status is `Completed with limitations`, a prominent limitations notice appears above Verified findings, and PDF export is allowed.
  - **AC3.4.3:** Given one or both mandatory capabilities cannot produce usable evidence, evidence is insufficient for a defensible report, or a critical evidence-integrity failure occurs (fabricated/untraceable evidence presented as verified, an unsupportable material claim that cannot be safely classified, or corrupted/misattributed provenance), When the run terminates, Then the outcome is `STOPPED WITH LIMITATIONS`, history status is `Stopped with limitations`, no report or PDF is generated, and the reason, unresolved gaps, `Review collected evidence`, and `New research` are shown.
  - **AC3.4.4:** Given a technical/runtime failure prevents a defensible outcome or safe continuation (unrecoverable persistence corruption, invalid internal state, or unrecoverable orchestration error), When the run terminates, Then the outcome is `Failed`, history status is `Failed`, the failure reason and any safely persisted evidence are retained, `Review collected evidence` appears when evidence exists, `New research` is offered, and no report/PDF is shown; a permanent provider outage with no usable mandatory evidence is `Stopped with limitations`, not `Failed`.
  - **AC3.4.5:** Given any stopped or failed run, When status is displayed anywhere, Then it is never labelled `Completed` or `Completed with limitations`, and a run is labelled `Completed`/`Completed with limitations` only after a report is generated and all FR10 criteria pass.
  - **AC3.4.6:** Given a run attempts a lifecycle transition, When the transition is invalid or the current state is terminal, Then the runtime rejects the transition and performs no further execution work or state change from that terminal state.

### US3.5 — Read the final report separating verified findings, estimates, assumptions, and unknowns

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want the final report to separate what is verified from estimates, assumptions, and unknowns with citations, so that I can make a decision without confusing evidence with speculation.
- **Priority:** Must Have
- **Requirements:** FR11
- **Dependencies:** US3.1, US3.4
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC3.5.1:** Given a completed report, When I read it in the conversation, Then it is shown with four clearly separated sections headed `Verified findings`, `Estimates`, `Assumptions`, and `Unknowns & limitations`, with compact citations tied to evidence records.
  - **AC3.5.2:** Given a material claim is in `Verified findings`, When I inspect its citation, Then at least one supporting evidence record exists, with two independent sources where feasible; no unsupported claim appears under Verified findings.
  - **AC3.5.3:** Given a report has outcome `Completed`, When I read it, Then it contains no unresolved material unsupported claims; given `Completed with limitations`, all remaining material gaps are disclosed and unsupported claims are classified as estimates, assumptions, or unknowns.
  - **AC3.5.4:** Given a Completed or Completed-with-limitations report, When I inspect its references, Then it identifies at least 10 distinct traceable evidence sources across the relevant research areas.
  - **AC3.5.5:** Given I view the report, When it renders, Then it stays in the conversation as headings and prose rather than becoming a dashboard grid, and technical metadata remains collapsed until requested.

### US3.6 — Export completed reports to PDF with the existing renderer

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want to export a completed report to PDF using the existing renderer, so that I can save and share the evidence-backed report with its limitations intact.
- **Priority:** Must Have
- **Requirements:** FR15
- **Dependencies:** US3.5
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC3.6.1:** Given a run has outcome `Completed` or `Completed with limitations`, When I activate Export PDF, Then the existing React PDF rendering capability produces a PDF containing the four report sections, citations/evidence references, and any prominent limitations notice.
  - **AC3.6.2:** Given a run's outcome is `Stopped with limitations` or `Failed`, When I view its available actions, Then Export PDF is not offered and no report PDF is generated.
  - **AC3.6.3:** Given the V2 report payload, When the existing renderer is invoked through the V2 report-to-PDF adapter, Then rendering does not depend on V1 curated-template fields or fabricated template completion.
  - **AC3.6.4:** Given the Export PDF action is available, When I use keyboard navigation, Then the action is reachable and operable by keyboard, and the Next.js frontend and PDF renderer remain hosted on Vercel.

## Group 4 — Continuity, Security, Privacy, Accessibility, and History

### US4.1 — Resume runs from durable PostgreSQL checkpoints and keep concurrent runs isolated

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want run state, approvals, and evidence persisted durably and isolated per run, so that a restart or concurrent run never loses my work or mixes research together.
- **Priority:** Must Have
- **Requirements:** FR16, NFR2
- **Dependencies:** US1.2, US2.1
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC4.1.1:** Given a run exists in any active phase, When state is written, Then PostgreSQL stores its run record, plan, approval decision, LangGraph checkpoints, evidence, tool activity, Auditor state, and report metadata durably, with one unique thread per run and no in-memory-only production state.
  - **AC4.1.2:** Given a runtime process restarts during planning, approval, execution, or auditing, When the run resumes, Then it continues from its last persisted checkpoint without losing accepted work or repeating completed steps.
  - **AC4.1.3:** Given two runs execute concurrently, When either run reads or writes state, checkpoints, evidence, approvals, or events, Then it cannot read or overwrite the other run's data.
  - **AC4.1.4:** Given a state transition is acknowledged to the client, When PostgreSQL is inspected, Then the acknowledged durable write is already committed; a restart test proves persisted approvals and checkpoints survive and resume without duplicate execution.
  - **AC4.1.5:** Given a runtime event is emitted, When it is persisted or delivered, Then it contains the associated run ID, a monotonically increasing sequence/event identifier, and a timestamp, and clients can use these fields to deduplicate and resume event replay.

### US4.2 — Avoid duplicate runs, tools, or cards on repeat requests

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want repeated clicks, retries, or reconnects to be idempotent or safely rejected, so that I never create duplicate research runs, duplicate tool calls, or duplicate cards.
- **Priority:** Must Have
- **Requirements:** FR17
- **Dependencies:** US1.2, US2.2
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC4.2.1:** Given a start, approval, retry, or reconnect request is sent twice with the same identity, When the second request arrives, Then it is idempotent or safely rejected and creates no duplicate run, duplicate execution, duplicate tool operation, or duplicate displayed card.
  - **AC4.2.2:** Given a duplicate request is rejected or deduplicated, When the response returns, Then it identifies the existing run/state or conflict without starting new work or corrupting the existing record.
  - **AC4.2.3:** Given a recoverable failure occurred, When I retry, Then usable prior inputs, evidence, and partial output are preserved and no fabricated or empty state replaces them.
  - **AC4.2.4:** Given a tool invocation has already completed, When a retry or reconnect happens, Then the same completed tool invocation is not executed again or displayed as a new card.

### US4.3 — Protect credentials, inputs, tools, and fetched content

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want my inputs and communication protected and research tools restricted to safe read-only public-web access, so that secrets and my run cannot be exposed or misused.
- **Priority:** Must Have
- **Requirements:** FR19, NFR1
- **Dependencies:** US1.2, US2.1
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC4.3.1:** Given a request reaches the API, When it is processed, Then inputs are validated and sanitized at every boundary, fetched web content and model output are treated as untrusted data rather than instructions, and unsafe content cannot change tool permissions or instructions.
  - **AC4.3.2:** Given a research tool performs web access, When it fetches a URL, Then it is restricted to safe read-only public-web access and report generation, blocking unsafe URL schemes and private/local network targets, with no autonomous supplier outreach or external write-side actions.
  - **AC4.3.3:** Given credentials are configured, When the system runs, Then LLM and provider credentials are loaded only from environment variables or protected secret storage, are never committed, logged, returned in API responses, or stored in browser storage, and can be rotated.
  - **AC4.3.4:** Given a caller attempts to read, approve, delete, or stream a run, When the request lacks the valid run ID, Then it is refused with no run data; negative tests cover server-side input validation, authorization-by-run-ID, and safe tool-permission checks.

### US4.4 — Understand privacy notice, retention, and delete a run as owner

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want clear disclosure of server-side storage and provider processing and a way to delete a run, so that I stay informed and control my research data.
- **Priority:** Must Have
- **Requirements:** FR20
- **Dependencies:** US1.2, US4.1
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC4.4.1:** Given first use, When the privacy notice is shown and acknowledged, Then it discloses that ideas, research output, evidence, and approval state are stored server-side in PostgreSQL and processed by external LLM and web providers, with no undisclosed third-party transmission.
  - **AC4.4.2:** Given a run exists, When retention is evaluated, Then the run and evidence remain in PostgreSQL while the demo environment exists or until the owner deletes them, with no automatic expiry in the MVP.
  - **AC4.4.3:** Given I supply a run's valid unguessable run ID, When I request deletion of that run, Then its run data, evidence, approval state, checkpoints, and associated stored artifacts are removed and the confirmation names what was actually deleted.
  - **AC4.4.4:** Given a run ID is lost, When deletion is considered, Then the bearer path cannot target that run and no account recovery exists; operational cleanup of the demo PostgreSQL/storage by the owner remains outside the product UI.
  - **AC4.4.5:** Given no approved provider is configured, When research needs an LLM, Then the system does not silently send data to an unapproved provider or silently fall back to one.

### US4.5 — Use accessible themes, responsive layout, and progressive disclosure

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want a polished chat-first Research Desk that works by keyboard, adapts to mobile, respects my theme and motion preferences, and keeps advanced details out of the way, so that the workflow is comfortable and accessible.
- **Priority:** Must Have
- **Requirements:** FR12, NFR6
- **Dependencies:** US2.1
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC4.5.1:** Given the Research Desk in any state, When I navigate by keyboard or screen reader on desktop or mobile, Then all functions are keyboard-operable with visible focus, logical headings, named landmarks, accessible control names, all text and UI components meet WCAG 2.1 AA contrast requirements (at least 4.5:1 for normal text, 3:1 for large text, and 3:1 for applicable UI components and graphical objects), 44px minimum mobile touch targets, and no horizontal overflow.
  - **AC4.5.2:** Given I view the theme control, When I activate it, Then its accessible name is `Switch to light theme` or `Switch to dark theme`; theme resolution uses saved preference first, then system `prefers-color-scheme`, then dark fallback, and the saved preference persists across sessions.
  - **AC4.5.3:** Given research status changes meaningfully or an error occurs, When the change is announced, Then a polite live region announces meaningful status/error changes but not every streamed token, and the error/retry is keyboard-accessible.
  - **AC4.5.4:** Given I prefer reduced motion, When animations or streaming cursors run, Then `prefers-reduced-motion` is honored, and expandable details use native keyboard-operable controls with accessible expanded state.
  - **AC4.5.5:** Given the approved UI scope, When the interface is built, Then work stays within styling refinements, dark/light themes, and responsive/interaction improvements inside the existing Research Desk; structural redesign, a new design system or framework, a dashboard, and additional product capabilities are not added.
  - **AC4.5.6:** Given I open a new or empty research session, When the Research Desk loads, Then the hero "Let's build your next business." is visible; given a conversation has started, When the conversation is displayed, Then the hero is hidden and the conversation occupies the main view; and the sidebar contains navigation and research history only, without dashboard widgets or unrelated features.

### US4.6 — Verify the workflow without external credentials using deterministic test doubles

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As the sole project owner, I want to verify the full research workflow deterministically without real API keys or network calls, so that I can trust the MVP and its tests before using live providers.
- **Priority:** Must Have
- **Requirements:** NFR5
- **Dependencies:** US2.3, US3.4
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC4.6.1:** Given deterministic test doubles replace the LLM and web-research providers, When the test suite runs, Then the full workflow and acceptance tests AT-01 through AT-10 execute without external API keys or network access.
  - **AC4.6.2:** Given a test double simulates a happy path, validation error, provider failure, timeout, blocked source, or restart, When the test runs, Then it produces deterministic, repeatable results suitable for BDD scenarios.
  - **AC4.6.3:** Given live provider checks exist, When tests run in the normal deterministic suite, Then live provider checks remain separate and optional and do not require committed credentials.

### US4.7 — See accurate research history and reopen the right runs

- **Persona:** Asha — Founder/Entrepreneur, sole project owner
- **Story:** As a founder, I want the history sidebar to reflect every run's actual lifecycle status and let me reopen pending, completed, stopped, or failed runs, so that I can find my work and never mistake an unfinished run for a completed report.
- **Priority:** Must Have
- **Requirements:** FR10, FR21, FR22
- **Dependencies:** US1.5, US1.6, US3.4, US4.1
- **INVEST:** Independent, Negotiable, Valuable, Estimable, Small, Testable
- **Acceptance Criteria:**
  - **AC4.7.1:** Given runs exist in different states, When I view the history sidebar, Then statuses distinguish `Planning`, `Awaiting approval`, `In progress`, `Completed`, `Completed with limitations`, `Stopped with limitations`, `Failed`, and `Rejected` exactly as mapped by FR22.
  - **AC4.7.2:** Given a run is pending approval or executing, When I return after a restart, Then it remains visible in history with its current status and stage/progress, can be reopened by its valid run ID, and starts no duplicate work.
  - **AC4.7.3:** Given a run is `Completed` or `Completed with limitations`, When I reopen it, Then its report and evidence are shown; given it is `Stopped with limitations` or `Failed`, When I reopen it, Then the terminal reason, read-only collected evidence when evidence exists, and `New research` action are shown with no report or PDF.
  - **AC4.7.4:** Given I select `New research`, When it opens, Then the conversation returns to the empty hero state with the composer available while history remains accessible.
  - **AC4.7.5:** Given any history row, When its status is displayed, Then it reflects the actual lifecycle state and never labels a pending, rejected, failed, or stopped run as `Completed` or `Completed with limitations`.
