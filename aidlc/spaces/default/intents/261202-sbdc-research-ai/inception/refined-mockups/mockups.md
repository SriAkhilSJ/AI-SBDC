# Refined Mockups

Mid-to-high fidelity mockups refining the rough mockups (`ideation/rough-mockups/wireframes.md`, `user-flow.md`, `blueprint.html`) against the 17 user stories (`inception/user-stories/stories.md`), `requirements.md`, and `team-practices.md`.

Confirmed design decisions (summary-confirmed): single-page streaming flow (no wizard); all five states per screen (loading, empty, error, success, partial); hand-rolled minimal CSS; WCAG 2.2 AA; two breakpoints (phone, desktop — mobile-first); clean neutral chat-app look (grayscale + one accent).

Standing project rules visible in every screen below: **left-sidebar history like ChatGPT** (FR5), **research streams like an AI chat** (FR2.2), **place comes from the user's words, asked only when missing** (FR1.2).

## Shell (all screens)

```
┌──────────────────────────────────────────────────────────────┐
│ ◧ SBDC Research                    [privacy]   (mobile: ☰)  │
├────────────┬─────────────────────────────────────────────────┤
│ HISTORY    │                                                 │
│            │              main content                       │
│ • Bengaluru│        (varies by screen below)                 │
│   café     │                                                 │
│ • Pune     │                                                 │
│   brewery  │                                                 │
│            │                                                 │
│ [+ New]    │                                                 │
└────────────┴─────────────────────────────────────────────────┘
```

- Left sidebar (desktop, ≥768px): fixed, 260px, history list + "New research" action — reachable from **every** screen (US5.1). Empty state inside the sidebar (US5.3).
- Phone (<768px): sidebar becomes an off-canvas drawer opened by ☰; main content full width.
- Top bar: product name, privacy notice link (US6.3). No account UI of any kind.
- Focus ring: 2px accent outline, visible on all interactive elements.

## Screen 1 — Start view (empty state)

```
┌────────────┬─────────────────────────────────────────────────┐
│ HISTORY    │        What do you want to build?               │
│ (empty     │   ┌───────────────────────────────────────────┐ │
│  state →)  │   │ "a cafe near Bengaluru people love…"      │ │
│            │   │ emoji, long text OK (FR1.1)              │ │
│ └──────────│   └───────────────────────────────────────────┘ │
│  Start your│  Place: auto-read from your words → [Bengaluru]│
│  first     │  (edit chip) — or the ask field, if no place   │
│  research  │  Depth: (● Short ○ Deep)                        │
│  above ↑   │              [ Research → ]                     │
│            │  🔒 We only research the place you give us.     │
└────────────┴─────────────────────────────────────────────────┘
```

- **Free-text box** (US1.1): large, chat-composer-like, multiline; accepts emoji/unicode up to ~4000 chars.
- **Place chip** (US1.2): parsed from text → shown as an editable chip; if no place found, an inline **Place ask field** appears above the button before Research can start (never a default market).
- **Depth selector** (US4.1): radio pair Short / Deep, default Short, visible before submit.
- **Empty input** (US1.3): submit disabled until non-whitespace; inline hint "Write what you want to build first." Double submit ignored (single-flight).
- **Privacy notice** link (US6.3) under the composer.
- States: *empty* (shown above), *error* (validation hint), *loading* n/a until submit.

## Screen 2 — Streaming view (research running)

```
┌────────────┬─────────────────────────────────────────────────┐
│ HISTORY    │  ▸ what I want: "cafe near Bengaluru…"  [edit]  │
│            │  ───────────────────────────────────────────    │
│            │  ⣾ Researching sectors near Bengaluru…          │
│            │  ▸ Café & specialty coffee — demand rising …     │
│            │  ▸ Craft brewery taprooms — new entrants …      │
│            │  ⚠ Metal fabrication services: sources partial  │
│            │  (live, chunk-by-chunk, chat-style — FR2.2)     │
└────────────┴─────────────────────────────────────────────────┘
```

- Composer collapses to a one-line query recap with **New research** action; stream renders in a chat-like response area, newest content appended as it arrives (US2.2, NFR1 — no time cap while streaming).
- **Progress inline** on this same screen (FR2.2): spinner line + running sector list.
- **Partial-source label** (US2.4): `⚠ … sources partial` badge on the affected section, plain language.
- **Interrupted** (US2.3): stream stops, replaced by error block — "The research connection stopped." + **[Retry]**; no PDF action, no "complete" state, nothing saved (AC5.2.2).
- **Keyboard:** focus stays on the recap line; stream region `aria-live="polite"` announces section completions, not every chunk.

## Screen 3 — Result view (success)

```
┌────────────┬─────────────────────────────────────────────────┐
│ HISTORY    │  ✅ Research complete — Bengaluru               │
│ • Bengaluru│  ┌───────────────────────────────────────────┐ │
│   café  ●  │  │ RECOMMENDED: Café & specialty coffee       │ │
│            │  │ 🔥 Trending: strongest momentum this month │ │
│            │  │ Problem statement: "…"(FR3.1)             │ │
│            │  └───────────────────────────────────────────┘ │
│            │  Recent startups near you (FR3.2)              │
│            │  • Roastery X — Indiranagar  • Bean Y — …      │
│            │  (or "No recent startups found for this place" │
│            │   — AC3.2.2)                                   │
│            │  Incomplete parts labeled (FR2.4)              │
│            │  [ Download PDF — Short ▾ ]  [ New research ]  │
└────────────┴─────────────────────────────────────────────────┘
```

- **Recommendation card** (US3.1): chosen sector, trending signal, written problem statement.
- **Contacts** scoped to the place in effect (US3.2); explicit empty text when none.
- **Depth control next to Download** (US4.1) — pre-selected from start view, changeable here; **Download PDF** (US4.2) triggers file save to device; no share link anywhere (AC4.2.2).
- Auto-saved to history on completion (US5.2) — new sidebar item appears with a brief highlight.
- States: *success* (above), *partial* (labels inline), *error* (unavailable/cold-start messages — Screen 5).

## Screen 4 — History sidebar behaviors

- **Listed:** every saved report, newest first; item shows sector + place + relative time (US5.1).
- **Open:** selecting an item loads that stored report view (same layout as Screen 3, read-only) with **New research** to return (AC5.1.2).
- **Empty** (US5.3): dashed placeholder — "Your research reports will live here. Start your first one →" linking to the composer.
- **Failed runs never appear** (AC5.2.2).

## Screen 5 — Degradation & unavailable states

```
┌────────────┬─────────────────────────────────────────────────┐
│            │  Research is temporarily unavailable.           │
│            │  The key service isn't reachable right now.     │
│            │  Your text is saved — [Try again]               │
│            │  ───────────────────────────────────────────    │
│            │  (cold start variant:) Taking longer than       │
│            │  usual to wake up — [Retry]                     │
└────────────┴─────────────────────────────────────────────────┘
```

- **Missing/exhausted key** (NFR4): plain "Research is temporarily unavailable" + retry; composer content preserved; no partial result ever rendered as finished (AC6.2.1).
- **Cold-start / idle window** (NFR5): retryable message in place of an error page (AC6.2.2).
- These blocks appear where Screen 2's error block appears — same position, same Retry pattern (one error pattern for the whole product).

## Responsive behaviour (two ranges)

| Range | Sidebar | Composer | Stream/result |
|---|---|---|---|
| Phone (<768px) | Off-canvas drawer (☰), overlay | Full-width, sticky bottom action | Single column, cards stack |
| Desktop (≥768px) | Fixed 260px column | Centered, max-width 760px | Two-column shell as drawn |

## Story → screen map

| Stories | Screen(s) |
|---|---|
| US1.1–US1.3 | 1 |
| US2.1–US2.4 | 2 (and 5 for degradation) |
| US3.1–US3.2 | 3 |
| US4.1–US4.2 | 3 |
| US5.1–US5.3 | 4 (persistent in shell) |
| US6.1–US6.3 | shell + 5 |

Component-level detail: `interaction-spec.md`. Tokens: `design-system-mapping.md`. WCAG 2.2 AA verification: `accessibility-checklist.md`.
