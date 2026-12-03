# Functional Spec — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/functional-design/`
Date: 2026-12-03
Stage: Functional Design (stage 13 of 19), unit `u1-shell` (kind: ui). Summary-confirmed before writing (auth 1d3f0405).

## Inputs

Consumes for this stage: `unit-of-work.md`, `unit-of-work-story-map.md`, `stories.md`, `requirements.md`, `components.md`, `contract-summary.md`.
Design treatments live in `inception/refined-mockups/mockups.md`, `accessibility-checklist.md`, and `ideation/rough-mockups/wireframes.md` — this spec binds them into behaviors; it does not restate pixel layouts.

## Scope

The shell is the entire browser surface: ChatGPT-style left history sidebar + main column (project.md Mandated), composer, streaming view, result view, PDF download, and degradation states. It consumes `u3-contracts` schemas for every call to `u2-research-api` and never touches the provider key. U1 owns 15 story rows (US1.1–1.3, 2.2–2.4, 3.1–3.2, 4.1–4.2, 5.1–5.3, 6.1–6.3) and PlaceResolver + HistoryStore logic.

## Client run state machine

```
idle ──submit(valid)──▶ submitting ──202──▶ streaming ──complete──▶ result
 │                        │                   │
 │                        │                   ├──error(interrupted)──▶ error-block ──Retry──▶ submitting
 │                        │                   ├──error(unavailable)──▶ degradation-block
 │                        │                   └──error(retryable)──▶ degradation-block(cold-start)
 │                        └──4xx/5xx Problem──▶ error-block | degradation-block
 ├──place-missing──▶ place-ask (focus moves to field) ──answer──▶ submitting
 └──history-open──▶ history-view (read-only result) ──New research──▶ idle
```

- **Single-flight:** while state ≠ idle/result/history-view, the submit control is disabled (double-submit rejected client-side; server also rejects `400 validation`).
- **No complete-after-error:** `result` is entered only on a `complete` event carrying a `ReportPayload`; error states never render as finished (NFR4.1, AC6.2.1).
- **Whole-request reject (Q2 of u3):** invalid input never leaves the composer — inline hint only (Q3 C: no character counter).

## W1 — Input & place (US1.1, US1.2, US1.3)

- Composer: multiline, emoji/unicode-safe, cap 4 000 chars (contract). No counter; if a submit is rejected for length/emptiness, show the inline hint under the box and keep the text.
- Place: resolved from the user's words by PlaceResolver (place-from-input rule); a chip shows the resolved place; when ambiguous/missing, the **place-ask field** appears ("Which place is this for?") and focus moves there (checklist). The place is never defaulted server-side — the request always carries the explicit `place`.
- Submit: Enter/Ctrl+Enter or the Research action; empty/whitespace text → inline hint, no network call (AC1.3.x).
- Announcements: "Place set to <place>" (polite) when the chip fills (checklist).

## W2 — Research run stream (US2.2, US2.3, US2.4)

- On accept (`202 AcceptedRun`): state → streaming; the composer's recap line keeps focus (mockups); the stream region is focusable, labelled "Research results", `aria-live="polite"` announcing **section completions only**, not chunks.
- Renders `RunEvent`s from `u3-contracts`: `progress` → inline progress line; `section`/`partial` → section card (title + content appended chat-style); `partial` also shows the ⚠ badge (sources failed for that section, FR2.4); `complete` → result view; `error` → error block.
- Events are validated against the contract schema before rendering; unknown/malformed events are ignored (defensive client).
- Interruption: `error(interrupted)` → error block with the standard Retry; Retry restarts the run (manual, no auto stream re-open, single-flight preserved — contract).
- Keyboard: focus stays on the recap line during streaming (mockups).

## W3 — Result view (US3.1, US3.2, US4.1)

- Recommendation card: sector, trending signal, problem statement (from `ReportPayload`).
- Contacts list: place-scoped; empty list renders the explicit no-contacts text (AC3.2.2).
- Depth selector: `short | deep`, default `short` (UI default applied before the request; contract requires the field).
- Actions: Download (W4) and New research (back to composer, cleared).

## W4 — Report PDF (US4.1, US4.2)

- Download button POSTs `PdfRequest { depth }` to `/api/runs/{runId}/pdf`; response is `application/pdf` bytes — no share link exists in the contract.
- On success: browser download + polite announcement "Report saved to your device" (checklist).
- Failure: the same degradation/error block pattern (503 Problem → unavailable/retryable copy + Retry).

## W5 — History (US5.1, US5.2, US5.3)

- Sidebar on every screen: desktop fixed 260 px column; phone <768 px off-canvas drawer (☰, overlay). Drawer: first item focused on open, Escape closes, focus returns to ☰ (checklist).
- List: newest first; item shows sector + place + relative time; selecting loads the stored report read-only (Screen 3 layout) with **New research** to return; heading focus signals the page change (checklist).
- Empty state: dashed placeholder "Your research reports will live here. Start your first one →" → composer (US5.3).
- **Storage (HistoryStore, Q2 A / Q4 A):** browser `localStorage` only; each record carries a schema `version`; keep the **last 50 reports**, oldest evicted silently; on load, migrate known older versions forward and discard only records that cannot be migrated. Failed/interrupted runs are never saved (AC5.2.2); save happens only on `complete`.
- Failed-run composer text is preserved for Try again (Screen 5).

## W6 — Shell & degradation (US6.1, US6.2, US6.3)

- One error pattern product-wide (mockups Screen 5): the degradation block appears where the stream error block appears — `unavailable` → "Research is temporarily unavailable." + Try again (composer content preserved); `retryable` (cold start/idle) → "Taking longer than usual to wake up…" + Retry; both use `role="alert"` + focus to the Retry control (checklist).
- Accessibility level: **WCAG 2.2 AA** (Q1 A; closes assumption A2) — the accessibility-checklist.md boxes are the sign-off; treatments (focus rings, live region, drawer, responsive ranges) are as written there.
- Privacy notice (NFR3): a short notice (modal; Escape closes, focus returns to trigger) stating typed text is sent to generate the report and is not stored server-side.
- Responsive: the two confirmed ranges from the checklist (phone <768 px, desktop ≥768 px); sticky Research action clear of safe area on phone.

## Derived entity view (client-side)

The shell persists a **HistoryRecord** (client-only, not part of the server contract):

| Field | Type | Notes |
|---|---|---|
| `version` | number | schema version for migration (Q4 A) |
| `savedAt` | timestamp | copied from `ReportPayload.savedAt` |
| `report` | `ReportPayload` (minus client fields) | as received on `complete` |

Eviction: inserting report #51 drops the oldest record silently (Q2 A).

## Rules honored by the shell (cross-reference)

- Contract error table → block copy mapping (W6); capped backoff ≤3 + manual Retry is the server's; the shell only ever offers **manual** Retry for interrupted runs (contract).
- Atomic breaking changes: the shell imports types from `u3-contracts` — version bumps update shell and API together; HistoryRecord `version` covers stored data across those bumps (Q4 A).
- Key safety: the shell never receives, logs, or renders the key (NFR3.1 boundary enforced by U3/U2).

## Open items

None — the four design questions are answered and summary-confirmed; brand remains the clean default (A5) until the person defines one.
