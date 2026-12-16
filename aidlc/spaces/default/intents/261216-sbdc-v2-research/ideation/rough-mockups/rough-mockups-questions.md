# Rough Mockups Questions

## Q1. [design] What are the primary user entry points and key screens/views?

A. Use the existing SBDC Research Desk (single-page chat-style app with left report-history sidebar and bottom composer) as the entry point. Add V2 views/states for idea submission, dynamic research plan review and approval, research progress with streaming evidence, Auditor findings and rework status, and the final evidence-backed report with PDF export. No dashboard redesign.
B. Add a new separate landing page and a multi-page admin dashboard.
C. Provide an API only; no UI changes.
D. Not yet defined.
E. Keep the existing UI unchanged; no V2 views.
X. Other (please specify)

[Answer]: A. Use the existing SBDC Research Desk as the entry point; add only the V2 workflow states (idea submission, dynamic plan and approval, streaming research/evidence, Auditor/rework, final evidence-backed report and PDF export). No dashboard redesign. [2026-12-16T19:02:27Z, **Mode:** chat]

## Q2. [design] What is the core user flow (happy path)?

A. Open Research Desk → enter a business idea (with objectives/constraints and place if requested) → system streams the Director's dynamic research plan → user reviews and approves the plan before research begins → live research progress streams evidence from Market and Competitor workers → Auditor flags unsupported claims and triggers bounded rework (maximum two cycles) → final report separates verified findings, estimates, assumptions, and unknowns with sources → user exports the PDF using the existing renderer.
B. Enter idea → automatic research → report without human approval.
C. Choose a template → generate a report.
D. Not yet defined.
E. None.
X. Other (please specify)

[Answer]: A. Human approval must happen after the Director generates the plan and before research execution; streaming research shows progress without implying completion; final report separates verified findings, estimates, assumptions, and unknowns; PDF export uses the existing renderer. [2026-12-16T19:02:27Z, **Mode:** chat]

## Q3. [design] What should the information hierarchy look like?

A. Chat-style research thread with the left history sidebar. Each run shows: idea header, plan/approval card before execution, streaming research sections and evidence cards with sources, Auditor status/rework notice, then final report sections separating verified findings, estimates, assumptions, and unknowns, with PDF export as the primary final action. Technical/advanced details collapse by default.
B. Dashboard-first with dense tables and all evidence visible at once.
C. Raw markdown dump with no structure.
D. Not yet defined.
E. None.
X. Other (please specify)

[Answer]: A. Full-width, left-aligned chat-first single continuous conversation beside the minimal sidebar; no centered narrow column or symmetric side gaps. The hero prompt "Let's build your next business." appears on new research. Once the idea is submitted, AI-SBDC streams its understanding progressively, inline research activity and tool cards (web search, evidence extraction, PDF writing/export, etc.) update live in the same conversation, followed by the plan for approval, research findings with compact citations beside them, Auditor notes, and the final report. Minimal sidebar contains only navigation and research history. Advanced logs, raw excerpts, technical metadata, and Auditor reasoning stay collapsed until needed. Bottom composer stays accessible and spans the available width. [2026-12-16T19:02:27Z, **Mode:** chat]

## Q4. [design] Are there existing brand guidelines, design systems, or UI patterns to follow?

A. Follow existing SBDC Research Desk UI patterns (chat-style feed, left history sidebar, bottom composer, existing styles) and project rules: always show report history in a left sidebar like ChatGPT; always stream the research response like an AI chat; no UI redesign and no new design system or framework.
B. Introduce a new brand system and dashboard redesign.
C. No constraints; free redesign.
D. Not yet defined.
E. None.
X. Other (please specify)

[Answer]: A. Preserve the existing SBDC Research Desk structure and familiar navigation (left report-history sidebar, chat-style research thread, bottom composer, existing streaming behavior). Keep the premium chat-first visual direction, but limit this work to styling refinements, dark/light themes, and responsive/interaction improvements within the existing Research Desk. Allowed: refined dark theme with light theme option, restrained accent, elegant typography, subtle borders, minimal clutter, hero prompt "Let's build your next business." for new research, full-width left-aligned conversation beside the minimal sidebar (no centered narrow column or symmetric gaps), real progressive streaming text, inline research activity and streamable inline tool cards (web search, evidence extraction, PDF writing/export) updating live in place through queued/running/completed/error states, compact citations, expandable logs/evidence excerpts/technical details, always-accessible bottom composer, polished evidence, clear approval interactions, responsive desktop/mobile, keyboard-first accessibility, and reduced-motion support. Explicitly prohibited: structural UI redesign, a new design system or UI framework, any new dashboard, or any additional product capabilities, and do not reopen approved project scope. Keep the SSE streaming event contract strictly as runtime/frontend integration that publishes existing runtime/tool events into the conversation — it is not a new research capability. The intelligence underneath remains the Director → Approval → Researchers → Auditor workflow. [2026-12-16T19:02:27Z, **Mode:** chat]

