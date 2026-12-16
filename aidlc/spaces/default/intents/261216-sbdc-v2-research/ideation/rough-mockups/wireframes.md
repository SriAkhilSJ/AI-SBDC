# Wireframes

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`), the scope document (`ideation/scope-definition/scope-document.md`), the intent backlog (`ideation/scope-definition/intent-backlog.md`), and the confirmed answers in `rough-mockups-questions.md` (Q1–Q7).

Low-fidelity layout and interaction wireframes only. All source names, URLs, claims, and figures below are placeholders for illustration, not real evidence.

## Visual and Interaction Direction

The earlier "no UI redesign" instruction is clarified:

- **Preserve the existing product structure and familiar navigation**: left report-history sidebar, single chat-style research thread, bottom composer, streaming research response.
- **Allow a substantial visual and interaction-quality upgrade inside that structure**: premium AI research workspace feel inspired by polished AI research/developer tools.
- **Visual language**: refined dark theme by default with a light theme option; deep charcoal surfaces, restrained accent color, elegant typography, subtle borders, calm spacing, minimal visual clutter.
- **Interaction quality**: smooth streaming text; expandable research activity; meaningful backend research events shown as live activity rather than fake animated progress; polished evidence cards with clickable sources; clear approval interactions.
- **Accessibility**: keyboard-first accessibility, WCAG 2.1 AA contrast/focus/labels, responsive desktop/mobile, and `prefers-reduced-motion` support.
- **Boundaries**: no new dashboard, no new backend features, no separate design system or UI framework.

## 1. Research Desk — Desktop (idea submitted, plan awaiting approval)

```text
+------------------------+------------------------------------------------------+
| SBDC                   | Research thread - single continuous response         |
| Research Desk          | Protein snacks - Whitefield   [Plan awaiting][Light] |
| [+ New research]       |------------------------------------------------------|
|                        | Context: Objectives: D2C + local retail             |
| RESEARCH HISTORY       |          Constraints: budget-conscious launch        |
| > Protein snacks India |          Place: Whitefield, Bengaluru                |
|   In progress - Plan   |                                                      |
|   EV charging business |                 +----------------------------------+ |
|   Cloud kitchen        |                 | You                              | |
|   Pet grooming         |                 | Protein-preserved healthy snacks | |
|                        |                 | in Whitefield... Objectives...   | |
|                        |                 +----------------------------------+ |
|                        |                                                      |
|                        | +--------------------------------------------------+ |
|                        | | AI  Research Desk - one continuous response      | |
|                        | |--------------------------------------------------| |
|                        | | Dynamic research plan - awaiting your approval   | |
|                        | | [Awaiting approval] Nothing researched yet.      | |
|                        | |                                                   | |
|                        | | Example tasks (Director dynamically selects):    | |
|                        | | 1 Market demand - local demand signals & growth  | |
|                        | | 2 Competitor landscape - products, pricing       | |
|                        | | 3 Evidence gaps - material claims to verify      | |
|                        | |                                                   | |
|                        | | Note: tasks are generated for this idea; P0       | |
|                        | | capabilities are Market & Competitor Intelligence | |
|                        | | (+ evidence/Auditor). Optional P1 areas are not   | |
|                        | | automatic tasks.                                  | |
|                        | |                                                   | |
|                        | | [ Approve plan ]  [ Reject plan / Revise idea ]   | |
|                        | | Approval card shows exactly what will be studied. | |
|                        | | Research cannot start without explicit approval.  | |
|                        | +--------------------------------------------------+ |
|                        |                                                      |
|                        | +--------------------------------------------------+ |
|                        | | Business idea (visible label)                    | |
|                        | | [ Describe your idea...                       ]  | |
|                        | | Objectives [ ]  Constraints [ ]  Place [ ]       | |
|                        | |                                  [ Start research ]|
|                        | +--------------------------------------------------+ |
+------------------------+------------------------------------------------------+
```

Layout constraints:
- Left report-history sidebar remains visible on desktop; it becomes a horizontal strip/collapsible panel on mobile.
- The idea header displays captured objectives, constraints, and place.
- The composer clearly captures the business idea, objectives, constraints, and place.
- The plan card shows a dynamic task list for this idea; example labels above are illustrative only. The task list must not read as a fixed five-task template, and P1 areas (customer research, regulatory research, financial calculator, extra connectors, UI extras) must not be mandatory tasks.
- Approval is an explicit human action before research begins.
- Header includes a keyboard-accessible theme toggle labelled "Switch to light theme" or "Switch to dark theme" with visible focus. Default theme is dark; the user's preference persists across sessions; when no saved preference exists, respect the system theme.
- **Reject plan / Revise idea:** the original plan becomes Rejected, focus returns to the composer, and the user can revise the idea/constraints and submit a new research run. No research begins for the rejected plan, and no automatic same-run Director re-planning is promised.

## 2. Same chat response after approval — streaming research and evidence

```text
+--------------------------------------------------------------+
| AI  Research Desk - same continuous response                 |
|--------------------------------------------------------------|
| [Plan approved - ok]                                         |
|                                                              |
| Research activity                                            |
| [Live]   Status events come from the backend                 |
|  1 Research Director - understanding business idea  [Done]   |
|  2 Market Intelligence - searching sources          [Done]   |
|  3 Competitor Intelligence - comparing pricing   [In progress]|
|  4 Evidence Auditor - validate claims              [Queued]   |
|                                                              |
| Live status: Researching 2 of 3 areas. Report is not complete.|
| [skeleton                                            ]       |
| [skeleton                                       ]            |
|                                                              |
| Evidence discovered                                          |
|   +------------------------------------------------------+   |
|   | S1 - placeholder industry article    Retrieved 16 Dec|   |
|   | source.example/placeholder-market-note               |   |
|   | "Excerpt placeholder: short supporting quote."       |   |
|   +------------------------------------------------------+   |
|   | S2 - placeholder competitor listing  Retrieved 16 Dec|   |
|   | source.example/placeholder-competitor-listing        |   |
|   | "Excerpt placeholder: pricing and positioning."      |   |
|   +------------------------------------------------------+   |
+--------------------------------------------------------------+
```

Streaming rules:
- Research streams into the same response and must never look finished while in progress.
- Show actual backend research activity/status events, not fake animated progress.
- Status changes use polite `aria-live` announcements, not every token.
- Evidence cards show clickable source links and retrieval dates.

## 3. Auditor and bounded rework state

```text
+--------------------------------------------------------------+
| AI  Research Desk - same continuous response                 |
|--------------------------------------------------------------|
| Evidence Auditor                              [Rework 1 of 2]|
|                                                              |
| Unsupported claim                            [Needs evidence] |
| "Demand is growing 18% per year."                            |
| No traceable source attached. (placeholder claim)           |
|                                                              |
| Weakly supported claim                    [Second source asked]|
| "Premium snack buyers will pay Rs X per pack."               |
| Only one weak listing found. (placeholder claim)            |
|                                                              |
| Status: Auditor requested bounded rework; returned to        |
| research workers. Maximum two rework cycles.                 |
+--------------------------------------------------------------+
```

Auditor display rules:
- Always show current rework cycle and maximum of two cycles.
- Announce status changes and identify errors/cycle count clearly.
- After two cycles with unresolved claims, the UI must show one of the two distinct outcomes below.

### 3a. Completes with limitations (final report still generated)

```text
+--------------------------------------------------------------+
| Evidence Auditor - cycle 2 of 2 complete                     |
| Outcome: COMPLETED WITH LIMITATIONS                           |
|--------------------------------------------------------------|
| Unresolved claims remain and are clearly labelled:           |
|  - "Demand grows 18% per year" -> Unknown / limitation       |
|  - "Willingness to pay Rs X" -> Assumption                    |
|                                                              |
| Final report is generated with a prominent limitations       |
| section; unsupported claims are never shown as verified.     |
| [ View final report ]   [ Export PDF ]                       |
+--------------------------------------------------------------+
```

### 3b. Stops explicitly with limitations (no completed report)

```text
+--------------------------------------------------------------+
| Evidence Auditor - cycle 2 of 2 complete                     |
| Outcome: STOPPED WITH EXPLICIT LIMITATIONS                   |
|--------------------------------------------------------------|
| The research run stopped because material claims could not   |
| be supported after two rework cycles.                        |
| Unresolved items:                                            |
|  - "Demand grows 18% per year" - no traceable source         |
|  - "Willingness to pay Rs X" - conflicting sources           |
|                                                              |
| No final report or PDF export is produced.                   |
| [ Start new research ]   [ Review collected evidence ]       |
+--------------------------------------------------------------+
```

Outcome difference and decision rule:
- **Completes with limitations** when: both mandatory research capabilities have returned usable evidence; the evidence registry contains at least 10 distinct traceable sources across relevant research areas; and remaining unsupported claims can be classified as estimates, assumptions, or unknowns without compromising the report's integrity.
  - Status: `COMPLETED WITH LIMITATIONS`
  - Generate final report; show prominent limitations; allow PDF export; history status `Completed with limitations`.
- **Stops explicitly with limitations** when: one or both mandatory research capabilities cannot produce usable evidence; the evidence is insufficient to produce a defensible report; or a critical research or evidence-integrity failure prevents responsible completion.
  - Status: `STOPPED WITH LIMITATIONS`
  - No completed report or PDF export; show the stopping reason and unresolved evidence gaps; allow `Review collected evidence` and `Start new research`; history status `Stopped with limitations`.

Sidebar history status examples:

| Outcome | History status |
|---|---|
| Successful report | Completed |
| Report with unresolved claims | Completed with limitations |
| No defensible report | Stopped with limitations |

Never label a stopped run as Completed.

## 4. Final report and PDF export

```text
+--------------------------------------------------------------+
| AI  Research Desk - same continuous response                 |
|--------------------------------------------------------------|
| Research report                                        [Done]|
| Rework cycles used: 1 of 2 max                               |
|                                                              |
| +----------------------------+ +----------------------------+ |
| | Verified findings          | | Estimates                  | |
| | - Placeholder finding [S1] | | - Placeholder estimate     | |
| | - Two sources [S1][S3]     | |   with stated basis        | |
| +----------------------------+ +----------------------------+ |
| | Assumptions                | | Unknowns & limitations    | |
| | - Placeholder assumption   | | - Source unavailable;     | |
| |                            | |   reported as limitation   | |
| +----------------------------+ +----------------------------+ |
|                                                              |
| Evidence records                                             |
| +----+--------------------------------+-----------+---------+ |
| | ID | Source URL                     | Retrieved | Excerpt | |
| +----+--------------------------------+-----------+---------+ |
| | S1 | source.example/placeholder...  | 16 Dec 26 | ...     | |
| | S2 | source.example/placeholder...  | 16 Dec 26 | ...     | |
| | S3 | source.example/placeholder...  | 16 Dec 26 | ...     | |
| +----+--------------------------------+-----------+---------+ |
|                                                              |
| [ Export PDF ]   [ Start another research ]                 |
+--------------------------------------------------------------+
```

## 5. Mobile stacked layout

```text
+---------------------------+
| SBDC Research Desk        |
| [History]  [Switch light] |
|---------------------------|
| Protein snacks - Whitefield|
| [Plan awaiting approval]  |
| Context: Objectives /     |
| Constraints / Place       |
| [You bubble]              |
| [Research plan card]      |
|  - dynamic tasks...       |
|  [Approve plan]           |
|  [Reject plan / Revise]   |
|                           |
| [Research activity]       |
| [Evidence discovered]     |
| [Auditor / rework]        |
| [Final report]            |
| [Export PDF]              |
|                           |
|---------------------------|
| Business idea             |
| [ textarea              ] |
| Objectives / Constraints  |
| Place                     |
| [ Start research ]        |
+---------------------------+
```

Mobile rules:
- Single-column stacked layout.
- History collapses to a horizontal strip or collapsible panel.
- Composer remains easily accessible at the bottom.
- 44px minimum touch targets; no horizontal overflow.

## 6. Required empty, loading, error, partial, and reconnect states

```text
Empty first use              Director planning (loading)    Plan generation failed
+------------------------+   +------------------------+    +------------------------+
| Let's research your    |   | Director is reading    |    | Could not generate a   |
| next business.         |   | the idea and drafting  |    | research plan -        |
| [Describe idea...]     |   | a dynamic plan...      |    | provider unavailable.  |
| Example chips          |   | [skeleton plan]        |    | [ Try again ]          |
| [ Start research ]     |   | Nothing researched yet |    | Input preserved;       |
+------------------------+   +------------------------+    | no approval card       |
                                                          +------------------------+

