# Code Generation Plan — u2-director-approval

## Summary

- Builds: U2 Director planning and approval deepening (strict plan-output validation, atomically persisted plan/tasks across the U1-managed transaction, idempotent startup/resume completion, retry/deletion behavior, deterministic tests).
- Touches: `services/research-runtime/app/adapters/u2_skeleton.py`, `services/research-runtime/app/orchestrator/service.py`, `services/research-runtime/tests/bdd/test_u2_director_approval.py`, `services/research-runtime/tests/unit/test_u2_planner.py`, plus U2 stage records under `aidlc/spaces/default/intents/261216-sbdc-v2-research/construction/u2-director-approval/code-generation/`.
- Tests: 15 deterministic tests — 7 BDD Harness/PostgreSQL scenarios + 8 unit tests — plus existing U1 suites remain green (no test weakened or skipped).

## Grounding and Approach

- **Functional source of truth:** `functional-design/functional-spec.md`, `rules.md` (BR1.1–BR3.3), `entities.md`, `traceability.json`; stories US1.3, US1.4, US1.5, US1.6, US2.1, US4.1, US4.4, US4.6, US4.7 mapped to U2.
- **Contract:** `inception/contract-design/contract-summary.md` (C-02/C-03/C-13/C-14/C-18, C-01/S-02 exact event payloads, error/idempotency/deletion rules, one-active-run).
- **NFR/design:** U2 `nfr-requirements/` (NFR1.8–1.12, NFR2.6–2.10, NFR3.6–3.7, NFR4.8–4.14, NFR5.5–5.7, NFR7.5–7.8, NFR8.7–8.11; RPO 0 covers plan/task/approval writes), `nfr-design/` (Q1=A shared U1-managed transaction across U1/U2 ports; C-01/S-02 PlanPayload/ApprovalPayload/PlanningFailedPayload exact fields; target-run deletion pending 409 invalid_state; other active run 409 conflict recovery_action resume; retry idempotency cleanup; log/error redaction vs contract SSE payloads), `infrastructure-design/infrastructure-specification.md` (reuse U1 single-host runtime/PostgreSQL/observability/CI; additive indexes/constraints only), `nfr-requirements/tech-stack-decisions.md`.
- **Testing Contract:** BDD scenario-first (`Methodology: bdd`; `Ordering: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite`), Standard strategy (5–8 tests per component + key boundary integration), MVP >=80% line coverage floor, deterministic/network-free with real PostgreSQL and provider doubles only. Plan ordering follows runner-readiness → behavior scenarios → feature slice → scenarios green → refactor → environment/docs.
- **Existing implementation baseline:** U1's minimal U2 adapter already provides minimal dynamic planning/approval/reject/retry; U2 deepens it for atomic plan commit, resume semantics, strict validation, and U2-owned tests. `research_plan.run_id UNIQUE` and `plan_task UNIQUE(plan_id, sequence)` with `plan_id` FK already exist in `migrations/0001_initial.sql`; no new table/column/index/migration is added. No new dependencies, env vars, secrets, or TypeScript/frontend changes.

## Story-to-Plan-Step Traceability

| Story / rule / NFR | Primary plan steps | Main code/test files |
|---|---|---|
| US1.3, AC1.3.1–AC1.3.3; FR3; BR1.1–BR1.4; NFR1.8, NFR1.10, NFR4.9, NFR4.10, NFR4.13 | Steps 2–5 | `app/adapters/u2_skeleton.py`, `app/orchestrator/service.py`, `tests/bdd/test_u2_director_approval.py`, `tests/unit/test_u2_planner.py` |
| US1.4, AC1.4.1–AC1.4.4; BR2.3–BR2.4; NFR2.7, NFR3.6, NFR3.7, NFR4.8, NFR1.11 | Steps 2–5 | `app/adapters/u2_skeleton.py`, `app/orchestrator/service.py`, tests |
| US1.5, AC1.5.1–AC1.5.4; BR2.1, BR2.5; NFR2.6–NFR2.8, NFR1.9, NFR7.6, NFR7.8 | Steps 2, 5–6 | `app/orchestrator/service.py`, `app/adapters/u2_skeleton.py`, tests |
| US1.6, AC1.6.1–AC1.6.4; BR2.2; NFR4.14, NFR2.9, NFR1.12 | Steps 2, 5–6 | `app/orchestrator/service.py`, `app/adapters/u2_skeleton.py`, tests |
| US2.1, US4.1, US4.4, US4.6, US4.7 contributions; NFR4.12, NFR4.14, NFR5.5–NFR5.7, NFR7.5, NFR8.7–NFR8.11 | Steps 1–8 | tests, `code-summary.md`, `source-manifest.json`, `traceability.json` |

