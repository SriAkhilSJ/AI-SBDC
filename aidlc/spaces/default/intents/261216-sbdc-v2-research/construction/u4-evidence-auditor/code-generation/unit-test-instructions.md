# Unit Test Instructions — u4-evidence-auditor

## Testing Contract and Scope

- **Methodology / ordering:** BDD from the team Testing Contract — behavior scenarios first, then implementation those scenarios describe, then run the suite. Scenarios use Given/When/Then structure in pytest names/docstrings and carry AC/FR/NFR/BR IDs.
- **Strategy:** Standard — five to eight unit tests per logical component plus key-boundary integration/BDD scenarios, reinforced with provenance/integrity, classification, bounded-cycle, outcome-precedence, deletion-partial-failure, and isolation coverage.
- **Scope floor:** MVP >=80% line coverage for `services/research-runtime/app` via pytest-cov; CI/Build and Test enforces it on the full suite of the assembled project. A U4 unit-scoped run does not judge the whole-package floor; thresholds are never lowered, skipped, or bypassed.
- **Determinism:** tests are network-free and need no provider/API keys. U4 tests use the real Harness/PostgreSQL, U3 `EvidenceRegistry`/repositories, and deterministic fake clock; existing deterministic external doubles are used only when a test advances runtime. No live provider/web/PDF calls.
- **U4 scope:** embedded module in `services/research-runtime/` (`app/adapters/u4_skeleton.py` plus existing `AuditRepository`/outcome/payload helpers); no new frontend/TypeScript or separate service.

## BDD-First Enforcement and Traceability

- **Scenarios:** `services/research-runtime/tests/bdd/test_u4_auditor_contract.py` contains 7 Given/When/Then scenarios covering completed outcome, <10 traceable sources, missing mandatory capability, provenance failure + max two cycles/no third, classifiable gaps after cycles -> CWL never verified, blocked/conflict limitations -> CWL, and run-scoped idempotent U4 deletion. Scenarios were authored as the behavior contract before finalizing the slice and all run green; no skip/xfail or weakened expectation.
- **Traceability:** every U4 BDD/unit test names its AC/FR/NFR/BR IDs in its docstring/module header, aligned with `functional-design/traceability.json`, `nfr-requirements/traceability.json`, `nfr-design/traceability.json`, `infrastructure-design/traceability.json`, and `code-generation/traceability.json`.
- **Real behavior:** claim evaluation, finding/cycle persistence, classification/outcome logic, and deletion run real application code and PostgreSQL; monkeypatch is used only to inject a `delete_findings` infrastructure failure in the dedicated partial-failure/retry unit test. No in-memory fallback.

## Prerequisites (one-time local/CI setup)

- Python 3.12+ (host verification ran on Python 3.11.9; Black target remains py312) and `pip`; from workspace root install dependencies if needed: `python -m pip install -r services/research-runtime/requirements-dev.txt` (or `-e "services/research-runtime[dev]"`).
- Local PostgreSQL 16+ reachable at the test database URL; for the shared local verification cluster use env `SBDC_TEST_DATABASE_URL=postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test` (ephemeral test-only credential; no production/provider secrets).
- Test-only configuration injected by fixtures: generated `SBDC_CURSOR_SECRET` with >=32 random bytes, test `SBDC_DATABASE_URL`, deterministic fake clock/jitter, and provider/web/PDF doubles. No `.env` file or real credentials required/committed.
- Existing test runner/config (`services/research-runtime/pyproject.toml`, `tests/conftest.py`) already exists; no new test dependency/config added by U4.

## Exact Run Commands (run as written from the workspace root; set `SBDC_TEST_DATABASE_URL` for the shared PostgreSQL)