Validation error             Provider / network error     Blocked / partial evidence
+------------------------+   +------------------------+    +------------------------+
| Business idea required |   | Research paused -      |    | 2 sources unavailable  |
| Keep typed content     |   | provider unavailable   |    | Results remain visible |
| [ Send disabled/error] |   | [ Try again ]          |    | Gaps = limitation,     |
+------------------------+   | No fabricated fallback |    | not invented evidence  |
                             +------------------------+    +------------------------+

Interrupted / reconnect      Approval pending
+------------------------+   +------------------------+
| Connection lost.       |   | Plan awaiting approval |
| Reconnecting to run... |   | Research has not begun |
| [Resume] no duplicate  |   | [Approve] [Reject]     |
| run created            |   +------------------------+
+------------------------+
```

State rules:
- **Director planning (loading):** appears immediately after Send and before the approval card; show progress/status text, skeletons, and clearly state that nothing has been researched yet.
- **Plan generation failed:** native error/alert with plain explanation and Try again; preserve the user's idea/objectives/constraints/place; no approval card and no research.
- **Blocked/unavailable sources:** partial results stay visible and gaps are reported as limitations, never invented evidence.
- **Reconnect:** resumes the existing run; never creates a duplicate run.

## 7. Progressive Disclosure — Default Collapsed/Expanded States

| Content | Default |
|---|---|
| Research activity timeline | Summary visible; detailed logs collapsed |
| Evidence cards | Source, date, and short excerpt preview visible |
| Full raw excerpts | Collapsed |
| Technical metadata | Collapsed |
| Auditor reasoning/details | Summary visible; details expandable |

Use native expandable controls (`<details>/<summary>` or buttons with `aria-expanded`), keyboard support (Enter/Space), and accessible labels. Expanded state must be reachable by keyboard and announced to assistive technology.

## 8. Accessibility annotations per screen/state

| Screen / state | Heading levels | Named landmarks / regions | Keyboard entry point and focus order | Other annotations |
|---|---|---|---|---|
| Research Desk / composer | h1 page title "SBDC Research Desk"; h2 "Research history" in sidebar; h2 thread title / current idea in main | banner header; complementary `aria-label="Research history sidebar"`; main `aria-label="Research thread"`; form `aria-label="Business idea"` | Skip link to composer; Tab order: sidebar New research/History -> main thread -> approval buttons -> composer fields -> Start research; visible focus on every control | Visible labels on all inputs; no placeholder-only labels; Enter submits or activates per native control |
| Theme control (desktop and mobile header) | No heading; a native button in header | Inside header/main-top region next to status | Reached by Tab in header before thread actions; Enter/Space toggles; visible focus | Label is "Switch to light theme" in dark mode or "Switch to dark theme" in light mode; default dark; persist user preference across sessions; respect system theme when no saved preference |
| Plan and approval | h2 "Research plan — awaiting your approval" inside main; task list is an ordered list | region `aria-labelledby` pointing to plan heading | Approval buttons reached by Tab; Enter/Space activates; after approval focus stays/moves to plan status or next continuation heading | Status announced politely; buttons native `<button>`; clear status text "Awaiting approval" |
| Streaming research / activity | h2 "Research activity"; h3 per worker/activity section | region `aria-labelledby="activity-title"`; live status region `role="status" aria-live="polite"` | Activity items are readable in DOM order; expandable activity controls use native buttons with `aria-expanded`, Enter/Space toggles | Announce status changes, not every streamed token; respect reduced motion |
| Evidence cards | h3 per evidence item or section heading with list | region/list `aria-label="Evidence discovered"` | Tab to each source link; links use descriptive text; focus visible | Descriptive link text; retrieval date as text; text alternatives for charts/non-text info |
| Auditor / rework | h2 "Evidence Auditor"; outcome h3 if shown | region `aria-labelledby` for Auditor; live status `aria-live="polite"` | Keyboard reaches any outcome actions (View final report / Start new research); focus visible | Announce cycle count and status changes; errors identified in text, not color only |
| Final report | h2 "Research report"; h3 sections: Verified findings, Estimates, Assumptions, Unknowns & limitations | region `aria-labelledby="report-title"`; table with `<caption>` | Tab to Export PDF and Start another research; after completion move focus to report heading or announce completion | Heading hierarchy, readable contrast, accessible PDF action; table headers associated |
| Empty / loading / error | h2 state heading ("Director is reading...", "Could not generate...", etc.) inside main | main region; loading status `role="status" aria-live="polite"`; error `role="alert"` | Retry/Try again button is the keyboard entry for error state; focus moves to error heading or alert on appearance | Clear recovery instructions; preserve user input on validation/plan-generation error |
| Mobile layout | Same heading outline and landmark names as desktop | Same landmarks; history becomes collapsible native button with `aria-expanded` and `aria-controls` | History toggle reachable first; Tab order remains logical; 44px minimum touch targets | Responsive stacking, no horizontal overflow; reduced-motion respected |

Global requirements:
- WCAG 2.1 AA: readable contrast, visible focus indicators, accessible names, valid semantic HTML, logical heading order.
- Respect `prefers-reduced-motion`: disable shimmer animations and smooth scrolling for users who request it.
- Streaming status must use polite announcements and must not announce every token.

## 9. Interaction rules

- Research cannot begin before explicit human approval of the Director's plan.
- The approval card must clearly show what will be researched.
- The plan card is dynamically generated for the idea and must not read as a fixed template; optional P1 areas are not automatic tasks.
- Streaming research must not imply the report is complete; activity reflects actual backend events.
- Evidence cards always show clickable source links and retrieval dates.
- Auditor rework shows the current cycle and maximum two cycles.
- The two post-cycle-2 outcomes are distinct: **Completes with limitations** (report available and exportable with prominent limitations) versus **Stops explicitly with limitations** (no completed report/PDF; stopping reason and unresolved claims shown). Follow the decision rule in Section 3 and never label a stopped run Completed.
- Partial results remain visible when a source fails, with the gap reported as a limitation.
- Reconnecting resumes the interrupted run without creating a duplicate run.
- **Reject plan / Revise idea:** rejecting the plan marks it Rejected, returns focus to the composer, and lets the user revise the idea/constraints and submit a new research run. No research begins for the rejected plan and no automatic same-run Director re-planning is promised.
- Advanced/technical details follow the progressive-disclosure defaults in Section 7, using native expandable controls with `aria-expanded`, keyboard support, and accessible labels.
- The header theme control is present on desktop and mobile; default dark; switch labels are "Switch to light theme" / "Switch to dark theme"; user preference persists; system theme is respected when no saved preference exists.
