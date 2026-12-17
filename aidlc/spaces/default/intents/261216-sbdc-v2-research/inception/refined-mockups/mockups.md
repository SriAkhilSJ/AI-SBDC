# Refined Mockups

Grounded in `wireframes.md`, `user-flow.md`, `stories.md`, `requirements.md`, `team-practices.md`, `design-system-mapping.md`, `interaction-spec.md`, and `accessibility-checklist.md`.

## 0. Scope and Visual Direction

- **Product:** AI-SBDC V2 — chat-first premium Research Desk inside the existing Next.js `u1-shell` structure. One continuous full-width, left-aligned conversation sits beside a minimal sidebar (navigation and research history only). No centered narrow column, no dashboard grid, no structural redesign, no new design system/framework, and no new product capabilities.
- **Layout:** conversation uses available width with 16px mobile / 24px tablet / 32px desktop padding; individual prose blocks (such as the hero paragraph) may cap near 760px while remaining left-aligned. The composer stays bottom-anchored and spans the conversation width.
- **Themes:** dark and light themes via semantic tokens in `design-system-mapping.md`; one header native button labelled `Switch to light theme` when dark is active and `Switch to dark theme` when light is active; resolution saved preference → system `prefers-color-scheme` → dark fallback; preference persists across sessions.
- **Status vocabulary (separate conversation and history labels):**
  - **Conversation status labels:** `Building your research plan`, `Plan awaiting approval`, `Researching`, `Auditor checking`, `Reconnecting` (while the current run remains active), and the exact terminal outcomes `Completed`, `Completed with limitations`, `Stopped with limitations`, `Failed`, `Rejected`. Statuses always use text + icon, never color alone.
  - **History status labels:** `Planning`, `Awaiting approval`, `In progress`, `Completed`, `Completed with limitations`, `Stopped with limitations`, `Failed`, `Rejected`.
- **Privacy of identifiers:** mockups and sample labels never display a full run ID, bearer token, or encoded request data. Runs are referred to by idea summary, time, and status (e.g. "protein snacks idea · 16 Dec").
- **Progressive disclosure defaults:** research activity summary visible, detailed logs collapsed; evidence URL/date/excerpt preview visible, raw excerpt and technical metadata collapsed; Auditor summary visible, reasoning/details expandable; native keyboard-operable expandable controls.

## 1. Screen / State Index

| ID | Screen / state | Stories covered | Key requirements |
|---|---|---|---|
| S1 | New research / empty hero (desktop + mobile) | US1.1, US4.5 | FR1, FR12, NFR6 |
| S2 | Composer validation error | US1.1 | FR1 |
| S2A | Place required prompt | US1.1 | FR1, FR12 |
| S3 | Director planning / loading | US1.3, US2.2 | FR3, FR12, FR13 |
| S4 | Planning failed | US1.4 | FR3, FR22 |
| S5 | Plan awaiting approval | US1.3, US1.5, US1.6 | FR3, FR4, FR5, FR12 |
| S6 | Plan rejected / returned composer | US1.6 | FR5 |
| S7 | Streaming research, tool cards, evidence | US2.1, US2.2, US3.1, US3.3 | FR6, FR7, FR12, FR13, FR14, NFR4 |
| S8 | Provider/network failure, blocked source, reconnect | US2.2, US2.3, US3.1 | FR6, FR13, FR16, FR18, NFR3 |
| S9 | Auditor bounded rework | US3.3 | FR9 |
| S10 | Completed report | US3.4, US3.5, US3.6 | FR10, FR11, FR15 |
| S11 | Completed with limitations report | US3.4, US3.5, US3.6 | FR10, FR11, FR15 |
| S12 | Stopped with limitations + read-only evidence | US3.1, US3.4, US4.7 | FR10, FR21, FR22 |
| S13 | Failed run | US1.4, US3.4, US4.7 | FR10, FR21, FR22 |
| S14 | History sidebar / mobile drawer / statuses | US4.1, US4.4, US4.5, US4.7 | FR2, FR16, FR20, FR21, FR22, NFR6 |
| S15 | Delete run confirmation dialog | US4.4 | FR20 |
| S16 | First-run privacy notice modal | US4.4 | FR20 |
| S17 | Global header, theme toggle, shell | US4.5, US4.7 | FR12, NFR6 |

