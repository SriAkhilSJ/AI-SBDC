# Wireframes

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`), the scope document (`ideation/scope-definition/scope-document.md`), the intent backlog (`ideation/scope-definition/intent-backlog.md`), and the confirmed answers in `rough-mockups-questions.md` (Q1–Q7).

Low-fidelity concept wireframes only. No new design system, dashboard, or extra features. All source names, URLs, claims, and figures below are placeholders for illustration, not real evidence.

## 1. Research Desk — Desktop (idea submitted, plan awaiting approval)

```text
+------------------------+------------------------------------------------------+
| SBDC Research Desk     | Protein snacks - Whitefield      [Plan awaiting...] |
| [+ New research]       |------------------------------------------------------|
|                        |                                                      |
| History                |                        +---------------------------+ |
| > Protein snacks ...   |                        | You                       | |
|   In progress - Plan   |                        | Protein-preserved healthy | |
|   EV charging - Mysuru |                        | snacks in Whitefield...   | |
|   Tiffin - Bengaluru   |                        +---------------------------+ |
|   Pet grooming ...     |                                                      |
|                        | +--------------------------------------------------+ |
|                        | | AI  Research Desk - one continuous response      | |
|                        | |--------------------------------------------------| |
|                        | | Research plan - awaiting your approval  [Awaiting]| |
|                        | | Nothing has been researched yet.                  | |
|                        | |                                                   | |
|                        | | What will be researched:                          | |
|                        | | 1 Market demand - local demand signals and growth | |
|                        | | 2 Competitor landscape - products, pricing        | |
|                        | | 3 Customers - segments, pain points, willingness  | |
|                        | | 4 Operations & suppliers - sourcing, packaging    | |
|                        | | 5 Regulatory checks - labelling, licensing        | |
|                        | |                                                   | |
|                        | | [ Approve plan ]   [ Request changes ]            | |
|                        | | Approval card shows what will be researched.      | |
|                        | | Research cannot start without explicit approval.  | |
|                        | +--------------------------------------------------+ |
|                        |                                                      |
|                        | +--------------------------------------------------+ |
|                        | | Business idea (visible label)                    | |
|                        | | [ Describe your idea, objectives, constraints ]  | |
|                        | |                                  [ Send ]        | |
|                        | +--------------------------------------------------+ |
+------------------------+------------------------------------------------------+
```

Layout constraints:
- Left report-history sidebar is always visible on desktop.
- Main area is a single chat-style research thread with the bottom composer.
- The Director's plan is a structured card inside the same response; approval is an explicit human action before research begins.
- Task names are dynamic in the product; the labels above are illustrative.

## 2. Same chat response after approval — streaming research and evidence

```text
+--------------------------------------------------------------+
| AI  Research Desk - same continuous response                 |
|--------------------------------------------------------------|
| [Plan approved - ok]                                         |
|                                                              |
| Researching...                                               |
| [Market Intelligence - in progress]  [Competitor - queued]   |
| [Evidence registry - 2 records so far]                       |
| Live status: Researching 1 of 2 specialist areas.            |
| Report is not complete.                                      |
|                                                              |
| Market Intelligence                                          |
|   [skeleton                                ]                 |
|   [skeleton                        ]                         |
|   Partial finding: healthy snacking demand signals exist in  |
|   metro India; claims pending evidence validation. [ph]      |
|                                                              |
| Competitor Intelligence                                      |
|   [skeleton                                ]                 |
|   [skeleton                        ]                         |
|                                                              |
| Evidence sources                                             |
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
- Research must not look finished while it is streaming.
- Status changes use polite `aria-live` announcements, not every token.
- Evidence cards show source link and retrieval date.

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
| research workers. Maximum two rework cycles. If still       |
| unsupported after two cycles, classify as estimate,          |
| assumption, or unknown, or stop with explicit limitations.   |
+--------------------------------------------------------------+
```

Auditor display rules:
- Always show current rework cycle and maximum of two cycles.
- Announce status changes and identify errors/cycle count clearly.

## 4. Final report and PDF export

```text
+--------------------------------------------------------------+
| AI  Research Desk - same continuous response                 |
|--------------------------------------------------------------|
| Final research report                                  [Done]|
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
| SBDC Research Desk   [=]  |
| [ History v ]             |
|---------------------------|
| Protein snacks - Whitefield|
| [Plan awaiting approval]  |
| [You bubble]              |
| [Research plan card]      |
|  - tasks...               |
|  [Approve plan]           |
|  [Request changes]        |
|                           |
| [Research streaming]      |
| [Evidence cards]          |
| [Auditor / rework]        |
| [Final report]            |
| [Export PDF]              |
|                           |
|---------------------------|
| Business idea             |
| [ textarea              ] |
| [ Send ]                  |
+---------------------------+
```

Mobile rules:
- Single-column stacked layout.
- History collapses to a horizontal strip or collapsible panel.
- Composer remains easily accessible at the bottom.
- 44px minimum touch targets; no horizontal overflow.

## 6. Required empty, loading, error, partial, and reconnect states

```text
Empty first use              Loading / streaming           Validation error
+------------------------+   +------------------------+    +------------------------+
| Describe your business |   | [skeleton          ]   |    | Business idea          |
| idea...                |   | [skeleton      ]       |    | [ required          ]  |
| [Chrome example chip]  |   | Researching...         |    | Please enter an idea   |
| [ Send ]               |   | not complete yet       |    | Keep typed text        |
+------------------------+   +------------------------+    +------------------------+

Provider / network error     Blocked / partial evidence    Interrupted / reconnect
+------------------------+   +------------------------+    +------------------------+
| Research paused -      |   | 2 sources unavailable  |    | Connection lost.       |
| provider unavailable   |   | Results remain visible |    | Reconnecting to run... |
| [ Try again ]          |   | Gaps = limitation,     |    | [Resume] no duplicate  |
| No fallback report     |   | not invented evidence  |    | run created            |
+------------------------+   +------------------------+    +------------------------+

Approval pending
+------------------------+
| Plan awaiting approval |
| Research has not begun |
| [Approve] [Request]    |
+------------------------+
```

## 7. Accessibility annotations per screen/state

| Screen / state | Required annotations |
|---|---|
| Research Desk / composer | Visible labels, keyboard access, focus indicator, logical landmarks |
| Plan and approval | Accessible approval controls, clear status, keyboard-operable actions |
| Streaming research | `aria-live` status announcements; avoid announcing every token |
| Evidence cards | Descriptive source-link text; text alternatives for non-text information |
| Auditor / rework | Announce status changes; clearly identify errors and cycle count |
| Final report | Heading hierarchy, readable contrast, accessible PDF action |
| Empty / loading / error | Announce meaningful state changes; clear recovery instructions |
| Mobile layout | 44px minimum touch targets, responsive stacking, no horizontal overflow |

## 8. Interaction rules

- Research cannot begin before explicit human approval of the Director's plan.
- The approval card must clearly show what will be researched.
- Streaming research must not imply the report is complete.
- Evidence cards always show source links and retrieval dates.
- Auditor rework shows the current cycle and maximum two cycles.
- Partial results remain visible when a source fails, with the gap reported as a limitation.
- Reconnecting resumes the interrupted run without creating a duplicate run.