## Implementation Steps (execute sequentially; mark each checkbox as completed)

- [x] **Step 1 — Verify existing test runner/configuration and record exact unit-scoped command.**
  Confirm the existing `services/research-runtime/pyproject.toml` pytest/asyncio/coverage config, pinned dependencies, and PostgreSQL test fixture. Run the existing smoke check `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_runner_smoke.py -q` and the U2 baseline check `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_planning_approval.py -q` to verify the runner works before new scenarios. Record the exact U2 unit-scoped commands in `unit-test-instructions.md`; do not change thresholds or test config. No production code change in this step.

- [x] **Step 2 — Behavior scenarios first (executable examples before implementation).**
  Write `services/research-runtime/tests/bdd/test_u2_director_approval.py` before production changes, with 7 Given/When/Then scenarios using the existing Harness + real PostgreSQL + deterministic provider doubles only at the ProviderGateway boundary. Cover: (1) dynamic 12-task valid plan with both mandatory capabilities, trimmed bounds, contiguous sequence 1..N, awaited approval and no pre-approval work; (2) invalid plan outputs (missing capability, P1 capability, 0/13 tasks, title>200/description>2,000, empty/whitespace, extra unknown fields, non-JSON) → terminal `failed`/`plan_failed`/`planning`/`retry_allowed=true`, zero plan/task rows, no approval/executable work, safe `plan_failed` event; (3) shared planning transaction rollback when `plan_ready` EventSink append fails after plan/task persistence — no plan/task rows, run ends `failed`/`plan_failed`, no `plan_ready` event; (4) startup/resume with a committed `awaiting_approval` plan whose run is still `planning` — completes run transition + one `plan_ready_awaiting_approval` checkpoint + exactly one `plan_ready` PlanPayload, no provider re-call, no `plan_failed`, no duplicates on re-advance; (5) concurrent approve vs reject (`asyncio.gather`) — exactly one `ApprovalDecision`/execution, one 200 and one 409 `invalid_state`; duplicate same-key/new-key approve behavior preserved (stored 200, no second decision); (6) failed-planning run retry semantics — target-run deletion `in_progress`/`incomplete` returns 409 `invalid_state`, another active run returns 409 `conflict` recovery_action `resume`, non-planning-failed run 409 `invalid_state`, same-key replay returns same new run; (7) C-01/S-02 exact event payloads — `plan_ready` PlanPayload (`lifecycle_state=awaiting_approval`, `history_status="Awaiting approval"`, `plan_version`, `tasks[]` with `plan_task_id`/`title`/`description`/`capability`/`sequence`), `plan_approved`/`run_rejected` ApprovalPayload, `plan_failed` PlanningFailedPayload, and no raw provider output/credentials/capability in logs/errors. Every scenario names its AC/FR/NFR/BR IDs. Run the new scenario file to record genuine failing baseline behavior (not import/syntax/skip) before Step 3; do not skip/xfail or weaken expectations.