## S1 — New Research / Empty Hero

**Stories:** US1.1, US4.5. **Desktop layout:**

```text
+------------------------+---------------------------------------------------------+
| AI-SBDC                |  Conversation                     [Switch to light theme] |
| Research Desk          |                                                         |
| [+ New research]       |  Let's build your next business.                        |
| HISTORY                |  Tell me your idea. I'll investigate the opportunity,   |
| > Protein snacks India |  gather evidence and challenge the assumptions.        |
|   EV charging Mysuru   |                                                         |
|   Cloud kitchen        |  +---------------------------------------------------+  |
|   Specialty coffee     |  | Business idea *                                  |  |
|   Pet grooming         |  | [ Describe your idea...                        ]  |  |
|                        |  | Objectives (optional)  Constraints (optional)   |  |
|                        |  | Place (optional)                     [ Send ]    |  |
|                        |  +---------------------------------------------------+  |
+------------------------+---------------------------------------------------------+
```

- **Labels:** Hero `h1`: "Let's build your next business."; supporting line as above. Sidebar brand "AI-SBDC / Research Desk"; primary sidebar action `+ New research`; history heading "HISTORY"; each history item shows idea summary + status text.
- **Composer fields:** visible labels/helper for Business idea (required, 1–4,000 chars), Objectives (optional, up to 1,000), Constraints (optional, up to 2,000), Place (optional, up to 200), and `Send` button. The existing Research Desk uses a compact composer; fields may be progressive but each remains accessible with visible labels.
- **Empty history:** shows text "No research yet. Start with an idea above." with no fabricated example runs.
- **Mobile (<768px):** top strip shows brand, `Menu` button, theme toggle, `+ New research`; hero and composer stack single-column; composer remains bottom-accessible; no horizontal overflow.
- **States:** hero appears only when a new/empty research conversation is active; after the first idea is sent the hero disappears and the conversation occupies the main region.

## S2 — Composer Validation Error

**Stories:** US1.1.

- Inline field error appears directly below the relevant field: empty/whitespace idea → "Please enter a business idea before sending."; over-limit field → "Business idea must be 4,000 characters or fewer." / "Objectives must be 1,000 characters or fewer." / "Constraints must be 2,000 characters or fewer." / "Place must be 200 characters or fewer."
- Error text uses text + icon (never color alone), `aria-invalid` and `aria-describedby` connect it to the field; focus moves to the first invalid field; all typed text is preserved; no run, conversation message, or history row is created.
- `Send` remains keyboard-operable; client-side error is also enforced by the trusted API.

## S2A — Place Required Prompt

**Stories:** US1.1.

- When the idea needs geographic context and no place was supplied in the text or Place field, the conversation does not create a research run and does not assume a default market. Instead an inline place-required prompt appears in/above the composer: **"Which place is this idea for? Add a place so no default market is assumed."**
- The `Place` field (visible label, max 200 chars) receives focus, with helper copy "e.g. Mysuru, India"; all typed idea, objectives, and constraints remain preserved. The composer stays in a `place-required` state until a non-blank place is supplied; selecting Send with the place continues the request, while clearing it re-shows the prompt. No error styling implies the user's idea was invalid; the prompt is a required context question, not a fabricated default.
- This state is announced via polite status and is keyboard-operable; on mobile it stacks within the bottom composer without overflow.

## S3 — Director Planning / Loading

**Stories:** US1.3, US2.2. **After Send, same conversation:**

