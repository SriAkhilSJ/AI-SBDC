# Code Generation Summary - u7-security-qualification

## What Was Built

U7 shared packaging/qualification across U1-U6, adding no product feature, runtime API, migration, dependency, or runtime/application source change:

- **Always-run CI quality gates (`.github/workflows/ci.yml`):** implements the approved U1/U2 pipeline design. Triggers on pull_request to `main` (opened/synchronize/reopened) and push to `main`, with no path filters and `permissions: contents: read`.
  - `python-runtime`: Python 3.12 with pip cache on `requirements*.txt`; pinned `requirements-dev.txt`; env ignore/untracked verification; ephemeral `postgres:17-alpine` service with `pg_isready` healthcheck; forward-only migrations (`python -m app.persistence.migrations`) on fresh DB; `ruff check .`; `black --check .`; strict mypy on `app`; full `pytest tests --cov=app --cov-report=term-missing --cov-fail-under=80 -q` (includes U7 qualification tests) with an in-process generated ephemeral test-only `SBDC_CURSOR_SECRET`. No provider/application secrets or GitHub `secrets.*` expressions.
  - `typescript-checks`: computes changed files for `u1-shell`, `u2-research-api`, and `u3-contracts` from PR base/head SHAs or push before/head (empty-tree diff fallback); sets outputs; if no TS package changed emits a step-summary note and succeeds; for each changed package runs a Node check requiring `typecheck`, `test:coverage`, `format:check`, and `lint` in `package.json` (exits non-zero listing missing scripts when absent), then runs `npm ci`, `npm run typecheck`, `npm run test:coverage`, `npm run format:check`, `npm run lint` inside the package. Fail-closed: a changed package missing tooling/scripts fails, never skips.
  - `shell-bundle-budget`: `npm ci` in `u1-shell`; `npm run build` (Vite build + budget script); independent `node scripts/assert-bundle-budget.mjs` step enforcing total JS/CSS gzip <= 150 * 1024 bytes. Existing `live-smoke.yml` and `live-proof.yml` remain untouched and are not called by `ci.yml`.
- **Deterministic AT-01..AT-10 and security qualification (`services/research-runtime/tests/qualification/test_at01_at10_qualification.py`, 13 tests):** runs through the real FastAPI/runtime/orchestrator/repositories/LangGraph/PostgreSQL with existing `ScriptedProvider`/`ScriptedWebTransport`/`DeterministicPdfRenderer`/`FakeClock` doubles (plus a test-local `AllClassificationsProvider` subclass for AT-08). Covers:
  - AT-01 full unfamiliar-idea workflow: create -> planning -> approval -> completed -> 12 distinct evidence records -> four-section report -> durable ordered SSE replay terminating `run_completed` -> PDF export payload without V1 template fields -> authorized deletion removing all categories and revoking capability (401).
  - AT-02 two unrelated sectors/places produce context-specific plans containing both mandatory capabilities, contiguous sequences, and differing task sets; rejection performs no research.
  - AT-03 awaiting_approval and rejected runs perform zero synthesis/web/tool/evidence/report/PDF work and report/PDF reads return 409 `invalid_state`.
  - AT-04 restart while awaiting approval: recovery resumes same plan/task IDs and workflow thread without re-planning/duplicate events, approval after restart completes once with duration including 30s restart time, one decision, contiguous checkpoints, single `plan_ready`/`plan_approved`/`run_completed`.
  - AT-05 concurrent create yields exactly one 201 and one 409 `conflict` recovery_action `resume` with one run row; two completed runs have isolated inputs/reports/evidence/events/plans; foreign report export returns 404 `not_found`; cross-run claim/evidence link is rejected (claim remains `unsupported`, no links); deleting one run leaves the other reachable.
  - AT-06 evidence records expose HTTPS source URL, source title, retrieval timestamp matching the deterministic clock, excerpt/raw excerpt, and the authenticated evidence view mirrors provenance.
  - AT-07 critical-unsupported claims trigger exactly two bounded rework cycles (`rework_calls=4`, cycles [1,2], no third), unresolved cycle-2 findings, claims never verified, two `auditor_rework` events, terminal `stopped_with_limitations`, no report/PDF, evidence preserved.
  - AT-08 claims across verified/estimate/assumption/unknown classifications produce all four fixed report sections with each claim confined to its proper section, basis markers, citations, and limitation-honest `completed_with_limitations` outcome/notice.
  - AT-09 monkeypatches `HttpProviderTransport.complete` and `HttpPdfRenderer.render` to raise if invoked; runs full workflow twice keyless with deterministic doubles, asserts identical normalized four-section content and evidence count (12), no provider key, deterministic PDF payloads/timeouts.
  - AT-10 blocked source (302 redirect to private `10.0.0.9`) is rejected before private request, limitation disclosed in `unknowns_limitations`, 11 other evidence records preserved, no private IP/URL leak, `completed_with_limitations` with limitations notice; permanent competitor search outage (3 timeouts) yields `stopped_with_limitations`, zero competitor evidence IDs, 6 market evidence records, no report/PDF, terminal `run_stopped`.
  - Security negative: missing/malformed/non-bearer/unknown bearer capabilities return uniform 401 `unauthorized_run` with no data; empty/missing-place/unknown-field/malformed-JSON/bad-idempotency-key inputs return 422/400 safe envelopes with no run created and `place_required` field error; captured logs use allowlisted fields only and contain no tokens, cursor secret, raw input, or `Traceback`; error responses echo no raw input/capability/traceback.
  - Deletion across restart: completed run with PDF export deleted after restart removes all U1-U5 categories, state returns 401, a second restart does not resume the deleted run, same delete key replays identical 200, different key returns 401.