- [x] **Step 3 — Feature slice: U2 Director planning/approval deepening in U1 runtime (data/repository/business/API boundary).**
  Modify `services/research-runtime/app/adapters/u2_skeleton.py`: implement strict plan-output validation models/helpers (Pydantic v2 BaseModel extra="forbid"; tasks array 1–12; trimmed non-empty title ≤200/description ≤2,000; capability exactly `market_intelligence` or `competitor_intelligence`; both mandatory capabilities present; no P1; provider sequence fields not accepted; U2 assigns contiguous sequence 1..N; JSON fence/object parsing preserves existing compatibility; any invalid output raises `PlanOutputError` with safe message, no fallback/template/repair/drop); expose `generate_plan_candidate(run_id, inputs, provider) -> (ResearchPlan, list[PlanTask])` performing only prompt construction/provider call/validation/ID/timestamp generation without DB writes (prompt sends only idea/objectives/constraints/place + fixed system instruction; never capability/cursor/credentials/secrets), and `persist_plan(plan, tasks, conn) -> (ResearchPlan, list[PlanTask])` delegating `PlanRepository.create_plan(plan, tasks, conn=conn)`; retain `read_plan`/`update_plan_status`/`delete_by_run` contract; keep a compatibility `generate_plan` wrapper only if needed by existing callers/tests, using candidate+transaction, and ensure `delete_by_run` returns `DeletionResult(unit="U2", deleted_categories=["plan"], remaining_categories=[], complete=True)` on success and `complete=False`, `remaining_categories=["plan"]`, safe error on failure, deleting only U2 plan/task rows through PlanRepository. Modify `services/research-runtime/app/orchestrator/service.py` `perform_planning`: call `generate_plan_candidate` outside the database transaction; then open ONE `async with self.db.transaction() as conn:` that locks the run `FOR UPDATE`, re-checks deletion_state/lifecycle_state planning, calls `u2.persist_plan(plan, tasks, conn)`, transitions `ResearchRun` `planning -> awaiting_approval`, writes `WorkflowCheckpoint(plan_ready_awaiting_approval)`, and appends C-01/S-02 `plan_ready` `PlanPayload` — commit atomically before metrics/logs and before any acknowledgment; on any exception/validation/provider failure/migration/persistence error, rollback leaves zero plan/task rows/transition/checkpoint/event and the existing `_record_planning_failure` writes terminal `failed`/`plan_failed`/`failure_stage=planning`/`retry_allowed=true` with safe reason and `PlanningFailedPayload` exactly once. Add resume defense-in-depth: when `read_plan(run_id)` already returns a committed valid plan while `lifecycle_state=planning`, inside the same single transaction complete `planning -> awaiting_approval` transition/checkpoint/`plan_ready` exactly once (skip duplicate checkpoint/event if present), never re-call provider, never write a second plan/plan_failed; if a planning attempt crashed before commit, resume re-runs planning step only for that run. Ensure no direct SQL against U1 tables from U2 and no other schema/column/table change: existing `research_plan(run_id)` unique and `plan_task(plan_id, sequence)` unique indexes in `migrations/0001_initial.sql` suffice; no migration file added. Keep endpoints/APIs unchanged; validate approval/reject/retry transactional behavior already in `gateway.py` (ensure approval decision/plan status/lifecycle/checkpoint/plan_approved and rejection/terminal/run_rejected remain atomic and retry deletion-pending logic matches design; adjust only if needed).

- [x] **Step 4 — Run behavior scenarios until green.**
  Run the new U2 BDD scenario file (`tests/bdd/test_u2_director_approval.py`) and the previously recorded U1 planning/approval/retry/deletion/restart checks affected by the refactor; fix implementation until U2 scenarios pass. Do not change scenario expectations, skip, or weaken tests; keep existing U1 suite behavior intact. Record pass results in `unit-test-instructions.md`/`code-summary.md` during Step 8.

- [x] **Step 5 — Add U2 unit tests for validation/prompt/privacy/deletion edge behavior.**
  Create `services/research-runtime/tests/unit/test_u2_planner.py` with 8 deterministic unit tests: strict validation accepts 12 valid tasks and rejects 13; rejects missing one mandatory capability; rejects P1/unknown capability; rejects empty/whitespace/over-limit title (201) and description (2,001); rejects unknown extra task fields/non-JSON; trims title/description and assigns contiguous sequence 1..N with generated plan_task_id; planning prompt contains only the four inputs and never seeded sentinel run capability/cursor/API key/credentials; `U2Planner.delete_by_run` returns `complete=False`/`remaining_categories=["plan"]`/safe error on repository failure and `complete=True`/category `plan` on success/retry; approval/reject/retry helper-level contract checks (stale plan_version precedence, target deletion-pending invalid_state vs active-run conflict resume as testable). Use deterministic fakes at the provider/repository failure boundary only; exercise real validation/planning code. Run unit tests green.

- [x] **Step 6 — Refactor while scenarios stay green.**
  Refactor shared validation/planning transaction helpers, type hints, and docstrings without changing behavior/rules/contracts/assertions; rerun U2 BDD+unit suite (and affected existing planning/approval/deletion tests) green. Run scoped Ruff, Black, and strict mypy on modified Python files; fix issues without weakening config/thresholds.

