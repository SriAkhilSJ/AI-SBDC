# Accessibility Checklist

WCAG 2.2 Level AA (confirmed target) for the refined mockups. Derived from `requirements.md` NFR2 and the stories' acceptance criteria (US1.x–US6.x); verified against `mockups.md` and `interaction-spec.md`. Method: per-screen design review — implementation will re-run these as a pre-merge check.

## Perceivable

- [ ] Text contrast ≥ 4.5:1 for normal text, ≥ 3:1 for large text (18.66px bold / 24px) — colour tokens tabled in `design-system-mapping.md` (AC6.1.2)
- [ ] UI component boundaries & focus indicators ≥ 3:1 against adjacent colours
- [ ] No information by colour alone: partial badges (⚠ + words), trending signal (icon + sentence), active history item (bar + bold), depth selection (filled dot + border) (AC6.1.2, NFR2)
- [ ] Streamed content readable at 200% zoom without loss (NFR2)
- [ ] Any audio/video: none in product scope

## Operable

- [ ] Every action reachable by keyboard alone: composer, place field, depth radios, Research, Retry, Download PDF, history items, drawer ☰ (AC6.1.2)
- [ ] Focus visible everywhere (2px accent, 2px offset); focus never trapped except in the privacy modal, where Escape closes and focus returns to the trigger
- [ ] Logical focus order matching visual order (sidebar → composer → actions)
- [ ] Error states move focus to the Retry / failing control (US2.3, US6.2)
- [ ] Drawer: focus first item on open, returns to ☰ on close; Escape closes (US5.1 phone)
- [ ] Single-flight submit: no timing-dependent interactions; no keyboard traps
- [ ] Target size ≥ 24×24px for all controls (WCAG 2.2 AA §2.5.8) — includes depth radios and sidebar close
- [ ] No interaction that requires specific gesture-only input

## Understandable

- [ ] Visible labels on every input: "What do you want to build?", "Which place is this for?" (US1.1, US1.2)
- [ ] Errors in plain language, inline, associated via `aria-describedby` — "Write what to build first.", "The research connection stopped." (US1.3, US2.3, AC6.2.1)
- [ ] Consistent placement of primary action across screens (bottom of content column)
- [ ] Page language set (`lang="en"`); English reports only (confirmed scope)
- [ ] Input purpose autocomplete where applicable (off — no forms beyond composer; no accounts, no PII fields)

## Robust

- [ ] Semantic elements: `nav` (history), `main`, headings hierarchy, `button`/`link` used correctly (AC6.1.2)
- [ ] ARIA used sparingly and per `interaction-spec.md`: `aria-live="polite"` on stream section arrivals (not per-chunk), `role="alert"` on error/unavailable blocks, `radiogroup` for depth
- [ ] Streaming region focusable and labelled "Research results"
- [ ] Works in current desktop and mobile browsers (FR6)
- [ ] 200% text-only zoom; 400% reflow at phone width without two-dimensional scroll (WCAG 1.4.10)

## Screen reader announcement plan

| Event | Announcement |
|---|---|
| Place detected | "Place set to Bengaluru" (polite) |
| Place ask appears | Focus moves to "Which place is this for?" field |
| Stream section arrives | Section heading (polite — batched, not every chunk) |
| Stream complete | "Research complete" (once) |
| Interrupted / key unavailable / cold start | Full message via `role="alert"` + focus to Retry |
| PDF saved | "Report saved to your device" (polite) |
| History opened | Page change signalled by heading focus |

## Responsive (two confirmed ranges)

- [ ] Phone `<768px`: drawer sidebar operable and dismissible; no horizontal scroll; sticky Research action clear of safe area
- [ ] Desktop `≥768px`: fixed sidebar does not obscure main content; tab order unaffected

## Sign-off criteria

All boxes verified at implementation against these artifacts; any failure is a defect against NFR2/AC6.1.2. Design-level verification for this stage is complete when `mockups.md`, `interaction-spec.md`, and `design-system-mapping.md` satisfy the boxes above — they do as written (this checklist references the exact treatments).
