# Unit Test Instructions — u1-research-skeleton

## Testing Contract and Scope

- **Methodology / ordering:** BDD from the team Testing Contract — write behavior scenarios first, then implement the code those scenarios describe, then run the suite. Scenarios use Given/When/Then structure in pytest test names/docstrings.
- **Strategy:** Standard — five to eight unit tests per logical component plus integration tests for key boundaries, reinforced with security, restart, deletion, and one end-to-end walking-skeleton test.
- **Scope floor:** MVP >=80% line coverage for `services/research-runtime/app` via pytest-cov; CI/Build and Test enforces it on the full suite; thresholds are never lowered, skipped, or bypassed to make a step pass.
- **Determinism:** tests are network-free and need no provider/API keys; external provider, public-web, and PDF-renderer boundaries use deterministic doubles; local PostgreSQL (ephemeral test database/schema) is the only external dependency. U1 adds no frontend/TypeScript source code, so existing TypeScript package tests/gates remain their own commands.

## BDD-First Enforcement and Traceability

- **Scenarios before code:** Step 3 of the plan writes the executable acceptance/BDD scenarios first and runs them to record a genuine failing baseline (failure from missing behavior, not import/syntax or skip) before implementing each slice. Then implementation proceeds until those scenarios pass green, followed by refactor with scenarios still green. Do not back-fill tests after implementation or mark scenarios skipped/xfail.
- **Traceability in tests:** every BDD/unit/integration/E2E test names the AC/FR/NFR/BR IDs it exercises in its test ID/docstring (e.g., `AC1.1.1`, `FR1`, `NFR4.1`, `BR1.1`), and the U1 test-to-rule map aligns with `functional-design/traceability.json` and the final `code-generation/traceability.json`. Tests that assert a requirement must not be weakened or deleted to make implementation pass.
- **Real walking skeleton:** internal orchestration, state transitions, persistence, approval, evidence validation/linking, Auditor decisions, and report composition are real code exercised against real local PostgreSQL; only external LLM provider, public web, and PDF renderer boundaries are replaced by deterministic doubles in tests. No in-memory-only production state or in-memory LangGraph checkpointer fallback is permitted.

## Focused Contract/Traceability Clarifications (Post-Review Gate)

No broad rebuild or test weakening was requested after the Code Generation review READY. The focused clarification pass documents: `ResearchRun.report_id` is an additive `contract_extensions.ResearchRun` projection from the U5-owned `Report.report_id` (present only after report composition for completed outcomes, removed with run deletion); BR1.4 returns `401 unauthorized_run` for missing/malformed/unknown/foreign capability or capability after completed deletion/tombstone purge, while a valid capability with deletion `in_progress`/`incomplete` returns `409 invalid_state` for non-delete operations per BR6.1; NFR7.1–NFR7.4 are defined once in `observability-requirements.md`.

**NFR R-02 explicit resolution (browser-storage authorization-secret exception):** logs/errors/non-public metadata redact full run IDs/cursors/raw input/prompts/evidence, while contract-required authenticated SSE payloads are permitted and never logged. Provider credentials and raw `Authorization` headers are prohibited from browser storage. The run capability is itself a 256-bit bearer authorization secret; U6's local history index intentionally stores the **actual bearer capability** (not a non-authorizing opaque reference) plus safe label/status metadata in same-origin persistent browser storage (for example `localStorage`) solely to reopen/reconcile that owner's runs. Persistent-storage risk is acknowledged (origin-access XSS/script can read and reuse the capability until cleanup) and controlled by: same-origin storage only; no provider credentials/raw Authorization headers; no third-party scripts/analytics/iframes with origin access; safe text rendering/no HTML injection; capability never in URL/query/history/referrer/cookies/DOM text/logs/telemetry/sample data; sent only as `Authorization: Bearer` to the configured runtime origin (never PDF Vercel/third party); entry removed only after successful `POST /runs/delete` 200. U6 owns browser-storage tests for persistence/reopen, deletion removal, no leakage, only-Authorization transmission, XSS-safe rendering, and the persistent-storage risk; U1 tests remain server-side redaction/auth/cookie/URL checks. These clarifications do not change U1 test expectations or coverage floors; all tests remain as specified above.

## Prerequisites (one-time local/CI setup)

