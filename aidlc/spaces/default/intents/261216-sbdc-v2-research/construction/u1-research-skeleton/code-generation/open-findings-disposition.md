# Open Review Findings — Focused Disposition (u1-research-skeleton)

The Code Generation gate rejection asked for focused contract/traceability clarification of four earlier open review findings before acceptance; no implementation rebuild is requested or performed. This record documents the resolution of each finding and the evidence.

## R-15 (Functional Design — `ResearchRun.report_id` consistency)

- **Status:** Resolved in `construction/u1-research-skeleton/functional-design/entities.md`.
- **Change:** `ResearchRun.report_id` is now explicitly listed in `contract_extensions.ResearchRun` (`approved_plan_version`, `report_id`, `failure_code`, `failure_stage`, `retry_allowed`, `limitations_notice`, `deletion_state`). Its attribute constraint now states the ownership/lifecycle rule: it is an additive persisted projection copied from the run-owned `Report.report_id` when report composition commits for `completed`/`completed_with_limitations`, omitted for active/stopped/failed/rejected runs, and removed with run deletion; U5 retains `Report` entity ownership.
- **Implementation alignment:** U1's `ResearchRun` entity/schema/repository include `report_id`; `ResearchOrchestrator` writes `report.report_id` atomically in the terminal transition only after report composition. `tests/e2e/test_u1_walking_skeleton_e2e.py`, `tests/bdd/test_auditor_outcomes_report.py`, and outcome/report tests assert report availability/ownership and stopped/failed no-report behavior. Contract C-13 pinned fields remain unchanged; the additive extension is repository-compatible.

## R-16 (Functional Design — deleted/revoked capability status behavior)

- **Status:** Resolved in `construction/u1-research-skeleton/functional-design/rules.md` BR1.4 (statement logic, violation behavior, and summary table).
- **Clarification:** Missing, malformed, unknown, foreign-run capability, or a capability after completed deletion/tombstone purge returns `401 unauthorized_run` with no data. A valid capability whose `RunDeletionRecord` is `in_progress`/`incomplete` is not treated as a 401 case for non-delete operations: per BR6.1 those return `409 invalid_state` and perform no work; only the allowed delete retry proceeds. This matches WF-8/WF-9 edge-case rows and BR6.1.
- **Test evidence:** `tests/bdd/test_deletion_privacy.py`, `tests/bdd/test_create_run_validation.py`, and integration auth/deletion tests cover deleted capability 401 and deletion-in-progress/incomplete non-delete 409.

## NFR Requirements R-02 (browser storage and full run capabilities)

- **Status:** Resolved and verified in `construction/u1-research-skeleton/nfr-requirements/security-requirements.md` NFR1.5 and `construction/u1-research-skeleton/functional-design/rules.md` BR4.4.
- **Resolution:** NFR1.5 and BR4.4 now explicitly prohibit provider credentials/Authorization secrets in browser storage while permitting U6's contract-approved local history index of opaque run capabilities under its constraints (never URLs, DOM, logs, or sample data). They also distinguish diagnostic logs/errors/telemetry/non-public metadata (redacted) from contract-required authenticated SSE envelope/payload fields (`RunEvent.run_id`, `EvidencePayload` excerpt/title/url/retrieved_at, `MessagePayload` text/delta, `ReportSectionPayload` content_delta), which stream over authenticated SSE and are never copied into logs/errors. NFR1.5 is now marked the authoritative alignment with BR4.4/C-01.
- **Test evidence:** `tests/unit/test_observability.py`, `tests/integration/test_sse_replay.py`, `tests/bdd/test_deletion_privacy.py`, and `tests/bdd/test_streaming_cursor_replay.py` verify allowlisted log/error redaction and contract SSE behavior.

## NFR Requirements R-07 (duplicate NFR7.1–NFR7.2 derived IDs)

- **Status:** Resolved — single authoritative definition exists.
- **Resolution:** `nfr-requirements/observability-requirements.md` holds the only NFR7.1–NFR7.4 requirement table and is explicitly marked the single authoritative definition. `nfr-requirements/security-requirements.md` contains no duplicate NFR7 requirement rows; its Observability section cross-references the authoritative table and its traceability line points to NFR7.1–NFR7.4. `nfr-design/security-design.md` likewise contains no duplicate NFR7 requirement table (NFR7 defined once in `observability-design.md`). Traceability sensor passes with no missing/duplicate derived IDs; NFR7.1–NFR7.4 map unambiguously to observability requirements/design and test targets.

## Verification

- No application implementation was rebuilt or weakened during this clarification pass.
- Traceability sensor for U1 Code Generation remains PASS (all upstream IDs mapped; N/A handoffs authorized).
- The previously approved code remains at `7fd1670`; only the focused design/requirements clarification edits and this disposition record are added before resubmission.
