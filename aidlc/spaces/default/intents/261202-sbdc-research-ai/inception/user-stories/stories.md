# User Stories

Format: INVEST-checked stories with Given/When/Then acceptance criteria (team practice). Priorities are MoSCoW; the MVP boundary is decided at Delivery Planning. Breakdown: by workflow (input → research → result → PDF → history → shell). IDs: `US{group}.{seq}` / `AC{group}.{seq}.{criterion}`.

## Workflow 1 — Input & place

### US1.1 — Free-text idea capture
As Asha, I want to type what I feel or want to build in one free-text box, so that I can start from a messy thought instead of a form.

- Priority: Must Have
- Requirements: FR1, FR1.1
- Dependencies: none
- Acceptance criteria:
  - **AC1.1.1** Given the start view, When Asha types text containing emoji, mixed unicode, and up to a few thousand characters, Then the input accepts all of it without breaking or truncating her words.
  - **AC1.1.2** Given any text she has typed, When she submits, Then exactly one research run starts with her text as the query.
- INVEST notes: Independent (first story of the flow), small, directly testable.

### US1.2 — Place from her words, asked when missing
As Asha, I want the place read from my own words, and a question only when I didn't say one, so that research is about *my* locality and never a market I never chose.

- Priority: Must Have
- Requirements: FR1.2 [project rule — place from input, never assumed]
- Dependencies: US1.1
- Acceptance criteria:
  - **AC1.2.1** Given Asha's text names a place or region (e.g. "near Bengaluru"), When research starts, Then that place is used as the scope and no place question is shown.
  - **AC1.2.2** Given Asha's text names no place, When she submits, Then the product asks for her place before any research starts and does not default to a whole-world or hidden market.
  - **AC1.2.3** Given the place question is shown, When she answers it, Then her answer becomes the scope for this run (and she can change it before starting).
- INVEST notes: independent behavior slice, testable against the standing Correction.

### US1.3 — Blocked empty input, single submit
As Asha, I want empty input blocked and double submits ignored, so that I don't start a blank or duplicate research run.

- Priority: Must Have
- Requirements: FR1.3
- Dependencies: US1.1
- Acceptance criteria:
  - **AC1.3.1** Given the input box is empty or whitespace-only, When she presses submit, Then nothing runs and an inline hint tells her what to write.
  - **AC1.3.2** Given a run has just started, When she double-clicks submit or presses Enter twice, Then only one run starts.
- INVEST notes: small guard story, independently testable.

## Workflow 2 — Research run

### US2.1 — Fixed shortlist near her locality
As Asha, I want research over a fixed shortlist of 3–5 candidate sectors near my locality using free sources, so that I get comparable options instead of an open-ended search.

- Priority: Must Have
- Requirements: FR2, FR2.1
- Dependencies: US1.2
- Acceptance criteria:
  - **AC2.1.1** Given a confirmed place, When research runs, Then 3–5 candidate sectors near that locality are evaluated.
  - **AC2.1.2** Given the founder-provided OpenAI-compatible key and free/public sources, When research runs, Then no paid market-data feed is contacted.
- INVEST notes: vertical slice of the core loop.

### US2.2 — Chat-style streaming with inline progress
As Asha, I want the research to stream back like an AI chat with progress on the start screen, so that I can see it working instead of staring at a spinner.

- Priority: Must Have
- Requirements: FR2.2 [project rule — streaming like a chat], NFR1
- Dependencies: US2.1
- Acceptance criteria:
  - **AC2.2.1** Given a run has started, When partial results arrive, Then each chunk appears incrementally in the response area, chat-style, while the run continues.
  - **AC2.2.2** Given a run of any duration, While it streams, Then progress stays visible inline on the start screen with no fixed time cap ending the run.
- INVEST notes: the signature experience; independently testable with a fake stream.

### US2.3 — Interrupted stream: plain error and Retry
As Asha, I want a plain-language error with Retry when the stream breaks, so that I never mistake a half-written result for a finished one.

- Priority: Must Have
- Requirements: FR2.3
- Dependencies: US2.2
- Acceptance criteria:
  - **AC2.3.1** Given a run is streaming, When the stream is interrupted, Then a plain-language error with a Retry control is shown in place of the partial output.
  - **AC2.3.2** Given the interrupted state, When Asha does nothing, Then no "complete" result, report, or download option is presented for that run.
- INVEST notes: degradation slice of the stream.

### US2.4 — Partial-source failures labeled
As Asha, I want parts of the research labeled incomplete when some sources failed, so that I know how much to trust the result.

