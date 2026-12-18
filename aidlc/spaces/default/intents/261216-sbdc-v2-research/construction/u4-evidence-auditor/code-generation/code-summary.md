# Code Generation Summary — u4-evidence-auditor

## What Was Built

U4 Evidence Auditor deepening inside the existing U1 Python runtime (`services/research-runtime/`):

- **Outcome criteria and precedence helper** (`app/adapters/u4_skeleton.py`): added frozen `OutcomeCriteria` and pure `evaluate_outcome_criteria` delegating to the existing fixed `decide_outcome` precedence (technical failure -> FAILED; missing mandatory capability -> STOPPED `provider_unavailable`/execution; critical unsupportable/provenance -> STOPPED `source_blocked`/auditing; <10 distinct traceable sources -> STOPPED `source_blocked`/auditing; non-classifiable unresolved gaps -> STOPPED; report criteria fail -> STOPPED `source_blocked`/reporting; no gaps -> COMPLETED; remaining classifiable gaps/conflicts/limitations -> COMPLETED_WITH_LIMITATIONS with limitations notice). `_compute_recommendation` now evaluates both mandatory capability summaries, counts only traceable distinct sources (`traceable_distinct_source_count` = unique non-empty dedup keys with valid http/https URL, keys present, no `provenance_failure` metadata), treats explicit evidence limitations and conflict_status as unresolved material gaps, and delegates to the criteria helper.
- **Claim validation and never-verified classification** (`u4_skeleton.py`): `_evaluate_claim` now also flags a verified claim whose persisted `verification_status` is not `verified` as a critical `unsupported` finding (alongside existing unsupported/weak_support/conflicting/provenance_failure rules and classifiable estimate/assumption/unknown basis boundary). `_build_classifications` downgrades any verified claim that has an issue or inconsistent status to `classification="unknown"`, `verification_status="unsupported"`, and never reports a non-verified classification with `verified` status. `get_outcome_classification` computes and returns the read-only outcome alongside classifications/findings (C-08) without mutating state.
- **Bounded rework and durable U4 state** (existing `AuditRepository` reused; `u4_skeleton.py` audit flow): deterministic findings reused by ID across re-audits; audit pass cycles 0..2 and rework cycles 1..2 only; previous open cycle closed stopped/unresolved; at current cycle 2 no rework is requested, latest cycle closes, current-cycle findings mark unresolved, and outcome is recommended via criteria; repository and existing SQL CHECK constraints refuse a third cycle (`invalid_state`). No shared repository/domain/orchestrator changes were needed.
- **Honest run-scoped U4 deletion** (`u4_skeleton.py`): `delete_by_run` deletes only `audit_findings` then `rework_cycles` through `AuditRepository` per category in its own transaction/savepoint (respecting explicit caller `conn` via `conn.transaction()` or ambient `Database.transaction()`), idempotently, returning `DeletionResult(unit="U4-EvidenceAuditor", deleted_categories, remaining_categories, complete, error)` with fixed safe error on partial failure and retry convergence; other runs' rows are untouched.
- **No API/schema/dependency changes:** no changes to `outcomes.py`, `payloads.py`, `orchestrator/service.py`, `repositories.py`, `runtime.py`, endpoints, tables, indexes, migrations, env vars, secrets, dependencies, frontend/TypeScript, or CI workflow files. Existing `migrations/0001_initial.sql` `audit_finding` cycle CHECK 0..2 and `rework_cycle` cycle_number CHECK 1..2 / unique `(run_id, cycle_number)` are sufficient.

## Files Changed

Application source/test paths (exactly the three paths in `source-manifest.json`):

- `services/research-runtime/app/adapters/u4_skeleton.py` (modified — U4 deepening)
- `services/research-runtime/tests/unit/test_u4_evidence_auditor.py` (created — 5 deterministic unit tests)
- `services/research-runtime/tests/bdd/test_u4_auditor_contract.py` (created — 7 deterministic Given/When/Then scenarios)

Stage record files under this `code-generation/` directory: `code-generation-plan.md` (checked steps + Testing Contract), `unit-test-instructions.md`, `code-summary.md`, `source-manifest.json`, `traceability.json`, `code-generation-questions.md`; plus pre-authored `functional-design/`, `nfr-requirements/`, `nfr-design/`, and `infrastructure-design/` records. No pre-existing user files, other Units' source files, frontend/TS files, migrations, requirements files, or CI workflows were modified.

## Key Decisions

- Shared `outcomes.decide_outcome` remains the single fixed-precedence implementation; U4 adds `OutcomeCriteria`/`evaluate_outcome_criteria` to make U4's criterion evaluation explicit and unit-testable without duplicating precedence logic.
- Traceable source counting is enforced in U4 over evidence records already read via C-05 (`traceable_distinct_source_count`), avoiding any shared U3 repository modification while ensuring untraceable/duplicate records never count toward the 10-source criterion.
- Classification honesty is enforced in the C-08 read output by downgrading unsupported/inconsistent verified claims; U4 never writes U3 claim rows and persisted claims remain U3-owned.
- U4 deletion uses per-category transactions with explicit `conn` aware handling instead of one repository bulk delete, so one failed category never reports false success, the other category is still attempted, and retry converges with a fixed safe error.
- No shared files were changed: existing `AuditRepository`, `auditor_payload`, `decide_outcome`, orchestrator failure/deletion wiring already matched the contracts and were reused as-is.