```text
AI-SBDC  [Building your research plan]
Let's understand this opportunity first.
I'm identifying the relevant research areas before creating your research plan.

  ✓ Understanding your business idea
    objectives, constraints and place captured
  ✓ Identifying relevant market research
  ◌ Preparing research plan ...

The research plan will appear here for your approval before execution.
> Detailed planning log (collapsed by default)

[ composer disabled while active run: "Building your research plan…" ]
```

- The user message (idea plus captured objectives/constraints/place) appears in the conversation above this turn; the conversation header shows captured context summary. The hero is hidden.
- Conversation status text `[Building your research plan]`/`[Researching]` reflects non-terminal state. The composer fields and `Send` are disabled while the active run is in progress, with explanatory text; no second concurrent run can be started from this conversation. No evidence, findings, or report section appears before approval.
- **Planning failure** is handled by S4; **reconnect/interrupted** by S8; **narrow mobile** stacks the same content single-column.

## S4 — Planning Failed

**Stories:** US1.4.

- Inline alert replaces the loading steps in the same conversation: **"Could not generate a research plan - provider unavailable."** with a native `Try again` button. All typed idea/objectives/constraints/place inputs remain preserved in the composer/context.
- No approval card, no research work, and no executable run are created. The planning attempt is recorded terminal `failed` with planning-failure reason and appears in history as `Failed` with the error and `Try again` action.
- Selecting `Try again` starts a new planning attempt linked to the failed attempt (same preserved inputs); while retrying, the conversation status returns to `Building your research plan` (history shows `Planning`). No `Completed` or `Completed with limitations` label ever appears.

## S5 — Plan Awaiting Approval

**Stories:** US1.3, US1.5, US1.6. **Inline plan block in conversation:**

```text
AI-SBDC  [Plan awaiting approval]

Here's the research plan I'd run for this idea.
Nothing has been researched yet. Your approval starts the investigation.

1  Market demand - demand signals and growth for <idea> in <place>
2  Competitor landscape - direct/indirect competitors, products, pricing and positioning
3  Evidence gaps - material claims needing traceable sources and independent corroboration

Tasks are generated for this idea - not a fixed template.
Optional P1 areas are not automatic tasks.

[ Approve plan ]   [ Reject plan / Revise idea ]

Research cannot start until you approve this plan.
```

- Plan tasks are **generated dynamically** from the submitted idea, objectives, constraints, and place; they are not a fixed five-task template. P0 Market Intelligence and Competitor Intelligence capabilities are available; optional P1 areas never appear automatically.
- **Approve plan** moves the run to `executing`, persists approval, and continues in the same conversation (S7). If the runtime restarts while this state is showing, the same plan returns in `Awaiting approval` and can be approved once; duplicate approval does not execute twice.
- **Reject plan / Revise idea** moves plan to `Rejected`, executes no research/evidence, returns focus to composer, and starts a new run on revised submission (S6). No automatic same-run re-planning is shown.
- `Approve plan` and `Reject plan / Revise idea` are native buttons reachable in that tab order.
- While awaiting approval, the composer fields and `Send` remain disabled with explanatory text ("Plan awaiting your approval. Approve or reject the plan to continue."); the user can only approve or reject the plan.

## S6 — Plan Rejected / Returned Composer

**Stories:** US1.6.

- The plan block shows status `Rejected` with text "Plan rejected. Nothing was researched." No approval actions remain; no research activity starts.
- Focus moves to the composer; prior idea/context remains available for editing; submitting revised input starts a new research run in conversation state `Building your research plan` (history `Planning`). The rejected row remains in history as `Rejected` and is never `Completed`.
- No `Cancelled` state, cancel button, or same-run re-planning appears.

## S7 — Streaming Research, Tool Cards, and Evidence

**Stories:** US2.1, US2.2, US3.1, US3.3. **Conversation after approval:**

```text
AI-SBDC  [Researching]
Plan approved. I'll start with market demand and competitor evidence,
then have the Auditor challenge anything unsupported.

  ✓ Market Intelligence - searching sources and extracting findings
  ◌ Competitor Intelligence - comparing products, pricing and positioning...
  ○ Evidence Auditor - will validate claims and request bounded rework

+---------------------------------------------------------------+
| Web Search                                            [Running] |
| Searching for <idea> in <place>                               |
|   ✓ Generated search query                                     |
|   ◌ Retrieving and extracting candidate results...            |
| > Full technical execution details (collapsed by default)      |
+---------------------------------------------------------------+
+---------------------------------------------------------------+
| Evidence Extraction                                [Completed] |
| ✓ Extracted 3 relevant sources                                 |
| ✓ Added source URLs, retrieval dates, and excerpts              |
| > Full technical execution details (collapsed by default)      |
+---------------------------------------------------------------+

<streaming assistant prose with compact citations [1], [2]>

Evidence sources
1  <Source title> — <descriptive source link>
   Retrieved 16 Dec 2026 · "Excerpt preview..."
   > Full raw excerpt and technical metadata (collapsed by default)
2  <Source title> — <descriptive source link>
   Retrieved 16 Dec 2026 · "Excerpt preview..."
   > Full raw excerpt and technical metadata (collapsed by default)

> Detailed research logs (collapsed by default)
[ composer disabled while active run: "Research in progress. You can start a new research run after this one finishes." ]
```

- Assistant text streams progressively; research activity and tool invocations are inline conversation items, never a separate dashboard. Conversation status is labelled `Researching` (history shows `In progress`), never complete before a terminal event; composer fields and `Send` stay disabled with "Research in progress. You can start a new research run after this one finishes." while the run is active.
- **Tool cards** web search, evidence extraction, PDF writing/export, and future tools: queued → running → completed/error; keyed by stable `invocation_id` so the same card updates in place; remain visible after completion; details collapsed by default. Errors preserve partial output and show a safe retry where appropriate; PDF writing/export shows discrete preparation → writing → completion stages and never a fake percentage.
- **Citations** are compact markers beside findings; each opens/reaches evidence URL, retrieval date, excerpt preview; raw excerpt and technical metadata collapse.
- **Reconnect/replay:** duplicate events do not duplicate cards/sections; dropped connection resumes from last acknowledged event without new run/tool execution (S8).
- **Research tasks** are assigned to the mandatory Market Intelligence and Competitor Intelligence capabilities as appropriate; no P1 capability is required or silently added.

## S8 — Provider/Network Failure, Blocked Source, Reconnect

**Stories:** US2.2, US2.3, US3.1.

| Condition | Inline presentation | Behavior |
|---|---|---|
| Recoverable provider/network error | Inline alert: "Research paused - could not reach the AI provider." + `Try again` | Preserve idea/context, collected evidence, partial output; no fabricated fallback/report or unapproved provider; safe retry resumes |
| Blocked/unavailable/rate-limited/timed-out source | Inline limitation line near affected research: e.g. "2 sources unavailable - reported as limitations." | Partial results remain visible; gap recorded as limitation in evidence; no invented evidence |
| Connection lost during stream | Inline banner: "Connection lost. Reconnecting to your research run… No duplicate run will be created." + `Resume research` | Reconnect uses same run/checkpoint; replay from last acknowledged event; no duplicate run/cards/tool calls; conversation status shows `Reconnecting` while the run stays active |
| Interrupted/loading states | Clearly labelled `Reconnecting` or `Building your research plan` conversation status and safe action | Never implies research completed; prior output retained; keyboard-accessible `Resume research`/`Try again` |
| Composer while active | Disabled fields + `Send` with the state explanation | Prevents a second concurrent run in the active conversation; composer re-enables only after a terminal outcome |

- Every external call is bounded by timeout + bounded retries; exhausted failure produces explicit outcome/reason, never an indefinite spinner.
- If one or both mandatory capabilities cannot produce usable evidence despite failures, the terminal outcome is `Stopped with limitations` (S12), not `Failed`; technical/runtime failures use S13.

## S9 — Auditor Bounded Rework

**Stories:** US3.3. **Inline Auditor section in conversation:**

