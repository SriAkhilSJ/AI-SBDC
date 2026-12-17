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

## NFR Requirements R-02 (browser storage and full run capabilities — explicit distinction)

- **Status:** Resolved explicitly in `nfr-requirements/security-requirements.md` NFR1.5, `functional-design/rules.md` BR4.4, `functional-design/functional-spec.md` WF-8 step 6, `nfr-design/security-design.md`, and `inception/contract-design/contract-summary.md` (C-01 and Contract Completeness item 1).
- **Resolution:** The run capability is a 256-bit bearer authorization secret. U6's local history index stores the **actual bearer capability** (not a non-authorizing opaque reference) plus safe label/status metadata in same-origin persistent browser storage (for example `localStorage`) solely to reopen/reconcile that owner's runs. This is an explicit, documented U6-scoped exception to the general prohibition on Authorization secrets in browser storage.
- **Persistent-storage risk acknowledged:** origin-access XSS/script can read and reuse the stored capability to access or delete the run until cleanup. Controls: same-origin storage only; provider credentials/raw `Authorization` headers never browser-stored; no third-party scripts/analytics/iframes with origin access; safe text rendering/no HTML injection; capability never in URL/query/history/referrer/cookies/DOM text/logs/telemetry/sample data; sent only as `Authorization: Bearer` to the configured runtime origin (never Vercel PDF/third parties); local entry removed only after successful `POST /runs/delete` 200.
- **Tests:** U6 owns browser-storage tests for persistence/reopen via actual capability, removal after successful delete 200, absence from URLs/history/referrer/DOM/logs/telemetry/sample data/third-party requests, no provider credentials/raw Authorization headers, XSS-safe rendering, and the acknowledged persistent-storage risk. U1 tests cover server-side 401/409 behavior, no cookie/URL capability exposure, no provider-secret/capability values in responses/logs/errors, and log/error redaction. Existing U1 tests (`tests/unit/test_observability.py`, `tests/bdd/test_deletion_privacy.py`, `tests/integration/test_sse_replay.py`, `tests/bdd/test_streaming_cursor_replay.py`) remain unchanged and pass.

## NFR Requirements R-07 (duplicate NFR7.1–NFR7.2 derived IDs)

- **Status:** Resolved — single authoritative definition exists.
- **Resolution:** `nfr-requirements/observability-requirements.md` holds the only NFR7.1–NFR7.4 requirement table and is explicitly marked the single authoritative definition. `nfr-requirements/security-requirements.md` contains no duplicate NFR7 requirement rows; its Observability section cross-references the authoritative table and its traceability line points to NFR7.1–NFR7.4. `nfr-design/security-design.md` likewise contains no duplicate NFR7 requirement table (NFR7 defined once in `observability-design.md`). Traceability sensor passes with no missing/duplicate derived IDs; NFR7.1–NFR7.4 map unambiguously to observability requirements/design and test targets.

## Verification

- No application implementation was rebuilt or weakened during this clarification pass.
- Traceability sensor for U1 Code Generation remains PASS (all upstream IDs mapped; N/A handoffs authorized).
- The previously approved code remains at `7fd1670`; only the focused design/requirements clarification edits and this disposition record are added before resubmission.
