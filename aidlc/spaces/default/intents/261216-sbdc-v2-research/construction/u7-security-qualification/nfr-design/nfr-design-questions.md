# NFR Design Questions - u7-security-qualification

## Context and Scope

- **Unit:** `u7-security-qualification` (U7, kind packaging; depends on all feature Units).
- **Inputs:** U7 NFR requirements (`performance-requirements.md` NFR4.30, `security-requirements.md` NFR1.30-NFR1.32, `scalability-requirements.md`, `reliability-requirements.md` NFR2.30/NFR3.30/NFR5.30/NFR8.30-NFR8.32, `observability-requirements.md` NFR7.30, `tech-stack-decisions.md`), `functional-spec.md`/`rules.md`/`entities.md`, `contract-summary.md` (C-22), and U1/U2 CI/infrastructure baselines.
- **Purpose:** choose concrete qualification, CI, and packaging design patterns. Already settled: no runtime source changes; deterministic provider/web/PDF/clock doubles; real runtime/PostgreSQL; no live keys/network; always-run CI jobs; no gate weakening; no paid/AWS infrastructure; U6 UI/U5 live Vercel endpoint remain owned by their Units.

## Q1. [architect] How should U7 structure deterministic qualification and CI gates so they prove integration without modifying runtime source or faking unavailable paths?

Context: AT-01..AT-10 span runtime, workers, Auditor, report, PDF boundary, restart, isolation, and security. Some paths (U6 browser UI, deployed U5 Vercel endpoint, live provider) cannot be exercised in a keyless network-free Python suite, and some TS packages lack required format/lint/test:coverage tooling.

A. Put deterministic qualification tests under `services/research-runtime/tests/qualification/` using the existing real Harness + PostgreSQL + `ScriptedProvider`/`ScriptedWebTransport`/`DeterministicPdfRenderer`/`FakeClock` doubles, adding only a test-local deterministic provider subclass for all four claim classifications. Assert AT-01..AT-10, isolation, negative auth/validation/tool-permission/redaction, and restart/deletion directly; leave UI/live-Vercel paths as explicit documented caveats. Implement `.github/workflows/ci.yml` with three always-run no-path-filter jobs: Python 3.12 + ephemeral PostgreSQL 17 + migrations + Ruff/Black/mypy strict + full pytest incl. qualification with >=80% coverage; changed-TS-package fail-closed script check + exact `typecheck`/`test:coverage`/`format:check`/`lint` commands (success note when none changed); and u1-shell build + independent 150 KB gzip script. No provider/application secrets; live-smoke/live-proof untouched. Do not edit runtime source or fake missing TS tooling; document prerequisites. (Recommended)
B. Modify runtime source/tests to make AT coverage easier and add stub TS scripts/configs that pass without real checks.
C. Put qualification tests in a separate new service with duplicated runtime code and mock internal repositories instead of real PostgreSQL.
D. Make CI jobs path-filtered and allow skips for any changed package missing scripts, and run live provider calls for PDF/UI coverage.

[Answer]: A. Qualification tests under tests/qualification use the real runtime/PostgreSQL harness and existing deterministic external doubles (plus a test-local all-classifications provider double); assert AT-01..AT-10, isolation, negative auth/validation/tool/redaction, and restart/deletion; document U6 UI/U5 live-Vercel caveats. `.github/workflows/ci.yml` implements three always-run no-filter jobs with Python 3.12, ephemeral PostgreSQL 17, migrations, Ruff/Black/mypy strict, full pytest + qualification coverage >=80%, fail-closed changed-TS-package checks with exact commands (success note if none changed), and u1-shell build + independent 150 KB gzip gate; no provider/application secrets; existing live workflows untouched; no runtime source edits or fake TS tooling. [2026-12-17T23:58:00Z, **Mode:** chat]

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