```text
AI-SBDC  [Auditor checking · Rework cycle 1 of 2]

I found claims that need stronger evidence before they can be reported as verified.
  "Demand is growing 18% per year." - No traceable source attached. [Needs stronger evidence]
  "Premium snack buyers will pay Rs X per pack." - Only one weak listing found;
  independent source needed. [Second source requested]

I've sent this back for bounded rework. Maximum two rework cycles; if still
unsupported after two cycles, it becomes an estimate, assumption, or unknown -
or the run stops with explicit limitations.

> Auditor reasoning details (summary visible; expandable)
```

- Shows current cycle count (1 of 2 or 2 of 2). After two cycles no third is requested; remaining unsupported claims are classified as estimate/assumption/unknown or outcome is `Stopped with limitations` per S12.
- No unsupported claim is ever labelled `Verified`. Reasoning summary visible; details expandable by keyboard. Status announcements are polite, not token-by-token. The composer remains disabled while Auditor checking/rework is active (same active-run rule as S3/S5/S7).

## S10 — Completed Report

**Stories:** US3.4, US3.5, US3.6. **Inline in same conversation:**

```text
AI-SBDC  [Completed]

Here's the evidence-backed report. Verified findings, estimates, assumptions,
and unknowns are kept separate.

Verified findings
  - <verified finding> [1]
  - <verified finding supported by two independent sources> [1][2]

Estimates
  - <estimate with stated basis and caveat> [estimate]

Assumptions
  - <assumption pending validation> [assumption]

Unknowns & limitations
  - <unknown; blocked/unavailable source reported as limitation> [1]

> Technical source metadata (collapsed by default)
> Evidence references / sources (expandable with URL, retrieval date, excerpt)

[ Export PDF ]   [ New research ]
```

- Outcome is `Completed` only when both mandatory capabilities returned usable evidence, at least 10 distinct traceable sources exist across relevant areas, no unresolved material unsupported/conflicting claim remains, and FR11 evidence/claim-classification rules pass. Verified findings have supporting evidence, using two independent sources where feasible; unresolved unsupported claims never appear as verified.
- Report stays in the conversation as headings/prose, not a dashboard grid. `Export PDF` is keyboard-operable; `Export PDF`/`New research` reachable by Tab after evidence/details. Once this terminal outcome is reached, the composer fields and `Send` become enabled for a new research run; they remained disabled throughout active planning, approval, research, and reconnect states.
- **Completed with limitations** uses the S11 variant; **Stopped/Failed** never use this screen.

## S11 — Completed With Limitations

**Stories:** US3.4, US3.5, US3.6.

- Same four-section layout as S10, with status tag **`Completed with limitations`** and prominent limitations notice directly above `Verified findings`:

```text
AI-SBDC  [Completed with limitations]
Outcome: COMPLETED WITH LIMITATIONS
The report was produced with unresolved claims clearly classified as estimates,
assumptions, or unknowns. Unresolved items remain disclosed below and in the report.

[ Prominent limitations notice: blocked/unavailable sources and remaining material gaps ]

Verified findings
Estimates
Assumptions
Unknowns & limitations

[ Export PDF ]   [ New research ]
```

- `Completed with limitations` requires both mandatory Market Intelligence and Competitor Intelligence capabilities to return usable evidence, and at least 10 distinct traceable sources across relevant research areas. Remaining unsupported, weakly supported, or conflicting claims must be classified as estimates, assumptions, or unknowns, or explicitly represented as limitations; no unsupported claim is presented as verified. History status reads `Completed with limitations`; `Export PDF` is allowed and labels the same limitations; no critical evidence-integrity failure remains.

## S12 — Stopped With Limitations

**Stories:** US3.1, US3.4, US4.7.

```text
AI-SBDC  [Stopped with limitations]
Outcome: STOPPED WITH LIMITATIONS
The research run stopped because <stopping reason>.

Unresolved evidence gaps:
  - <claim or research gap> - <reason>
  - <claim or research gap> - <reason>

No final report or PDF export is produced.

[ Review collected evidence ]   [ New research ]
```