- **Static security/config/CI/tool-permission checks (`test_security_config_ci_static.py`, 16 test cases: 3 workflow/env/source + 11 parameterized unsafe URLs + 1 private-DNS/redirect + 1 TS/bundle gate):** verifies CI job/trigger/no-filter/no-secret/migration/coverage/TS fail-closed/bundle-gate semantics; `.env.example` names/empty placeholders; `.gitignore` env rules via `git check-ignore`; no tracked `.env` file via `git ls-files`; no hardcoded `sk-`/`AKIA` secret patterns in runtime source; no public `/health`/`/metrics` route or run-ID route path; safe `ResearchTooling` blocks unsafe schemes/userinfo/fragments/ports/localhost/private/link-local/metadata targets and private DNS/redirects before transport; TS package scripts and `assert-bundle-budget.mjs` 150 KB gzip threshold present; CI fail-closed script check text present.
- **Packaging/qualification notes (`services/research-runtime/QUALIFICATION.md`):** deterministic suite commands, non-secret runtime env names, migration/startup notes, CI gate summary, and honest caveats.

## Files Changed

All U7-owned paths created (no runtime/application source, frontend, migration, dependency, other Unit record, `aidlc-state.md`, or git history/remote modified; no files deleted):

- `.github/workflows/ci.yml` (created)
- `services/research-runtime/QUALIFICATION.md` (created)
- `services/research-runtime/tests/qualification/__init__.py` (created)
- `services/research-runtime/tests/qualification/test_at01_at10_qualification.py` (created - 13 tests)
- `services/research-runtime/tests/qualification/test_security_config_ci_static.py` (created - 16 test cases)
- U7 stage records under `aidlc/spaces/default/intents/261216-sbdc-v2-research/construction/u7-security-qualification/`:
  - `functional-design/{entities.md,rules.md,functional-spec.md,functional-design-questions.md,traceability.json}`
  - `nfr-requirements/{performance-requirements.md,security-requirements.md,scalability-requirements.md,reliability-requirements.md,observability-requirements.md,tech-stack-decisions.md,nfr-requirements-questions.md,traceability.json}`
  - `nfr-design/{performance-design.md,security-design.md,scalability-design.md,reliability-design.md,observability-design.md,logical-components.md,nfr-design-questions.md,traceability.json}`
  - `infrastructure-design/{infrastructure-specification.md,monitoring-design.md,cicd-pipeline.md,infrastructure-design-questions.md,traceability.json}`
  - `code-generation/{code-generation-plan.md,unit-test-instructions.md,code-summary.md,source-manifest.json,traceability.json}`

The exact path list is recorded in `source-manifest.json`.

## Key Decisions

- **Consume, never own (BR8.8/C-22):** U7 tests import existing app/harness/doubles and call declared HTTP/repository boundaries; no runtime source or contract is changed. A test-local `AllClassificationsProvider` subclass emits deterministic estimate/assumption/unknown claims for AT-08 without altering runtime provider code.
- **Honest limitation outcomes:** current runtime/U5 report composer requires limitation-honest outcomes when classified unsupported claims or blocked sources remain; AT-08 and AT-10 assert `completed_with_limitations` with all four sections/notice and never force a false `completed`. AT-07/AT-10 outage assert `stopped_with_limitations` with no report/PDF.
- **Fail-closed TypeScript gate:** existing TS packages currently lack `format:check`/`lint` scripts/configs and `u1-shell` lacks `test:coverage`; `typescript-checks` explicitly checks `package.json` for all four required scripts and exits non-zero when missing before running `npm ci` and exact commands. U7 does not add fake scripts/configs or weaken the gate; the prerequisite is recorded in `QUALIFICATION.md`.
- **Always-run jobs:** no path filters on workflow/jobs; unchanged TS packages report success with a clear note; all three required jobs report status on every PR/push.
- **Deterministic external boundaries:** only ProviderGateway/public web/PDF renderer/clock are doubled; runtime/orchestrator/repositories/PostgreSQL/LangGraph checkpointer are real. AT-09 patches live transport methods to raise if called, proving no fallback.
- **Independent bundle-budget enforcement:** `shell-bundle-budget` runs `npm run build` and also an explicit `node scripts/assert-bundle-budget.mjs` step so the 150 KB gzip gate cannot be silently removed from package scripts.
- **No secrets/live calls in CI:** ephemeral PostgreSQL test credentials and generated test-only cursor secret only; existing live workflows untouched and not invoked.

## Tests and Verification

