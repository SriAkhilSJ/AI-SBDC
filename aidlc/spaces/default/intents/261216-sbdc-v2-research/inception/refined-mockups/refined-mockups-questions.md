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

[Answer]: A. Keep the approved premium chat-first direction inside the existing Research Desk: full-width left-aligned conversation beside minimal sidebar, hero for new/empty research, progressive streaming text, inline tool cards/citations, dark/light themes, and subtle styling refinements; no structural redesign, new design system/framework, dashboard, or new capabilities. [2026-12-17T05:39:29Z, **Mode:** chat]

## Q2. [design] How should owner deletion of a run be exposed in the UI?

A. Add a minimal accessible per-run Delete action in the history item (visible on hover/focus or via an inline action) that opens a confirmation dialog naming the run and that deletion removes run data, evidence, approval state, checkpoints, and stored artifacts, returning focus on close. (Recommended)
B. Provide deletion only as an API path with no visible UI control in the refined mockups.
C. Add a full account/data-management settings page for deletion.
D. Not yet defined.
X. Other (please specify)

[Answer]: A. Minimal accessible per-run Delete action in the history item, visible on hover/focus or inline, opening an irreversible confirmation dialog naming the run and that deletion removes run data, evidence, approval state, checkpoints, and stored artifacts; do not claim success until backend deletion is confirmed; show deletion failure visibly; return focus on close. [2026-12-17T05:39:29Z, **Mode:** chat]

## Q3. [design] Which responsive breakpoints and mobile navigation pattern should apply?

A. Mobile-first standard breakpoints: compact phone 320–767px (single column, sidebar collapses to top strip/menu), tablet 768–1023px (compact/collapsible sidebar), desktop 1024–1439px (expanded minimal sidebar), large desktop 1440px+; minimum 44px touch targets and no horizontal overflow. (Recommended)
B. Desktop-only layout with no mobile refinements.
C. Custom breakpoints invented only for this project without aligning to the existing Research Desk.
D. Not yet defined.
X. Other (please specify)

[Answer]: A. Mobile-first standard breakpoints as starting design targets — 320–767px single column with sidebar collapsed to top strip/menu, 768–1023px compact/collapsible sidebar, 1024–1439px expanded minimal sidebar, 1440px+ large desktop — validated against the existing Research Desk layout and CSS conventions; minimum 44px touch targets, no horizontal overflow; mobile sidebar menu defines focus enter/exit and returns focus to its trigger on dismissal. [2026-12-17T05:39:29Z, **Mode:** chat]

## Q4. [design] How should components map to the existing design system?

A. Reuse the existing Research Desk structure and styles (`u1-shell` components/CSS tokens) and map refined components to them; add only CSS token refinements for dark/light themes, typography, spacing, focus, and responsive behavior, with no new design system or framework. (Recommended)
B. Replace existing styling with a new component library and token system.
C. Leave all visual styling to implementation with no mapping document.
D. Not yet defined.
X. Other (please specify)

[Answer]: A. Reuse existing `u1-shell` Research Desk structure, styles, and CSS tokens, map refined components to them, and add only CSS token refinements for dark/light themes, typography, spacing, focus, and responsive behavior, with no new design system or framework. [2026-12-17T05:39:29Z, **Mode:** chat]

## Q5. [design] Which interaction patterns should errors, recovery, and progressive disclosure use?

A. Use inline, process-local patterns: field-level inline validation near composer; inline plan-failure alert with Try again; inline provider/network error or reconnecting banner with safe retry/resume; inline Auditor/rework and terminal-outcome regions; details collapsed by default via native expandable controls. Modals only for first-run privacy acknowledgment and destructive deletion confirmation. (Recommended)
B. Use toast notifications and modals for nearly all errors and states.
C. Show full raw logs/excerpts expanded by default so nothing is hidden.
D. Not yet defined.
X. Other (please specify)