- Used when one or both mandatory capabilities cannot produce usable evidence, evidence is insufficient for a defensible report, or a critical evidence-integrity failure occurs. History status reads `Stopped with limitations`.
- `Review collected evidence` opens the read-only collected-evidence view: records list source link, retrieval date, excerpt, unresolved gaps; read-only, no report/PDF generated. `New research` returns to S1. Never labelled `Completed`/`Completed with limitations`.

## S13 — Failed Run

**Stories:** US1.4, US3.4, US4.7.

- Outcome tag `[Failed]` / `Outcome: FAILED` with plain-language failure reason (e.g. planning failure, unrecoverable persistence corruption, invalid internal state, unrecoverable orchestration error). No report or PDF action. Never labelled `Completed`/`Completed with limitations`.
- Actions: `Review collected evidence` when safely persisted evidence exists (read-only view with source links/dates/excerpts) and `New research`. Failure reason and any safely persisted evidence retained; history status `Failed`.
- A permanent provider outage that leaves mandatory capability(ies) without usable evidence is presented as S12 `Stopped with limitations`, not S13.

## S14 — History Sidebar / Mobile Drawer / Statuses

**Stories:** US4.1, US4.4, US4.5, US4.7.

- **Sidebar (>=768px):** fixed 260px width at tablet (768–1023px), desktop (1024–1439px), and large desktop (1440px+), with no new collapse control; brand "AI-SBDC / Research Desk", `+ New research`, `HISTORY` heading, list of runs showing idea summary + status text (`Planning`, `Awaiting approval`, `In progress`, `Completed`, `Completed with limitations`, `Stopped with limitations`, `Failed`, `Rejected`). Each row exposes an accessible `Delete` action via a visible-on-hover/focus inline action or overflow menu button (not hover-only; keyboard/touch accessible) labelled for that run by idea summary; no raw run IDs shown. A failed-planning row also exposes `Try again`, which starts a new planning attempt linked to the failed attempt using preserved inputs and never restarts/mutates the failed run.
- **Tablet validation:** confirm the fixed 260px sidebar behavior against `u1-shell/src/styles/app.css` (which already has phone `<768px` and desktop `>=768px` with a fixed 260px sidebar); if any 768–1023px conflict is found, record the specific responsive override rather than adding a new navigation pattern.
- **Mobile:** sidebar collapses to top strip with `Menu` button; opening exposes the same history list in an accessible drawer; focus moves into drawer, Escape closes and returns focus to `Menu` trigger; 44px touch targets; no horizontal overflow.
- `New research` returns to S1 empty hero/conversation and keeps history available. Completed/completed-with-limitations runs reopen report/evidence; stopped/failed runs reopen S12/S13 with terminal reason + read-only evidence; pending/executing runs reopen their current stage/progress after restart without duplicate work. History never labels pending/stopped/failed runs as completed.
- **Empty history:** "No research yet. Start with an idea above." (no fabricated history).

## S15 — Delete Run Confirmation Dialog

**Stories:** US4.4.

```text
+--------------------------------------------------------------+
| Delete this research run?                                 [X] |
|                                                              |
| This permanently deletes this run and its evidence, approval |
| state, checkpoints, and stored artifacts. It cannot be undone.|
|                                                              |
| Run: <idea summary, date>                                    |
|                                                              |
|                              [ Cancel ]   [ Delete run ]      |
+--------------------------------------------------------------+
```

- Triggered only from the history item's accessible Delete action; dialog receives focus, `dialog`/modal semantics, focus trapped, Escape/Cancel closes and returns focus to the originating Delete action. Initial focus on heading or Cancel; destructive `Delete run` is clearly labelled, last in tab order, not autofocused.
- `Delete run` sends the deletion request using the valid run capability; on backend success closes dialog, removes row from history, and announces deletion via status ("Research run deleted."). On failure keeps dialog/data visible and displays an inline error ("Could not delete this run. Nothing was removed. Try again."); never claims success before backend confirmation. Deletion is irreversible; no undo control is implied.

