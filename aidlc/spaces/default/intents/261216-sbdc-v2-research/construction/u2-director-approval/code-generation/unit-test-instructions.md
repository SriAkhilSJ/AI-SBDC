# Unit Test Instructions — u2-director-approval

## Testing Contract and Scope

- **Methodology / ordering:** BDD from the team Testing Contract — write behavior scenarios first, then implement the code those scenarios describe, then run the suite. Scenarios use Given/When/Then structure in pytest test names/docstrings and carry the AC/FR/NFR/BR IDs they exercise.
- **Strategy:** Standard — five to eight unit tests per logical component plus key-boundary integration/BDD scenarios, reinforced with security/redaction, restart, concurrency, deletion, and idempotency coverage.
- **Scope floor:** MVP >=80% line coverage for `services/research-runtime/app` via pytest-cov; CI/Build and Test enforces it on the full suite of the assembled project. A U2 unit-scoped run does not judge the whole-package floor; thresholds are never lowered, skipped, or bypassed.
- **Determinism:** tests are network-free and need no provider/API keys. Only the external LLM boundary (`ProviderGateway`) is replaced by deterministic doubles; U2 planning/approval use cases, U1 orchestration, repository adapters, and PostgreSQL are real. Local PostgreSQL (ephemeral test DB/schema) is the only external dependency.
- **U2 scope:** embedded module in `services/research-runtime/`; no new frontend/TypeScript or separate service. U1 TypeScript/bundle gates remain their own existing checks.

## BDD-First Enforcement and Traceability

- **Scenarios before code:** Step 2 writes executable U2 BDD scenarios in `services/research-runtime/tests/bdd/test_u2_director_approval.py` and runs them to record a genuine failing baseline (failure from missing behavior, not import/syntax/skip) before Step 3 implementation. Then the feature slice is implemented, scenarios run green, and refactoring happens with scenarios green. Do not back-fill or skip scenarios.
- **Traceability:** each U2 BDD/unit test names the AC/FR/NFR/BR IDs it exercises in its docstring/test ID (e.g., `AC1.3.1`, `AC1.5.4`, `FR3`, `NFR2.7`, `NFR1.8`, `BR1.2`, `BR2.3`, `BR3.1`), aligned with `functional-design/traceability.json`, `nfr-requirements/traceability.json`, `nfr-design/traceability.json`, and final `code-generation/traceability.json`.
- **Real behavior with deterministic external double:** dynamic planning/validation, atomic transaction persistence, approval/rejection/retry, resume recovery, and deletion use real application code and PostgreSQL. No mocked repositories/state machine/checkpoint persistence; no in-memory-only fallback.

## Prerequisites (one-time local/CI setup)

- Python 3.12+ and `pip`; from workspace root install dependencies if needed: `python -m pip install -r services/research-runtime/requirements-dev.txt` (or `-e "services/research-runtime[dev]"`).
- Local PostgreSQL 16+ reachable at the test database URL injected by `services/research-runtime/tests/conftest.py` (ephemeral test-only credential; no production/provider secrets).
- Test-only configuration injected by fixtures: generated `SBDC_CURSOR_SECRET` with >=32 random bytes, test `SBDC_DATABASE_URL`, deterministic fake clock/jitter, and provider/web/PDF doubles. No `.env` file or real credentials are required/committed.
- Existing test runner/config (`services/research-runtime/pyproject.toml`, `tests/conftest.py`) already exists from U1; no new test dependency/config is added for U2.

## Exact Run Commands (run as written from the workspace root)

