# Wireframes

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`), the scope document (`ideation/scope-definition/scope-document.md`), the intent backlog (`ideation/scope-definition/intent-backlog.md`), and the confirmed answers in `rough-mockups-questions.md` (Q1–Q7).

Low-fidelity layout and interaction wireframes only. All source names, URLs, claims, and figures below are placeholders for illustration, not real evidence.

## Visual and Interaction Direction — Chat-First

AI-SBDC should visually feel like a **premium AI conversation platform**, not a traditional research dashboard, **within the existing Research Desk structure**. This is a styling and interaction-quality refinement, not a structural redesign.

- **Scope allowance:** styling refinements, dark/light themes, and responsive/interaction improvements inside the existing Research Desk only.
- **Explicitly prohibited:** structural UI redesign, a new design system or UI framework, any new dashboard, or any additional product capabilities. Do not reopen approved project scope.
- **SSE boundary:** the SSE streaming event contract is strictly runtime/frontend integration that publishes existing runtime/tool events into the conversation; it is not a new research capability.
- **Chat-first:** one continuous conversation, not a dashboard card grid; full-width left-aligned conversation beside the minimal sidebar (no centered narrow column or symmetric gaps).
- **New research hero:** “Let's build your next business.” — “Tell me your idea. I'll investigate the opportunity, gather evidence and challenge the assumptions.”
- **Real streaming:** text appears progressively as the AI works; streaming must not imply completion; inline research activity and streamable inline tool cards are driven by real backend events (no fake animated progress).
- **Minimal sidebar:** only navigation and research history.
- **Compact citations:** sources appear alongside relevant findings as small citation markers; source details show URL, retrieval date, and excerpt.
- **Expandable details:** detailed logs, raw excerpts, technical metadata, and Auditor reasoning stay hidden until needed.
- **Bottom composer:** always accessible; captures idea, objectives, constraints, and place when relevant.
- **Visual style:** elegant dark theme with a refined light theme option, restrained accent, elegant typography, subtle borders, minimal clutter, responsive desktop/mobile, keyboard-first accessibility, reduced-motion support.
- **Intelligence remains unchanged:** underneath, the workflow is still Director → Approval → Researchers → Auditor, using the approved MVP capabilities and scope.

## 0. Streamable Conversation and Tool Activity

Layout:
- **Full-width, left-aligned conversation** beside the minimal sidebar; no centered narrow column and no symmetric left/right gaps. Use the available width with comfortable padding (e.g., 24–32px). Only individual prose blocks such as the hero paragraph may be capped for readability (e.g., ~760px) while staying left-aligned.
- Hero is left-aligned (“Let's build your next business.”); composer spans the available width beneath the conversation.
- Keep the minimal sidebar (navigation and research history only).

Streaming rules:
- Every AI response streams progressively; assistant text appears as it is generated.
- Research activity and tool invocations stream inline in the same conversation as first-class conversation items — never a separate progress dashboard.
- A reusable Tool Activity component serves web search, evidence extraction, PDF writing/export, and any future tool.
- Tool cards update in place using a stable invocation ID; never create a new card for every event. Results stay visible after completion; errors preserve partial output and offer safe retry where appropriate.
- PDF writing/export shows discrete preparation/writing/completion stages unless real progress events exist — never fake a percentage.

Tool card lifecycle:
- **Queued:** tool name and pending status appear in the conversation.
- **Running:** live status and incremental output appear.
- **Completed:** final result and available actions appear; results remain visible.
- **Error:** plain-language failure, partial results preserved, safe retry offered.

```text
+---------------------------------------------------------------+
| [search icon] Web Search                             [Running] |
| Searching for Indian protein snack brands and product pricing  |
|   ✓ Generated search query                                     |
|   ✓ Searching sources...                                      |
|   ◌ Retrieving and extracting results...                      |
|                                                               |
| > Full technical execution details (collapsed by default)      |
+---------------------------------------------------------------+

