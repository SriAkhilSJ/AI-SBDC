# Unit Test Instructions — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/code-generation/`
Date: 2026-12-03
Stage: Code Generation (stage 17 of 19), unit `u1-shell` (kind: ui), Full mode.
Framework: vitest + jsdom + @testing-library/react + user-event; coverage v8 under `test/`, thresholds lines 80. Happy path + ≥2 edge cases per behaviour (construction Testing Standards). Testids are the anchors from `frontend-components.md`.

## Suites

### 1. `tests/ShellReducer.test.ts`
- transitions: idle→submitting→streaming→result (valid complete event); submitting→idle on validation error; streaming→error on `error(interrupted)`; streaming→degradation on `unavailable` and `retryable`; history-view open/load and back-to-idle via New research
- guards: submit ignored while single-flight (state ≠ idle); `result` unreachable without a valid `ReportPayload` (attempt with malformed complete → error path)
- save-on-complete: persistence hook fires only in the complete transition; error paths never call save

### 2. `tests/StreamConsumer.test.ts`
- valid fixture events dispatch in order and land in one rAF flush (mock rAF)
- unknown event type → ignored (no dispatch, dev warn stub)
- malformed payload → error-block action, no crash
- partial event → sets partial flag for badge

### 3. `tests/MarkdownSection.test.ts` (XSS corpus — NFR3.2)
- fixtures: `<script>`, `<img onerror>`, `javascript:` link, `<iframe>`, inline `style`, mutation-XSS nested payloads → rendered inert (no script execution, no attribute handlers, links stripped/neutralized)
- allowlist positives: bold/italic/lists/code blocks/links render with `rel="noopener noreferrer"`
- image tags stripped

### 4. `tests/HistoryStore.test.ts`
- save on complete only; list newest-first; cap 50 evicts oldest silently
- versioned record: known older version migrates forward; unknown/corrupt record discarded on read
- `QuotaExceededError` → evict-oldest retry → non-blocking notice; run unaffected
- blob unusable → `unavailable` signal (sidebar degrades, no throw)

### 5. `tests/PlaceResolver.test.ts`
- explicit place in input → chip set (+ announcement text)
- ambiguous/missing → ask-field signal (focus target), no defaulting
- whitespace-only input → inline hint, no resolve attempt

### 6. `tests/PdfClient.test.ts`
- success: POST body `{depth}`, save triggered, announce text "Report saved to your device"
- 400 validation / 503 Problem → DegradationRouter variants; pending state set synchronously

### 7. `tests/DegradationRouter.test.ts`
- table-driven over the contract error table: code→variant+copy mapping (`unavailable`, `retryable`, interrupted) — every row asserted; unknown code → safe fallback copy, never raw text

### 8. `tests/PerfMarks.test.ts`
- DEV: the four marks (`stream-event-render`, `shell-interactive`, `history-read`, `history-save`) record; console report invoked
- prod-mode stub: no-ops (no marks, no console)

### 9. `tests/FocusManager.test.ts` + `tests/LiveAnnouncer.test.ts`
- drawer: first item focused on open, Esc closes, focus returns to ☰
- recap line keeps focus during stream; retry button receives focus on error (`role="alert"`)
- announcements: place set, section headings only (chunks not announced), "Research complete", "Report saved to your device"

### 10. `tests/App.flow.test.ts` (integration)
- composer → submit → stream sections → result view renders card/contacts/depth default Short
- no-contacts explicit text (AC3.2.2)
- single-flight: double submit produces one run
- failed run: error block + Try again preserves composer text; nothing saved to history
- history: empty-state CTA, open saved report read-only, New research returns cleared composer

## Conventions

- Mock `fetch` and `EventSource`-level consumption at the StreamConsumer/PdfClient seams — no real network.
- localStorage mocked per-test (fresh store each test).
- Do not assert on styling internals; assert roles, text, testids, focus.
