# Design System Mapping

Grounded in the approved `wireframes.md`, `user-flow.md`, `stories.md`, `requirements.md`, `team-practices.md`, and the existing `u1-shell/src/styles/app.css` Research Desk styles. Scope is limited to styling refinements, dark/light themes, and responsive/interaction improvements within the existing Research Desk: no structural redesign, new design system, or new UI framework.

## 1. Existing Baseline (u1-shell)

| Existing token / rule | Current value / behavior | Refined use |
|---|---|---|
| `--accent` | `#1e5c3a` | Keep as light-theme primary accent; add dark-theme pair below |
| `--accent-ring` | `#1e5c3a` | Keep as light focus ring; add dark-theme ring |
| `--accent-soft` | `#e8f3ec` | Light soft accent backgrounds / selected states |
| `--bg` / `--bg-soft` | `#ffffff` / `#f7f9f7` | Light page and sidebar/surface-muted backgrounds |
| `--border` | `#dfe3df` | Light decorative dividers; refined control boundaries use `--border-strong` |
| `--text` / `--text-soft` | `#1a1f1c` / `#5a6560` | Light primary and secondary text |
| `--warn` / `--danger` | `#9a6700` / `#a4262c` | Light warning / destructive text and icons |
| `--shadow-sm/md/lg` | Existing three shadows | Keep light shadows; use lighter dark elevation tokens |
| `--radius` | `14px` | Card/composer/panel radius; small controls use 8px; pills use 999px |
| Focus rule | `outline: 2px solid var(--accent-ring); outline-offset: 2px` | Keep for all `:focus-visible` states |
| Font stack | `"Inter", system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif` | Keep; no new font or icon dependency |
| Responsive baseline | Phone `< 768px`, desktop `>= 768px` with fixed `260px` sidebar above it | Preserve existing two-range behavior: `<768px` uses the accessible mobile drawer/top strip; `>=768px` keeps the fixed 260px sidebar; refine padding/targets only |
| `.feed` | Centered `780px` column with `margin: 0 auto` | **Override:** remove centered max-width and auto margins; use available conversation width, left-aligned |
| `.hero` | Centered with `max-width: 560px` | **Override:** left-align the hero; no centered text; only the paragraph/prose block may use a ~760px reading measure while staying left-aligned |
| `.composer`, `.stream`, `.result` | Capped at `760px` | **Override:** remove 760px caps; span the available conversation width |
| `.save-notice`, `.partial-badge`, `.block-error`, `.block-degradation`, `.place-chip`, `.next-steps`, `.chart-track` | Hard-coded light-theme colors | **Override:** replace hard-coded colors with semantic theme tokens (`--surface`, `--border-strong`, `--text`, `--text-soft`, `--warn-soft`, `--danger-soft`, `--accent-soft`, etc.) and verify readability/contrast in light and dark themes |

## 2. Semantic Token Table

All tokens live as CSS custom properties in the existing stylesheet approach (e.g. `:root` for light defaults, `[data-theme="dark"]` overrides, with `prefers-color-scheme` fallback when no saved preference exists).

