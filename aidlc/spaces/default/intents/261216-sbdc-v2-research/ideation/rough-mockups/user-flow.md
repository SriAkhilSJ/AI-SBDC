# User Flow

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`), the scope document (`ideation/scope-definition/scope-document.md`), the intent backlog (`ideation/scope-definition/intent-backlog.md`), and the confirmed answers in `rough-mockups-questions.md` (Q1–Q7).

The flow is presented inside AI-SBDC as a chat-first premium AI conversation platform (not a traditional research dashboard): one continuous full-width, left-aligned conversation beside a minimal sidebar (navigation and research history only), hero prompt “Let's build your next business.” for new research, real progressive streaming text, inline research activity and streamable inline tool cards (web search, evidence extraction, PDF writing/export) backed by actual backend events, compact citations beside findings, expandable details collapsed until needed, an always-accessible bottom composer, elegant dark/light themes, refined typography, and reduced-motion support. Underneath, the workflow remains Director → Approval → Researchers → Auditor; approved project scope is not reopened.

Scope boundary: keep the premium chat-first visual direction, but limit the UI work to styling refinements, dark/light themes, and responsive/interaction improvements within the existing Research Desk. Explicitly prohibited: structural UI redesign, a new design system or UI framework, any new dashboard, or additional product capabilities. The SSE streaming event contract is strictly runtime/frontend integration publishing existing runtime/tool events into the conversation — not a new research capability.

## Happy Path

```text
Open Research Desk
        |
        v
Submit business idea + objectives + constraints + place
        |
        v
Director planning (loading: nothing researched yet)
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

1. **Open AI-SBDC** — the current research conversation opens with a minimal sidebar (navigation and research history), the chat thread, and the always-accessible bottom composer. On a fresh visit, show the hero “Let's build your next business.” instead of a blank screen.
2. **Submit business idea** — user enters a business idea, objectives, constraints, and place in the composer and selects **Send**. The idea appears as a user message in the conversation, and the conversation header shows the captured objectives, constraints, and place.
3. **AI-SBDC understanding/planning (loading)** — before the plan appears inline, show streaming text and inline activity steps (“Understanding your business idea / Identifying relevant market research / Preparing research plan…”) with skeleton lines. Nothing has been researched yet.
4. **Director generates a dynamic research plan** — the plan appears inline in the same continuous conversation with an **Plan awaiting approval** status. The task list is generated for this specific idea (not a hardcoded sector template, and not a fixed five-task list). Optional P1 areas are not automatic tasks.
5. **Human reviews and approves** — user reads the inline plan showing what will be researched, then selects **Approve plan**. Research cannot start before this explicit approval. Approval is persisted and can resume after a restart.
6. **Market + Competitor research** — approved plan tasks are assigned to Market Intelligence and Competitor Intelligence workers. Progress streams into the same conversation through text and inline research activity events (completed / in progress / queued). Streaming is labelled as in progress, not complete.
7. **Evidence collection** — each evidence record includes source URL, retrieval date, and supporting excerpt. Compact citations appear beside findings in the conversation; source records show clickable links and retrieval dates.
8. **Auditor validation** — the Auditor checks claims against evidence. If claims are unsupported, it requests bounded rework (maximum two cycles) and shows the current cycle count.
9. **Final report** — the result is presented as four clearly separated sections: Verified findings, Estimates, Assumptions, and Unknowns & limitations, with references to evidence records.
10. **PDF export** — user selects **Export PDF**; the existing PDF renderer generates the report. The action is keyboard-accessible.

## Alternative and Error Paths

### Plan rejection — Reject plan / Revise idea
```text
Plan awaiting approval
   |
   | Reject plan / Revise idea
   v
Plan status becomes Rejected
   |
   v
Focus returns to composer
   |
   v
User revises idea / constraints and submits a new research run
   |
   v
New run starts with Director planning (no research on rejected plan)
```
- Research does not begin for the rejected plan.
- Focus returns to the composer; the user can revise idea/constraints and submit a new research run.
- No automatic same-run Director re-planning is promised or added as a new MVP capability.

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

### Director planning failure
```text
User submits idea
   |
   v
Director planning (loading)
   |
   | plan generation fails (provider/network error)
   v
Alert: "Could not generate a research plan - provider unavailable."
   |
   v
[ Try again ] preserves the idea, objectives, constraints and place
   |
   v
No approval card and no research run are created
```

### Provider / network failure during research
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