- Priority: Should Have
- Requirements: FR2.4
- Dependencies: US2.2
- Acceptance criteria:
  - **AC2.4.1** Given some sources failed while others succeeded, When the result renders, Then the incomplete parts are labeled as such in plain language.
  - **AC2.4.2** Given all sources failed, When the result would render, Then the run is treated as failed (US2.3 path), not as a complete result with empty sections.
- INVEST notes: independent labeling rule, testable with mixed fixtures.

## Workflow 3 — Result

### US3.1 — Recommendation, trending signal, problem statement
As Asha, I want the result to name the sector to choose, flag what's hot right now, and write my problem statement, so that I leave with a decision and the words to explain it.

- Priority: Must Have
- Requirements: FR3, FR3.1
- Dependencies: US2.1
- Acceptance criteria:
  - **AC3.1.1** Given a completed run, When the result renders, Then one sector is recommended from the shortlist with its reasoning.
  - **AC3.1.2** Given the completed research, When the result renders, Then a trending-sector signal ("what's hot right now") is included.
  - **AC3.1.3** Given the chosen sector, When the result renders, Then a written problem statement for that sector is included.
- INVEST notes: one value slice of the output; each AC separately verifiable.

### US3.2 — Startup contacts scoped to her place
As Asha, I want contacts of recent startups scoped to my place, so that I can look at real examples near me.

- Priority: Should Have
- Requirements: FR3.2
- Dependencies: US3.1
- Acceptance criteria:
  - **AC3.2.1** Given the place in effect for the run, When the result renders, Then listed recent-startup contacts are scoped to that place.
  - **AC3.2.2** Given contacts could not be scoped or found, When the result renders, Then the section says so rather than showing unrelated entries.
- INVEST notes: independent section, mockable source.

## Workflow 4 — Report (PDF)

### US4.1 — Short or Deep depth choice
As Asha, I want to choose Short or Deep report depth, so that I can trade time for detail on each run.

- Priority: Must Have
- Requirements: FR4.1
- Dependencies: US3.1
- Acceptance criteria:
  - **AC4.1.1** Given a completed result, When Asha chooses depth, Then the choice is Short or Deep and the chosen depth is what the report is generated from.
  - **AC4.1.2** Given she does not choose, Then a default depth is pre-selected and visible before download.
- INVEST notes: small choice slice.

### US4.2 — Download PDF to her device
As Asha, I want to download the report as a PDF on my device, so that I can keep and share it myself with no account.

- Priority: Must Have
- Requirements: FR4, FR4.2
- Dependencies: US4.1
- Acceptance criteria:
  - **AC4.2.1** Given a completed result and chosen depth, When she presses download, Then a PDF containing the run's sector analysis is saved to her device. Content assertions (re-baseline R3): PDF text extraction contains every sector section title and ≥2 chart labels; the document embeds ≥2 rendered chart figures. Download-plumbing tests alone do NOT satisfy this AC.
  - **AC4.2.2** Given the download completes, Then no shareable link or hosted copy is offered (out of scope by decision).
- INVEST notes: end-to-end vertical slice.

## Workflow 5 — History

### US5.1 — Left-sidebar history on every screen
As Asha, I want my past reports in a left sidebar reachable from every screen, like ChatGPT, so that I can jump back to earlier research without hunting.

- Priority: Must Have
- Requirements: FR5 [project rule — left sidebar like ChatGPT]
- Dependencies: US2.2 (a run must be able to finish and save)
- Acceptance criteria:
  - **AC5.1.1** Given one or more saved reports, When Asha is on any screen (start, streaming, result, report), Then the left sidebar lists her history and is visible/expandable there.
  - **AC5.1.2** Given the sidebar, When she selects a past report, Then she is taken to that report's stored view.
- INVEST notes: standing design rule made testable.

### US5.2 — Saved runs appear after completion
As Asha, I want each finished research run saved automatically, so that my history fills up without me doing anything.

- Priority: Must Have
- Requirements: FR5, FR5.1 (storage half)
- Dependencies: US3.1
- Acceptance criteria:
  - **AC5.2.1** Given a run completes, When it finishes, Then the report is saved on her own device and appears in the sidebar.
  - **AC5.2.2** Given an interrupted or failed run (US2.3), Then nothing is saved as a complete report.
- INVEST notes: storage slice, independent of sidebar chrome.

### US5.3 — Empty history guides the first run
As Asha, I want an empty sidebar that points me to my first research, so that a fresh visit doesn't look broken.