## S16 — First-Run Privacy Notice Modal

**Stories:** US4.4.

```text
+--------------------------------------------------------------+
| Before you start                                          [X] |
|                                                              |
| AI-SBDC stores your idea, research output, evidence, and    |
| approval state on its server (PostgreSQL) and sends relevant |
| research text to external AI and public-web providers to    |
| run the research. Research runs remain until you delete them; |
| you can delete a run from Research history.                  |
|                                                              |
|                                            [ I understand ]  |
+--------------------------------------------------------------+
```

- First-run acknowledgment is required before starting research; modal focus is trapped with labelled `dialog`. Escape, close, or `[X]` may hide the dialog and return focus to the composer, but acknowledgment remains unset: any `Send` or start-research attempt reopens the notice instead of creating a run, so research cannot start without explicit acknowledgment. Selecting `I understand` records acknowledgment, closes the dialog, and returns focus to the composer. Discloses server-side PostgreSQL storage, external LLM/web-provider processing, and the owner deletion path. No preselected/auto-accepted consent, no hidden third-party transmission; no raw credentials/secrets ever shown.

## S17 — Global Header, Theme Toggle, and Shell

- Header contains brand/sidebar access (mobile), current conversation status/stage when relevant, and one native theme button. Accessible labels toggle between `Switch to light theme` (when dark active) and `Switch to dark theme` (when light active); click persists preference in `sbdc.theme`; resolution saved preference → system `prefers-color-scheme` → dark fallback; no settings page or additional theme controls.
- Both themes use semantic tokens from `design-system-mapping.md` with contrast ≥4.5:1 normal text, ≥3:1 large/UI/focus; statuses use text + icon; `prefers-reduced-motion` disables shimmer/smooth transitions.
- **Responsive breakpoints (validated against existing `u1-shell/src/styles/app.css` two-range CSS):** compact phone `320–767px` single-column stacked conversation + top strip/menu drawer; tablet `768–1023px` keeps the existing fixed 260px sidebar (history visible/reachable, 24px conversation padding); desktop `1024–1439px` fixed 260px sidebar with standard desktop layout (32px padding); large desktop `1440px+` same structure with comfortable padding. No new collapse control; no horizontal overflow; minimum 44×44px touch targets. The existing CSS has phone `<768px` and desktop `>=768px`; any 768–1023px conflict found during implementation must be recorded as a specific override, not a silent new navigation pattern.

## Story Coverage Matrix

| Story | Primary screens/states |
|---|---|
| US1.1 | S1, S2, S2A |
| US1.2 | S5, S14, S15 (bearer ID never displayed; run label uses idea summary) |
| US1.3 | S3, S5 |
| US1.4 | S4, S13 |
| US1.5 | S5, S7 |
| US1.6 | S5, S6, S3 |
| US2.1 | S7, S3 |
| US2.2 | S3, S7, S8 |
| US2.3 | S8 |
| US3.1 | S7, S8, S12 |
| US3.2 | S7 (evidence registration/dedup rules reflected in citations/details), S8 |
| US3.3 | S7, S9 |
| US3.4 | S10, S11, S12, S13 |
| US3.5 | S10, S11 |
| US3.6 | S10, S11 |
| US4.1 | S3, S5, S7, S14 (durable resume/isolation reflected in states) |
| US4.2 | S1, S2, S5, S7, S8 (single-flight Send/approve/retry/reconnect) |
| US4.3 | S1, S2, S7, S16 (safe input/tool/credential behavior) |
| US4.4 | S14, S15, S16 |
| US4.5 | S1, S3, S5, S7, S14, S17 |
| US4.6 | S10, S12, S13, S16 (deterministic test-double behavior; no external keys shown) |
| US4.7 | S12, S13, S14 |
