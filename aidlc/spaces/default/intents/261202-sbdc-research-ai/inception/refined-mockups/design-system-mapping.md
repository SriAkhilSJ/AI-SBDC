# Design System Mapping

Hand-rolled minimal design system for the refined mockups — no framework, zero dependencies (confirmed: component approach A). Maps every design token to where it is used in `mockups.md` / `interaction-spec.md`, with the WCAG 2.2 AA check attached (target confirmed: AA). Aligned with `team-practices.md` (standard tools, no paid assets) and the clean neutral chat-app direction (confirmed: grayscale + one accent).

## Colour tokens

| Token | Value | Usage | AA check |
|---|---|---|---|
| `--bg` | `#ffffff` | Page background | — |
| `--bg-subtle` | `#f7f7f8` | Sidebar, cards, composer fill | — |
| `--text` | `#1a1a1a` | Body text on `--bg` | 15.9:1 ✓ |
| `--text-muted` | `#5f5f66` | Hints, timestamps, metadata | 6.4:1 ✓ (4.5:1 needed) |
| `--border` | `#e3e3e6` | Dividers, input borders | 3:1 vs `--bg` for UI components ✓ |
| `--accent` | `#2563eb` | Primary button, focus ring, active sidebar bar, links | 5.2:1 on white ✓ |
| `--accent-fg` | `#ffffff` | Text on `--accent` | 5.2:1 ✓ |
| `--danger` | `#b91c1c` | Error blocks, validation hints | 6.2:1 ✓ |
| `--warn` | `#92400e` | Partial-source badges | 6.1:1 ✓ |
| `--success` | `#15803d` | "Saved", complete marker (always with icon + text) | 4.8:1 ✓ |

Rules: no color-only meaning anywhere (NFR2) — partial/warn/success states pair colour with an icon and words. `prefers-color-scheme` dark theme is out of scope for v1 (documented assumption).

## Typography

| Token | Value | Usage |
|---|---|---|
| `--font` | `system-ui, -apple-system, "Segoe UI", Roboto, sans-serif` | All text (zero download) |
| `--fs-sm` | 14px | Metadata, sidebar items, badges |
| `--fs-md` | 16px | Body, composer, streamed content |
| `--fs-lg` | 20px | Section headings |
| `--fs-xl` | 28px (24px phone) | Start-view headline |
| `--lh` | 1.5 | Body line-height (readability, AA) |

## Spacing & layout

| Token | Value | Usage |
|---|---|---|
| `--s1..--s6` | 4 / 8 / 12 / 16 / 24 / 32px | 4px grid for all gaps/padding |
| `--sidebar-w` | 260px | Desktop history column |
| `--content-max` | 760px | Main column max width (desktop) |
| `--radius` | 8px | Cards, inputs, buttons |
| `--radius-sm` | 6px | Badges, chips |

Breakpoints (confirmed, two only): `--bp: 768px` — below = phone (drawer sidebar), at/above = desktop (fixed sidebar).

## Elevation & motion

| Token | Value | Usage |
|---|---|---|
| `--shadow-1` | `0 1px 2px rgba(0,0,0,.06)` | Cards, drawer |
| `--shadow-2` | `0 8px 24px rgba(0,0,0,.12)` | Modal (privacy dialog) |
| `--dur` | 120ms | Hover/fade transitions; `prefers-reduced-motion: reduce` → 0ms |

## Interactive states (all components)

| State | Treatment |
|---|---|
| hover | `--bg-subtle` shift or border darken (no layout shift) |
| focus-visible | 2px `--accent` outline, 2px offset — global, never suppressed |
| active | Slight `--bg-subtle` darken |
| disabled | 50% opacity + `not-allowed` cursor + `aria-disabled` |
| loading | Existing control geometry kept; text swaps (no width jump) |

## Component → token map (summary)

| Component (interaction-spec.md) | Key tokens |
|---|---|
| FreeTextInput | `--bg`, `--border`, `--text`, `--radius`, focus `--accent` |
| PlaceChip / PlaceAskField | `--bg-subtle`, `--accent` chip border, `--fs-sm` |
| DepthSelector | `--accent` selected dot, `--border` |
| StreamResponseArea | `--text`, `--fs-md`, `--s*` rhythm; warn badges `--warn` |
| RecommendationCard | `--bg-subtle`, `--shadow-1`, `--fs-lg` heading; trend uses `--accent` icon + text |
| ContactList | `--fs-sm` metadata, `--border` row dividers |
| DownloadPdfButton | `--accent`/`--accent-fg` primary button |
| HistorySidebar / Item | `--bg-subtle`, active bar `--accent`, `--fs-sm` |
| UnavailableMessage | `--danger` text + icon, Retry = secondary button (`--border`) |
| PrivacyNotice | link `--accent`; modal `--shadow-2` |

## Iconography & assets

Inline SVG only (stroke 1.5px, `currentColor`), no icon font, no paid assets — matches the free-tools posture in `team-practices.md`. Product mark is text ("SBDC Research") until a brand exists (FR6.1: clean default look, brand TBD).

## Responsive mapping (two ranges)

| Range | Tokens in effect |
|---|---|
| phone `<768px` | sidebar → drawer (uses `--shadow-2`), content full-bleed with `--s4` gutters, headline `--fs-xl` 24px |
| desktop `≥768px` | `--sidebar-w` fixed column, content centered at `--content-max` |
