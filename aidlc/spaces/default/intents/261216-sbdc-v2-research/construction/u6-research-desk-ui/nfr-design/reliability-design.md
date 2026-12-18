# Reliability Design — u6-research-desk-ui

Grounded in `nfr-requirements/reliability-requirements.md` (NFR2.1–NFR2.5), `nfr-requirements/accessibility-requirements.md`, `functional-design/functional-spec.md`, `functional-design/rules.md`, `contract-summary.md` (C-01/S-02 replay/terminal, error envelope), and `nfr-requirements/tech-stack-decisions.md`.

## Design Summary

U6 is a deterministic client state machine plus resilient authenticated transport: durable server truth is fetched/replayed through the runtime; UI state never invents completion, never duplicates runs/cards/commands, and degrades safely on storage or network failures.

## Streaming Resilience

- **State authority:** pure `deskReducer` holds current `RunView`; terminal flag set only on terminal events/commands (`plan_failed`, `run_rejected`, `run_completed`, `run_stopped`, `run_failed`, reject API). Once terminal, `applyEvent` ignores further events.
- **Dedupe/gap/replay:** `SseClient` tracks `lastSequence` (seeded from initial cursor `v1.<n>.`) and `lastCursor`; duplicate sequence ignored; sequence gap triggers abort+reconnect from last accepted cursor; replayed events deduped. State upserts by stable IDs make replay idempotent even across fresh stream handles: tool cards by `invocationId`, evidence by `evidence_id`, messages by `messageId`, report drafts by `sectionId`.
- **Reconnect:** fetch/stream errors or non-terminal stream end → schedule reconnect with exponential backoff (`min(600*2^(attempt-1), 5000)ms`, default max 5 attempts) → `STREAM_RECONNECTING` shows banner/status `Reconnecting` while keeping prior output and disabled composer. Exhausted attempts surface retryable `interrupted` state with `Resume research`; manual `handle.resume()` resets attempts and reconnects from last cursor; closed handle restarts with saved cursor. No new `POST /runs` on reconnect.
- **Fatal stream errors:** 401/404/400/409/malformed/foreign run events call `onError` non-retryable → safe `actionError`/provider alert, stream closed, prior output preserved.

## Single-Flight and One Active Run

- `ResearchDeskUI` uses module-level handler guards: `inFlightRef` around create/approve/reject/retry/delete/open/evidence; `pdfInFlightRef` around PDF export; reducer `submitting`/`commandPending`/`deleting`/`pdfPending` disable controls and show busy labels (`Starting…`, `Approving…`, `Retrying…`, `Deleting…`, `Preparing PDF…`).
- Composer disabled whenever `submitting`, active non-terminal run (submitted/planning/awaiting_approval/executing/auditing/reworking/reconnecting), or `commandPending==="retry"`; explanatory copy identifies exact reason. Terminal outcomes/rejection re-enable composer for new run; `New research` resets to S1.
- HTTP 409 conflict on create shows safe message that another run is active; no history entry added. Failed creation restores composer/inputs.

## Failure Recovery and Deletion Safety

- **Idempotency:** every mutating POST gets UUID `Idempotency-Key`; delete retries reuse the same key per target capability until 200 success; duplicate approve/reject/retry guarded client-side and server-idempotent by contract.
- **Delete failure:** `handleConfirmDelete` dispatches `DELETE_START`; only parsed 200 `DeleteResult` triggers `HistoryIndex.remove`, `DELETE_SUCCESS`, dialog close, stream close if current, announce `Research run deleted.`; any error/503 dispatches `DELETE_FAILED` fixed message `Could not delete this run. Nothing was removed. Try again.` keeping dialog/entry; focus remains in dialog with alert.
- **PDF failure:** explicit alert `Could not export the PDF. Nothing was downloaded. Try again.`; success status only after application/pdf blob download attempt succeeds.
- **Reopen/history degradation:** `HistoryIndex.list()` invalid/corrupt/unavailable → entries empty + unavailable flag + sidebar message; composer unaffected. Reopen 401/404 shows safe `actionError`, no entry deletion. Stop/failed reopen best-effort evidence fetch; report fetch failure surfaces safe reopen error.
- **Partial output preservation:** provider/source/tool errors leave prior messages/activity/evidence/tool partial output rendered; `Resume research`/`Try again` reconnect same run.

## Truthfulness Gates

| Outcome | Terminal source | Report/PDF |
|---|---|---|
| Completed | `run_completed` COMPLETED + four-section report | report + Export PDF eligible |
| Completed with limitations | `run_completed` COMPLETED_WITH_LIMITATIONS + notice | report + prominent notice + Export PDF eligible |
| Stopped with limitations | `run_stopped` STOPPED_WITH_LIMITATIONS | no report/PDF; read-only evidence via `/runs/evidence` |
| Failed (non-planning) | `run_failed` FAILED | no report/PDF; read-only evidence when available |
| Failed planning | `plan_failed` failure_code=plan_failed/retry_allowed | no approval/report/PDF; Try again `POST /runs/retry` |
| Rejected | reject 200 / `run_rejected` | no research/report/PDF; focus composer |

## Verification

`ResearchDeskReducer.test.ts` covers every transition/terminal immutability; `SseClient.test.ts` reconnect/gap/dedupe; `ResearchDeskUI.test.tsx` duplicate Send/Approve, delete 503→200 same key, PDF failure, plan failure/retry, reconnect same-run.

## Traceability

- NFR2.1, NFR2.2, NFR2.3, NFR2.4, NFR2.5; supports FR13/FR17/FR18/FR22.
