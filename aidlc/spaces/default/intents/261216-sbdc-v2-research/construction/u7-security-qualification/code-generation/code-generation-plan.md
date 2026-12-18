# Code Generation Plan - u7-security-qualification

## Summary

- Builds: U7 shared packaging/qualification across U1-U6 - deterministic AT-01 through AT-10 qualification harness through the real runtime and PostgreSQL with existing provider/web/PDF/clock doubles; integrated repository-port isolation, unauthorized/validation/redaction negatives, safe tool URL/SSRF/redirect checks, restart/resume and deletion qualification; always-run `.github/workflows/ci.yml` quality gates (`python-runtime`, `typescript-checks`, `shell-bundle-budget`); non-secret packaging/qualification notes. Adds no product feature, runtime API, migration, dependency, or runtime source change.
- Touches: `.github/workflows/ci.yml`, `services/research-runtime/tests/qualification/{__init__.py,test_at01_at10_qualification.py,test_security_config_ci_static.py}`, `services/research-runtime/QUALIFICATION.md`, and U7 stage records under `aidlc/spaces/default/intents/261216-sbdc-v2-research/construction/u7-security-qualification/`.
- Tests: 29 deterministic qualification tests (15 runtime/acceptance/isolation/security/deletion tests + 14 static CI/env/secret/tool-permission tests including parameterized URL cases) executed against real runtime/PostgreSQL with no API keys or network; full assembled Python suite remains the CI coverage gate (>=80% line coverage floor unchanged); existing U1/U2 E2E/BDD suites remain green and unmodified.

## Grounding and Approach

- **Functional source of truth:** U7 `functional-design/{entities.md,rules.md,functional-spec.md,functional-design-questions.md,traceability.json}` (BR8.1-BR8.8; US4.3 AC4.3.1-AC4.3.4 and US4.6 AC4.6.1-AC4.6.3).
- **Requirements/acceptance:** `scope-document.md` AT-01 through AT-10, `V2-ACCEPTANCE-TESTS.md`, `requirements.md` NFR1/NFR5/NFR8 (and related FR16/FR18/FR19/FR22), `contract-summary.md` C-22 plus C-01/S-01/S-02, C-10, C-11, C-12, C-13..C-21.
- **NFR/infrastructure:** U7 `nfr-requirements/` (NFR1.30-NFR1.32, NFR2.30, NFR3.30, NFR4.30, NFR5.30, NFR7.30, NFR8.30-NFR8.32), `nfr-design/`, `infrastructure-design/{infrastructure-specification.md,monitoring-design.md,cicd-pipeline.md,infrastructure-design-questions.md,traceability.json}`, and U1/U2 CI/CD baselines.
- **Boundaries:** U7 consumes declared contracts/doubles/repository ports only; does not modify U1-U6 runtime/application/frontend source, other Unit records, `aidlc-state.md`, or git history/remote; does not run AI-DLC engine state/next/report or commit/push.
- **Testing Contract:** BDD (`Methodology: bdd`; `Ordering: Write behavior scenarios first, then implement the code those scenarios describe, then run the suite.`), Standard strategy, MVP >=80% line coverage floor, deterministic/network-free tests with external doubles only (see full rendered contract below).

## Story-to-Plan-Step Traceability

| Story / acceptance / rule | Primary plan steps | Main files |
|---|---|---|
| US4.6 AC4.6.1-AC4.6.3; AT-01..AT-10; BR8.1, BR8.4, BR8.6 | Steps 1-3, 5 | `services/research-runtime/tests/qualification/test_at01_at10_qualification.py` |
| US4.3 AC4.3.1-AC4.3.4; BR8.4, BR8.5, BR8.8 | Steps 1, 3, 5 | `services/research-runtime/tests/qualification/test_at01_at10_qualification.py`, `test_security_config_ci_static.py` |
| NFR8.30-NFR8.32; BR8.2, BR8.3, BR8.7; U1/U2 CI design | Steps 2, 4, 5 | `.github/workflows/ci.yml`, `test_security_config_ci_static.py`, `services/research-runtime/QUALIFICATION.md` |
| Packaging/env/secret hygiene; NFR1.30, NFR8.32 | Steps 2, 4, 5 | `.github/workflows/ci.yml`, `QUALIFICATION.md`, `test_security_config_ci_static.py` |

## Implementation Steps (execute sequentially; mark each checkbox as completed)

- [x] **Step 1 - Verify environment, runner, and existing tests.**
  Confirm existing `services/research-runtime` pytest/pyproject/PostgreSQL test fixture and shared PostgreSQL 17 at `SBDC_TEST_DATABASE_URL`; run the runner smoke test (`tests/unit/test_runner_smoke.py`) and inspect existing U1 E2E/BDD qualification surfaces. Record exact U7 unit-scoped commands in `unit-test-instructions.md`. No runtime source or threshold changes.

- [x] **Step 2 - Implement always-run CI quality gates (`.github/workflows/ci.yml`).**
  Add the approved U1/U2 CI workflow: PR-to-main (`opened/synchronize/reopened`) and push-to-main triggers with no path filters; `permissions: contents: read`; always-run `python-runtime` (Python 3.12, pip cache, pinned `requirements-dev.txt`, env ignore/untracked check, ephemeral `postgres:17-alpine` service with `pg_isready`, migrations on fresh DB, Ruff, Black, strict mypy on `app`, full pytest incl. qualification with generated ephemeral test-only `SBDC_CURSOR_SECRET` and `--cov-fail-under=80`), `typescript-checks` (compute changed files for `u1-shell`/`u2-research-api`/`u3-contracts`, Node 22, fail-closed package.json script check for `typecheck`/`test:coverage`/`format:check`/`lint`, exact four commands for each changed package, success note when none changed), and `shell-bundle-budget` (`npm ci`, `npm run build`, independent `node scripts/assert-bundle-budget.mjs` enforcing 150 KB gzip). No provider/application secrets or `secrets.*` expressions; existing `live-smoke.yml`/`live-proof.yml` untouched.

- [x] **Step 3 - Implement deterministic qualification tests for AT-01 through AT-10, security, isolation, and deletion.**
  Create `services/research-runtime/tests/qualification/__init__.py` and `test_at01_at10_qualification.py`: AT-01 full unfamiliar-idea workflow/report/PDF/SSE/deletion; AT-02 cross-sector non-hardcoded plans; AT-03 no execution before approval or after rejection; AT-04 awaiting-plan restart recovery + approval + completion; AT-05 concurrent create one 201/one 409 + run-scoped state/report/evidence/events/plans + foreign report 404 + cross-run claim link rejection + deletion isolation; AT-06 evidence URL/retrieved_at/excerpt provenance; AT-07 bounded two-cycle Auditor rework and honest stopped outcome; AT-08 all four report classifications with test-local deterministic provider subclass; AT-09 patched live transport fail + repeatable keyless two-run result; AT-10 blocked redirect limitation with 11 evidence and permanent outage stopped with no fabricated competitor evidence; unauthorized/negative validation/log redaction; deletion across restart with tombstone replay/401. Use only deterministic doubles at external boundaries, real runtime/PostgreSQL elsewhere.

- [x] **Step 4 - Implement static security/config/CI/tool-permission checks and packaging notes.**
  Create `test_security_config_ci_static.py`: CI workflow structure/no filters/no secrets/migrations/coverage/TS fail-closed/bundle gate checks; env templates names-only and `.gitignore`/tracked-env hygiene via `git check-ignore`/`git ls-files`; no hardcoded provider key patterns in runtime source; no public health/metrics route or run-ID route paths; parameterized unsafe/private URL blocks before transport plus private DNS and redirect-to-private blocks; TS package gate script/bundle-budget script assertions. Add `services/research-runtime/QUALIFICATION.md` documenting deterministic suite commands, non-secret env names, CI gates, and honest caveats (U6 UI, U5 live Vercel PDF endpoint, missing TS tooling prerequisite, host Python 3.11.9 vs CI 3.12, live checks excluded).

- [x] **Step 5 - Run final qualification, regression, lint/format/typecheck, and record evidence.**
  Run `python -m black`/`ruff` on changed qualification files; run full qualification suite with `SBDC_TEST_DATABASE_URL`; run existing U1 E2E walking-skeleton test and relevant U2/BDD regression as needed; verify mypy on changed files/provider strict config. Do not modify runtime source or weaken thresholds to make tests pass; where current runtime behavior is limitation-honest (e.g., classified/blocked outcomes yielding `completed_with_limitations`), assert the honest outcome rather than faking `completed`. Record exact results/caveats in `code-summary.md`, list all U7 paths in `source-manifest.json`, and write/validate `traceability.json` sensors.

## Verification and Quality Gate Expectations

- **U7 unit-scoped qualification command (workspace root):**
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/qualification -q` with `SBDC_TEST_DATABASE_URL` pointing at local PostgreSQL.
- **Full Python CI-equivalent gate:** `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests --cov=services/research-runtime/app --cov-report=term-missing --cov-fail-under=80 -q` (CI runs from service dir with equivalent `--cov=app`).
- **Python quality commands on changed files:** `python -m ruff check services/research-runtime/tests/qualification`; `python -m black --check services/research-runtime/tests/qualification`; strict mypy per service config as applicable.
- **Existing E2E regression:** `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/e2e/test_u1_walking_skeleton_e2e.py -q`.
- **No weakening:** 80% coverage floor, Ruff/Black/mypy strict, changed TS exact gates, 150 KB gzip bundle script, and live-workflow isolation remain enforced. U6 UI and U5 live Vercel PDF endpoint are explicitly recorded caveats owned by those Units.
- **Traceability:** validate all U7 stage `traceability.json` files with the traceability sensor (manual schema-valid tables matching U1/U2 targeting existing U7 files/tests); ensure `source-manifest.json` lists every created U7 path.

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