+---------------------------------------------------------------+
| [search icon] Web Search                           [Completed] |
| Searching for Indian protein snack brands and product pricing  |
|   ✓ Generated search query                                     |
|   ✓ Searched sources                                           |
|   ✓ Retrieved 4 candidate results                              |
|   ✓ Extracted 3 relevant sources                               |
|                                                               |
| 3 relevant results extracted. Source URLs and retrieval dates  |
| added to the evidence registry. (placeholder results)          |
| > Full technical execution details (collapsed by default)      |
+---------------------------------------------------------------+

+---------------------------------------------------------------+
| [PDF icon] PDF Writing & Export                      [Running] |
| Preparing report sections, writing the PDF and export file     |
|   ✓ Preparing report sections                                  |
|   ◌ Writing PDF document...                                   |
|   ○ Finalizing export file                                     |
| > Full technical execution details (collapsed by default)      |
+---------------------------------------------------------------+
```

Streaming backend contract (runtime/frontend integration only — not a new research capability):
- Scope boundary: SSE publishes existing runtime/tool events into the conversation; it does not add new research capabilities or changes to the approved Director → Approval → Researchers → Auditor workflow.
- Backend publishes events as work happens (SSE for one-way run updates; the existing API handles actions such as approve/plan and retry).
- Suggested envelope: `{ event_id, run_id, type, invocation_id, tool, status, message, timestamp }`.
- Event types include `assistant.message.start`, `assistant.message.delta`, `assistant.message.complete`, `research.activity`, `tool.queued`, `tool.started`, `tool.output.delta`, `tool.completed`, `tool.failed`, `evidence.discovered`, `auditor.started`, `auditor.completed`, `report.section.delta`, `report.completed`, `run.completed`, `run.failed`.
- Frontend finds the relevant conversation message/tool invocation, updates it in place, preserves partial output, ignores duplicate events, and reconnects from the last acknowledged event without duplicate tool cards/executions.
- Meaningful statuses (queued, started, completed, error, approval pending) use a polite live region; never announce every streamed token.

## 1. New Research / Empty State (Desktop)

```text
+------------------------+-------------------------------------------------------+
| AI-SBDC                |  Conversation                  [Switch to light theme]  |
| Research Desk          |                                                       |
| [+ New research]       | Let's build your next business.                       |
|                        | Tell me your idea. I'll investigate the opportunity,  |
| HISTORY                | gather evidence and challenge the assumptions.        |
| > Protein snacks India |                                                       |
|   EV charging Mysuru   |                                                       |
|   Cloud kitchen        |                                                       |
|   Specialty coffee     |                                                       |
|   Pet grooming         |                                                       |
|                        | +---------------------------------------------------+ |
|                        | | Idea, objectives, constraints, place (helper)     | |
|                        | | [ Describe your idea...                        ]  | |
|                        | |                                            [ Send ]| |
|                        | +---------------------------------------------------+ |
+------------------------+-------------------------------------------------------+
```

- Full-width, left-aligned conversation beside the minimal sidebar; no centered narrow column and no symmetric side gaps. Hero text is left-aligned; composer spans the available width.
- Sidebar is minimal: brand, **New research**, research history only.
- Hero appears for a new research; no blank screen and no hardcoded template sector.
- Composer label/helper names all expected inputs: business idea, objectives, constraints, and place when relevant.

## 2. User Submits Idea — AI-SBDC Planning (Loading, Same Conversation)

```text
+---------------------------------------------------------------+
| You                                                           |
| I want to start a protein snacks business in India...         |
|                                                           You |
|                                                               |
| AI-SBDC  [Researching]                                        |
| Let's understand this opportunity first.                      |
| I'm identifying the relevant research areas before creating   |
| your research plan.                                           |
|                                                               |
|   (✓) Understanding your business idea                        |
|       objectives, constraints and place captured              |
|   (✓) Identifying relevant market research                    |
|   (o) Preparing research plan ...                             |
|                                                               |
| The research plan will appear here for your approval before   |
| execution.                                                    |
|                                                               |
| > Detailed planning log (collapsed by default)                |
|                                                               |
| [ composer pinned at bottom: Message...   [ Send ] ]          |
+---------------------------------------------------------------+
```

- Show this loading state between Send and the inline plan.
- Context (idea, objectives, constraints, place) is captured and displayed in the conversation/run header.
- No research has started yet.

## 3. Plan Awaiting Approval — Inline in the Same Conversation

```text
+---------------------------------------------------------------+
| AI-SBDC  [Plan awaiting approval]                             |
|                                                               |
| Here's the research plan I'd run for this idea.               |
| Nothing has been researched yet. Your approval starts the     |
| investigation.                                                |
|                                                               |
|  1  Market demand - demand signals and growth for protein-    |
|     preserved healthy snacks in India                         |
|  2  Competitor landscape - direct/indirect competitors,       |
|     products, pricing and positioning                         |
|  3  Evidence gaps - material claims needing traceable sources |
|     and independent corroboration                             |
|                                                               |
| Tasks are generated for this idea - not a fixed template.     |
| Optional P1 areas are not automatic tasks.                    |
|                                                               |
| [ Approve plan ]   [ Reject plan / Revise idea ]             |
|                                                               |
| Research cannot start until you approve this plan.            |
+---------------------------------------------------------------+
```

- Approval card/area clearly shows exactly what will be researched.
- **Reject plan / Revise idea:** original plan becomes `Rejected`; focus returns to the composer; user revises idea/constraints and submits a new research run. No research begins for the rejected plan. No automatic same-run Director re-planning is promised.
- Plan examples are P0 Market/Competitor/evidence tasks, not a fixed five-task template.

## 4. After Approval — Same Conversation Streams Research and Evidence

- Assistant text streams progressively; inline tool cards (e.g., **Web Search**, **Evidence Extraction**) appear and update queued → running → completed in place; see Section 0.
- Evidence records/citations appear inline in the same conversation; no separate dashboard.

```text
+---------------------------------------------------------------+
| AI-SBDC  [Researching]                                        |
| Plan approved. I'll start with market demand and competitor   |
| evidence, then have the Auditor challenge anything unsupported.|
|                                                               |
|   (✓) Market Intelligence - searching sources and extracting   |
|       findings                                                |
|   (o) Competitor Intelligence - comparing products, pricing   |
|       and positioning ...                                     |
|   ( ) Evidence Auditor - will validate claims and request     |
|       bounded rework                                          |
|                                                               |
|   [skeleton                                  ]                |
|   [skeleton                        ]                          |
| Live status: Researching 2 of 3 areas. Report is not complete.|
|                                                               |
| Healthier snacking demand appears to be rising in metro India |
| [1], while competitor pricing varies by pack size [2].        |
|                                                               |
| Evidence sources                                              |
|  1  Placeholder industry article                              |
|     source.example/placeholder-market-note                    |
|     Retrieved 16 Dec 2026                                     |
|     "Excerpt placeholder: short supporting quote."            |
|     > Full raw excerpt and technical metadata (collapsed)     |
|  2  Placeholder competitor listing                            |
|     source.example/placeholder-competitor-listing             |
|     Retrieved 16 Dec 2026                                     |
|     "Excerpt placeholder: pricing and positioning details."   |
|     > Full raw excerpt and technical metadata (collapsed)     |
|                                                               |
| > Detailed research logs (collapsed by default)               |
+---------------------------------------------------------------+
```

- Inline research activity is part of the conversation; not a separate dashboard.
- Compact citation markers `[1]`, `[2]` appear beside findings; clicking a citation reaches the source detail/evidence record.
- Evidence records show URL, retrieval date, and excerpt preview; full raw excerpts/technical metadata collapse by default.
- Streaming status is announced politely and never appears as a finished report.

## 5. Auditor and Bounded Rework State

```text
+---------------------------------------------------------------+
| AI-SBDC  [Evidence Auditor · Rework cycle 1 of 2]            |
| I found two claims that need stronger evidence before they    |
| can be reported as verified.                                  |
|                                                               |
|  "Demand is growing 18% per year." - No traceable source      |
|  attached. [Needs stronger evidence]                          |
|  "Premium snack buyers will pay Rs X per pack." - Only one    |
|  weak listing found; independent source needed.               |
|  [Second source requested]                                    |
|                                                               |
| I've sent this back for bounded rework. Maximum two rework    |
| cycles; if still unsupported after two cycles, it becomes an  |
| estimate, assumption, or unknown - or the run stops with      |
| explicit limitations.                                         |
|                                                               |
| > Auditor reasoning details (summary visible; expandable)     |
+---------------------------------------------------------------+
```

### 5a. Outcome — COMPLETED WITH LIMITATIONS (report generated)

```text
+---------------------------------------------------------------+
| AI-SBDC  [Complete with limitations]                          |
| Outcome: COMPLETED WITH LIMITATIONS                           |
| The report was produced with unresolved claims clearly        |
| classified as estimates, assumptions, or unknowns.            |
| Unresolved items:                                             |
|  - "Demand grows 18% per year" -> Unknown / limitation        |
|  - "Willingness to pay Rs X" -> Assumption                    |
|                                                               |
| Prominent limitations notice in the final report.             |
| [ View final report ]   [ Export PDF ]                       |
| History status: Completed with limitations                    |
+---------------------------------------------------------------+
```

### 5b. Outcome — STOPPED WITH LIMITATIONS (no completed report)

```text
+---------------------------------------------------------------+
| AI-SBDC  [Stopped with limitations]                           |
| Outcome: STOPPED WITH LIMITATIONS                             |
| The research run stopped because material claims could not be |
| supported after two rework cycles.                            |
| Unresolved items:                                             |
|  - "Demand grows 18% per year" - no traceable source          |
|  - "Willingness to pay Rs X" - conflicting sources            |
|                                                               |
| No final report or PDF export is produced.                    |
| [ Review collected evidence ]   [ New research ]             |
| History status: Stopped with limitations                      |
+---------------------------------------------------------------+
```

Terminal outcome decision rule:
- **Complete with limitations** when all of these hold:
  1. Both mandatory research capabilities returned usable evidence.
  2. The evidence registry contains at least 10 distinct traceable sources across relevant research areas.
  3. Remaining unsupported claims can be classified as estimates, assumptions, or unknowns without compromising the report's integrity.
  - Status `COMPLETED WITH LIMITATIONS`; final report generated; prominent limitations; PDF export allowed; history status `Completed with limitations`.
- **Stop explicitly with limitations** when any of these hold:
  1. One or both mandatory research capabilities cannot produce usable evidence.
  2. The evidence is insufficient to produce a defensible report.
  3. A critical research or evidence-integrity failure prevents responsible completion.
  - Status `STOPPED WITH LIMITATIONS`; no completed report or PDF; show stopping reason and unresolved evidence gaps; actions `Review collected evidence` (opens a read-only evidence view listing collected records with source links, retrieval dates, excerpts, and unresolved gaps; does not generate a report or PDF) and `New research`; history status `Stopped with limitations`.

Sidebar history status examples:

| Outcome | History status |
|---|---|
| Successful report | Completed |
| Report with unresolved claims | Completed with limitations |
| No defensible report | Stopped with limitations |

Never label a stopped run as Completed.

## 6. Final Report Inline in Conversation and PDF Export

```text
+---------------------------------------------------------------+
| AI-SBDC  [Complete]                                           |
| Here's the evidence-backed report. Verified findings,         |
| estimates, assumptions, and unknowns are kept separate.       |
|                                                               |
| Verified findings                                             |
|  - Placeholder verified finding tied to an evidence record [1]|
|  - Placeholder finding supported by two independent sources  |
|    [1][2]                                                     |
|                                                               |
| Estimates                                                     |
|  - Placeholder estimate with stated basis and caveat          |
|    [estimate]                                                 |
|                                                               |
| Assumptions                                                   |
|  - Placeholder assumption pending validation [assumption]     |
|                                                               |
| Unknowns & limitations                                        |
|  - Placeholder unknown; one source unavailable and reported   |
|    as a limitation [1]                                        |
|                                                               |
| > Technical source metadata (collapsed by default)            |
|                                                               |
| [ Export PDF ]   [ New research ]                            |
+---------------------------------------------------------------+
```

- Report stays in the conversation; headings and prose, not a dashboard grid.
- Citations are compact and tied to evidence details.
- Export PDF uses the existing PDF renderer if feasible and is keyboard-operable.
- The wireframe above shows the no-limitations `Complete` variant. When the Auditor ends in `COMPLETED WITH LIMITATIONS`, the status tag reads `Completed with limitations` and a prominent Limitations notice appears directly above Verified findings; unresolved claims remain labelled and PDF export is still available.

## 7. Mobile Layout (Chat-First)

```text
+---------------------------+
| AI-SBDC          [Menu]   |
| [Switch to light theme]   |
| [+ New research]          |
|---------------------------|
| History [expand]          |
|---------------------------|
| You: I want to start a    |
| protein snacks business...|
|                           |
| AI-SBDC [Researching]     |
| Let's understand this     |
| opportunity first.        |
|  (v) Understanding idea   |
|  (v) Identifying market   |
|  (o) Preparing plan ...   |
|                           |
| (streaming continues;     |
|  hero appears only for a  |
|  new/empty research)      |
|                           |
|---------------------------|
| Describe your idea...     |
| [ composer              ] |
| [ Send ]                  |
+---------------------------+
```

Mobile rules:
- Single-column stacked conversation.
- Minimal sidebar collapses to a top strip/menu.
- Theme control and New research remain accessible.
- Composer stays accessible at the bottom; 44px minimum touch targets; no horizontal overflow.
- Same heading order and landmarks as desktop.

## 8. Required Empty, Loading, Error, Partial, and Reconnect States

```text
Empty first use / hero       Director planning (loading)    Plan generation failed
+------------------------+   +------------------------+    +------------------------+
| Let's build your next  |   | AI-SBDC [Researching]  |    | Could not generate a   |
| business.              |   | Let's understand this  |    | research plan -        |
| [Describe idea...]     |   | opportunity first.     |    | provider unavailable.  |
| [ Send ]               |   | (✓) Understanding idea |    | [ Try again ]          |
+------------------------+   | (o) Preparing plan ... |    | Input preserved;       |
                             +------------------------+    | no approval card       |
                                                           +------------------------+

