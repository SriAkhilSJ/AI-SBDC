# Unit Test Instructions — u3-research-workers-evidence

## Testing Contract and Scope

- **Methodology / ordering:** BDD from the team Testing Contract — write behavior scenarios first, then implement the code those scenarios describe, then run the suite. Scenarios use Given/When/Then structure in pytest test names/docstrings and carry the AC/FR/NFR/BR IDs they exercise.
- **Strategy:** Standard — five to eight unit tests per logical component plus key-boundary integration/BDD scenarios, reinforced with security/redaction, URL/SSRF/DNS-rebinding, provenance/dedup/independence/conflict, rework, resume/revocation, deletion, and determinism coverage.
- **Scope floor:** MVP ≥80% line coverage for `services/research-runtime/app` via pytest-cov; existing CI and Build and Test enforce the whole-app floor on the full suite. A U3 unit-scoped run does not judge the whole-package floor; thresholds are never lowered, skipped, or bypassed.
- **Determinism:** tests are network-free and need no provider/API keys. Only external LLM (`ProviderGateway`) and public-web (`WebTransport`) boundaries are replaced by deterministic doubles; U3 worker/tooling/evidence/claim logic, repositories, U1 orchestration, and PostgreSQL are real. `SBDC_WEB_TRANSPORT` stays fail-closed `unavailable`. Local PostgreSQL (test DB/schema) is the only external dependency.
- **U3 scope:** embedded module in `services/research-runtime/`; no new frontend/TypeScript or separate service. Existing TypeScript/bundle gates remain their own checks.

## BDD-First Enforcement and Traceability

- **Scenarios before code:** Step 2 writes executable U3 BDD scenarios in `services/research-runtime/tests/bdd/test_u3_research_workers_evidence.py` and runs them to record a genuine failing baseline (failure from missing behavior, not import/syntax/skip) before Step 3 implementation. Then the feature slice is implemented, scenarios run green, and refactoring happens with scenarios green. Do not back-fill or skip scenarios.
- **Traceability:** each U3 BDD/unit test names the AC/FR/NFR/BR IDs it exercises in its docstring/test ID, aligned with `functional-design/traceability.json`, `nfr-requirements/traceability.json`, `nfr-design/traceability.json`, and final `code-generation/traceability.json`.
- **Real behavior with deterministic external doubles:** worker dispatch, tool invocation lifecycle/reuse, evidence/claim persistence, rework, resume/revocation, and deletion use real application code and PostgreSQL. No mocked repositories/state machine/checkpoint persistence; no in-memory-only fallback.

## Prerequisites (one-time local/CI setup)

- Python 3.12+ (host may be 3.11; package metadata target remains ≥3.12) and `pip`; dependencies already pinned in `services/research-runtime/requirements*.txt`.
- Local PostgreSQL reachable at the test database URL injected by `services/research-runtime/tests/conftest.py`; local verification uses the shared temp PostgreSQL 17 at `127.0.0.1:55432` database `sbdc_v2_test` via `SBDC_TEST_DATABASE_URL` (test-only credential; no production/provider secrets).
- Test-only configuration injected by fixtures: generated `SBDC_CURSOR_SECRET` ≥32 random bytes, test `SBDC_DATABASE_URL`, deterministic fake clock/jitter, ProviderGateway/WebTransport doubles. No `.env` file or real credentials required/committed.
- Existing test runner/config (`services/research-runtime/pyproject.toml`, `tests/conftest.py`) already exists; no new test dependency/config is added for U3.

## Exact Run Commands (run as written from the workspace root)

Set test database URL once in the shell:
`$env:SBDC_TEST_DATABASE_URL="postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test"`