- Priority: Should Have
- Requirements: FR5.1
- Dependencies: US5.1
- Acceptance criteria:
  - **AC5.3.1** Given no saved reports exist, When any screen loads, Then the sidebar shows an empty state that guides her to start the first research.
- INVEST notes: smallest possible polish slice.

## Workflow 6 — Site shell & degradation

### US6.1 — Responsive shell with accessible defaults
As Asha, I want the site to work in desktop and mobile browsers with a clean default look and controls I can operate by keyboard, so that nothing gets in the way of the research.

- Priority: Must Have
- Requirements: FR6, FR6.1, NFR2
- Dependencies: none (shell is the frame for all workflows)
- Acceptance criteria:
  - **AC6.1.1** Given any workflow screen, When viewed in a current desktop and a current mobile browser, Then layout and controls work on both.
  - **AC6.1.2** Given the start view, Then it uses a clean default look (brand TBD) with labeled inputs, keyboard-operable controls, readable contrast, and no color-only indicators.
- INVEST notes: horizontal-feeling but shippable as one shell slice with per-screen checks.

### US6.2 — Unavailable research says so, never fakes completion
As Asha, I want a clear "Research is temporarily unavailable" message when the key is missing or used up, and a retryable message on hosting cold starts, so that I always know what happened and what to do.

- Priority: Must Have
- Requirements: NFR4, NFR5
- Dependencies: US2.1
- Acceptance criteria:
  - **AC6.2.1** Given the model key is missing or exhausted, When she starts a run, Then "Research is temporarily unavailable" (plain language) is shown and no partial result renders as finished.
  - **AC6.2.2** Given a request outlives the free-tier idle window, When it fails, Then a retryable message is shown instead of an error page.
- INVEST notes: two degradation sources, one user-visible contract; both testable with fault injection.

### US6.3 — Key stays invisible, privacy notice present
As Asha, I want the founder's API key never shown to me and a short privacy notice about what I type, so that I trust the product with my half-formed ideas.

- Priority: Must Have
- Requirements: NFR3
- Dependencies: US1.1
- Acceptance criteria:
  - **AC6.3.1** Given any screen or report, Then the OpenAI-compatible key never appears in the UI, network responses shown to her, logs she can see, or the PDF.
  - **AC6.3.2** Given the input flow, Then a basic privacy notice covering what users type is reachable from the start view.
- INVEST notes: compliance slice, independently auditable.

## Coverage note

17 stories across the six workflows. Every FR1–FR6 / NFR1–NFR5 element is mapped in `traceability.json`. Standing project rules are carried as explicit stories: place-from-input (US1.2), chat-style streaming (US2.2), left-sidebar history (US5.1).

## Re-baseline R3 (2026-12-04) — depth stories

### US6.1 — Numbers an entrepreneur can plan with (FR6)
As Asha, I want the report to show an unit-economics band for the chosen sector
(capex, monthly costs, margin, break-even, cost structure), so that I can judge
whether the business is financeable.

- Priority: Must Have
- Requirements: FR6
- Dependencies: US3.1
- Acceptance criteria:
  - **AC6.1.1** Given a completed run, Then the result and PDF contain an economics band with capex/monthly/margin ranges and a break-even note, every value labeled "curated benchmark — verify locally".
  - **AC6.1.2** Given the economics values, Then none of them originate from the language model (they come from the curated sector templates) — asserted by test.

### US6.2 — Regulatory checklist (FR7)
As Asha, I want a checklist of licences/registrations for the chosen sector with
the issuing authority, so that I know the compliance steps before starting.

- Priority: Must Have
- Requirements: FR7
- Dependencies: US3.1
- Acceptance criteria:
  - **AC6.2.1** Given a completed run, Then the result and PDF contain ≥3 regulation items, each with name and authority.

### US6.3 — Citations on every claim (FR8)
As Asha, I want each section to list the sources actually used, so that I can
trust and verify the analysis.

- Priority: Must Have
- Requirements: FR8
- Dependencies: US2.2
- Acceptance criteria:
  - **AC6.3.1** Given a completed run, Then each section event carries ≥1 citation URL and the UI lists them under the section.
  - **AC6.3.2** Given the PDF, Then it lists the citations per section (content assertion).

### US6.4 — ≥2 source classes (FR9)
- Acceptance criteria:
  - **AC6.4.1** Given a run where ≥2 source classes respond, Then research notes include facts from both classes; where a class fails, FR2.4 degradation labeling applies and the run may still complete.
