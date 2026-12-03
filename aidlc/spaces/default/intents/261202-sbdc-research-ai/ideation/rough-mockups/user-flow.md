# User Flow

Grounded in the intent statement (`ideation/intent-capture/intent-statement.md`), the scope document (`ideation/scope-definition/scope-document.md`), the intent backlog (`ideation/scope-definition/intent-backlog.md`), and the confirmed answers in `rough-mockups-questions.md` (Q1–Q5).

## Flow: Sector Research to PDF

- Persona: aspiring entrepreneur (the single user of the product)
- Trigger: the user opens the site

Steps:

1. Start view -> types what they feel or want, with their place in the text -> submit enables.
2. Start view (inline progress) -> presses "Start research" -> research runs on the same screen with progress shown inline (no separate progress screen, Q2-B); empty input is blocked with an inline hint.
3. Start view -> research completes -> view swaps to the Result view.
4. Result view -> reads the recommendation (trending signal), problem statement, and startup contacts -> chooses report depth (Short or Deep).
5. Result view -> presses "Download PDF" -> PDF downloads to the device (download only; no shareable link).
6. Later visit -> opens History from the header -> sees saved reports -> presses Open -> reads the saved report again.

Success outcome: the user has downloaded a deep-analysis PDF with graphs and can find the report again in History.

Error paths:

- Empty or whitespace-only input -> inline hint on the Start view -> user adds their input text.
- Research failure (network or source trouble) -> plain-language error with Retry on the Start view -> retry runs the research again.
- Model key missing or exhausted -> clear message on the Start view ("Research is temporarily unavailable") -> no half-written result is shown.
- Some sources failed but others succeeded -> Result view marks which parts are incomplete instead of presenting partial data as complete.

## Flow Diagram

```
[Open site]
    |
    v
[Start view: type input + place]
    |
    v
[Start research] ---> (empty input) ---> [inline hint, stay]
    |
    v
[Inline progress on Start view] ---> (failure) ---> [error + Retry]
    |
    v
[Result view: recommendation + trending]
    |
    +----> [Problem statement]
    +----> [Startup contacts]
    +----> [Pick depth: Short / Deep]
    |
    v
[Download PDF] -----> [PDF saved to device]
    |
    v
[History view] -----> [Open a past report]
```

## Notes

- The result is reached without any intermediate pages: progress lives on the Start view (Q2-B).
- No follow-up conversation about the same research in v1 (out of scope, scope document).
- History is reachable from the header on every screen, so returning to past reports is one click from anywhere.
