# Functional Design Questions — u4-evidence-auditor

## Design Plan

- **Unit:** `u4-evidence-auditor` (U4, kind `service`, embedded module in the U1-owned Python runtime service; depends on U3; owns only `AuditFinding` and `ReworkCycle`).
- **Inputs:** `unit-of-work.md` (U4 definition), `unit-of-work-story-map.md` (U4 rows: US2.1, US2.3, US3.2, US3.3, US3.4, US3.5, US4.1, US4.4, US4.6), `stories.md`, `requirements.md`, `components.md` (`EvidenceAuditor`), `contract-summary.md` (C-05, C-07, C-08, C-16, C-20), existing `app/adapters/u4_skeleton.py`, `app/domain/outcomes.py`, `app/domain/payloads.py`, and U1/U2/U3 design baselines.
- **Outputs:** `entities.md`, `rules.md` (BR1.1–BR3.3), `functional-spec.md`, `traceability.json`.
- **Carried from approved inputs (not open questions):** maximum two rework cycles and never a third; unsupported claims never labelled verified; four outcomes with fixed precedence (mandatory capabilities, >=10 distinct traceable sources, critical integrity failures, conflicts/limitations, technical failure -> Failed); findings with required evidence; read-only C-08 interface; run-scoped deleteByRun with honest partial failure; no cross-Unit table writes; deterministic tests without external keys/network.

## Q1. [product] What exact claim, finding, rework-cycle, and outcome rules must U4 enforce?

Context: FR9/FR10 and stories US3.3/US3.4 define bounded rework, classification honesty, and four terminal outcomes, while C-07/C-08/C-16 fix the ports and `entities.md` fixes the two entities. The precise gap classification and precedence ordering need pinning so tests and reports are deterministic.

A. Evaluate every material claim against linked run evidence/provenance: verified claims need >=1 independent support with no contradictions and persisted verification_status verified; issues are `unsupported`, `weak_support`, `conflicting`, or `provenance_failure` with fixed safe required_evidence; persistent deterministic `AuditFinding` per (run, claim, cycle 0..2, issue type) and `ReworkCycle` 1..2 only (repository and schema refuse cycle 3); never present unsupported/conflicting/provenance-failed/inconsistent claims as verified (downgrade to unknown/unsupported in C-08 read output); outcome precedence technical failure -> FAILED, missing mandatory capability -> STOPPED `provider_unavailable`/execution, critical unsupportable/provenance -> STOPPED `source_blocked`/auditing, <10 distinct traceable sources (excluding untraceable/duplicate rows) -> STOPPED `source_blocked`/auditing, non-classifiable remaining gaps -> STOPPED, report criteria fail -> STOPPED reporting, no gaps -> COMPLETED, remaining classifiable estimate/assumption/unknown gaps or conflicts/limitations -> COMPLETED_WITH_LIMITATIONS with limitations notice. (Recommended)
B. Count all evidence rows toward 10 even with bad provenance; allow a third rework cycle when critical gaps remain; label verified claims with any support link as verified.
C. Let U4 write claim rows directly and recompute verification_status itself; let outcome be chosen by U5 report composition.
D. Treat any blocked source or conflict as FAILED instead of Stopped/Completed with limitations.

[Answer]: A. Evaluate material claims against evidence/provenance; deterministic AuditFinding per gap and max two ReworkCycle rows (never third, repository+schema refuse); never present unsupported/inconsistent claims as verified; fixed outcome precedence Failed > missing capability > critical integrity/provenance > <10 distinct traceable sources > non-classifiable gaps > report criteria > Completed > Completed with limitations; untraceable/duplicate rows never count toward 10; conflicts/limitations keep Completed with limitations; U4 never writes claim/evidence rows.

## Q2. [architect] How should U4 persist, classify, emit events, and delete its own state within existing U1–U3 boundaries?

Context: C-16/C-20 give U4 its own repository/deletion port, C-05 is read-only, and U1 owns lifecycle/events. The run-scoped deletion failure contract and event payload shape must be pinned without adding infrastructure or cross-Unit writes.

A. Keep `AuditFinding`/`ReworkCycle` SQL inside `AuditRepository` over existing `audit_finding`/`rework_cycle` tables (already bounded by CHECK cycle 0..2/cycle_number 1..2); read evidence/claims/worker summaries only via U3 C-05/C-04 ports; emit only canonical `auditor_started`/`auditor_rework`/`auditor_completed` via U1 EventSink with safe payload fields and safe summaries (no raw claim text/excerpts/secrets/full run capability); C-08 read interface is read-only and returns `{outcome, classifications, findings}`; `delete_by_run(run_id)` deletes only `audit_findings` then `rework_cycles` in per-category transactions idempotently, returns `DeletionResult(unit="U4-EvidenceAuditor", ...)` with `complete=false`, failed category in `remaining_categories`, and safe error on partial failure so U1 reports `deletion_incomplete` and retry converges; technical exceptions propagate to U1 which records FAILED at auditing. (Recommended)
B. Add a new U4-owned microservice and separate database with its own queue and endpoints.
C. Write directly to U3 claim/evidence tables and U1 run_event tables from U4 for convenience.
D. Report deletion success even when a category fails and swallow technical failures as Completed with limitations.

[Answer]: A. Reuse existing U4 tables through AuditRepository; read only via U3 ports; emit canonical safe auditor events via U1 EventSink; read-only C-08 classification output never promoting unsupported claims; run-scoped per-category idempotent deleteByRun returning honest DeletionResult with safe error and retry convergence; technical exceptions propagate to U1 FAILED path; no new infrastructure or cross-Unit writes.

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