## Q5. [design] What device/form factors must be supported?

A. Responsive desktop and mobile web on the existing website: mobile uses a single-column stacked layout and at least 44px touch targets; no native mobile app.
B. Desktop only.
C. Native iOS and Android apps are required.
D. Not yet defined.
E. Not applicable.
X. Other (please specify)

[Answer]: A. Responsive desktop and mobile web only; no native mobile apps. Mobile uses stacked layout, at least 44px touch targets, and no horizontal overflow. [2026-12-16T19:02:27Z, **Mode:** chat]

## Q6. [design] What accessibility requirements apply?

A. WCAG 2.1 AA baseline: keyboard navigation, visible focus, logical heading hierarchy and landmarks, visible labels on inputs, text alternatives for charts/evidence, readable contrast, `aria-live` announcements for streaming status and errors, and respect for `prefers-reduced-motion`.
B. No accessibility requirement.
C. Full WCAG 2.1 AAA compliance.
D. Not yet defined.
E. Basic only; not specified.
X. Other (please specify)

[Answer]: A. WCAG 2.1 AA baseline. Per-screen/state annotations: Research Desk/composer (visible labels, keyboard access, focus indicator, logical landmarks); plan/approval (accessible controls, clear status, keyboard-operable actions); streaming research (aria-live status announcements without announcing every token); evidence cards (descriptive link text, text alternatives for non-text information); Auditor/rework (announce status changes, identify errors and cycle count); final report (heading hierarchy, readable contrast, accessible PDF action); empty/loading/error (announce meaningful state changes, clear recovery instructions); mobile (44px minimum touch targets, responsive stacking, no horizontal overflow). Motion: respect prefers-reduced-motion and disable shimmer/smooth scrolling for users who request it. [2026-12-16T19:02:27Z, **Mode:** chat]

## Q7. [design] Which empty, loading, error, and partial states must the UI handle?

A. Empty first-use state, loading/streaming state, validation errors, provider/network error, unavailable or blocked sources shown as limitations, partial/unknown evidence sections, interrupted stream with resume after reconnect, and approval-pending state.
B. Happy path only; errors can be generic.
C. Not yet defined.
D. None.
X. Other (please specify)

[Answer]: A. Include all listed empty, loading, error, partial, and reconnect states. Critical interaction rules: approval card must clearly show what will be researched before approval; streaming research must not imply report completion; evidence cards show source links and retrieval dates; Auditor rework shows current cycle and maximum of two cycles; partial results remain visible when a source fails; reconnecting resumes an interrupted run without creating a duplicate run. [2026-12-16T19:02:27Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Q1 Entry points and screens — Existing SBDC Research Desk; add only the V2 workflow states, no dashboard redesign.
- Q2 Core user flow — Idea submission → Director dynamic plan → human approval before execution → Market/Competitor research + evidence → Auditor bounded rework (max two cycles) → final report separating verified findings, estimates, assumptions, unknowns → PDF export.
- Q3 Information hierarchy — Full-width left-aligned chat-first single continuous conversation; hero prompt for new research; progressive streaming text; inline research activity and streamable inline tool cards (web search, evidence extraction, PDF writing/export) updating queued/running/completed/error in place; compact citations; Auditor notes; final report; minimal sidebar (navigation and history only); advanced details collapsed until needed; bottom composer spans available width.
- Q4 Existing UI patterns — Preserve SBDC Research Desk structure/navigation (left sidebar, chat thread, bottom composer, streaming). Keep premium chat-first visual direction but limit to styling refinements, dark/light themes, and responsive/interaction improvements inside the existing Research Desk: full-width left-aligned conversation, hero, restrained accent, elegant typography, subtle borders, progressive streaming, inline activity, streamable tool cards, compact citations, expandable details; Director → Approval → Researchers → Auditor underneath. Explicitly prohibited: structural UI redesign, a new design system/framework, any new dashboard, or additional product capabilities; do not reopen approved scope. SSE streaming event contract is strictly runtime/frontend integration publishing existing runtime/tool events, not a new research capability.
- Q5 Device support — Responsive desktop and mobile web only; no native apps; 44px touch targets; no horizontal overflow.
- Q6 Accessibility — WCAG 2.1 AA baseline with per-screen accessibility annotations and prefers-reduced-motion support.
- Q7 UI states — Empty, loading/streaming, validation, provider/network error, blocked/unavailable sources as limitations, partial/unknown evidence, interrupted stream with resume, approval-pending; no duplicate run on reconnect.

- Looks correct
- Request changes

[Answer]: Looks correct