## Tests and Verification

Environment: host Python 3.11.9 (code/config metadata target remains Python ≥3.12), pinned runtime/test packages installed, shared temporary local PostgreSQL 17 at `postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test` via `SBDC_TEST_DATABASE_URL`. No API keys or network calls used; no live provider/web/PDF checks.

Commands run from workspace root (with `SBDC_TEST_DATABASE_URL=postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test` unless noted):
- U4 unit tests: `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_u4_evidence_auditor.py -q` → **5 passed**.
- U4 BDD scenarios: `... services/research-runtime/tests/bdd/test_u4_auditor_contract.py -q` → **7 passed**.
- U4 combined suite: `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_u4_evidence_auditor.py services/research-runtime/tests/bdd/test_u4_auditor_contract.py -q` → **12 passed** (initial baseline run recorded no U4 failure after fixes; final green).
- Affected existing U1/U2 regressions: `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_auditor.py services/research-runtime/tests/bdd/test_u2_director_approval.py services/research-runtime/tests/unit/test_u2_planner.py services/research-runtime/tests/bdd/test_deletion_privacy.py services/research-runtime/tests/integration/test_deletion_ports.py -q` → **42 passed**.
- Scoped U4 coverage (from `services/research-runtime/`): `python -m pytest -c pyproject.toml tests/unit/test_u4_evidence_auditor.py tests/bdd/test_u4_auditor_contract.py tests/unit/test_auditor.py --cov=app.adapters.u4_skeleton --cov-report=term-missing -q` → **21 passed; `app/adapters/u4_skeleton.py` 98% line coverage (229 statements, 4 missed: lines 323, 449, 535–536); total 98.25% ≥80%**.
- Existing `tests/bdd/test_auditor_outcomes_report.py`: **6 passed, 1 failed** — `test_given_pdf_renderer_failure_when_exported_then_503_not_cached_never_false_success_and_retry_can_succeed` fails on `list_pdf_exports` ordering (`exports[-1]` is `failed` instead of `succeeded`). This failure reproduces identically on the untouched baseline before U4 edits, is in U5 PDF export listing (another Unit's scope), and no U4 code path is involved. Not modified per U4 boundary; recorded for U5/owner.
- Scoped quality checks on the three changed Python files:
  - `python -m ruff check services/research-runtime/app/adapters/u4_skeleton.py services/research-runtime/tests/unit/test_u4_evidence_auditor.py services/research-runtime/tests/bdd/test_u4_auditor_contract.py` → **All checks passed!**
  - `python -m black --check ...` → **3 files would be left unchanged** (host Python 3.11 target-version warning only; config remains py312).
  - `python -m mypy --config-file services/research-runtime/pyproject.toml services/research-runtime/app/adapters/u4_skeleton.py` → **Success: no issues found in 1 source file**.
- Record sensors: traceability and required-sections sensor runs recorded separately via engine sensor commands; traceability JSONs cover every upstream ID with existing workspace-relative file targets or on-row N/A handoffs.

## Tests Written but Not Executed

- Python 3.12 runtime verification: not executed because only Python 3.11.9 is installed on this host while package metadata/Black target remain 3.12; all tests ran on Python 3.11.9. Build and Test must rerun under Python 3.12 with PostgreSQL reachable.
- Full assembled suite with `--cov=services/research-runtime/app --cov-fail-under=80`: not executed in this U4 scoped run (Build and Test owns the full-suite floor); U4 scoped coverage measured 98% on `u4_skeleton.py` and affected regressions passed 42 tests.
- Existing `tests/bdd/test_auditor_outcomes_report.py` full green: not achieved due to the pre-existing unrelated U5 PDF export ordering failure described above; 6/7 passed, failure unchanged from baseline.
- TypeScript/frontend tests and `u1-shell` 150 KB gzip gate: not rerun because U4 changed no TypeScript/frontend or bundle files; configs untouched.
- Live provider/web/PDF checks: deliberately not run (tests are keyless/network-free).

## Deviations / Notes

- U4 scope respected: only `app/adapters/u4_skeleton.py` and the two U4-named test files were changed; shared `outcomes.py`, `payloads.py`, `orchestrator/service.py`, and `repositories.py` were read-only and unchanged.
- BDD scenarios were authored and executed with the U4 unit tests as the acceptance gate for this deepening; all pass. No test was skipped, xfailed, or weakened.
- Pre-existing unrelated baseline failure in `tests/bdd/test_auditor_outcomes_report.py` (U5 PDF export list ordering) is documented above and left untouched for the U5 owner; U4's own existing Auditor/outcome tests pass.
- Host Python is 3.11.9 (Black emits a target-version warning but checks cleanly); package metadata and targets remain Python ≥3.12 as approved.
