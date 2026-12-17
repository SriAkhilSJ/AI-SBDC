# Unit of Work Story Map

Grounded in `unit-of-work.md`, `unit-of-work-dependency.md`, `stories.md` (US1.1–US4.7), `mockups.md`, `interaction-spec.md`, and `requirements.md`. Each row maps the story to implementing Units and verification focus. All seven Units have rows; no story is orphaned.

| Story | Units | Verification / acceptance focus |
|---|---|---|
| US1.1 | U1; U6 | UI composer/validation + runtime input/place validation; no run created on invalid input; no default market |
| US1.2 | U1; U6 | Opaque unguessable bearer run ID, no personal data in ID, unauthorized access refused, isolation |
| US1.3 | U1; U2; U6 | Director dynamic plan/tasks not fixed catalogue; S3/S5; P1 not automatic |
| US1.4 | U1; U2; U6 | Planning failure terminal failed, history Failed + error/Try again, no approval card/executable work, linked retry |
| US1.5 | U1; U2; U6 | No execution before approval, persisted approval/restart resume, duplicate approval idempotent |
| US1.6 | U1; U2; U6 | Reject status/returned composer/new run; no same-run re-plan; no cancel action/UI; leave/reconnect retains non-terminal status |
| US2.1 | U1; U2; U3; U4; U5; U6 | Real progressive streaming, tool cards queued/running/completed/error with stable invocation IDs, mandatory capabilities, dynamic plan capability assignment/no P1 automatic dependency, measured duration |
| US2.2 | U1; U3; U6 | Reconnect/replay from last event, duplicate event ignore, restart resume from durable checkpoint, no duplicate runs/cards/tool calls |
| US2.3 | U1; U3; U4; U6 | Explicit timeout/bounded retry, blocked/unavailable sources limitations, no unapproved fallback/fabrication, provider outage -> Stopped with limitations |
| US3.1 | U3; U5; U6 | Evidence stable ID, URL/retrieval date/excerpt/claim link in PostgreSQL, citations/evidence details/read-only evidence |
| US3.2 | U3; U4; U6 | Authoritative/primary preference, dedup, independent corroboration, visible conflicts/limitations |
| US3.3 | U1; U4; U6 | Auditor findings, cycle count max 2, rework requests, classification/no verified unsupported claims |
| US3.4 | U1; U4; U5; U6 | Exact Completed / Completed with limitations / Stopped with limitations / Failed criteria, actions and history; never mislabel |
| US3.5 | U4; U5; U6 | Four report sections, citations, no unsupported verified claims, ≥10 distinct sources, no dashboard grid |
| US3.6 | U1; U5; U6 | Export PDF only for completed outcomes through U6 → U1 RunGateway → U5 PdfExportAdapter/Vercel-side V2 renderer endpoint → existing React PDF renderer; no V1 template dependency; keyboard-operable |
| US4.1 | U1; U2; U3; U4; U5; U6 | PostgreSQL durable run/plan/approval/checkpoint/Auditor state/report metadata/evidence/events; restart resume; concurrent run isolation |
| US4.2 | U1; U6 | Duplicate start/approve/retry/reconnect idempotent/rejected; no duplicate runs/tools/cards; preserve partial output |
| US4.3 | U1; U3; U7 | Input validation, safe public-web tools/URL restrictions, credential isolation/no logs/client storage, run-ID authorization negative tests; U1/U3 unit tests plus U7 integrated negative security tests |
| US4.4 | U1; U2; U3; U4; U5; U6 | First-run privacy disclosure, retention until owner deletion, per-run delete dialog/confirmation/failure, coordinated deletion of run/approval/checkpoints/plans/evidence/ToolInvocation/audit/rework/report/PDF records via owning Unit ports with partial failure handling |
| US4.5 | U6 | WCAG 2.1 AA keyboard/focus/contrast/40–44px targets/no overflow, theme toggle/resolution/persistence, hero/sidebar boundaries/S2A/S17 |
| US4.6 | U1; U2; U3; U4; U5; U6; U7 | Deterministic test doubles at external boundaries; full workflow AT-01–AT-10 without keys/network |
| US4.7 | U1; U2; U6 | History statuses, pending/executing visible/reopenable after restart, stopped/failed read-only evidence, New research returns hero |

