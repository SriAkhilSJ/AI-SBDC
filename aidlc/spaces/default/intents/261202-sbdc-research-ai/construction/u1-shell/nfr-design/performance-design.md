# Performance Design — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit `u1-shell` (kind: ui), Full mode. Summary confirmed before writing (auth e47a0323).
Answers: Q1 A (markdown + DOMPurify), Q2 A (budgets + User Timing marks).

## Inputs

Consumes for this stage: `performance-requirements.md`, `security-requirements.md`, `tech-stack-decisions.md`, `functional-spec.md`, `contract-summary.md`, and `rules.md` (u3 contract rules honored by the shell).

## NFR1.1 — Event→render pipeline (mechanism)

**StreamConsumer → rAF-batched renderer.** SSE events are parsed and zod-validated against `@sbdc/contracts` the moment they arrive, then pushed into a queue; a single `requestAnimationFrame` flush per frame drains the queue into one React state update. A 32 KB section chunk therefore costs one text-node commit per frame — input, the recap line, and scroll stay interactive. `performance.mark("stream-event-render") fires inside the flush (Q2 A). Priority: user input and the terminal event always enqueue ahead of buffered section chunks.

## NFR1.2 — First interactive ≤ 2.5 s (mechanism)

- Vite production build with a manual vendor chunk (React runtime separated from app code); **initial JS budget ≤ 150 KB gzip** enforced by a build-time size check in the unit's verify step.
- System fonts only (zero font requests); no third-party runtime origins in the bundle (also serves CSP NFR3.5).
- History metadata index loads in the same boot pass — no second round-trip before the shell is interactive.

## NFR1.3 — History ≤ 100 ms (mechanism)

**HistoryStore keeps an index/payload split:** on boot one `localStorage` read parses the single records blob into (a) a metadata index (id, sector, place, savedAt) used by the sidebar and (b) payloads kept by reference. Rendering the 50-row list walks the index only; opening a report is a reference lookup (no re-parse). `performance.mark("history-read")` wraps boot read; `performance.mark("history-save")` wraps the save call.

## NFR1.4 — Interaction feedback ≤ 50 ms (mechanism)

Pending states are set synchronously in the same reducer transition that leaves `idle` (submit) / enters `downloading` (PDF) — no `await` before the disable. Inline hints and the place-chip announcement are pure local state.

## PERF1 — Cross-unit latency marks (Q2 A instrumentation)

`PerfMarks` module (dev-only console report, zero shipped UI) instruments exactly four points:

| Mark | Budget it observes |
|------|--------------------|
| `stream-event-render` | NFR1.1 (≤ 100 ms from arrival) |
| `shell-interactive` | NFR1.2 (≤ 2.5 s) |
| `history-read` | NFR1.3 (≤ 100 ms) |
| `history-save` | NFR1.3 (≤ 50 ms) |

Marks are stripped from production behavior (calls become no-ops when `import.meta.env.DEV` is false). Server-side legs of PERF1 (first progress ≤ 2 s, first section ≤ 10 s, PDF ≤ 15 s) are observed by u2/u3 — the shell only renders their timing honestly.

## RES1 / RES2 — Memory & quota (mechanism)

- Save path: `try { write } catch (QuotaExceededError) → evict oldest → retry once → else non-blocking notice` (run unaffected).
- Only the active run's sections and the opened report hold payload copies; the sidebar holds index rows (RES2). No duplicate `ReportPayload` objects across components — references, not clones.