- **Test runner readiness / minimal collection smoke** (must succeed before the first scenario cycle):
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_runner_smoke.py -q`
- **U3 baseline existing tests (before changes):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_research_tools_evidence.py services/research-runtime/tests/unit/test_evidence_registry.py services/research-runtime/tests/unit/test_research_tooling.py services/research-runtime/tests/unit/test_provider_gateway.py -q`
- **Run U3 new BDD behavior scenarios while developing the slice:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_u3_research_workers_evidence.py -q`
- **Run U3 new unit tests:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_u3_deepening.py -q`
- **U3 unit-scoped combined suite (Build and Test executes as recorded):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_u3_research_workers_evidence.py services/research-runtime/tests/unit/test_u3_deepening.py services/research-runtime/tests/bdd/test_research_tools_evidence.py services/research-runtime/tests/unit/test_evidence_registry.py services/research-runtime/tests/unit/test_research_tooling.py services/research-runtime/tests/unit/test_provider_gateway.py -q`
- **Affected existing U1/U2 regressions (scoped file paths):**
  - `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_planning_approval.py services/research-runtime/tests/bdd/test_restart_idempotency.py services/research-runtime/tests/bdd/test_deletion_privacy.py services/research-runtime/tests/bdd/test_auditor_outcomes_report.py -q`
  - `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/integration/test_postgres_repositories.py services/research-runtime/tests/integration/test_deletion_ports.py services/research-runtime/tests/integration/test_restart_recovery.py -q`
- **U3 scoped lint/format/typecheck (changed U3 Python files only):**
  - `python -m ruff check services/research-runtime/app/adapters/u3_skeleton.py services/research-runtime/app/adapters/research_tooling.py services/research-runtime/tests/bdd/test_u3_research_workers_evidence.py services/research-runtime/tests/unit/test_u3_deepening.py`
  - `python -m black --check services/research-runtime/app/adapters/u3_skeleton.py services/research-runtime/app/adapters/research_tooling.py services/research-runtime/tests/bdd/test_u3_research_workers_evidence.py services/research-runtime/tests/unit/test_u3_deepening.py`
  - `python -m mypy --config-file services/research-runtime/pyproject.toml services/research-runtime/app/adapters/u3_skeleton.py services/research-runtime/app/adapters/research_tooling.py`
- **Full-suite coverage floor (Build and Test, not part of U3 unit-scoped command):** Build and Test runs the assembled full suite with `--cov=services/research-runtime/app --cov-fail-under=80` (and existing `.github/workflows/ci.yml` `python-runtime` runs repo-wide pytest with `--cov=app --cov-fail-under=80`). Per Testing Contract, if a unit-scoped run exits non-zero solely on the full-package coverage threshold with every selected test passing, record that as a floor check, not a failed test.

## Expected Coverage Targets

- `services/research-runtime/app` ≥80% line coverage via pytest-cov, enforced by Build and Test on full suite and existing CI; U3 modules/tests must contribute coverage of new classification/ranking/independence/conflict/canonical_url/reuse/transaction/guard/rework/deletion/benchmark branches. Never alter `fail_under`, `--cov-fail-under`, excluded paths, or test selection to make a step pass.
- U3 tests exercise happy paths and error/edge cases: URL policy/DNS-rebinding/redirects/untrusted content, worker tool lifecycle/reuse/error caching/atomic finalize/rollback/revocation, evidence provenance/dedup/independence/source_type/conflict/claim rules/rework aliases/idempotency, deletion partial failure/retry and isolation, allowlisted logs/safe errors/EventSink boundary, local demo p95 benchmarks with pinned fixtures, deterministic no-network/no-key tests.

## Test Organization and Volume

- **U3 new BDD scenarios (`services/research-runtime/tests/bdd/test_u3_research_workers_evidence.py`):** 6 Given/When/Then scenarios on real Harness/PostgreSQL + ProviderGateway/WebTransport doubles covering error ToolInvocation reuse; atomic execution finalize/rollback on EventSink failure; source_type classification/ranking + canonical final URL dedup/independence; canonical_url extraction independence; conflict_status registration flags/visibility; revocation guard + deletion partial failure/retry + rework aliases/idempotency.
- **U3 new unit tests (`services/research-runtime/tests/unit/test_u3_deepening.py`):** 8 deterministic tests covering classification/ranking matrix, independence resolution, conflict flags, ordered evidence reads/alias behavior, extract canonical_url/timeout validation, DNS resolved_addresses/private-block fetch, deletion savepoint/partial failure normalization, local demo p95 benchmarks (mixed valid/invalid/dedup/conflict ≥20; 12 evidence/60 claims ≥20 rounds), and rework idempotency/guard.
- **Existing U3/U1/U2 suites remain green (not duplicated as new tests):** `tests/bdd/test_research_tools_evidence.py`, `tests/unit/test_evidence_registry.py`, `tests/unit/test_research_tooling.py`, `tests/unit/test_provider_gateway.py`, and affected U1/U2 BDD/integration suites above; full suite run by Build and Test must remain ≥80% coverage.
- **Volume:** Standard strategy satisfied by 6 BDD scenarios + 8 unit tests (14 new) plus 74 existing U3 tests and U1/U2 suites.

## Mocking / Stubbing Guidance

- Replace only external LLM (`ProviderGateway`) and web (`WebTransport`) boundaries with deterministic doubles; use local PostgreSQL and real U3/U1 logic (tooling policy/extraction, worker dispatch, evidence/claim/rework, repositories, transactions, API routes, events). Do not mock PostgreSQL/repositories/orchestration for production-path assertions; targeted monkeypatches are allowed only to simulate infrastructure failure (EventSink failure, deletion category failure) in dedicated failure-path tests.
- Deterministic doubles simulate valid sources/submissions, invalid/malformed provider output, timeout/429/5xx/4xx/auth/unconfigured provider, blocked/private/DNS-rebound/redirect URLs, canonical link pages, prompt-injection content, conflicts/copies/syndication, restart crash points, rework decisions/failures, partial deletion. No real sleeps/network/keys; DNS-bound fetch tests use custom transports accepting `resolved_addresses`.
- Use generated test-only sentinel values (capability, cursor, API key, raw input, page injection, source excerpt) for redaction/limitation assertions; never use real credentials.

## Test Data Management

- Use local PostgreSQL schema/database from existing fixtures; unique run capabilities per test; fixtures clean up rows between tests; never rely on data left by another test.
- For reuse/resume/rollback mutating scenarios, use real Harness flows plus targeted failure-injection monkeypatches; deterministic timestamps/IDs/clock/jitter from fixtures; assertion of persisted rows/events/checkpoints and safe error envelopes, not private implementation details except targeted hooks. No randomized/unseeded data, no live network, no browser storage.

## Failure Diagnostics and Guardrails

- Tests assert safe V2 error envelopes/status codes/allowlisted codes and messages, not raw exception strings; seeded log/error/event capture asserts allowlisted fields and zero sentinel leakage (contract-required EvidencePayload/ToolPayload fields permitted only in authenticated EventSink/API payloads/read views).
- If a test exposes a design/contract gap, do not weaken/skip tests or lower thresholds; surface the gap in the review/summary and follow the governed path. Never mark scenarios skipped/xfail or reduce coverage to pass.