- [x] **Step 7 — Environment/build configuration verification.**
  Verify no new dependency, environment variable, secret, migration, frontend/TypeScript, or CI workflow change is required: existing `pyproject.toml` pytest/coverage/mypy/Ruff/Black config and pinned deps remain unchanged; existing PostgreSQL tables/indexes already enforce plan/task constraints; `.env.example`/.gitignore unchanged; u1-shell 150 KB gzip gate and TypeScript package configs untouched. Run the existing PostgreSQL migration/startup readiness check or affected integration test to confirm existing schema supports U2 with no new migration. Record any test not executed (if environment lacks PostgreSQL) with reason—never false success.

- [x] **Step 8 — Documentation, summary, manifest, and traceability.**
  Write `aidlc/spaces/default/intents/261216-sbdc-v2-research/construction/u2-director-approval/code-generation/code-summary.md` (files changed, key decisions, test results/coverage, tests not executed with reason, deviations), `source-manifest.json` listing exactly the created/modified application source/test paths (`services/research-runtime/app/adapters/u2_skeleton.py`, `services/research-runtime/app/orchestrator/service.py`, `services/research-runtime/tests/bdd/test_u2_director_approval.py`, `services/research-runtime/tests/unit/test_u2_planner.py`; include any other source path actually changed), and `traceability.json` via `bun .aidlc/tools/aidlc.ts engine sensor-traceability --stage code-generation --unit u2-director-approval --output-path <that path> --write-upstream`, mapping every upstream AC/NFRx.y from U2 functional-design/nfr-requirements/nfr-design/BRx.y rule to an existing workspace-relative implementation or test file. Run required-sections/traceability sensors and record results; final review follows only after Step 5 files exist.

## Verification and Quality Gate Expectations

- **First runnable test command before scenarios:** `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_runner_smoke.py -q` (workspace root).
- **U2 unit-scoped suite (Build and Test runs as recorded in `unit-test-instructions.md`):** `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_u2_director_approval.py services/research-runtime/tests/unit/test_u2_planner.py -q`.
- **BDD ordering:** Step 2 scenarios written and run failing before Step 3 implementation; Step 4/6 green; no skip/xfail/back-fill.
- **Coverage floor:** `services/research-runtime` app ≥80% line coverage via pytest-cov measured by Build and Test on the full suite (U2 unit-scoped run does not judge whole-package floor); never lower thresholds or skip tests. NFR8.10 Build and Test independently verifies Python 3.12+, PostgreSQL migrations, restart recovery, and reproduced ≥80% coverage.
- **Deterministic/network-free:** only ProviderGateway external LLM boundary is doubled; real orchestration/repositories/PostgreSQL; no API keys/network/live provider calls; existing U1 live checks untouched.
- **Quality commands:** scoped Ruff/Black/mypy strict on changed U2 Python files; no new infrastructure/CI/TypeScript changes.
- **Build/Test handoff:** U2 BDD/unit commands, existing suite green, fail-closed migration/startup check, and traceability/sensors green; Code Generation review runs only after Step 5 files exist.

## Testing Contract

```json
{
  "version": 1,
  "methodology": "bdd",
  "source": "team",
  "ordering": "Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.",
  "scope": "mvp",
  "test_strategy": "standard",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "- **Methodology**: bdd\n- **Methodology evidence**: Behavior-driven development is the affirmed practice: write behavior scenarios first, then the code those scenarios describe.\n- **Ordering**: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.\n- Scope floor: MVP targets 80% line coverage per package, run before merge. The 80 percent MVP floor is the team practice; enforcing it per package is the chosen V2 implementation approach.\n- Tooling for V2: pytest for the Python runtime and Vitest for TypeScript.\n- CI enforcement for V2: CI runs typecheck, tests with the 80 percent line-coverage floor, and lint for changed packages before merge.\n- Tests stay deterministic and network-free, using test doubles instead of external API calls, so the workflow can be tested without external API keys (AT-09)."
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "bdd",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Verify the existing test runner/configuration and record the exact unit-scoped command.",
      "Behavior scenarios - define executable examples for the observable feature slice before implementation.",
      "Feature slice - implement the required data, repository, business, API, and frontend layers.",
      "Behavior scenarios - run the scenarios until they pass.",
      "Feature slice - refactor while the scenarios stay green.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:cc5669516df341649a58284b07fb6a351f98a57bed0bde0b5ed030dd5b0a220c",
  "contract_sha256": "sha256:a97121f7415a80cfdd0660260074d0f71ad4a41e87579aa1d17a86f6735878b5"
}
```
