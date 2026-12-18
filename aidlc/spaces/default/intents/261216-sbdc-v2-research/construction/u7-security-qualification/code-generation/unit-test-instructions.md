# Unit Test Instructions - u7-security-qualification

## Testing Contract and Scope

- **Methodology / ordering:** BDD from the team Testing Contract - write behavior/qualification scenarios first, then implement the harness/CI artifacts those scenarios describe, then run the suite. Tests use Given/When/Then wording in docstrings and carry the AT/AC/FR/NFR/BR IDs they exercise.
- **Strategy:** Standard - five to eight tests per logical component plus boundary/security/integration/E2E coverage; U7 provides integrated deterministic qualification across U1-U6 (AT-01..AT-10, negative security/auth/validation/tool-permission/redaction, repository-port isolation, restart/resume/deletion, static CI/env/secret checks).
- **Scope floor:** MVP >=80% line coverage for `services/research-runtime/app` via pytest-cov, enforced by CI `python-runtime` on the full suite; U7's own unit-scoped run is a qualification/regression gate and does not lower or replace the package floor.
- **Determinism:** tests are network-free and need no provider/API keys. Only external boundaries (`ProviderGateway`, public web transport/fetch, PDF renderer, clock) use deterministic doubles; runtime/API/orchestrator/repositories/LangGraph/PostgreSQL are real. Local PostgreSQL (shared test DB + isolated fixture schema) is the only external dependency.
- **U7 scope:** packaging/qualification only. No runtime application/domain source, migrations, env variable, dependency, frontend/UI source, other Unit record, `aidlc-state.md`, or git history/remote is modified.

## BDD-First Enforcement and Traceability

- **Scenario ordering:** qualification scenarios are organized by acceptance/security rule (AT-01..AT-10, unauthorized/negative, deletion across restart, static CI/env/tool checks) before finalizing CI/packaging artifacts; assertions must fail on real behavior rather than skip/xfail required behavior.
- **Traceability:** each test names its AT/AC/FR/NFR/BR IDs; `code-generation/traceability.json` maps AC4.3.1-AC4.3.4, AC4.6.1-AC4.6.3, NFR1.30-NFR1.32, NFR2.30, NFR3.30, NFR4.30, NFR5.30, NFR7.30, NFR8.30-NFR8.32, and BR8.1-BR8.8 to existing U7 test/CI/doc files.
- **Honest outcomes:** where current runtime intentionally yields `completed_with_limitations` (classified unsupported claims, blocked source limitation), tests assert that limitation-honest outcome and four-section/notice content instead of forcing `completed` or faking a pass.

## Prerequisites (one-time local/CI setup)

- Python 3.12+ and `pip` (CI uses Python 3.12; the local verification host used Python 3.11.9 with the shared PostgreSQL 17 instance, caveat recorded in `code-summary.md`).
- Install pinned runtime/dev dependencies from workspace root:
  `python -m pip install -r services/research-runtime/requirements-dev.txt`
- Local PostgreSQL 16+ reachable at `SBDC_TEST_DATABASE_URL` (qualification used `postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test`; fixture default is port 5432 `sbdc_v2_test`). The fixture creates an isolated schema, applies forward-only SQL migrations + LangGraph `PostgresSaver` schema, and truncates tables per test.
- Test-only configuration injected by fixtures: generated `SBDC_CURSOR_SECRET` >=32 random bytes, test `SBDC_DATABASE_URL`, deterministic fake clock/jitter, deterministic provider/web/PDF doubles. No `.env`, provider key, or live credential is required or committed.
- No new U7 dependency or config is added; existing `pyproject.toml`, `requirements*.txt`, and `tests/conftest.py` are used unchanged.

## Exact Run Commands (run as written from the workspace root)

- **Test runner readiness / minimal collection smoke:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_runner_smoke.py -q`
- **U7 deterministic AT-01..AT-10 qualification tests:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/qualification/test_at01_at10_qualification.py -q`
- **U7 static security/env/config/CI/tool-permission tests:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/qualification/test_security_config_ci_static.py -q`
- **U7 unit-scoped combined qualification suite (Build and Test executes as recorded):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/qualification -q`
  (Set `$env:SBDC_TEST_DATABASE_URL = "postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test"` for the shared local PostgreSQL 17 instance.)
