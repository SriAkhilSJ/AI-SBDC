# Business Rules - u7-security-qualification

Grounded in `unit-of-work.md` (U7 packaging), `unit-of-work-story-map.md`, `stories.md` (AC4.3.1-AC4.3.4, AC4.6.1-AC4.6.3), `requirements.md` (NFR1, NFR5, NFR8), `scope-document.md` (AT-01 through AT-10), `V2-ACCEPTANCE-TESTS.md`, `contract-summary.md` (C-22), and `functional-design-questions.md` (Q1-Q2 = A). These rules are scoped to integrated qualification and packaging; they never weaken or contradict runtime Unit rules and add no product behaviour.

```yaml
rules:
  - id: BR8.1
    statement: The deterministic qualification harness verifies AT-01 through AT-10 through the real runtime and PostgreSQL using deterministic external doubles with no API keys or network access.
    category: constraint
    applies_to: services/research-runtime/tests/qualification/, AT-01..AT-10 evidence, CI python-runtime job
    trigger: U7 qualification or CI python-runtime job runs.
    logic: >-
      Exercise the full workflow through real FastAPI/orchestrator/repository/LangGraph/PostgreSQL code with
      deterministic doubles only at external ProviderGateway, public-web, PDF renderer, and clock boundaries.
      AT-01 end-to-end unfamiliar idea; AT-02 non-hardcoded cross-sector plans; AT-03 no execution before
      approval/rejection; AT-04 restart approval/resume; AT-05 concurrent admission and repository-port isolation;
      AT-06 evidence URL/date/excerpt provenance; AT-07 bounded two-cycle Auditor rework; AT-08 four-section report
      classification; AT-09 repeatable keyless/network-free execution; AT-10 blocked/unavailable sources reported as
      limitations with no fabricated evidence. Live provider/web/PDF checks remain separate and optional.
    violation_behavior: Fail qualification when any required AT assertion fails, is skipped/xfailed without executed behaviour, uses real keys/network, or reports a false pass; record UI/live-Vercel gaps explicitly rather than faking.
    source: [NFR5, AC4.6.1, AC4.6.2, AC4.6.3]

  - id: BR8.2
    statement: CI always runs the three required jobs with no path filters and fails closed when changed-package tooling or required configuration is missing.
    category: constraint
    applies_to: .github/workflows/ci.yml python-runtime, typescript-checks, shell-bundle-budget
    trigger: pull_request targeting main or push to main.
    logic: >-
      Trigger on pull_request (opened/synchronize/reopened) to main and push to main with no paths/paths-ignore
      filters. Run python-runtime, typescript-checks, and shell-bundle-budget on every run so each reports a status.
      typescript-checks computes changed files for u1-shell, u2-research-api, u3-contracts; for each changed package
      it checks package.json for typecheck, test:coverage, format:check, and lint and exits non-zero when any is
      missing before running npm ci and the exact commands. If no TS package changed, report success with an explicit
      note. shell-bundle-budget builds u1-shell and independently runs assert-bundle-budget.mjs.
    violation_behavior: Never skip a changed package's gate or downgrade a missing script/tool to a warning; fail the job and require the owning Unit to add real tooling.
    source: [NFR8, AC4.3.3]

  - id: BR8.3
    statement: Quality thresholds are never weakened; Python coverage floor, lint/format/typecheck, changed TS package gates, and the 150 KB gzip bundle budget remain enforced.
    category: constraint
    applies_to: python-runtime and typescript-checks and shell-bundle-budget quality gates
    trigger: Any CI or qualification run.
    logic: >-
      Enforce Python 3.12+ with Ruff check, Black --check, strict mypy on app, pytest full suite including
      tests/qualification with --cov-fail-under=80 on services/research-runtime/app. Changed TypeScript packages must
      pass tsc --noEmit, vitest coverage command, Prettier format check, and ESLint. u1-shell build must keep total
      JS/CSS gzip <= 150 * 1024 bytes via scripts/assert-bundle-budget.mjs and exit non-zero when exceeded. No
      threshold, config, test selection, or gate may be lowered or bypassed to make a step pass.
    violation_behavior: Fail the gate; any change to thresholds requires an explicit reviewed requirements/scope change.
    source: [NFR8, NFR1, AC4.6.2]

  - id: BR8.4
    statement: No secrets, provider keys, live credentials, or raw sensitive data enter CI, tests, env templates, logs, errors, or tracked files.
    category: security
    applies_to: ci.yml, .env.example, .gitignore, qualification tests, harness logs/errors
    trigger: CI configuration, env/secret hygiene checks, or qualification workflow execution.
    logic: >-
      CI uses no provider/application secrets and no secrets expressions; only ephemeral PostgreSQL test credentials
      and a generated test-only SBDC_CURSOR_SECRET. .env.example files contain variable names/empty placeholders
      only (plus the reserved SBDC_WEB_TRANSPORT=unavailable literal); services/research-runtime/.gitignore ignores
      .env, .env.* except .env.example, .venv/, __pycache__/, coverage/, .coverage; git check-ignore passes and no
      .env or credential file is tracked. Logs/errors contain only allowlisted fields and no raw capability, cursor,
      provider key, PDF adapter secret, raw idea input, or stack trace. Static scans reject committed sk-/AKIA-like
      provider secrets and public health/metrics routes.
    violation_behavior: Fail CI/qualification; never print or commit secret values; remove leaked values from artifacts.
    source: [NFR1, AC4.3.3]

  - id: BR8.5
    statement: Integrated security negative checks cover uniform unauthorized responses, request validation boundaries, safe read-only public-web tool permissions, and no silent provider fallback.
    category: security
    applies_to: qualification tests, runtime HTTP/API boundary, ResearchTooling, ProviderGateway behavior
    trigger: Security qualification suite runs.
    logic: >-
      Assert missing/malformed/unknown/foreign/deleted run capabilities return uniform 401 unauthorized_run with no
      run data; error envelopes never echo raw input/capability/stack traces. Assert invalid payloads (empty idea,
      missing place -> 422 place_required, unknown field, malformed JSON -> 400, invalid Idempotency-Key -> 400)
      create no run. Assert web fetch/search rejects unsafe schemes, userinfo, fragments, non-80/443 ports,
      localhost/private/link-local/metadata targets, private DNS resolution, and redirect-to-private before
      transport. Assert provider unavailability/blocked sources are explicit limitations/failures with no
      unapproved fallback or template completion. Assert run-scoped routes are run-agnostic and cross-run evidence
      cannot link to another run's claim.
    violation_behavior: Fail qualification; never weaken negative assertions or expose run data on authorization failure.
    source: [NFR1, AC4.3.1, AC4.3.2, AC4.3.4]

  - id: BR8.6
    statement: Qualification verifies restart/resume and deletion durability through real PostgreSQL and process restart.
    category: reliability
    applies_to: AT-04 restart scenario, deletion/restart qualification test, repository ports
    trigger: Qualification restart/deletion tests run.
    logic: >-
      Restart while awaiting approval, recover via startup recovery, and assert same plan/task IDs, same workflow
      thread, no provider re-plan, zero duplicate events/decisions, then approve and complete with completion
      duration including elapsed restart time. Complete a run with PDF export, delete through POST /runs/delete,
      assert all run-scoped categories removed across U1-U5 repositories, state becomes 401, tombstone replays the
      same-key 200 after another restart, and a different delete key returns 401.
    violation_behavior: Fail qualification when restart repeats work/creates duplicates or deletion leaves run data/access; never fake persistence with in-memory state.
    source: [NFR5, AC4.6.2]

  - id: BR8.7
    statement: Packaging reproduces the documented Python/PostgreSQL runtime and non-secret environment contract while leaving existing live workflows and deployment untouched.
    category: policy
    applies_to: services/research-runtime packaging, QUALIFICATION.md, ci.yml, existing workflows
    trigger: Packaging/CI review or fresh environment setup.
    logic: >-
      Pin Python >=3.12, runtime/dev requirements, forward-only SQL migrations plus PostgresSaver schema setup, and
      document run/migration/test commands. CI applies migrations to fresh ephemeral PostgreSQL before tests. Keep
      .github/workflows/live-smoke.yml and live-proof.yml untouched and optional; ci.yml never calls live provider
      or Vercel endpoints; no paid infrastructure or AWS dependency is introduced.
    violation_behavior: Fail packaging review if live workflows are modified/called by CI, migrations/readiness are skipped, or undocumented secrets are required.
    source: [NFR8, AC4.6.3]

  - id: BR8.8
    statement: U7 consumes declared contracts and repository ports for qualification and adds no product features, runtime API, or cross-Unit source changes.
    category: constraint
    applies_to: U7 source-manifest scope, qualification tests, runtime source ownership
    trigger: Any U7 code or artifact change.
    logic: >-
      Changes are limited to U7 packaging/qualification/test/CI paths and U7 record artifacts:
      .github/workflows/ci.yml, services/research-runtime/tests/qualification/,
      services/research-runtime/QUALIFICATION.md, and construction/u7-security-qualification/**. Do not modify
      runtime domain/application source owned by U1-U5, frontend owned by U6, other Unit design records,
      aidlc-state.md, git history/remote, or weaken existing tests/thresholds. Qualification uses declared public
      interfaces, deterministic doubles, and repository ports only.
    violation_behavior: Reject out-of-scope edits; report runtime issues to the owning Unit instead of patching their source in U7.
    source: [NFR1, NFR8, AC4.6.1]
```

## Human-Readable Rules Summary

| Rule | Summary |
|---|---|
| BR8.1 | Deterministic AT-01..AT-10 harness through real runtime/PostgreSQL with external doubles only; no keys/network |
| BR8.2 | CI always runs three required jobs with no path filters; missing changed-package scripts fail closed |
| BR8.3 | Never weaken 80% coverage, Ruff/Black/mypy strict, TS gates, or 150 KB gzip bundle budget |
| BR8.4 | No secrets/keys/raw sensitive data in CI, env templates, logs/errors, or tracked files; env names only |
| BR8.5 | Uniform 401 auth negatives, validation negatives, safe tool URL/SSRF/redirect restrictions, no silent fallback |
| BR8.6 | Restart/resume and deletion durability verified through real PostgreSQL and process restart |
| BR8.7 | Reproducible Python/PostgreSQL packaging/config; migrations in CI; live workflows untouched/optional |
| BR8.8 | U7 consumes contracts/ports only; no product features/runtime source changes; scope limited to U7 paths |
