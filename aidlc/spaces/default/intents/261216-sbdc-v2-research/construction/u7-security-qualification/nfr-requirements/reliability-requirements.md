# Reliability Requirements - u7-security-qualification

Grounded in `functional-spec.md` (WF-1, WF-3, WF-4), `rules.md` (BR8.1, BR8.2, BR8.3, BR8.6, BR8.7), `requirements.md` (FR16, FR18, NFR2, NFR3, NFR5, NFR8), `contract-summary.md` (C-22, timeout/retry/error/deletion rules), and `nfr-requirements-questions.md` (Q1 = A). Targets are deterministic qualification gates, not production availability claims.

## Requirement Summary

U7 qualifies durability, restart/resume, deletion, bounded failure handling, deterministic testability, and engineering quality gates without changing runtime code. The suite uses the real runtime and PostgreSQL, deterministic doubles only at external boundaries, and fails honestly on required-behaviour gaps.

## Reliability and Durability Requirements (NFR2)

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR2.30 | Restart/resume and deletion durability qualification | After a runtime restart while `awaiting_approval`, startup recovery resumes the same plan/task IDs and workflow `thread_id` without re-planning, duplicate events/checkpoints, or extra decisions; approval after restart completes with one `plan_approved`/`run_completed` and duration >= elapsed restart time. Deletion of a completed run with PDF export removes all run-scoped categories across U1-U5 repositories, revokes state access (401), survives another restart, replays the stored 200 for the same delete key, and rejects a different key with 401. | `test_at04_approval_and_workflow_resume_after_runtime_restart`, `test_deletion_removes_all_run_data_and_revokes_capability_across_restart`, existing U1 restart/deletion suites. |

## Timeout, Retry, and Failure Handling Requirements (NFR3)

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR3.30 | Honest provider/source failure and no silent fallback qualification | A permanent competitor search outage produces `stopped_with_limitations` with zero competitor evidence IDs, preserved market evidence, explicit failure/limitation reason, no report/PDF, and terminal `run_stopped`; a blocked/private redirect source produces a disclosed limitation, 11 remaining traceable evidence records, no blocked/private URL leakage, and an honest `completed_with_limitations` report with limitations notice; unsupported claims trigger at most two bounded Auditor rework cycles and are never labelled verified; live provider calls are never invoked (patched live transport methods would fail the test if called). | AT-07, AT-09, AT-10 tests; tool URL block tests; static no-fallback checks. |

## Deterministic Testability Requirements (NFR5)

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR5.30 | Keyless, network-free AT-01..AT-10 qualification | All AT-01..AT-10 scenarios execute through the real runtime/PostgreSQL with deterministic provider/web/PDF/clock doubles, no API keys, no external network, and repeatable normalized output across repeated runs; live checks remain separate/optional and are not invoked by CI or qualification. | `tests/qualification/test_at01_at10_qualification.py` all 15 tests; AT-09 repeatability/no-key test; CI python-runtime job env (no provider keys). |

## Engineering Quality Gates (NFR8)

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR8.30 | Always-run CI jobs with fail-closed changed-package checks | `.github/workflows/ci.yml` triggers on PR to main and push to main with no path filters and defines `python-runtime`, `typescript-checks`, and `shell-bundle-budget` always-run jobs; `typescript-checks` computes changed packages and fails non-zero when a changed package lacks any of `typecheck`, `test:coverage`, `format:check`, `lint`; no TS package changed reports success with note; no silent skip/weakening. | Static CI test in `test_security_config_ci_static.py`; workflow review; local YAML parse check. |
| NFR8.31 | Enforced coverage, lint, format, typecheck, and bundle-budget gates | `python-runtime` runs Python 3.12 with ephemeral PostgreSQL, applies migrations, runs Ruff, Black, strict mypy, and full pytest incl. qualification with `--cov-fail-under=80`; `shell-bundle-budget` runs `u1-shell` build and independently runs `assert-bundle-budget.mjs` enforcing 150 KB gzip; changed TS packages run exact coverage/typecheck/format/lint commands. Thresholds are never lowered or bypassed. | CI static test, full pytest coverage evidence in `code-summary.md`, existing `assert-bundle-budget.mjs` inspection, changed-package command assertions. |
| NFR8.32 | Packaging reproducibility and no quality-target weakening | Python >=3.12 pinned runtime/dev manifests, forward-only SQL migrations + PostgresSaver setup, non-secret `.env.example` names, `.gitignore` env rules, and `QUALIFICATION.md` run/test/caveat documentation allow reproducing the MVP demo environment; existing live workflows remain untouched/optional; no threshold reduction or skipped required tests. | Static env/CI tests, migration command in CI, `QUALIFICATION.md`, `source-manifest.json` scope check, `code-summary.md` caveats. |

## Traceability

- NFR2 -> NFR2.30.
- NFR3 -> NFR3.30.
- NFR5 -> NFR5.30.
- NFR8 -> NFR8.30, NFR8.31, NFR8.32.
