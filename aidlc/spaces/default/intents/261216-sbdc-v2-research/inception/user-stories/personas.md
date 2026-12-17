# Personas

## Primary Persona

### Asha — Founder/Entrepreneur and Sole Project Owner

- **Role:** Founder/Entrepreneur evaluating an unfamiliar business idea; also the single project owner and only user of AI-SBDC in the MVP.
- **Goals:**
  1. Understand whether an unfamiliar business idea is worth pursuing using real, traceable evidence rather than generic templates.
  2. See clearly what is verified, estimated, assumed, unknown, or blocked before committing time or money.
  3. Keep control of the workflow by approving the research plan before any research executes and by deleting her own research data.
  4. Recover her work after a disconnect, browser close, or runtime restart without duplicate runs or lost evidence.
- **Pain Points:**
  - Research tools that fabricate confident answers or fall back to fixed sector templates.
  - Not being able to tell which claims have real sources, which are estimates, and which are simply unknown.
  - Losing progress when a streaming session drops or a server restarts.
  - Hidden third-party data handling, unclear retention, or no way to delete a research run.
  - Dense dashboards or noisy logs that hide the current research status and next action.
- **Tech Comfort:** Medium–high; comfortable with a chat-style web app, keyboard navigation, PDF downloads, and reviewing cited evidence.
- **Frequency:** Occasional — evaluates a business idea across one complete research run at a time; may keep several runs in history.
- **Context:** Works alone with AI agents; uses the chat-first Research Desk on desktop and mobile; has no separate account login or multi-user roles in the MVP. Possession of an opaque run ID is her access capability, while she remains the owner and plan approver.

## Journey State Variants (Same Persona)

These are contexts of Asha's single persona, not separate user roles:

- **First-time visitor:** Opens the empty Research Desk, sees the "Let's build your next business." hero, and enters an idea.
- **Planning:** Waits while the Director builds a dynamic plan; sees that nothing has been researched yet.
- **Approver:** Reviews the plan awaiting approval and chooses Approve or Reject plan / Revise idea.
- **Researcher:** Watches real streaming progress, inline tool cards, evidence citations, and Auditor rework.
- **Recovering user:** Reconnects after a dropped stream or leaves/reopens the app while a run is executing or paused; finds the run in history and resumes without duplicates.
- **Report reader:** Reads the four report sections (Verified findings, Estimates, Assumptions, Unknowns & limitations) and exports PDF when completed.
- **Limitation reviewer:** Reviews collected evidence when a run stops or fails, or reads the prominent limitations notice on a completed-with-limitations report.
- **Returning owner:** Returns to history to reopen a run or delete a run's data and receives the privacy notice disclosure.

## Persona Relationships and Priority

- **Primary and only persona:** Asha, Founder/Entrepreneur and sole project owner.
- **No separate personas in the MVP:** No SBDC advisor/reviewer persona, no separate Administrator persona, and no multi-user permissions or shared workspace roles exist in the approved scope.
- **Priority:** All Must Have stories serve Asha's single end-to-end research journey. Journey-state variants are listed on stories for clarity; they do not create additional user accounts.

## Story Map by Journey Step

| Journey context | Stories |
|---|---|
| Start and plan | US1.1, US1.2, US1.3, US1.4, US1.5, US1.6 |
| Research progress and resilience | US2.1, US2.2, US2.3 |
| Evidence, audit, and report | US3.1, US3.2, US3.3, US3.4, US3.5, US3.6 |
| Continuity, security, privacy, accessibility, and history | US4.1, US4.2, US4.3, US4.4, US4.5, US4.6, US4.7 |
