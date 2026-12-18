# Reliability Requirements — u6-research-desk-ui

Grounded in `functional-spec.md`, `rules.md`, `requirements.md` (FR13, FR16–FR18, FR22, NFR2), `contract-summary.md` (C-01/S-02 replay/terminal contract, error envelope), and `technology-stack.md`. UI reliability here means truthful state, resilient streaming, single-flight safety, and safe local degradation; durable server persistence remains owned by U1–U5.

## Requirement Summary

U6 must never lose or duplicate displayed work on transient stream failures, must never present non-terminal/stopped/failed runs as completed, must prevent duplicate commands/runs from repeated clicks, and must degrade safely when local history storage is unavailable or corrupted.

## Reliability Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR2.1 | Authenticated SSE reconnect and replay | Stream uses `Authorization: Bearer`; tracks last accepted sequence and opaque cursor; duplicate/lower sequences ignored; gaps and dropped connections reconnect from last accepted cursor (`?cursor=` and `Last-Event-ID`) with bounded exponential auto-reconnect (5 attempts) and a keyboard-operable `Resume research` manual action; terminal events close stream; no duplicate run/tool card/tool execution is created. | `SseClient.test.ts` duplicate/gap/reconnect/manual-resume/terminal tests; `ResearchDeskUI.test.tsx` reconnect banner/resume same-run test asserts only one POST `/runs`; stable `invocation_id` tool card tests. |
| NFR2.2 | Terminal truthfulness | Completed/Completed with limitations render only after terminal outcome with report eligibility; Stopped with limitations and Failed never render report/Export PDF or `Completed` labels; Rejected never executes research; unknown/malformed events are ignored or surface safe error without fabricating state. | Reducer tests for all four outcomes/rejected/plan_failed/terminal immutability; UI tests S10–S13/S6 assert no export-pdf/report on stopped/failed/rejected. |
| NFR2.3 | Single-flight and one active run | Composer fields/Send disabled while submitting or active (planning/awaiting approval/executing/auditing/reworking/reconnecting); Send/Approve/Reject/Retry/Resume/Export/Delete guard duplicate activation via reducer pending state and in-flight refs; one active run per conversation enforced UI-side in addition to server 409 conflict handling; rejection/failed planning preserve typed inputs. | `ResearchDeskUI.test.tsx` duplicate Send/Approve/Delete and composer-disabled tests; reducer command pending tests; `RunGateway.test.ts` 409 safe handling. |
| NFR2.4 | Safe local history degradation | Corrupt/invalid/unknown-version `sbdc.v2.history` or unavailable storage yields empty history + `History unavailable this session.` without breaking composer/new research; storage write failures do not block run creation or UI interaction. | `HistoryIndex.test.ts` corrupt/invalid/version tests; storage failure `theme.test.ts`; UI continues rendering with history unavailable. |
| NFR2.5 | Safe failure recovery for commands and deletes | Approval/reject/retry/PDF/evidence/delete/start failures preserve prior state/partial output/inputs and display safe error copy; delete failure (including 503 `deletion_incomplete`) keeps dialog/data/capability and reuses same Idempotency-Key for retry; PDF failure never claims success; reopen failure keeps history entry and shows safe error. | `ResearchDeskUI.test.tsx` delete 503 then 200 same-key test, PDF failure explicit test, plan failure/retry test; reducer `DELETE_FAILED`/`PDF_FAILED`/`EVIDENCE_FAILED`/`REOPEN_FAILED` tests. |

## Constraints

- No offline queue or client-side mutation retry daemon is added; manual safe retry/resume actions and idempotency keys are used instead.
- Server PostgreSQL persistence/restart recovery is owned by U1–U5; U6 relies on durable `GET /runs/state`/`GET /runs/report`/`GET /runs/evidence` and cursor replay for reopen/resume.

## Traceability

- NFR2 → NFR2.1, NFR2.2, NFR2.3, NFR2.4, NFR2.5.