| Token | Light theme | Dark theme | Role |
|---|---|---|---|
| `--bg` | `#ffffff` | `#0f1210` | Page background |
| `--bg-soft` | `#f7f9f7` | `#151b17` | Sidebar / muted surface |
| `--surface` | `#ffffff` | `#1a211c` | Inline cards, tool cards, dialogs |
| `--surface-raised` | `#ffffff` | `#202922` | Elevated dialog / menu surface |
| `--border` | `#dfe3df` | `#2f3b33` | Decorative dividers only; never the sole boundary identifying an interactive control |
| `--border-strong` | `#5a6560` | `#7c9284` | Control boundary for inputs, buttons, menus, toggles, plan/evidence cards (must meet ≥3:1 against adjacent background/surface) |
| `--text` | `#1a1f1c` | `#f2f6f3` | Primary text |
| `--text-soft` | `#5a6560` | `#b8c7be` | Secondary text, dates, metadata |
| `--text-inverse` | `#ffffff` | `#07130c` | Text on accent/primary buttons |
| `--accent` | `#1e5c3a` | `#6fd3a0` | Primary action, focus/active accent |
| `--accent-strong` | `#174a2f` | `#8be0b8` | Hover/pressed accent; dark-theme ring |
| `--accent-soft` | `#e8f3ec` | `#1c3326` | Soft accent backgrounds, selected history row |
| `--accent-ring` | `#1e5c3a` | `#8be0b8` | 2px focus outline color |
| `--warn` | `#9a6700` | `#f5c451` | Warning text/icon (never color-only) |
| `--warn-soft` | `#fff4d6` | `#3a2c10` | Warning/limitations notice background |
| `--danger` | `#a4262c` | `#ff9a9a` | Destructive/error text/icon |
| `--danger-soft` | `#fdeceb` | `#3a1b1b` | Error/alert background |
| `--success` | `#1e6b43` | `#79d6a6` | Success/completed indicator with text/icon |
| `--shadow-sm` | `0 1px 3px rgba(0,0,0,.06)` | `0 1px 3px rgba(0,0,0,.35)` | Subtle elevation |
| `--shadow-md` | `0 4px 12px rgba(0,0,0,.08)` | `0 4px 12px rgba(0,0,0,.45)` | Dialogs/menus |
| `--radius-sm` | `8px` | `8px` | Inputs, compact buttons |
| `--radius` | `14px` | `14px` | Cards, composer, plan block |
| `--radius-pill` | `999px` | `999px` | Status pills, citation markers |

**Contrast validation gate (must be tested and pass before implementation sign-off):** the listed token pairs are design targets, not claimed verified results. Before implementation sign-off, measure and pass: normal text ≥ `4.5:1`, large text ≥ `3:1`, UI components/control boundaries and graphical objects ≥ `3:1` (use `--border-strong`, not decorative `--border`, for input/button/menu/toggle/card control boundaries), and the 2px focus outline ≥ `3:1` against adjacent colors. Test at minimum these foreground/background pairs in both themes: `--text`/`--bg`, `--text`/`--surface`, `--text`/`--bg-soft`, `--text`/`--surface-raised`, `--text-soft`/`--bg`, `--text-soft`/`--surface`, `--text-soft`/`--bg-soft`, `--text-soft`/`--surface-raised`, `--text-inverse`/`--accent`, `--accent`/`--bg`, `--accent`/`--surface`, `--accent-ring`/`--bg`, `--accent-ring`/`--surface`, `--accent-ring`/`--bg-soft`, `--accent-ring`/`--surface-raised`, `--border-strong`/`--bg`, `--border-strong`/`--surface`, `--border-strong`/`--bg-soft`, `--border-strong`/`--surface-raised`, `--warn`/`--warn-soft`, `--danger`/`--danger-soft`, `--danger`/`--surface-raised`, and `--success`/`--bg`; also test every text, icon, status, link, focus-ring, and control-boundary token used on dialogs, menus, sidebar rows, delete actions, and status surfaces against its actual background. Status is always conveyed by text + icon/shape, never color alone. Record measured ratios in implementation sign-off and accessibility verification; any pair below threshold must be corrected before sign-off.

## 3. Typography Scale

| Style | Size / line-height | Weight | Usage |
|---|---|---|---|
| Hero heading (`h1`) | 32px / 1.15 (mobile 28px / 1.2) | 700 | "Let's build your next business." |
| Section heading (`h2`) | 24px / 1.25 | 700 | Turn heading, plan heading, report/auditor headings |
| Assistant lead | 18px / 1.45 | 600 | Assistant lead sentence / outcome line |
| Body | 16px / 1.55 | 400 | Conversation prose, plan items, report body |
| Label / button | 14px / 1.4 | 600 | Buttons, field labels, status pills, meta |
| Meta / caption | 13px / 1.4 | 400 | Retrieval dates, collapsed details hints, evidence metadata |

