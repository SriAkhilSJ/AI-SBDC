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
- u3's tech-stack decision (Next.js on Vercel free tier) is the parent for u2; this stage specialises it (route handlers for SSE, direct fetch gateway, in-memory caps) rather than re-deciding it.
- NFR2 (accessibility) is explicitly N/A for this service with reason recorded in traceability + tech-stack NFR2.1 — the API returns only JSON/SSE.

## Deviations
- linter/type-check sensors not fired: this stage's outputs are markdown with no .ts/.ts files; the path filters reject the directory (same posture as other md-only stages).
- upstream-coverage must be fired on a deliverable file, not the stage directory (directory fire crashes the sensor with EISDIR).

## Tradeoffs
- Per-instance rate-limit counters (SEC6) trade global accuracy for zero cost — documented as best-effort so nothing over-claims.
- No alerting/tracing vendors (OBS7/OBS8): request-id log correlation is the entire ops surface at MVP scale.

## Open questions
- None: summary confirmation was OFF for this stage and every target was inherited (inception NFR1-5, contract error table, u3 PERF1/OPS/OBS).
