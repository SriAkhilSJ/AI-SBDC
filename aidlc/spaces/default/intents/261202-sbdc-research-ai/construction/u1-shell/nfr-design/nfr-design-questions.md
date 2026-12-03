# NFR Design Questions — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/nfr-design/`
Date: 2026-12-03
Stage: NFR Design (stage 15 of 19), unit `u1-shell` (kind: ui), Full mode.

Inputs read for this stage: `nfr-requirements/performance-requirements.md` (NFR1.1–1.4, PERF1, RES1–2), `nfr-requirements/security-requirements.md` (NFR3.1–3.5, NFR4.1–4.3, threats), `nfr-requirements/tech-stack-decisions.md` (Q1 A stack, NFR2.1, NFR5.1), `functional-design/functional-spec.md`, `inception/contract-design/contract-summary.md`.
Already decided elsewhere (not re-asked): TLS/headers/endpoint-validation from u3's NFR Design (A across the board); storage cap/versioning from FD; single-flight and terminal-event-only completion from FD.

Produced design artifacts: `performance-design.md`, `security-design.md`, `logical-components.md`, `traceability.json`.

Answer all in one line (e.g. "1A 2B"), or say "your recommendation".

## Q1 — How should streamed report sections render?

Section content arrives as markdown-capable text from the model. NFR3.2 requires untrusted-content handling; the design must pick the rendering approach.

- **A (Recommended): Markdown rendering with a sanitizer.** Render sections as markdown through a small renderer wrapped by DOMPurify (allowlist: emphasis, lists, code, links with `rel="noopener"`; strip HTML/images/scripts). Best match for the chat-style mockups; ~10 KB gzip; the sanitizer is the NFR3.2 control.
- **B: Plain-text rendering.** Sections render as text with preserved line breaks — zero injection surface, zero dependencies; bold/lists/links show as literal markdown symbols (visibly uglier for an "AI chat" feel).
- **C: Hand-rolled minimal subset.** A tiny in-house parser handling only bold/italic/code/paragraph breaks — no third-party dep, but every edge case becomes yours to secure and test.

## Q2 — How deep should performance instrumentation go?

performance-requirements.md sets budgets (NFR1.1–1.4, PERF1, RES1). The design decides what measurement ships in the MVP.

- **A (Recommended): Budgets + lightweight marks.** Instrument with the User Timing API (`performance.mark/measure`) at the four budgeted points (event→render, first interactive, history read, save) and a dev-only console report. Numbers are observable later without shipping any UI.
- **B: Budgets only.** No instrumentation now; benchmarking is a release-stage concern. Least code, but budgets are then unverifiable in practice.
- **C: Budgets + visible dev overlay.** A debug panel showing live timings — most insight during development, but extra surface to keep out of production.

## [Answer]

Q1 A — Markdown rendering with DOMPurify sanitizer (allowlist: emphasis, lists, code, links with rel="noopener"; strip HTML/images/scripts).
Q2 A — Budgets + lightweight User Timing marks at the four budgeted points, dev-only console report, no shipped UI.

## Consolidated Summary Confirmation

[Answer]: Looks correct