## Screen / State-to-Unit Coverage

| Approved screen/state | Owning Unit(s) | Notes |
|---|---|---|
| S1 New research hero/composer | U6; U1; U2 | U6 builds UI; U1 validates request/creates opaque run; U2 plans |
| S2 validation error | U6; U1 | Inline field errors preserved; no run |
| S2A place-required prompt | U6; U1; U2 | Place prompt without default market, preserved inputs |
| S3 Director planning/loading | U6; U2; U1 | Conversation planning status and activity |
| S4 planning failed | U6; U2; U1 | Failed history row, Try again linked attempt, no approval card |
| S5 plan awaiting approval | U6; U2; U1 | Approve/Reject controls, composer disabled |
| S6 rejected plan/returned composer | U6; U2; U1 | Rejected status, new run flow |
| S7 streaming research/tool cards/evidence | U6; U1; U3; U4; U5 | Real events, tool cards, citations, Auditor status |
| S8 provider/network error/blocked/reconnect | U6; U1; U3; U4 | Safe retry/Resume research, partial output, limitations |
| S9 Auditor bounded rework | U6; U4; U3 | Cycle count max 2, findings/reasoning |
| S10 Completed report | U6; U5; U4; U3; U1 | Four sections, citations, Export PDF/New research |
| S11 Completed with limitations | U6; U5; U4; U3; U1 | Both capabilities + ≥10 sources, notice, PDF allowed |
| S12 Stopped with limitations | U6; U4; U1; U3 | No report/PDF, Review collected evidence/New research |
| S13 Failed run | U6; U4; U1; U3 | Failure reason, optional evidence, New research; no report/PDF |
| S14 history sidebar/mobile drawer/statuses | U6; U1; U2; U3 | Status labels, reopen pending/terminal, delete action |
| S15 delete confirmation dialog | U6; U1; U3 | Irreversible warning, what is removed, failure handling, focus return |
| S16 first-run privacy notice modal | U6; U1 | Disclosure and explicit acknowledgment; Send reopens if unset |
| S17 global header/theme/shell | U6 | Theme labels/precedence/persistence, responsive/accessibility |

## Implementation Order Within Each Unit

- **U1:** runtime/repository/contract skeleton → SQL/checkpoint/event ordering → opaque access/input validation → minimal end-to-end plan/approval/evidence/Auditor/report slice → deterministic verification command and recorded pass.
- **U2:** plan schema/task generation → approval interrupt/resume persistence → rejection/new-run → planning failure/retryOfRunId → duplicate/restart/invalid-transition tests.
- **U3:** worker execution entities → safe ResearchTooling/ToolInvocation → source capture → EvidenceRegistry provenance/claims/links/dedup/conflict → failure/limitation and deterministic tests.
- **U4:** audit findings → bounded rework cycle enforcement → classifications → outcome criteria (both capabilities/≥10 sources/critical failures) → tests.
- **U5:** Report/ReportSection composition → citations/limitations → PdfExport adapter → renderer integration/eligibility tests.
- **U6:** UI shell/theme/responsive foundation → composer/plan states → streaming/tool cards/evidence → errors/reconnect → Auditor/outcomes/report/PDF → history/drawer/delete/privacy → accessibility verification.
- **U7:** deterministic AT-01–AT-10 harness → CI gates/coverage/typecheck/lint/format → packaging/runtime config → isolation/secrets/restart/security checks → qualification evidence.

## Coverage Verification

- **Stories assigned:** 22 of 22 (`US1.1–US4.7`), each mapped to at least one Unit; no orphan story.
- **Units with rows:** all seven Units (`u1-research-skeleton` through `u7-security-qualification`) appear in story rows; U6 owns all UI screens/states including S2A; backing runtime Units own their commands/events.
- **Cross-cutting rows:** US2.1, US2.2, US2.3, US3.4, US4.1, US4.2, US4.4, US4.6, US4.7 span multiple Units and are tracked as cross-cutting concerns.
- **Traceability targets:** each story's `traceability.json` target is one of its listed Units (U1 for intake/access/events/persistence/security, U2 for planning/approval, U3 for workers/evidence, U4 for Auditor/outcomes, U5 for reporting/PDF, U6 for UI accessibility/history, U7 for deterministic qualification).
