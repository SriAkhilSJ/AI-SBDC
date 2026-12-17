<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs.

## Interpretations
- 2026-12-17T23:28:16Z — Q1=A confirmed via delegated ChatGPT session: one U1-managed shared transaction across U1/U2 ports + idempotent startup/resume detection. Review-01 NOT-READY on C-01/S-02 event payload conflict; repaired all five findings; iteration 2 READY with one non-blocking minor (RunDeletionRecord wording).

## Deviations
- 2026-12-17T23:30:05Z — Kept all NFR design within U1 runtime/DB/observability patterns; no new infrastructure, queue, cache, or secret.

## Tradeoffs
- 2026-12-17T23:28:16Z — Accepted the shared-transaction design over per-port transactions + resume-only repair to satisfy RPO 0 and eliminate the plan-commit/transition crash window.

## Open questions
- 2026-12-17T23:28:16Z — Minor non-blocking: `scalability-design.md` mentions U1's `RunDeletionRecord` (U1 concept) for deletion-pending; refer to U1 deletion state/tombstone in code-generation docs if needed.