### Auditor stop conditions and distinct outcomes
```text
Auditor finds unsupported claims
   |
   v
Bounded rework cycle 1 of 2
   |
   |-- still unsupported --> cycle 2 of 2
   |                            |
   |                            |-- supported --> Final report -> PDF export
   |                            |
   |                            +-- still unsupported after cycle 2
   |                                    |
   |                                    +--> Outcome A: COMPLETES WITH LIMITATIONS
   |                                    |    Final report generated and exportable;
   |                                    |    unresolved claims shown as estimate/
   |                                    |    assumption/unknown with prominent notice.
   |                                    |
   |                                    +--> Outcome B: STOPS EXPLICITLY WITH LIMITATIONS
   |                                         No completed report or PDF export;
   |                                         stopping reason and unresolved claims shown;
   |                                         actions: New research / Review collected evidence.
   |
   +-- supported --> Final report -> PDF export
```
- Unsupported claims are never presented as verified facts.
- Maximum two rework cycles per research run.
- **Complete with limitations** when: both mandatory research capabilities returned usable evidence; the evidence registry contains at least 10 distinct traceable sources across relevant research areas; and remaining unsupported claims can be classified as estimates, assumptions, or unknowns without compromising report integrity. Result: `COMPLETED WITH LIMITATIONS`, final report generated with prominent limitations, PDF export allowed, history status `Completed with limitations`.
- **Stop explicitly with limitations** when: one or both mandatory research capabilities cannot produce usable evidence; evidence is insufficient for a defensible report; or a critical research/evidence-integrity failure prevents responsible completion. Result: `STOPPED WITH LIMITATIONS`, no completed report or PDF, stopping reason and unresolved evidence gaps shown, actions `Review collected evidence` (opens a read-only evidence view listing collected records with source links, retrieval dates, excerpts, and unresolved gaps; no report/PDF is generated) and `New research`, history status `Stopped with limitations`.
- Successful report history status: `Completed`. Never label a stopped run as Completed.

## Flow Presentation Rules

- Chat-first: one continuous full-width, left-aligned conversation, not a dashboard card grid or centered narrow column; minimal sidebar contains only navigation and research history; composer spans the available width.
- New research opens with left-aligned hero “Let's build your next business.” and “Tell me your idea. I'll investigate the opportunity, gather evidence and challenge the assumptions.”
- Real progressive streaming text; every AI response streams progressively. Research activity and tool invocations appear inline in the conversation as first-class items (web search, evidence extraction, PDF writing/export, etc.) — not fake animated progress or a separate progress dashboard. Research must never look complete while streaming.
- Streamable tool cards update in place by stable invocation ID through queued → running → completed/error; results remain visible after completion; errors preserve partial output and offer safe retry. PDF export shows discrete preparation/writing/completion stages unless real progress events exist — never fake a percentage.
- Backend publishes SSE events as work happens: assistant text deltas, research activity, tool queued/started/output/completed/failed, evidence discovered, auditor started/completed, report section deltas, run completed/failed. Reconnect resumes from the last acknowledged event without duplicate runs, tool cards, or tool executions.
- Plan approval pauses the same conversation; after approval, research/evidence/Auditor/report continue in that same thread.
- Compact citations appear beside relevant findings; source records show URL, retrieval date, excerpt preview. Evidence details always show clickable source links and retrieval dates.
- Reconnecting resumes the existing run; never creates a duplicate run.
- Visual direction: premium AI conversation platform inside existing structure; refined dark theme with light theme option; restrained accent; elegant typography; subtle borders; minimal clutter; keyboard-first accessibility; `prefers-reduced-motion` respected.
- Header theme control on desktop and mobile is labelled "Switch to light theme" / "Switch to dark theme", keyboard accessible with visible focus; theme resolution: saved preference first, then system theme (`prefers-color-scheme`), falling back to dark if unavailable; user preference persists across sessions.
- Progressive disclosure defaults: research activity summary visible with detailed logs collapsed; evidence source/date/short excerpt preview visible; full raw excerpts collapsed; technical metadata collapsed; Auditor reasoning/details summary visible and expandable — using native controls with `aria-expanded`, keyboard support, and accessible labels.
- Rejecting a plan becomes Rejected and returns focus to the composer for a new research run; no automatic same-run Director re-planning is added.
- Underlying intelligence remains the Director → Approval → Researchers → Auditor workflow. Allowed: styling refinements, dark/light themes, responsive/interaction improvements within the existing Research Desk. Explicitly prohibited: structural UI redesign, new design system or UI framework, new dashboard, or additional product capabilities; approved scope is not reopened. The SSE streaming event contract is strictly runtime/frontend integration publishing existing runtime/tool events into the conversation — not a new research capability.

## State Summary

| State | UI behavior |
|---|---|
| Empty first use | Hero “Let's build your next business.” + “Tell me your idea. I'll investigate the opportunity, gather evidence and challenge the assumptions.” + composer; no blank screen and no template fallback |
| Director planning (loading) | Inline activity steps “Understanding your business idea / Identifying relevant market research / Preparing research plan…” + skeleton lines; nothing researched yet |
| Plan generation failed | Error alert with plain explanation and Try again; input preserved; no approval card |
| Loading / streaming | Progressive text + inline research activity; live status announced politely; not complete; compact citations beside findings |
| Streamable tool cards | First-class inline conversation items for web search, evidence extraction, PDF writing/export and future tools; queued → running → completed/error; update in place by invocation ID; results stay visible; partial output preserved |
| Approval pending | Inline plan with clear status; Approve and Reject plan / Revise idea controls |
| Validation error | Field-level message near composer; typed content kept; no run created |
| Provider / network error | Plain-language explanation and retry; no fabricated fallback |
| Blocked source / partial evidence | Partial results visible; gap labelled as limitation |
| Interrupted stream / reconnect | Reconnect to existing run; no duplicate run |
| Auditor cycle 2: completes with limitations | Final report generated/exportable; unresolved claims labelled and prominent limitation notice; history status Completed with limitations |
| Auditor cycle 2: stops explicitly with limitations | No completed report/PDF; stopping reason and unresolved claims shown; New research / Review collected evidence (read-only evidence view); history status Stopped with limitations |
| Final report | Verified / Estimates / Assumptions / Unknowns sections in conversation + citations + PDF export |