- Python 3.12+ and `pip`; from the workspace root: `python -m pip install -r services/research-runtime/requirements-dev.txt` (or `python -m pip install -e "services/research-runtime[dev]"` once the package metadata exists).
- Local PostgreSQL 16+ reachable at `postgresql://sbdc_runtime:sbdc_test@127.0.0.1:5432/sbdc_v2_test` (ephemeral test-only credential; no production secrets). The test fixture creates/migrates an isolated schema for the test session and cleans up run/test rows per test.
- Test-only configuration is injected by fixtures: a generated `SBDC_CURSOR_SECRET` with >=32 random bytes, test `SBDC_DATABASE_URL`, deterministic fake clock/jitter, and provider/web/PDF doubles. No `.env` file or real provider credential is required or committed.

## Exact Run Commands (run as written from the workspace root)

- **Test runner readiness / minimal collection smoke** (must succeed before the first scenario cycle):
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_runner_smoke.py -q`
- **Run one BDD scenario file while developing a slice** (example; substitute the exact scenario path):
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_create_run_validation.py -q`
- **All BDD behavior scenarios:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd -q`
- **All unit tests:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit -q`
- **All integration tests (PostgreSQL + API/SSE/restart/deletion boundaries):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/integration -q`
- **Full U1 unit/integration/BDD suite with coverage floor:**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests --cov=services/research-runtime/app --cov-report=term-missing --cov-fail-under=80 -q`
  (Per Testing Contract, a unit-scoped run can exit non-zero solely on the full-package coverage threshold with every selected test passing; record that with the Unit test results as a floor check, not a failed test. Build and Test checks the floor on the full suite.)
