# Rough Mockups — Wireframes

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`), the scope document (`ideation/scope-definition/scope-document.md`), the intent backlog (`ideation/scope-definition/intent-backlog.md`), and the confirmed answers in `rough-mockups-questions.md` (Q1–Q5). Low-fidelity structural wireframes (ASCII), desktop-first with mobile noted per screen.

## Information Architecture Outline

- **Start view** (entry point): text input panel for what the user feels or wants, with their place read from the input text; research runs inline on this same view (Q2-B); history entry point in the header.
- **Result view**: recommendation with trending signal, written problem statement, startup contacts, report depth choice, PDF download.
- **History view**: list of saved past reports; opens any saved report into the result view.
- Single-page structure: Start <-> Result, Start <-> History; no follow-up conversation view (out of scope).

## Screen 1: Start (with inline progress)

```
+--------------------------------------------------+
| [Logo] SBDC Research          [History]          |
+--------------------------------------------------+
|                                                  |
|  What do you feel or want to build?              |
|  +--------------------------------------------+  |
|  | e.g. I want to start a business in cafe    |  |
|  | in Whitefield, Bangalore                   |  |
|  +--------------------------------------------+  |
|  [ Start research ]                              |
|                                                  |
|  -- progress state (same screen, after submit) --|
|  | Researching sectors for your input...       |  |
|  | [=========>         ] 55%                  |  |
|                                                  |
+--------------------------------------------------+
```

- States: empty (placeholder + enabled button with hint), loading (inline progress as above), error (plain-language failure with Retry, below).
- Error state: replace progress block with `Research could not start - check your connection and try again.  [Retry]`.
- Accessibility: h1 on the page heading; landmarks `header`/`main`/`footer`; keyboard entry point = the text area (Tab), submit via button (Enter/Space); progress announced via a polite live region.
- Mobile (<768px): single stacked column; input and button full width; touch targets >= 44x44 px.

## Screen 2: Result

```
+--------------------------------------------------+
| [Logo] SBDC Research          [History]          |
+--------------------------------------------------+
| Your sector recommendation                       |
| +----------------------------------------------+ |
| | Chosen sector: <name>   Trending: <signal>   | |
| +----------------------------------------------+ |
| Problem statement                                |
| <2-4 sentence write-up>                          |
|                                                  |
| Recent startup contacts                          |
|  - <name> - <city> - <link>                      |
|  - <name> - <city> - <link>                      |
|                                                  |
| Report depth: ( ) Short   ( ) Deep               |
| [ Download PDF ]                                 |
|                                                  |
+--------------------------------------------------+
```

- States: loading (skeleton of the result blocks while research finishes on the Start view, then swap), success (above), error (failure with Retry back to Start), partial (if some sources failed: note which parts are incomplete rather than hiding them).
- Accessibility: h1 page heading, h2 per block (Recommendation, Problem statement, Contacts); keyboard: Tab through depth radio group (arrow keys) then Download; download button is the primary action; no color-only trending indicator (icon + text).
- Mobile: blocks stack; download button full width.

## Screen 3: History

```
+--------------------------------------------------+
| [Logo] SBDC Research          [History]          |
+--------------------------------------------------+
| Your past reports                                |
| +----------------------------------------------+ |
| | <sector> - <place>        <date>   [Open]    | |
| | <sector> - <place>        <date>   [Open]    | |
| +----------------------------------------------+ |
|                                                  |
+--------------------------------------------------+
```

- States: empty (first-time user: "No reports yet - start your first research." + primary action back to Start), populated (list above; newest first), error (could not load list; Retry).
- Accessibility: h1 page heading; list as semantic list; each Open is a link/button with an accessible name including the sector; keyboard entry point = first list item.
- Mobile: list rows wrap to two lines; no horizontal scrolling.

## Design Notes

- Visual style: clean default look — brand not yet defined (Q3); flagged as an assumption to confirm before Refind Mockups.
- Devices: desktop and mobile browsers both (Q4); mobile layouts noted per screen.
- Accessibility baseline: not yet defined by the person (Q5) — sensible defaults applied: WCAG-oriented keyboard support, labeled inputs, contrast-safe text, non-color-only indicators; confirm before refinement.
- Progress runs inline on the Start screen — there is no separate progress page (Q2-B), while progress is still counted as part of the v1 screen set (Q1-B).