Validation error             Provider / network error     Blocked / partial evidence
+------------------------+   +------------------------+    +------------------------+
| Business idea required |   | Research paused -      |    | 2 sources unavailable  |
| keep typed content     |   | provider unavailable   |    | Results remain visible |
| [ invalid state ]      |   | [ Try again ]          |    | Gaps shown as          |
+------------------------+   | No fabricated fallback |    | limitations, never     |
                             +------------------------+    | invented evidence      |
                                                           +------------------------+

Interrupted / reconnect      Approval pending              Auditor outcomes
+------------------------+   +------------------------+    +------------------------+
| Connection lost.       |   | Plan awaiting approval |    | Completed with         |
| Reconnecting to run... |   | Research has not begun |    | limitations / or       |
| No duplicate run       |   | [Approve] [Reject /    |    | Stopped with           |
| [Resume]               |   |  Revise idea]          |    | limitations - distinct |
+------------------------+   +------------------------+    | rules in Section 5     |
                                                           +------------------------+
```

State rules:
- **Director planning (loading):** between Send and approval card; progress text, inline steps, nothing researched yet.
- **Plan generation failed:** alert with plain explanation and Try again; preserve idea/objectives/constraints/place; no approval card or research run.
- **Validation error:** field-level message near composer; keep typed content; no run created.
- **Provider/network error:** plain explanation and retry; no fabricated fallback/unapproved provider.
- **Blocked/partial evidence:** partial results remain visible; gaps labelled limitations.
- **Reconnect:** resumes existing run; never creates duplicate run.
- **Auditor outcomes:** distinct statuses/actions/history entries per Section 5.

## 9. Progressive Disclosure — Default Collapsed/Expanded States

| Content | Default |
|---|---|
| Research activity timeline | Summary visible; detailed logs collapsed |
| Evidence cards / source previews | Source, retrieval date, and short excerpt preview visible |
| Full raw excerpts | Collapsed |
| Technical metadata | Collapsed |
| Auditor reasoning/details | Summary visible; details expandable |

Use native expandable controls (`<details>/<summary>` or buttons with `aria-expanded`), keyboard support (Enter/Space), and accessible labels. Expanded state must be reachable by keyboard and announced to assistive technology.

## 10. Accessibility Annotations per Screen/State

| Screen / state | Heading levels | Named landmarks / regions | Keyboard entry point and focus order | Other annotations |
|---|---|---|---|---|
| New research / hero / composer | h1 hero "Let's build your next business."; h2 "Research history" in sidebar | banner header; complementary sidebar `aria-label="Research history sidebar"`; main `aria-label="AI-SBDC conversation"`; form `aria-label="Business idea, objectives, constraints, and place"` | Skip link to composer; Tab order: sidebar New research/History -> main conversation -> composer -> Send; visible focus | Visible labels/helper for idea/objectives/constraints/place; Enter submits via button |
| Theme control (desktop and mobile header) | No heading; native button in header | Inside chat header region next to status | Reached by Tab in header; Enter/Space toggles; visible focus | Label "Switch to light theme" / "Switch to dark theme"; theme resolution: saved preference first, then system theme (`prefers-color-scheme`), falling back to dark if unavailable; persist preference |
| Conversation planning / loading | h2 "AI-SBDC" / conversation turn heading; h3 activity heading if present | main conversation region; live status `role="status" aria-live="polite"` | Activity items in DOM order; expandable planning log toggle via native control, Enter/Space | Announce meaningful status, not every token; respect reduced motion |
| Plan and approval | h2 "Here's the research plan I'd run for this idea." | region `aria-labelledby`; status text "Plan awaiting approval" | Approve plan then Reject plan / Revise idea reachable by Tab; Enter/Space activates; on reject focus moves to composer | Native buttons; status announced; no research before approval |
| Streaming research / activity | h2 AI-SBDC turn; h3 "Research activity" if structured | main conversation; live status `role="status" aria-live="polite"` | Expandable logs/details reachable by Tab with `aria-expanded`, Enter/Space | Announced politely, not every token; reduced motion stops cursor/shimmer |
| Streamable tool cards | h3 tool name inside article/region `aria-label="<Tool> tool activity"` | inline within main conversation; status pill text queued/running/completed/error; polite live region for meaningful status only | Tool details reachable by Tab with native details/summary or button `aria-expanded`; Enter/Space toggles; focus remains visible | Updates in place by invocation ID; preserve partial output; error message text and safe retry; no fake percentage |
| Evidence / citations | h3 "Evidence sources" | region/list `aria-label="Evidence sources"` | Tab to each citation marker and source link; descriptive accessible names | Citation labels ("Source 1"); link text descriptive; retrieval date as text; full excerpts collapsed via native control |
| Auditor / rework and outcomes | h2/h3 Auditor or outcome heading | region `aria-labelledby`; live status `aria-live="polite"` | Outcome actions (View final report / Export PDF / Review collected evidence / New research) reachable by Tab | Announce cycle count and status changes; errors in text not color alone |
| Final report | h2 AI-SBDC turn; h3 "Verified findings", "Estimates", "Assumptions", "Unknowns & limitations" | region `aria-labelledby="report-heading"` | Tab to Export PDF and New research; after completion move focus to report heading or announce | Heading hierarchy, readable contrast, accessible PDF action; technical metadata collapsed; completed-with-limitations shows prominent Limitations notice above Verified findings |
| Empty / loading / error | h2 state heading ("Director is reading...", "Could not generate...") inside main | main region; loading `role="status" aria-live="polite"`; error `role="alert"` | Retry/Try again is keyboard entry for error state; focus moves to error heading/alert | Clear recovery instructions; preserve user input on validation/plan-generation error |
| Mobile layout | Same heading outline and landmarks as desktop | Same landmarks; history toggle native button with `aria-expanded`/`aria-controls` | History/menu toggle reachable first; logical Tab order; 44px minimum touch targets | Responsive stacking, no horizontal overflow; reduced-motion respected |

Global requirements:
- WCAG 2.1 AA: readable contrast, visible focus indicators, accessible names, valid semantic HTML, logical heading order.
- Respect `prefers-reduced-motion`: disable shimmer/cursor/pulse animations and smooth scrolling for users who request it.
- Streaming status uses polite announcements and must not announce every token.

## 11. Interaction Rules

- Chat-first: one continuous full-width, left-aligned conversation beside the minimal sidebar (navigation/history only); no centered narrow column or dashboard card grid.
- Every AI response streams progressively; research activity and tool invocations stream inline as first-class conversation items (web search, evidence extraction, PDF writing/export, etc.) using a reusable tool card that updates in place by stable invocation ID through queued → running → completed/error. Results stay visible; errors preserve partial output.
- Streaming backend publishes SSE events as work happens (message deltas, activity, tool queued/started/output/completed/failed, evidence discovered, auditor, report deltas, run completed/failed); reconnect resumes from last acknowledged event without duplicate runs/tool cards.
- Research cannot begin before explicit human approval of the Director's plan.
- The approval block clearly shows what will be researched; plan tasks are Director-generated for the idea, not a fixed template; optional P1 areas are not automatic tasks.
- Reject plan / Revise idea marks the plan Rejected, returns focus to the composer, and starts a new research run only when the user submits again; no automatic same-run Director re-planning is promised.
- Streaming research shows real backend activity events and progressive text; it must not imply the report is complete.
- Compact citations appear beside findings; evidence records always show source URL, retrieval date, and excerpt preview.
- Auditor rework shows current cycle and maximum two cycles; terminal outcomes follow the Section 5 decision rule and history statuses. Never label a stopped run as Completed.
- Partial results stay visible when a source fails; gaps are reported as limitations.
- Reconnecting resumes the interrupted run without creating a duplicate run.
- Advanced/technical details follow Section 9 defaults using native expandable controls with `aria-expanded`, keyboard support, and accessible labels.
- Header theme control is present on desktop and mobile, labels "Switch to light theme"/"Switch to dark theme"; theme resolution: saved preference first, then system theme (`prefers-color-scheme`), falling back to dark if system preference is unavailable; user preference persists across sessions.
- Visually like a premium AI conversation platform within the existing Research Desk; intelligence beneath remains Director → Approval → Researchers → Auditor. Allowed: styling refinements, dark/light themes, responsive/interaction improvements. Explicitly prohibited: structural UI redesign, new design system/framework, new dashboard, or additional product capabilities; do not reopen approved scope. The SSE streaming event contract is strictly runtime/frontend integration publishing existing runtime/tool events into the conversation — not a new research capability.
