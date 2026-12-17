# Refined Mockups Questions

## Design Plan

- **Product track:** This is a user-facing UI product; the API developer-experience section is not applicable at this stage and the V2 HTTP/SSE contract remains owned by Contract Design.
- **Fidelity:** Mid-to-high fidelity specification-level mockups in Markdown (state-by-state layouts, copy, components, responsive and accessibility annotations) extending the approved chat-first Research Desk; no structural redesign and no new design system/framework.
- **Representation of stories:** Each US1.1–US4.7 maps to explicit screen/state mockups, component specs, and acceptance-relevant interaction behavior.
- **Interaction patterns:** Inline conversation flows, inline plan approval/rejection, progressive disclosure for details, inline error/recovery states, native accessible controls; modal only for first-run privacy acknowledgment and destructive confirmation where applicable.
- **States:** Empty/first-use, Director planning/loading, plan awaiting approval, plan generation failed, validation error, provider/network error, streaming research/evidence, tool activity queued/running/completed/error, Auditor bounded rework, completed/completed-with-limitations report, stopped/failed limitations, interrupted/reconnecting, and privacy/deletion states.
- **Design system alignment:** Reuse the existing `u1-shell` Research Desk structure, styles, and CSS token approach; define only styling refinements, dark/light theme tokens, responsive behavior, and interaction improvements within scope.
- **Accessibility & responsive:** WCAG 2.1 AA baseline, keyboard-first, visible focus, landmarks/headings, polite live region, reduced motion, 44px touch targets, mobile-first stacked layout with existing drawer/strip sidebar pattern.

## Q1. [design] Visual direction and fidelity for refined mockups?

A. Keep the approved premium chat-first direction inside the existing Research Desk: full-width left-aligned conversation beside minimal sidebar, hero for new/empty research, progressive streaming text, inline tool cards/citations, dark/light themes, and subtle styling refinements; no structural redesign, new design system/framework, dashboard, or new capabilities. (Recommended)
B. Introduce a new visual identity and component library while keeping the general flow.
C. Produce only low-fidelity sketches without styling details.
D. Not yet defined.
X. Other (please specify)

[Answer]:

## Q2. [design] How should owner deletion of a run be exposed in the UI?

A. Add a minimal accessible per-run Delete action in the history item (visible on hover/focus or via an inline action) that opens a confirmation dialog naming the run and that deletion removes run data, evidence, approval state, checkpoints, and stored artifacts, returning focus on close. (Recommended)
B. Provide deletion only as an API path with no visible UI control in the refined mockups.
C. Add a full account/data-management settings page for deletion.
D. Not yet defined.
X. Other (please specify)

[Answer]:

## Q3. [design] Which responsive breakpoints and mobile navigation pattern should apply?

A. Mobile-first standard breakpoints: compact phone 320–767px (single column, sidebar collapses to top strip/menu), tablet 768–1023px (compact/collapsible sidebar), desktop 1024–1439px (expanded minimal sidebar), large desktop 1440px+; minimum 44px touch targets and no horizontal overflow. (Recommended)
B. Desktop-only layout with no mobile refinements.
C. Custom breakpoints invented only for this project without aligning to the existing Research Desk.
D. Not yet defined.
X. Other (please specify)

[Answer]:

## Q4. [design] How should components map to the existing design system?

A. Reuse the existing Research Desk structure and styles (`u1-shell` components/CSS tokens) and map refined components to them; add only CSS token refinements for dark/light themes, typography, spacing, focus, and responsive behavior, with no new design system or framework. (Recommended)
B. Replace existing styling with a new component library and token system.
C. Leave all visual styling to implementation with no mapping document.
D. Not yet defined.
X. Other (please specify)

[Answer]:

## Q5. [design] Which interaction patterns should errors, recovery, and progressive disclosure use?

A. Use inline, process-local patterns: field-level inline validation near composer; inline plan-failure alert with Try again; inline provider/network error or reconnecting banner with safe retry/resume; inline Auditor/rework and terminal-outcome regions; details collapsed by default via native expandable controls. Modals only for first-run privacy acknowledgment and destructive deletion confirmation. (Recommended)
B. Use toast notifications and modals for nearly all errors and states.
C. Show full raw logs/excerpts expanded by default so nothing is hidden.
D. Not yet defined.
X. Other (please specify)

[Answer]:

## Q6. [design] How should theme selection and persistence be represented?

A. A single native accessible header control labelled `Switch to light theme` / `Switch to dark theme`; resolution uses saved preference first, then system `prefers-color-scheme`, then dark fallback; persist the chosen preference across sessions; no separate settings page or additional theme controls. (Recommended)
B. Add theme controls in both sidebar and settings page.
C. Follow system theme only with no manual toggle.
D. Not yet defined.
X. Other (please specify)

[Answer]:

## Q7. [design] How detailed should the visual token and component specification be?

A. Provide a compact design-token table (semantic color roles for dark/light, typography scale, spacing scale, radii/borders, focus ring, motion durations/easing) mapped to existing CSS custom-property/class conventions, plus component specs using the component-spec-template format and exact interaction/state copy. (Recommended)
B. Provide only high-level mood descriptions with no token or component details.
C. Provide pixel-perfect image comps only, with no structured interaction/accessibility spec.
D. Not yet defined.
X. Other (please specify)

[Answer]:
