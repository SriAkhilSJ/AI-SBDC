# Monitoring Design — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/infrastructure-design/`
Date: 2026-12-03
Stage: Infrastructure Design (stage 16 of 19), unit `u1-shell` (kind: ui), Full mode. Summary confirmed before writing (auth 0508c8fb).
Answers: Q1 A (Vercel static), Q2 A (zero-dependency observability).

## Inputs

Consumes for this stage: `performance-design.md`, `security-design.md`, `logical-components.md`, `components.md`, `functional-spec.md`, `contract-summary.md`, and `rules.md` (u3 contract rules honored by the shell).

## Observability contract (Q2 A — nothing leaves the browser)

| Layer | Mechanism | Covers |
|-------|-----------|--------|
| Performance | `PerfMarks` User Timing marks at the four budgeted points (`stream-event-render`, `shell-interactive`, `history-read`, `history-save`) with a **dev-only console report**; production calls are no-ops | NFR1.1–NFR1.4 budgets, PERF1 client legs |
| Client errors | `window.onerror` + `unhandledrejection` → `console.error` with a compact context line (state name, event type, no payload content) | NFR4.3 / unexpected JS faults |
| Expected failures | The contract error surfaces themselves ARE monitoring signal: DegradationRouter blocks (`unavailable`, `retryable`, interrupted) render the state and `console.error` a structured line (code + runId, no content) | NFR4.1, NFR4.2, NFR3.5 |
| Server-side facts | u2's API logs carry run/error/cold-start facts (owned by that unit; u1 only renders envelopes honestly) | PERF1 server legs, retry/interrupt counts |
| Deploy health | Vercel deployment status + CI results per SHA (cicd-pipeline.md) | NFR5.1, release confidence |

Privacy alignment (NFR3.3): no analytics, no session replay, no third-party beacons — the console lines never include typed input or report content.

## Budget verification story

- **In CI/dev:** PerfMarks code paths are unit-tested (marks present with `import.meta.env.DEV`, no-ops otherwise); `BundleBudget` asserts the ≤ 150 KB gzip initial budget on every build.
- **In the field:** nothing is shipped to measure real devices during the MVP (Q2 A — accepted tradeoff). A release-stage manual spot-check on a mid-range phone verifies NFR1.1/NFR1.2 against the marks' dev report.

## Explicit upgrade path (named, not built)

**Sentry free tier (5k errors/mo)** is the designated post-MVP addition if field errors justify it: browser SDK + source maps on Vercel, still zero-cost. Trigger to adopt: repeated `console.error` fault lines that users report but dev cannot reproduce. Adopting it is a new decision — this artifact does not pre-authorize it.

## What is explicitly NOT monitored in MVP

RUM/dashboards, uptime paid checks, session replay, custom alerting, client-side log shipping, user-facing status page.
