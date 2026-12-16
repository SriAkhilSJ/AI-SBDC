# User Flow

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`), the scope document (`ideation/scope-definition/scope-document.md`), the intent backlog (`ideation/scope-definition/intent-backlog.md`), and the confirmed answers in `rough-mockups-questions.md` (Q1–Q7).

## Happy Path

```text
Open Research Desk
        |
        v
Submit business idea
        |
        v
Director generates dynamic plan
        |
        v
Human reviews and approves
        |
        v
Market + Competitor research
        |
        v
Evidence collection
        |
        v
Auditor validation
        |
   Unsupported claims?
     /             \
   Yes              No
    |                |
    v                v
Bounded rework    Final report
(max 2 cycles)       |
    |                v
    +----------> Final report
                     |
                     v
                 PDF export
```

## Happy Path Steps

1. **Open Research Desk** — the existing chat-style page opens with the left report-history sidebar, main research thread, and bottom composer.
2. **Submit a business idea** — user enters an idea, objectives, and constraints in the composer and selects **Send**. The idea appears as a user message in the thread.
3. **Director generates a dynamic research plan** — the Director produces a plan for this specific idea (not a hardcoded sector list). The plan appears inside the same continuous response with a clear **Awaiting approval** status.
4. **Human reviews and approves** — user reads the plan card showing what will be researched, then selects **Approve plan**. Research cannot start before this explicit approval. Approval is persisted and can resume after a restart.
5. **Market + Competitor research** — approved plan tasks are assigned to Market Intelligence and Competitor Intelligence workers. Progress streams into the same chat response. Market and Competitor findings appear as they are gathered; streaming is labelled as in progress, not complete.
6. **Evidence collection** — each evidence record includes source URL, retrieval date, and supporting excerpt. Evidence cards appear in the thread with links and dates.
7. **Auditor validation** — the Auditor checks claims against evidence. If claims are unsupported, it requests bounded rework (maximum two cycles) and shows the current cycle count.
8. **Final report** — the Auditor-approved result is presented as four clearly separated sections: Verified findings, Estimates, Assumptions, and Unknowns & limitations, with references to evidence records.
9. **PDF export** — user selects **Export PDF**; the existing PDF renderer generates the report. The action is keyboard-accessible.

## Alternative and Error Paths

### Plan rejection / Request changes
```text
Plan awaiting approval
   |
   | Request changes
   v
Focus moves to composer / inline field
   |
   v
User describes changes -> Director revises plan
   |
   v
Awaiting approval again (research not started)
```
- Research does not begin.
- The user's input is preserved.
- The revised plan is shown before any research starts.

### Invalid input
```text
User selects Send with empty/invalid idea
   |
   v
Validation error near field ("Please enter a business idea before sending.")
   |
   v
User's typed content is kept; no run is created
```

### Provider / network failure
```text
Research in progress
   |
   | LLM provider unavailable / rate-limited / network error
   v
"Research paused - could not reach the AI provider." + Try again
   |
   v
Retry or resume; no fabricated fallback report or unapproved provider
```

### Blocked or unavailable sources / partial evidence
```text
Research worker cannot retrieve a source
   |
   v
Partial results remain visible
   |
   v
Gap is reported as a limitation; no invented evidence
   |
   v
Report labels limitation clearly (unknowns/limitations section)
```

### Interrupted streaming / reconnect
```text
Connection drops while streaming
   |
   v
Banner: "Connection lost. Reconnecting to run_... No duplicate run will be created."
   |
   v
Reconnect uses the persisted run/checkpoint and resumes streaming
```

### Runtime restart during approval
```text
Plan awaiting approval -> runtime restarts
   |
   v
Run and approval state persist (durable PostgreSQL checkpoint)
   |
   v
User returns, sees same plan awaiting approval, approves, and workflow resumes
```

### Auditor stop conditions
```text
Auditor finds unsupported claims
   |
   v
Bounded rework cycle 1 of 2
   |
   |-- still unsupported --> cycle 2 of 2
   |                            |
   |                            |-- supported --> final report
   |                            |
   |                            +-- still unsupported --> classify as estimate/assumption/unknown,
   |                                                      or stop with explicit limitations
   |
   +-- supported --> final report
```
- Unsupported claims are never presented as verified facts.
- Maximum two rework cycles per research run.
- After two cycles, the run completes with limitations or stops explicitly with limitations.

## State Summary

| State | UI behavior |
|---|---|
| Empty first use | Guidance, example ideas, composer; no blank screen and no template fallback |
| Loading / streaming | Skeleton cards and live status; clearly not a completed report |
| Approval pending | Plan card with clear status; Approve and Request changes controls |
| Validation error | Field-level message near input; typed content kept; no run created |
| Provider / network error | Plain-language explanation and retry; no fabricated fallback |
| Blocked source / partial evidence | Partial results visible; gap labelled as limitation |
| Interrupted stream / reconnect | Reconnect to existing run; no duplicate run |
| Final report | Verified / Estimates / Assumptions / Unknowns sections plus evidence table and PDF export |
