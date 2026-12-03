# Security & Reliability Requirements — u1-shell

Record: `aidlc/spaces/default/intents/261202-sbdc-research-ai/construction/u1-shell/nfr-requirements/`
Date: 2026-12-03
Stage: NFR Requirements (stage 14 of 19), unit `u1-shell` (kind: ui), Full mode. Summary confirmed before writing (auth 968a2bd9).

## Inputs

Consumes for this stage: `functional-spec.md`, `requirements.md`, `contract-summary.md`, and `rules.md` (the u3 contract rules this shell honors — error table, key-safety, single-flight).
Also read: `inception/domain-design/components.md`, `memory/phases/construction.md` (Security + Error Handling standards).

## NFR3 — Security & Privacy (u1 requirements)

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| NFR3.1 | The provider key **never** enters the client: not in the bundle, not in any `/api/*` response or SSE event, not in localStorage, not in any rendered string. The shell only calls first-party `/api/*` routes and renders the contract's fixed envelope fields only. | NFR3, contract §key safety (boundary is u3/u2; u1 enforces the render/hold side) |
| NFR3.2 | Streamed/model content is **untrusted**: sections, partials, and report payloads render as text (React text nodes / a sanitized markdown renderer — never raw HTML injection). No `dangerouslySetInnerHTML` on model output. | NFR3; construction Security standard (validate at boundaries) |
| NFR3.3 | localStorage holds only the user's own typed input + received report payloads (place, sector, sections) — no credentials, no key, no tracking identifiers; the privacy notice discloses exactly this before the first run (FD W6). Data leaves only if the user clears browser data. | NFR3, NFR3.1, contract-summary privacy note |
| NFR3.4 | Records are **schema-validated on read**: a stored record failing its `version`+shape check is discarded (never rendered); known older versions migrate forward (FD Q4 A); corrupted or foreign-origin data cannot reach the view. | FD Q4 A; construction Error Handling (fail loudly at boundary) |
| NFR3.5 | Transport is HTTPS-only hosting; no secrets in URLs, query strings, or client logs; error surfaces render the contract's safe message copy only — never stacks or exception text. | NFR3, contract error envelope |

## NFR4 — Reliability & Fault Tolerance (u1 requirements)

| ID | Requirement | Rationale / Source |
|----|-------------|--------------------|
| NFR4.1 | A run renders as finished **only** on the terminal `complete` event with a valid `ReportPayload`; `error(interrupted)` → error block + manual Retry, `unavailable`/`retryable` → degradation block (FD W6); partial sections stay visibly partial (⚠ badge); failed/interrupted runs are **never** saved (AC5.2.2). Single-flight: submit disabled while state ≠ idle/result/history. | NFR4, FD state machine, contract error table |
| NFR4.2 | Storage faults never break a run: quota exceeded → evict-oldest then non-blocking notice (performance-requirements RES1); unreadable/corrupt records are discarded on load (NFR3.4); a HistoryStore failure degrades to "history unavailable this session" with the composer still fully usable. | NFR4, construction Error Handling (recoverable vs fatal) |
| NFR4.3 | The stream consumer tolerates out-of-order/unknown events: unknown event types are ignored (forward compatibility), malformed payloads stop that render with the error block — the client never crashes on data. | NFR4, contract atomic-change rule |

## Threats → mitigation (u1 surface)

| Threat | Mitigation |
|--------|------------|
| Key exfiltration via client | NFR3.1 — client never receives it; envelope fields only |
| XSS via streamed/model content | NFR3.2 — text-node rendering, sanitized markdown, CSP-friendly bundle (no inline scripts) |
| Poisoned localStorage (other tabs/extensions) | NFR3.3 + NFR3.4 — schema validation on read, discard on failure |
| User mistakes partial output for a finished report | NFR4.1 — terminal-event-only completion, visible partial state |
| Run flood / double submits | NFR4.1 single-flight + server `400 validation` for bad input (contract) |
