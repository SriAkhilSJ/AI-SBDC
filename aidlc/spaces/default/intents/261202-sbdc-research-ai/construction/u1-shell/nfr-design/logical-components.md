# Logical Components — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit `u1-shell` (kind: ui), Full mode. Summary confirmed before writing (auth e47a0323).
Answers: Q1 A (markdown + DOMPurify), Q2 A (budgets + marks).

## Inputs

Consumes for this stage: `performance-requirements.md`, `security-requirements.md`, `tech-stack-decisions.md`, `functional-spec.md`, `contract-summary.md`, and `rules.md` (u3 contract rules honored by the shell).

## Logical components

Design-level seams (each becomes one or more files at Code Generation; names align with `inception/domain-design/components.md` and `frontend-components.md` testids).

| Component | Responsibility | NFRs | Test hooks |
|-----------|----------------|------|------------|
| **ShellReducer** | The run state machine (idle → submitting → streaming → result; error/degradation/history branches), single-flight guard, terminal-event gate, save-on-complete transition | NFR4.1, NFR4.3 | Pure reducer unit tests: every transition table row + illegal-transition rejections; testid `research-submit` disabled-state assertions |
| **StreamConsumer** | SSE connection, zod validation against `@sbdc/contracts`, unknown-event ignore, malformed → error block, rAF-batched queue | NFR1.1, NFR4.3 | Event-fixture unit tests (valid/partial/unknown/malformed); mark `stream-event-render` asserted in dev |
| **MarkdownSection** | Q1 A pipeline: markdown render → DOMPurify allowlist → single sanctioned innerHTML; link hardening | NFR3.2 | XSS fixture corpus renders inert; allowlist positive cases (lists/code/links) |
| **HistoryStore** | Index/payload split, cap 50 silent eviction, versioned records, migrate-forward, validate-on-read, quota eviction → notice, `unavailable` degradation | NFR1.3, NFR3.3, NFR3.4, NFR4.2, RES1, RES2 | Mocked `localStorage` unit tests: cap, eviction, corrupt-record discard, quota path; testid `history-panel` / `history-item` |
| **PlaceResolver** | place-from-input → chip or ask-field; no server-side default (FD W1) | FD W1 (AC1.2.x) | Unit: ambiguous/missing/explicit cases; testids `place-chip`, `place-ask` |
| **PdfClient** | POST `PdfRequest {depth}` → bytes → browser save + "Report saved" announce; pending ≤ 50 ms | NFR1.4, FD W4 | fetch-mock unit tests (success, 400, 503 Problem); testid `download-pdf` |
| **DegradationRouter** | Contract Problem code → block variant + copy (`unavailable` / `retryable` / interrupted), `role="alert"` + focus-to-Retry | NFR4.1, NFR3.5 | Table-driven unit tests over the contract error table; testids `error-block`, `retry-button` |
| **PerfMarks** | Q2 A: User Timing marks at the four budgeted points; dev-only console report; prod no-op | NFR1.1–1.4 | Unit: marks present with DEV, absent (no-op) in prod mode |
| **FocusManager + LiveAnnouncer** | Checklist behaviors: recap-line focus during stream, drawer focus trap/return, section-level polite announcements | A11y (checklist), FD W2/W5/W6 | Testing Library: focus assertions per checklist row; testid `stream-region`, `history-drawer` |
| **BundleBudget** | Build-time size assertion for the ≤ 150 KB gzip initial budget | NFR1.2 | Verify-step check (fails the unit's build on regression) |

## Boundary rules

- Only **StreamConsumer** touches the network for runs; only **PdfClient** for downloads; both call first-party `/api/*` (NFR3.1).
- Only **MarkdownSection** ever sets `innerHTML`, and only on sanitized output (NFR3.2).
- Only **ShellReducer** mutates run state; components dispatch intents (no scattered `setState` for the machine).
- Only **HistoryStore** touches localStorage (NFR3.3/NFR3.4 chokepoint).
- Contract types come exclusively from `@sbdc/contracts` (NFR5.1) — no local re-declarations.
