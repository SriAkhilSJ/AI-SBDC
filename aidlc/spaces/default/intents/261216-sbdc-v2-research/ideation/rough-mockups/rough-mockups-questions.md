# Rough Mockups Questions

## Q1. [design] What are the primary user entry points and key screens/views?

A. Use the existing SBDC Research Desk (single-page chat-style app with left report-history sidebar and bottom composer) as the entry point. Add V2 views/states for idea submission, dynamic research plan review and approval, research progress with streaming evidence, Auditor findings and rework status, and the final evidence-backed report with PDF export. No dashboard redesign.
B. Add a new separate landing page and a multi-page admin dashboard.
C. Provide an API only; no UI changes.
D. Not yet defined.
E. Keep the existing UI unchanged; no V2 views.
X. Other (please specify)

[Answer]:

## Q2. [design] What is the core user flow (happy path)?

A. Open Research Desk → enter a business idea (with objectives/constraints and place if requested) → system streams the Director's dynamic research plan → user reviews and approves the plan before research begins → live research progress streams evidence from Market and Competitor workers → Auditor flags unsupported claims and triggers bounded rework (maximum two cycles) → final report separates verified findings, estimates, assumptions, and unknowns with sources → user exports the PDF using the existing renderer.
B. Enter idea → automatic research → report without human approval.
C. Choose a template → generate a report.
D. Not yet defined.
E. None.
X. Other (please specify)

[Answer]:

## Q3. [design] What should the information hierarchy look like?

A. Chat-style research thread with the left history sidebar. Each run shows: idea header, plan/approval card before execution, streaming research sections and evidence cards with sources, Auditor status/rework notice, then final report sections separating verified findings, estimates, assumptions, and unknowns, with PDF export as the primary final action. Technical/advanced details collapse by default.
B. Dashboard-first with dense tables and all evidence visible at once.
C. Raw markdown dump with no structure.
D. Not yet defined.
E. None.
X. Other (please specify)

[Answer]:

## Q4. [design] Are there existing brand guidelines, design systems, or UI patterns to follow?

A. Follow existing SBDC Research Desk UI patterns (chat-style feed, left history sidebar, bottom composer, existing styles) and project rules: always show report history in a left sidebar like ChatGPT; always stream the research response like an AI chat; no UI redesign and no new design system or framework.
B. Introduce a new brand system and dashboard redesign.
C. No constraints; free redesign.
D. Not yet defined.
E. None.
X. Other (please specify)

[Answer]:

## Q5. [design] What device/form factors must be supported?

A. Responsive desktop and mobile web on the existing website: mobile uses a single-column stacked layout and at least 44px touch targets; no native mobile app.
B. Desktop only.
C. Native iOS and Android apps are required.
D. Not yet defined.
E. Not applicable.
X. Other (please specify)

[Answer]:

## Q6. [design] What accessibility requirements apply?

A. WCAG 2.1 AA baseline: keyboard navigation, visible focus, logical heading hierarchy and landmarks, visible labels on inputs, text alternatives for charts/evidence, readable contrast, `aria-live` announcements for streaming status and errors, and respect for `prefers-reduced-motion`.
B. No accessibility requirement.
C. Full WCAG 2.1 AAA compliance.
D. Not yet defined.
E. Basic only; not specified.
X. Other (please specify)

[Answer]:

## Q7. [design] Which empty, loading, error, and partial states must the UI handle?

A. Empty first-use state, loading/streaming state, validation errors, provider/network error, unavailable or blocked sources shown as limitations, partial/unknown evidence sections, interrupted stream with resume after reconnect, and approval-pending state.
B. Happy path only; errors can be generic.
C. Not yet defined.
D. None.
X. Other (please specify)

[Answer]:
