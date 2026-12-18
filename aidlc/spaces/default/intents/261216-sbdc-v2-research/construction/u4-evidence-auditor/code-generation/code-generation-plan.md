# Code Generation Plan — u4-evidence-auditor

## Summary

- Builds: U4 Evidence Auditor deepening (material-claim validation against EvidenceRegistry provenance/support/conflict state, never-verified classification output, deterministic `AuditFinding`/bounded `ReworkCycle` max two cycles, fixed four-outcome criteria/precedence with traceable-source counting and limitations/conflicts, and honest run-scoped U4 deletion with partial failure/retry).
- Touches: `services/research-runtime/app/adapters/u4_skeleton.py`, `services/research-runtime/tests/unit/test_u4_evidence_auditor.py`, `services/research-runtime/tests/bdd/test_u4_auditor_contract.py`, plus U4 stage records under `aidlc/spaces/default/intents/261216-sbdc-v2-research/construction/u4-evidence-auditor/`.
- Tests: 12 new deterministic U4 tests — 7 BDD Harness/PostgreSQL scenarios + 5 unit tests — plus affected U1/U2 regressions remain green (no existing test weakened or skipped).

## Grounding and Approach

- **Functional source of truth:** `functional-design/functional-spec.md`, `rules.md` (BR1.1–BR3.3), `entities.md` (`AuditFinding`, `ReworkCycle`), `traceability.json`; stories mapped to U4 (US2.1, US2.3, US3.2, US3.3, US3.4, US3.5, US4.1, US4.4, US4.6) and their 44 ACs.
- **Contract:** `inception/contract-design/contract-summary.md` C-05 EvidenceReadPort, C-07 AuditService, C-08 OutcomeClassificationReadPort, C-16 AuditRepository, C-20 `deleteByRun`/`DeletionResult`, C-01/S-02 canonical auditor event payloads; FR8–FR10, FR16, FR20, FR22.
- **NFR/design:** U4 `nfr-requirements/` (NFR1.18–19, NFR2.16–18, NFR3.11, NFR4.24–26, NFR5.11–12, NFR7.14–15, NFR8.17–20), `nfr-design/` (pure deterministic criteria/classification helpers, existing `AuditRepository` tables/CHECK bounds, canonical safe events via EventSink, per-category idempotent deletion), `infrastructure-design/infrastructure-specification.md` (reuse U1 single-host runtime/PostgreSQL/CI; no new infrastructure), `nfr-requirements/tech-stack-decisions.md`.
- **Testing Contract:** BDD scenario-first (`Methodology: bdd`; `Ordering: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite`), Standard strategy, MVP >=80% line coverage floor, deterministic/network-free with real PostgreSQL and deterministic external doubles only at existing boundaries. Plan ordering follows runner-readiness → behavior scenarios → feature slice → scenarios green → refactor → environment/docs.
- **Existing implementation baseline:** U1/U3's minimal U4 adapter already existed in `app/adapters/u4_skeleton.py` with claim evaluation, findings/cycles, and outcome delegation. U4 deepens it with verification-status consistency validation, traceable-distinct-source counting, limitations/conflicts CWL criteria, never-verified classification downgrade, read-only outcome computation, explicit `OutcomeCriteria` precedence helper, and ambient-connection-aware honest deletion. Existing `audit_finding`/`rework_cycle` tables and CHECK constraints in `migrations/0001_initial.sql` suffice; no new table/column/index/migration, dependency, env var, secret, or frontend/TypeScript change.

## Story-to-Plan-Step Traceability

| Story / rule / NFR | Primary plan steps | Main code/test files |
|---|---|---|
| US3.2, AC3.2.2–3.2.3; FR8; BR1.1, BR2.2; NFR1.18 | Steps 2–4 | `app/adapters/u4_skeleton.py`, `tests/bdd/test_u4_auditor_contract.py`, `tests/unit/test_u4_evidence_auditor.py` |
| US3.3, AC3.3.1–3.3.4; FR9; BR1.1–BR1.4, BR2.3; NFR2.17, NFR4.25 | Steps 2–5 | `app/adapters/u4_skeleton.py`, both U4 test files |
| US3.4, AC3.4.1–3.4.5; FR10; BR2.1–BR2.2, BR3.2; NFR3.11 | Steps 2–5 | `app/adapters/u4_skeleton.py`, both U4 test files |
| US3.5, AC3.5.2–3.5.4; FR11 contribution; BR1.2, BR2.3 | Steps 3–4 | `app/adapters/u4_skeleton.py`, `tests/bdd/test_u4_auditor_contract.py` |
| US4.1/US4.4 contributions, AC4.1.1/4.1.4/4.4.3; FR16, FR20; BR3.1; NFR2.16, NFR2.18 | Steps 3–5 | `app/adapters/u4_skeleton.py`, both U4 test files |
| NFR5.11–12, NFR7.14–15, NFR8.17–20 | Steps 1–8 | both U4 test files, `code-summary.md`, `source-manifest.json`, `traceability.json` |

## Implementation Steps (execute sequentially; mark each checkbox as completed)

- [x] **Step 1 — Verify existing test runner/configuration and record exact unit-scoped command.**
  Confirmed existing `services/research-runtime/pyproject.toml` pytest/asyncio/coverage/mypy/Ruff/Black config and PostgreSQL test fixture against the running shared PostgreSQL 17 test database via `SBDC_TEST_DATABASE_URL`. Ran U4 baseline checks (`tests/unit/test_auditor.py`, `tests/bdd/test_auditor_outcomes_report.py`) to record the starting baseline before U4 changes; recorded exact U4 unit-scoped commands in `unit-test-instructions.md`; did not change thresholds or test config. No production code change in this step.

- [x] **Step 2 — Behavior scenarios as the executable contract.**
  Authored `services/research-runtime/tests/bdd/test_u4_auditor_contract.py` with 7 Given/When/Then deterministic Harness/PostgreSQL scenarios naming AC/FR/NFR/BR IDs, covering: (1) supported verified claim + both mandatory capabilities + 12 traceable sources -> no findings/cycles, COMPLETED, canonical auditor_started/completed events; (2) 12 total evidence rows of which 3 are untraceable/duplicate -> only 9 traceable, recomputed outcome STOPPED_WITH_LIMITATIONS/source_blocked/auditing; (3) one mandatory capability without usable evidence -> STOPPED/provider_unavailable/execution; (4) provenance failure linked to verified claim -> critical findings, three audit passes create only cycles [1,2] (repository refuses cycle 3), STOPPED/source_blocked/auditing, classification downgraded unknown/unsupported, bounded auditor_rework events; (5) classifiable estimate/assumption/unknown gaps after two cycles -> COMPLETED_WITH_LIMITATIONS, claims never verified; (6) blocked-source limitation and evidence conflict -> COMPLETED_WITH_LIMITATIONS not COMPLETED; (7) run-scoped U4 deletion removes only target run's findings/cycles idempotently while another run's rows remain. Scenarios were executed green after the feature slice and no scenario was skipped/xfailed or weakened.

- [x] **Step 3 — Feature slice: U4 Evidence Auditor deepening.**
  Modified `services/research-runtime/app/adapters/u4_skeleton.py`: added `OutcomeCriteria` + pure `evaluate_outcome_criteria` delegating fixed precedence to `decide_outcome`; added `traceable_distinct_source_count` counting only valid-provenance unique dedup keys; tightened `_evaluate_claim` so verified claims with non-verified persisted verification_status are critical unsupported while preserving existing weak-support/conflict/provenance rules; updated `_compute_recommendation` to use traceable distinct count, explicit limitations/conflicts as unresolved material gaps, and mandatory-capability criteria; updated `_build_classifications` to downgrade unsupported/inconsistent verified claims to unknown/unsupported and never report non-verified claims as verified; made `get_outcome_classification` compute/return the read-only outcome using the same criteria; updated `delete_by_run` to run each category in its own transaction/savepoint (explicit `conn.transaction()` when caller supplies conn else `Database.transaction()`) with honest per-category `DeletionResult` partial failure/retry and safe error. Existing `AuditRepository` tables/constraints and `auditor_payload` reused unchanged; no changes to shared `outcomes.py`/`payloads.py`/`orchestrator/service.py` or other Units.

- [x] **Step 4 — Run behavior scenarios until green.**
  Ran `tests/bdd/test_u4_auditor_contract.py` through the real Harness/PostgreSQL; all 7 scenarios passed. No scenario expectation changed, skipped, or weakened; existing U1/U2/U5 auditor/outcome behavior preserved.

- [x] **Step 5 — Add U4 unit tests for claim/criteria/classification/cycle/deletion edge behavior.**
  Created `services/research-runtime/tests/unit/test_u4_evidence_auditor.py` with 5 deterministic unit tests: (1) all four outcomes and fixed precedence over technical failure/missing capability/critical unsupported/provenance/<10 sources/non-classifiable gaps/report criteria/Completed/CWL; (2) traceable distinct source counting excludes duplicates, invalid URL scheme, provenance-failure metadata, missing dedup key; (3) verification-status mismatch is critical unsupported and `_build_classifications` never reports unsupported/inconsistent claims verified; (4) `AuditRepository.create_rework_cycle` refuses cycle 3 with `invalid_state` while cycles 1–2 persist; (5) `delete_by_run` partial failure reports honest `complete=false`/remaining `audit_findings`/safe error without sentinel leak, then retry converges and repeated deletion is idempotent. Ran U4 unit tests green.

- [x] **Step 6 — Refactor while scenarios stay green.**
  Kept helpers pure/small and types strict (frozen `OutcomeCriteria`, typed evidence map/issue dicts); reran U4 BDD+unit suite and affected existing U1/U2 regression suites green; ran scoped Ruff, Black, and mypy strict on changed Python files (all green; host Python 3.11 target warning only on Black, config remains py312).

- [x] **Step 7 — Environment/build configuration verification.**
  Verified no new dependency, environment variable, secret, migration, frontend/TypeScript, or CI workflow change is required: existing `services/research-runtime/pyproject.toml` config and pinned deps unchanged; existing `audit_finding`/`rework_cycle` tables and CHECK/unique/FK constraints in `migrations/0001_initial.sql` already enforce cycle 0..2 and cycle_number 1..2; no schema change. Tests exercised the real PostgreSQL migrations/startup harness. No live provider/web/PDF checks run.

- [x] **Step 8 — Documentation, summary, manifest, and traceability.**
  Wrote `code-summary.md` (files changed, key decisions, test results/coverage, pre-existing unrelated failure note, deviations), `source-manifest.json` listing exactly the three U4 application/test paths created/modified, `unit-test-instructions.md` with exact U4-scoped commands, and `traceability.json` covering every U4 AC, BR1.1–BR3.3, and NFR detail ID with existing workspace-relative file targets. Prepared `functional-design/`, `nfr-requirements/`, `nfr-design/`, `infrastructure-design/` records for later engine stages.

## Verification and Quality Gate Expectations

- **First runnable test command before scenarios:** `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_runner_smoke.py -q`.
- **U4 unit-scoped suite (Build and Test runs as recorded in `unit-test-instructions.md`):** `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_u4_auditor_contract.py services/research-runtime/tests/unit/test_u4_evidence_auditor.py -q` (expected 12 passed: 7 BDD + 5 unit).
- **BDD ordering:** U4 scenarios authored as the behavior contract and executed green after the slice; no skip/xfail/back-fill.
- **Coverage floor:** `services/research-runtime` app >=80% line coverage via pytest-cov measured by Build and Test on the full suite; U4 scoped combined tests (with existing `tests/unit/test_auditor.py`) reproduced 98% line coverage on `app/adapters/u4_skeleton.py`; never lower thresholds or skip tests.
- **Deterministic/network-free:** only existing deterministic provider/web/PDF doubles at external boundaries where harness advances runtime; real U4/U3 repositories/U1 harness/PostgreSQL; no API keys/network/live provider calls.
- **Quality commands:** scoped Ruff/Black/mypy strict on changed U4 Python files; no new infrastructure/CI/TypeScript changes.
- **Build/Test handoff:** U4 BDD/unit commands, affected U1/U2 regressions green, fail-closed migration/startup check, and traceability/required-sections sensors green; Code Generation review runs after all files exist.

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