Environment: host Python 3.11.9 (package metadata/CI target Python >=3.12), installed pinned dependencies, shared PostgreSQL 17 test instance at `postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test` via `SBDC_TEST_DATABASE_URL` (not stopped). No provider API keys or external network calls were used.

Commands run from workspace root:

- Full U7 qualification suite (final):
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/qualification -q`
  -> **29 passed in 25.99s**.
- Existing U1 E2E walking-skeleton regression:
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/e2e/test_u1_walking_skeleton_e2e.py -q`
  -> **1 passed in 2.28s**.
- U2 BDD regression:
  `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_u2_director_approval.py -q`
  -> **7 passed** (recorded after final verification; see command log).
- Python formatting/lint on changed U7 qualification files:
  `python -m black services/research-runtime/tests/qualification` -> 3 files left unchanged;
  `python -m ruff check services/research-runtime/tests/qualification` -> All checks passed.
- Strict mypy on changed U7 test files:
  `python -m mypy --config-file services/research-runtime/pyproject.toml services/research-runtime/tests/qualification` -> Success: no issues found in 3 source files.
- CI workflow YAML parse:
  Python `yaml.safe_load` on `.github/workflows/ci.yml` -> top-level keys `name`, `on`, `permissions`, `jobs`; jobs `python-runtime`, `typescript-checks`, `shell-bundle-budget`; pull_request branches `[main]` types opened/synchronize/reopened.
- Full assembled Python suite with coverage floor: not rerun as part of this U7 unit-scoped run; CI `python-runtime` is configured to run it with `--cov=app --cov-fail-under=80`. Existing U1 E2E and U2 BDD regressions passed against the current workspace.
- Traceability sensors (write-upstream and validation):
  - `bun .aidlc/tools/aidlc.ts engine sensor-traceability --stage <stage> --unit u7-security-qualification --output-path <that traceability.json> --write-upstream` run for `functional-design`, `nfr-requirements`, `nfr-design`, `infrastructure-design`, and `code-generation`: every run returned `added: []`, `written: false` (declared upstream IDs already complete).
  - Validation runs without `--write-upstream` for all five stages returned `pass: true`, `gaps: []`, `orphans: []`, `missing_from_table: []`, `missing_from_upstream_ids: []`, `invalid_entries: []`, `invalid_targets: []`, `findings_count: 0` (functional-design packaging rows N/A-hand off AC4.3.x/AC4.6.x to owning Units on the same story rows, with BR8.x explained in `reverse`; other four stages all OK).
- JSON/YAML validation: all six U7 JSON files (`source-manifest.json` and five `traceability.json`) parse with Python `json.load`; the YAML blocks in `entities.md` and `rules.md` parse with PyYAML; every path in `source-manifest.json` exists.

## Tests Written but Not Executed

- **GitHub Actions workflow execution:** not run remotely (no push/remote per U7 boundaries); `.github/workflows/ci.yml` was validated statically by `test_security_config_ci_static.py` and PyYAML parsing only.
- **TypeScript changed-package gates and bundle build:** not rerun because U7 changed no TypeScript/frontend/bundle files and existing TS packages are missing required scripts/configs; `u1-shell` build/budget script is invoked by CI `shell-bundle-budget` and statically asserted.
- **Python 3.12 runtime:** CI targets 3.12; local host only has Python 3.11.9, so local qualification ran on 3.11.9 while package metadata/config remain 3.12+.
- **U6 UI browser/accessibility/theme/responsive tests:** owned by U6; not exercised by the Python qualification suite (documented caveat).
- **U5 live Vercel `POST /api/v2/report/pdf` endpoint and secret provisioning:** owned by U5; deterministic qualification verifies the C-10 payload/eligibility/secret boundary via `DeterministicPdfRenderer` and `pdf_unavailable`, not the deployed Vercel route (documented caveat).
- **Live provider/web/PDF checks:** deliberately excluded from deterministic suite/CI; existing `live-smoke.yml`/`live-proof.yml` remain separate/manual and untouched.

## Deviations / Notes

- **AT-08/AT-10 outcome expectation:** current runtime admits classified unsupported claims and blocked sources as `completed_with_limitations` with four sections/notice (and U5 composer rejects a `COMPLETED` report with unresolved classified gaps). U7 tests assert that limitation-honest outcome rather than changing runtime source; no false `completed` pass.
- **TypeScript tooling prerequisite:** existing packages lack Prettier/ESLint configs/scripts and `u1-shell` lacks `test:coverage`; CI is intentionally fail-closed and `QUALIFICATION.md` documents this honestly rather than faking/passing missing tooling. A U7-only change touches no TS package so `typescript-checks` reports success with the no-changed-package note.
- **Local test DB override:** shared PostgreSQL 17 runs on port 55432, so verification set `SBDC_TEST_DATABASE_URL`; `tests/conftest.py` default remains port 5432. The shared PostgreSQL was not stopped.
- **No AI-DLC state/engine mutation or git commit/push:** U7 did not run engine state/review/next/report or commit/push per subagent boundaries; only U7-owned files/artifacts were created.
- **Host encoding/Black warning:** host Python 3.11.9 emits a Black target-version safety warning; Black/ruff/mypy still report clean on the changed files and project targets remain Python 3.12.