- **U1 E2E walking-skeleton verification command (Construction Verification Command):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/e2e/test_u1_walking_skeleton_e2e.py -q`
  This runs the real deterministic end-to-end slice with local PostgreSQL and external doubles (create → validation → plan/approval → mandatory market/competitor research/evidence → Auditor bounded pass → terminal outcome/report or explicit stop/fail → durable SSE/replay → deletion/restart coverage as applicable) and is recorded/run green at the U1 checkpoint before later Units begin.
- **Python quality checks (matching CI/Python stack, workspace root):**
  - `python -m ruff check services/research-runtime`
  - `python -m black --check services/research-runtime`
  - `python -m mypy --config-file services/research-runtime/pyproject.toml services/research-runtime/app`
- **Migration/startup readiness check command:** run the service migration/setup command against the ephemeral PostgreSQL test database (including LangGraph `PostgresSaver` schema setup) and assert startup readiness passes/fails closed appropriately; the exact command is recorded in the service README and exercised in `tests/integration/test_checkpoint_persistence.py` and network-free CI; reproducible E2E command above remains the construction verification command.
- **Existing TypeScript packages (only when touched; no new U1 TS source):** U1 CI Pipeline stage supplies exact package-scoped `npm run test:coverage`, `npm run typecheck`, `npm run format:check`, `npm run lint` commands; do not use bare `npm test` or bare `vitest run` as a coverage gate.

## Expected Coverage Targets

- `services/research-runtime/app` >=80% line coverage measured by pytest-cov (`--cov=services/research-runtime/app --cov-fail-under=80`); the package config mirrors the 80% floor so CI and full-suite Build and Test enforce it.
- Test both happy paths and error/edge cases for every component: validation/auth failures, malformed/unknown/foreign/deleted capabilities, cursor tamper/ahead/foreign, blocked URLs/redirects, transient retries and non-retryable failures, idempotency replay/conflict/expiry, duplicate approval, invalid transitions/terminal immutability, evidence dedup/independence/conflicts, max 2 Auditor cycles, outcome precedence, deletion partial/complete/replay, restart recovery, no duplicate cards/work, no secret/raw-data leakage.
- Coverage is measured on the full package suite; Build and Test verifies the floor; never alter `fail_under`, `--cov-fail-under`, excluded paths, or test selection to make a step pass.

## Test Organization and Volume

- **BDD scenarios (`tests/bdd/`):** `test_create_run_validation.py`, `test_planning_approval.py`, `test_research_tools_evidence.py`, `test_auditor_outcomes_report.py`, `test_streaming_cursor_replay.py`, `test_restart_idempotency.py`, `test_deletion_privacy.py` — scenario-first executable examples per workflow/rule/AC, including security negative paths.
- **Per-component unit tests (`tests/unit/`):** `test_state_machine.py`, `test_validation.py`, `test_cursor_hmac.py`, `test_provider_gateway.py`, `test_research_tooling.py`, `test_evidence_registry.py`, `test_auditor.py`, `test_report_composer.py`, `test_idempotency.py`, `test_deletion.py`, `test_observability.py` — at least 5–8 tests per logical component (Standard strategy), focusing on boundaries, error handling, and deterministic behavior.
- **Integration tests (`tests/integration/`):** `test_postgres_repositories.py`, `test_api_runs.py`, `test_sse_replay.py`, `test_checkpoint_persistence.py`, `test_restart_recovery.py`, `test_deletion_ports.py` — real PostgreSQL transactions/constraints, FastAPI app dependency/auth/streaming, pinned `langgraph-checkpoint-postgres` `PostgresSaver` schema/persistence and `thread_id`/`WorkflowCheckpoint` resume across process restart (no in-memory fallback), disable/restart/recreate app process at every checkpoint boundary, SSE replay with no event loss/duplication, coordinated deletion/savepoint behavior, concurrent admission race, idempotency, and PDF boundary contract/secret handling.
- **E2E (`tests/e2e/`):** `test_u1_walking_skeleton_e2e.py` — single deterministic end-to-end scenario through the real runtime with external doubles; verifies persisted rows/events across idea submission → dynamic plan → human approval → mandatory Market/Competitor workers → evidence registration/links → real Auditor decision → final four-section report or explicit stop/fail outcome; recorded construction verification command.
- **Explicit recovery, idempotency, and security matrix:** tests must include (a) process restart/resume at planning, approval, execution, audit, report, and terminal boundaries; (b) SSE replay/reconnect with no event loss or duplication; (c) idempotent replay/conflict for create/approve/reject/retry/export/delete; (d) concurrent run admission/one-active-run serialization; (e) interrupted or partial deletion cleanup and retry; (f) unauthorized/missing/malformed/unknown/foreign/deleted run access; (g) malformed/tampered/foreign/ahead/deleted-run cursor rejection; (h) prompt injection in fetched source content/model output; (i) SSRF/private-local-metadata URLs and redirect-to-private targets; (j) secret/capability/cursor/raw-input/evidence/stack-trace leakage in logs/errors; and (k) cross-run repository-port isolation. PDF boundary tests verify C-10 report ownership/eligibility and `SBDC_PDF_ADAPTER_SECRET`/internal-token non-exposure with a deterministic PDF double; the existing React PDF renderer/frontend is not redesigned or modified.
- **Volume:** Standard strategy is met across 11 logical components + boundary integration tests + E2E; security/restart/deletion scenarios are explicit and must not be reduced to happy-path-only tests.

## Mocking / Stubbing Guidance

- Replace only external boundaries in tests: `ProviderGateway` (LLM provider), `ResearchTooling` (public web search/fetch/extraction), and the U5 PDF renderer endpoint/deterministic PDF double. Do not mock internal repositories, state machine, LangGraph `PostgresSaver` checkpoint persistence, idempotency, evidence integrity, Auditor rules, report composition, or PostgreSQL behavior — exercise real code and real local PostgreSQL. Verify the existing PDF adapter contract/secret handling and leave the existing Vercel React PDF renderer/frontend unchanged.
- Deterministic doubles simulate success, validation errors, timeout, transient 429/5xx, connection reset, auth/config failures, permanent outage, blocked/private/redirect URLs, parse/output failures, and PDF success/unavailable. Inject a deterministic monotonic/wall clock and seeded jitter source for NFR4.5/NFR3 retry tests; do not use real sleeps or live network.
- No real credentials, provider keys, or production-like secrets in fixtures/tests; use generated test-only sentinel values (e.g., fake capability, cursor, API key, idea/objectives/constraints/place text, evidence excerpt, prompt/completion, stack trace) for redaction tests.

## Test Data Management

- Use local ephemeral PostgreSQL database/schema and unique run IDs per test; rollback/cleanup rows in fixtures between tests; never rely on data left from another test.
- Seed deterministic evidence/claim fixtures (at least 10 distinct traceable sources for completed outcome cases; duplicate copies with shared dedup/independence keys; conflicting evidence; blocked/unavailable source cases; critical-unsupportable vs classifiable unsupported claims; mandatory capability missing cases).
- Use deterministic IDs/timestamps/monotonic values in tests; no randomized data without a fixed seed, no live network, no external service state, no local browser storage needed by U1.

## Failure Diagnostics and Guardrails

- Tests assert safe error envelopes/status codes/allowlisted codes and recovery actions, not implementation internals or raw error strings. Log-capture tests assert allowlisted JSON fields only and zero seeded sentinel leakage.
- Startup tests assert fail-closed behavior with safe key/expected-form messages and no secret values.
- If a test exposes a spec/contract gap, do not weaken the test or threshold; update the design/contract only through the governance gate. Never mark scenarios skipped/xfail or reduce coverage to make a step pass.