- **Test runner readiness / minimal collection smoke**:
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_runner_smoke.py -q`
- **U4 unit tests (expected 5 passed):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_u4_evidence_auditor.py -q`
- **U4 BDD scenarios (expected 7 passed):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_u4_auditor_contract.py -q`
- **U4 unit-scoped combined suite (Build and Test executes as recorded; expected 12 passed: 7 BDD + 5 unit):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_u4_auditor_contract.py services/research-runtime/tests/unit/test_u4_evidence_auditor.py -q`
- **Affected existing U1/U2 auditor/outcome/planning/deletion regression checks:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_auditor.py services/research-runtime/tests/bdd/test_u2_director_approval.py services/research-runtime/tests/unit/test_u2_planner.py services/research-runtime/tests/bdd/test_deletion_privacy.py services/research-runtime/tests/integration/test_deletion_ports.py -q` (expected 42 passed)
- **U4 scoped coverage measurement (combined with existing Auditor unit tests; expected 21 passed and `app/adapters/u4_skeleton.py` 98% line coverage):**
  run from `services/research-runtime/`: `python -m pytest -c pyproject.toml tests/unit/test_u4_evidence_auditor.py tests/bdd/test_u4_auditor_contract.py tests/unit/test_auditor.py --cov=app.adapters.u4_skeleton --cov-report=term-missing -q`
- **U4 scoped lint/format/typecheck (changed U4 Python files only):**
  - `python -m ruff check services/research-runtime/app/adapters/u4_skeleton.py services/research-runtime/tests/unit/test_u4_evidence_auditor.py services/research-runtime/tests/bdd/test_u4_auditor_contract.py`
  - `python -m black --check services/research-runtime/app/adapters/u4_skeleton.py services/research-runtime/tests/unit/test_u4_evidence_auditor.py services/research-runtime/tests/bdd/test_u4_auditor_contract.py`
  - `python -m mypy --config-file services/research-runtime/pyproject.toml services/research-runtime/app/adapters/u4_skeleton.py`
- **Existing PostgreSQL migration/startup readiness check:** covered by existing U1 migration runner/fixtures and affected integration tests; U4 adds no migration because `migrations/0001_initial.sql` already defines `audit_finding` (cycle CHECK 0..2) and `rework_cycle` (cycle_number CHECK 1..2, unique `(run_id, cycle_number)`).
- **Full-suite coverage floor (Build and Test, not part of U4 unit-scoped command):** Build and Test runs the assembled project full suite with `--cov=services/research-runtime/app --cov-fail-under=80`; U4 does not add an unscoped full-suite command. If a unit-scoped run exits non-zero solely on full-package coverage threshold with all selected tests passing, record it as a floor check, not a failed test; Build and Test checks the floor on the full suite.

## Expected Coverage Targets

- `services/research-runtime/app` >=80% line coverage via pytest-cov (`--cov=services/research-runtime/app --cov-fail-under=80`), enforced by Build and Test on full suite and CI `python-runtime` job; U4 module measured 98% line coverage under combined U4+Auditor unit/BDD tests. Never alter `fail_under`, `--cov-fail-under`, excluded paths, or test selection to make a step pass.
- U4 tests exercise happy paths and error/edge cases: all four issue types, verification-status mismatch, never-verified classification, traceable distinct source counting excluding untraceable/duplicate rows, all four outcome criteria/precedence including technical failure -> FAILED and missing capability -> STOPPED, max-two cycles/third-cycle refusal, classifiable gaps -> CWL, conflicts/limitations -> CWL, deletion partial failure/safe error/retry/idempotent/run isolation, deterministic no-network/no-key tests.

## Test Organization and Volume

- **U4 BDD (`tests/bdd/test_u4_auditor_contract.py`):** 7 Given/When/Then scenarios on real Harness/PostgreSQL covering supported COMPLETED, untraceable source count STOPPED, missing capability STOPPED, provenance failure max-two-cycles/STOPPED/never-verified, classifiable gaps CWL/never-verified, blocked/conflict limitations CWL, and run-scoped deletion isolation/idempotency.
- **U4 unit (`tests/unit/test_u4_evidence_auditor.py`):** 5 deterministic unit tests covering outcome criteria/precedence, traceable source count, verification mismatch/classification downgrade, repository refusal of cycle 3, and deletion partial failure/retry convergence.
- **Existing suites remain green:** affected U1/U2 regression set passed 42 tests; existing `tests/bdd/test_auditor_outcomes_report.py` had 6 passed and 1 pre-existing unrelated failure in a U5 PDF export list-ordering assertion (reproduces at baseline before U4 edits; not caused by U4 and outside U4 scope).
- **Volume:** Standard strategy satisfied by 7 BDD scenarios + 5 unit tests (12 new U4 tests) plus existing Auditor/outcome/deletion coverage.

## Mocking / Stubbing Guidance

- Replace no U4 internal logic for production-path assertions: use real PostgreSQL, `AuditRepository`, `EvidenceRegistry`, `U3Workers` read ports, `EventSink`, and fake clock. Targeted monkeypatch on `AuditRepository.delete_findings` is allowed only to inject an infrastructure failure for deletion partial-failure/retry coverage.
- Deterministic fixtures seed evidence/claims/worker executions directly through repositories/registry and fixed clock; no real sleeps/network/live keys.
- Use generated test-only sentinel exception text (`SENTINEL-U4-DELETE`) for redaction assertion; never real credentials.

## Test Data Management

- Use local PostgreSQL schema/database from existing fixtures; unique run capabilities / deterministic seeded IDs per test; fixtures truncate tables between tests; no reliance on leftover rows.
- For run isolation, seed a second terminal run row directly through `RunRepository.create_run` (single-active-run unique index avoids two active runs) with deterministic ID; evidence/claims/findings/cycles are seeded for both runs and deletion assertions verify only target run's U4 rows are removed.
- Assert persisted rows/events/classifications/safe error text; no randomized/unseeded data, no live network, no browser storage.

## Failure Diagnostics and Guardrails

- Tests assert safe `DeletionResult`/error strings and absence of seeded sentinel exception text; seeded BDD event payload checks assert canonical latest event fields and count bounded `auditor_rework` events.
- If a test exposes a design/contract gap, do not weaken/skip tests or lower thresholds; surface the gap in summary/review and follow the approved governance path. Never mark scenarios skipped/xfail or reduce coverage to pass.
