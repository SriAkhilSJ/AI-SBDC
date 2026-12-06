<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->

## Interpretations
- Q&A self-selection: the person delegated the four design questions ("U recommend which is best??" with priorities "nice performance, research team") and the four recommended A-choices were recorded `--on-instruction --message bbfac04f` — A is both the recommendation and the best fit for those priorities (5 s parallel feeds keep NFR1.2 while preserving source coverage; pipeline-owned retries keep the stream smooth; per-phase durations keep performance diagnosable; FeedClient seam keeps the research-source boundary testable).
- u3's NFR Design (TLS/headers/zod/abuse caps) and u2's nfr-requirements rows are inherited, not re-decided; this stage's designs are mechanisms under those targets (same posture as u1-shell's nfr-design).
- Q3 A extends OBS2's `run_complete` fields with `feeds_ms/model_ms/assembly_ms` — read as design latitude inside "structured logging design", still ≤ 4 lines/run (OBS4).

## Deviations
- Circuit breakers (NFR guide default) deliberately NOT used: a breaker is cross-request state and SCALE3/SCALE4 forbid it; timeout→`partial`/`error` mapping is the fail-fast path at MVP scale (recorded in reliability-design).
- linter/type-check sensors fired and path-filter rejected (`**/*.{ts,js}` / `**/*.{ts,tsx}`) — markdown-only outputs, same N/A posture as other md-only stages.
- upstream-coverage fired on security-design.md (deliverable FILE), not the directory — the directory fire EISDIR quirk from nfr-requirements holds.

## Tradeoffs
- Q1 A trades slow-feed thoroughness (5 s ceiling) for the NFR1.2 first-section budget; a missed feed becomes a labelled `partial` section instead of delaying the run (DEGR1).
- Errors are constructed from allowlisted copy (NFR4.2 structural reading) rather than serialized-and-scrubbed — simpler and stronger, at the cost of every error needing a named copy entry.

## Open questions
- None: summary confirmation was OFF for this stage; all four design questions answered (delegated, on-instruction); every NFRx.y target inherited or designed here with traceability OK rows.