- **Existing U1 E2E regression (recorded walking-skeleton verification command):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/e2e/test_u1_walking_skeleton_e2e.py -q`
- **Existing U2 BDD regression:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_u2_director_approval.py -q`
- **Full Python suite with coverage floor (CI-equivalent):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests --cov=services/research-runtime/app --cov-report=term-missing --cov-fail-under=80 -q`
- **Python lint/format/typecheck on changed U7 test files:**
  - `python -m ruff check services/research-runtime/tests/qualification`
  - `python -m black --check services/research-runtime/tests/qualification`
  - `python -m mypy --config-file services/research-runtime/pyproject.toml services/research-runtime/app` (CI strict typecheck target; U7 changes add no app source)
- **CI workflow static checks:** exercised by `test_security_config_ci_static.py`; no live workflow dispatch or network call is run from qualification.

## Expected Coverage Targets

- `services/research-runtime/app` >=80% line coverage via pytest-cov (`--cov=app --cov-fail-under=80` in CI), enforced on the full suite; U7 adds no application lines to cover but exercises integrated paths across U1-U5. Never alter `fail_under`, `--cov-fail-under`, excluded paths, or test selection to make a step pass.
- U7 tests cover happy paths and error/edge cases: AT-01..AT-10; missing/malformed/unknown capabilities; empty/missing-place/unknown-field/malformed-JSON/bad-idempotency-key validation; allowlisted log fields/no secret/raw-input/Traceback leakage; blocked unsafe URL schemes/userinfo/fragment/ports/private/metadata/CGNAT targets/private DNS/redirect-to-private; concurrent create admission; cross-run port isolation; restart recovery without duplicate work; deletion across restart/tombstone replay.
- CI gates enforce coverage, Ruff/Black/mypy strict, changed-package TS `typecheck`/`test:coverage`/`format:check`/`lint` fail-closed, and `u1-shell` 150 KB gzip budget.

## Test Organization and Volume

- **Runtime qualification (`services/research-runtime/tests/qualification/test_at01_at10_qualification.py`):** 15 tests - AT-01 E2E workflow/report/PDF/SSE/deletion; AT-02 non-hardcoded cross-sector plans; AT-03 no pre-approval/rejection work; AT-04 restart approval/resume; AT-05 concurrent admission + repository-port isolation; AT-06 evidence provenance; AT-07 bounded two-cycle rework; AT-08 four-section classification; AT-09 keyless deterministic repeatability/no live transport; AT-10 blocked redirect limitation; AT-10 permanent outage honest stop; unauthorized/validation/redaction negatives; deletion across restart/tombstone.
- **Static security/config/CI (`test_security_config_ci_static.py`):** 16 test cases - workflow structure/no-secrets, env templates/ignore/tracked hygiene, runtime source/route scan, 11 parameterized unsafe/private URL tool-permission cases, private DNS/redirect-to-private case, and TS gate/bundle-budget script check = 16. Combined with 13 runtime tests = 29 total collected qualification tests.
- **Existing U1/U2/U3-U5 suites:** remain owned by their Units and run in full CI suite; U1 E2E and U2 BDD regression commands above confirm no regressions from U7.

## Mocking / Stubbing Guidance

- Replace only external boundaries: ProviderGateway (deterministic `ScriptedProvider`/test-local `AllClassificationsProvider`), public-web transport/fetch (`ScriptedWebTransport`, `WebTransportError`, `RawFetchResponse`), PDF renderer (`DeterministicPdfRenderer`), and clock (`FakeClock`). Internal orchestration, state machine, idempotency, repositories, LangGraph/PostgreSQL checkpointer, evidence integrity, Auditor rules, and report composer remain real.
- Patch live transport methods only to prove they are NOT called in AT-09 (`HttpProviderTransport.complete`, `HttpPdfRenderer.render` raise `AssertionError`). Do not mock internal runtime modules to make AT tests pass.
- Static tests read repository files/git state and call real `ResearchTooling` with a deterministic transport/resolver; no network/sleeps/real keys.

## Test Data Management

- Shared PostgreSQL test database with session-scoped unique schema created/migrated via `apply_migrations(include_checkpointer=True)` and dropped after session; per-test `TRUNCATE ... RESTART IDENTITY CASCADE`; no reliance on leftover data.
- Deterministic inputs: fixed unfamiliar idea/place, second-sector payload, deterministic provider plans/claims, fake clock, generated test-only cursor secret from fixtures, sentinel secret in base settings; no random IDs asserted as literals; no live network state.
- Cleanup via authorized delete in AT-01/AT-09/isolation tests; fixture truncates rows between tests; no production data or credentials used.

## Failure Diagnostics and Guardrails

- Assert safe error envelopes/status codes/allowlisted codes, not raw exception text; capture logs via `SafeLogger` stream and assert allowlisted keys/no sentinel leakage; error responses must not echo raw input/capability/traceback.
- If a test exposes a runtime issue, do not weaken the assertion or patch runtime source in U7; report/fix with owning Unit or record honest caveat where path is owned elsewhere (U6 UI, U5 live Vercel PDF endpoint). Never mark required tests skipped/xfail or lower thresholds.
- Local host Python 3.11.9 vs CI Python 3.12 caveat and shared PostgreSQL port 55432 override are recorded in `code-summary.md`; CI uses Python 3.12 and ephemeral PostgreSQL 17 service on port 5432.