- **Test runner readiness / minimal collection smoke** (must succeed before the first scenario cycle):
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_runner_smoke.py -q`
- **U2 baseline check (existing U1 planning/approval scenarios regression)**:
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_planning_approval.py -q`
- **Run U2 BDD behavior scenarios while developing the slice**:
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_u2_director_approval.py -q`
- **Run U2 unit tests**:
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_u2_planner.py -q`
- **U2 unit-scoped combined suite (Build and Test executes as recorded)**:
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_u2_director_approval.py services/research-runtime/tests/unit/test_u2_planner.py -q`
- **Affected existing U1 planning/approval/retry/deletion/restart regression checks (scoped file paths for the refactored planning service)**:
  - `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_planning_approval.py services/research-runtime/tests/bdd/test_restart_idempotency.py services/research-runtime/tests/bdd/test_deletion_privacy.py -q`
  - `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/integration/test_postgres_repositories.py services/research-runtime/tests/integration/test_deletion_ports.py services/research-runtime/tests/integration/test_restart_recovery.py -q`
- **U2 scoped lint/format/typecheck (changed U2 Python files only)**:
  - `python -m ruff check services/research-runtime/app/adapters/u2_skeleton.py services/research-runtime/app/orchestrator/service.py services/research-runtime/app/orchestrator/gateway.py services/research-runtime/app/runtime.py services/research-runtime/tests/bdd/test_u2_director_approval.py services/research-runtime/tests/unit/test_u2_planner.py`
  - `python -m black --check services/research-runtime/app/adapters/u2_skeleton.py services/research-runtime/app/orchestrator/service.py services/research-runtime/app/orchestrator/gateway.py services/research-runtime/app/runtime.py services/research-runtime/tests/bdd/test_u2_director_approval.py services/research-runtime/tests/unit/test_u2_planner.py`
  - `python -m mypy --config-file services/research-runtime/pyproject.toml services/research-runtime/app/adapters/u2_skeleton.py services/research-runtime/app/orchestrator/service.py services/research-runtime/app/orchestrator/gateway.py services/research-runtime/app/runtime.py`
- **Existing PostgreSQL migration/startup readiness check:** covered by existing U1 migration runner/fixtures and affected integration tests above (`tests/integration/test_postgres_repositories.py`, `tests/integration/test_checkpoint_persistence.py`); U2 adds no migration file because `migrations/0001_initial.sql` already enforces `research_plan(run_id) UNIQUE` and `plan_task(plan_id, sequence) UNIQUE`. Build and Test independently runs the full suite on Python 3.12+, verifies migrations/restart recovery, and reproduces >=80% coverage.
- **Full-suite coverage floor (Build and Test, not part of U2 unit-scoped command):** Build and Test runs the assembled project full suite with `--cov=services/research-runtime/app --cov-fail-under=80`; U2 does not add an unscoped full-suite command to this file. Per Testing Contract, if any unit-scoped run exits non-zero solely on the full-package coverage threshold with every selected test passing, record that as a floor check, not a failed test; Build and Test checks the floor on the full suite.

## Expected Coverage Targets

- `services/research-runtime/app` >=80% line coverage via pytest-cov (`--cov=services/research-runtime/app --cov-fail-under=80`), enforced by Build and Test on full suite and CI `python-runtime` job; U2 modules/tests must contribute coverage of new validation/resume/rollback/retry/deletion branches. Never alter `fail_under`, `--cov-fail-under`, excluded paths, or test selection to make a step pass.
- U2 tests exercise happy paths and error/edge cases: plan validation bounds (0/13 tasks, missing/P1 capability, empty/whitespace/over-limit title/description, extra fields, non-JSON), prompt data minimization/no secrets, shared transaction rollback on late failure, committed-plan resume without re-planning/plan_failed, duplicate/concurrent approval-rejection serialization and plan_version precedence, linked retry/deletion-pending/active-run semantics, deletion partial failure/retry, safe logs/errors/events exact C-01/S-02 payloads and redaction, deterministic no-network/no-key tests.

## Test Organization and Volume

- **U2 BDD scenarios (`services/research-runtime/tests/bdd/test_u2_director_approval.py`):** 7 Given/When/Then scenarios on the real Harness/PostgreSQL + deterministic provider doubles covering valid 12-task dynamic plan and no pre-approval work; invalid output variants -> failed/plan_failed/no rows; shared transaction rollback on EventSink failure; committed-plan resume exactly once/no provider re-call; concurrent approve vs reject single decision; retry eligibility/deletion-pending/active-run conflict; exact C-01/S-02 PlanPayload/ApprovalPayload/PlanningFailedPayload and no raw secrets/log leakage.
- **U2 unit tests (`services/research-runtime/tests/unit/test_u2_planner.py`):** 12 deterministic unit tests — original 8 covering validation boundary/exact limits, capability/P1/extra-field rejection, trim/sequence/strict models, prompt minimization with sentinel secrets, deleteByRun partial failure/success wrapper, approval/retry contract helper behavior, plus 4 added verification tests covering committed-plan shape validation, cross-run plan/deletion isolation, 20-iteration plan validation+persistence p95 ≤200 ms with U2 histogram samples, and 20+ iteration local approve/stale/read/retry/reject p95 ≤500 ms with U2 counters/histograms recorded.
- **Existing U1 suites remain green (not duplicated as U2 commands beyond scoped affected regression checks):** `tests/bdd/test_planning_approval.py` and related planning/approval/restart/deletion integration tests must continue passing; full suite run by Build and Test must remain >=80% coverage.
- **Volume:** Standard strategy satisfied by 7 BDD scenarios + 12 unit tests (19 total) for U2 components/boundaries, plus existing U1 component tests.

## Mocking / Stubbing Guidance

- Replace only external LLM boundary (`ProviderGateway`) with deterministic doubles in tests; use local PostgreSQL and real U2/U1 logic (planning validation, transactions, repositories, API routes, events). Do not mock PostgreSQL/repositories/orchestration/state machine for production-path assertions; targeted repository monkeypatches are allowed only to simulate infrastructure failure (e.g., EventSink failure or deleteByRun failure) in dedicated failure-path tests.
- Deterministic doubles simulate valid 12-task plan, missing capability, P1 capability, 0/13 tasks, empty/whitespace/over-limit title/description, extra unknown fields, non-JSON output, provider error/timeout/rate limit; no real sleeps/network/live provider keys.
- Use generated test-only sentinel values (capability, cursor, API key, raw input, prompt text) for redaction/prompt-minimization assertions; never use real credentials or production-like secrets.

## Test Data Management

- Use local ephemeral PostgreSQL schema/database from existing fixtures; unique run capabilities per test; fixtures clean up rows between tests; never rely on data left by another test.
- For resume/rollback scenarios, seed deterministic `ResearchRun`/`ResearchPlan`/`PlanTask` rows through repositories/transactions to simulate a committed plan with run still `planning` or a failed mid-transaction write; use deterministic timestamps/IDs/monotonic clock from fixtures.
- Assert persisted rows/events/checkpoints and safe error envelopes; do not assert implementation internals except targeted failure-injection hooks. No randomized/unseeded data, no live network, no browser storage needed by U2.

## Failure Diagnostics and Guardrails

- Tests assert safe V2 error envelopes/status codes/allowlisted codes and recovery actions, not raw exception strings; seeded log/error/event capture asserts allowlisted fields and zero sentinel leakage (contract-required `plan_ready` PlanPayload fields permitted only in event stream).
- If a test exposes a design/contract gap, do not weaken/skip tests or lower thresholds; surface the gap in the review/summary and follow the approved governance path. Never mark scenarios skipped/xfail or reduce coverage to pass.