[Answer]: A. Inline process-local patterns: field-level inline validation near the composer; inline plan-failure alert with Try again; inline provider/network error or reconnecting banner with safe retry/resume; inline Auditor/rework and terminal-outcome regions; details collapsed by default via native expandable controls. Modals only for first-run privacy acknowledgment and destructive deletion confirmation. [2026-12-17T05:39:29Z, **Mode:** chat]

## Q6. [design] How should theme selection and persistence be represented?

A. A single native accessible header control labelled `Switch to light theme` / `Switch to dark theme`; resolution uses saved preference first, then system `prefers-color-scheme`, then dark fallback; persist the chosen preference across sessions; no separate settings page or additional theme controls. (Recommended)
B. Add theme controls in both sidebar and settings page.
C. Follow system theme only with no manual toggle.
D. Not yet defined.
X. Other (please specify)

[Answer]: A. A single native accessible header control labelled `Switch to light theme` / `Switch to dark theme`; resolution uses saved preference first, then system `prefers-color-scheme`, then dark fallback; persist the chosen preference across sessions; no separate settings page or additional theme controls. [2026-12-17T05:39:29Z, **Mode:** chat]

## Q7. [design] How detailed should the visual token and component specification be?

A. Provide a compact design-token table (semantic color roles for dark/light, typography scale, spacing scale, radii/borders, focus ring, motion durations/easing) mapped to existing CSS custom-property/class conventions, plus component specs using the component-spec-template format and exact interaction/state copy. (Recommended)
B. Provide only high-level mood descriptions with no token or component details.
C. Provide pixel-perfect image comps only, with no structured interaction/accessibility spec.
D. Not yet defined.
X. Other (please specify)

[Answer]: A. Compact design-token table (semantic color roles dark/light, typography scale, spacing, radii/borders, focus ring, motion durations/easing) mapped to existing CSS custom-property/class conventions, plus component specs using the component-spec-template format with exact states, behavior, and copy; state-by-state layout specs not image-only comps; all 22 Must Have stories mapped to screen states and interactions; no returned run ID or bearer ID in mockups, logs, telemetry, or sample labels; avoid introducing dashboard, account settings, cancellation, or optional P1 features. [2026-12-17T05:39:29Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Q1 Visual direction — Keep approved premium chat-first direction inside existing Research Desk; full-width left-aligned conversation beside minimal sidebar, hero only for new/empty research, progressive streaming text, inline tool cards and citations, dark/light themes, subtle refinements; no structural redesign, new design system/framework, dashboard, or new capabilities.
- Q2 Owner deletion — Minimal accessible per-run Delete action in history item opening an irreversible confirmation dialog naming the run and that deletion removes run data, evidence, approval state, checkpoints, and stored artifacts; confirm only after backend success; show failure visibly; return focus on close.
- Q3 Responsive/mobile — Mobile-first target breakpoints 320–767 / 768–1023 / 1024–1439 / 1440+ validated against existing Research Desk CSS/layout; collapsible mobile sidebar with focus enter/exit and return to trigger; 44px targets; no horizontal overflow.
- Q4 Design system mapping — Reuse existing `u1-shell` structure/styles/CSS tokens; add only dark/light, typography, spacing, focus, responsive token refinements; no new design system or framework.
- Q5 Interaction patterns — Field validation near composer; inline plan-failure alert/Try again; inline provider/network error or reconnect banner with safe retry/resume; inline Auditor/rework/terminal outcomes; native expandable details collapsed by default; modals only first-run privacy acknowledgment and destructive deletion confirmation.
- Q6 Theme control — One native accessible header control `Switch to light theme` / `Switch to dark theme`; saved preference → system `prefers-color-scheme` → dark fallback; persist preference; no settings page or extra theme controls.
- Q7 Specification depth — Compact token table mapped to existing CSS custom-property/class conventions plus component specs via component-spec-template with exact state copy; state-by-state layouts; map all 22 stories; no full run ID in mockups/logs/telemetry/sample labels; distinct terminal outcomes with no report/PDF on stopped/failed; avoid new dashboard, settings, cancellation, or P1 scope.

- Looks correct
- Request changes

[Answer]: Looks correct