The existing Inter/system font stack is retained. Avoid all-caps paragraphs; uppercase is limited to compact status/eyebrow labels.

## 4. Spacing, Layout, and Radii

- Spacing scale: `4, 8, 12, 16, 24, 32, 48px`.
- Conversation padding: 16px mobile, 24px tablet, 32px desktop; conversation uses available width (no centered narrow column or symmetric side gaps); only individual prose blocks such as hero paragraph may cap readability around 760px while staying left-aligned.
- Sidebar: fixed `260px` at every width `>= 768px` (tablet, desktop, large desktop), with history visible and reachable; mobile `<768px` uses top strip + accessible drawer; contains navigation (`New research`) and research history only. No new collapse control is required; validated against existing `u1-shell/src/styles/app.css` two-range behavior (`phone <768`, `desktop >=768` plus fixed 260px sidebar). If implementation validation finds a conflict at 768–1023px, record the specific override rather than silently introducing a new navigation pattern.
- Composer: bottom-anchored, spans available conversation width, 12–16px internal padding, visible labels/helper and accessible Send button.
- Radii: 8px compact controls/inputs, 14px cards/composer/plan/inline blocks, pill for status/citations.
- Minimum touch target: 44×44px; at least 8px spacing between adjacent interactive targets.

## 5. Theme Resolution and Mapping

- **Precedence:** saved user preference (`localStorage` `sbdc.theme` = `light` or `dark`) → system `prefers-color-scheme` → dark fallback.
- **DOM application:** set `data-theme="light"` or `data-theme="dark"` on the document root; when no saved value exists, CSS/media query follows system preference; default dark when neither is available.
- **Header control:** one native button with accessible name `Switch to light theme` when dark is active, or `Switch to dark theme` when light is active; click writes the new preference and persists it across sessions. No settings page or sidebar theme control.
- **No flash requirement:** theme attributes/token lookup are applied before conversation content paints; if system change occurs with no saved preference, the UI updates without reload.
- **Existing components mapping:**

| Existing Research Desk structure | Refined mapping |
|---|---|
| `.shell`, `.sidebar`, `.main`, mobile drawer classes in `u1-shell` | Keep structure; apply `--surface`/`--bg-soft`/`--border` tokens and mobile drawer focus behavior; do not introduce new navigation model |
| Existing composer/messages/cards (`Composer`, `StreamView`, `ResultView`, `Blocks`, `HistoryPanel`, `PrivacyNoticeModal`, `MarkdownSection`, `AppShell`) | Retain component boundaries; add/refine class modifiers for theme, tool card, plan block, outcome banner, inline error, status pill, evidence details; no new UI framework |
| Existing `HistoryStore` localStorage | Continue local UI state; persisted runs/evidence/approvals remain PostgreSQL source of truth per requirements; theme preference uses its own local storage key |
| Existing PDF renderer/report | Unchanged visual renderer; V2 report-to-PDF adapter supplies V2 content and limitations notice |

## 6. Motion and Icons

- Duration/easing: `120ms ease-out` micro-feedback, `180ms ease-out` entrances, `180ms ease-in` exits; never exceed 300ms; no flashing over 3 times/second.
- Reduced motion: `@media (prefers-reduced-motion: reduce)` disables shimmer, skeleton pulsing, smooth scrolling, and transitions; status changes remain understandable through text/live region.
- Icons are existing inline/decorative assets or simple CSS glyph shapes with text labels; no new icon library. Status pills always pair icon + text (`Planning`, `Awaiting approval`, `In progress`, `Completed`, `Completed with limitations`, `Stopped with limitations`, `Failed`, `Rejected`).

## 7. Scope Guardrails

- No structural UI redesign, no new design system/framework, no dashboard grid, no account/settings page, no new product capabilities.
- The existing Research Desk components, CSS token approach, PDF renderer, and Vercel frontend remain the source of truth.
- This mapping is limited to refinements that preserve `u1-shell` structure and the approved chat-first interaction model.
