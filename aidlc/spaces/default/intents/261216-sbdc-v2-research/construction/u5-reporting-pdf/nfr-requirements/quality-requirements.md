# Quality Requirements — u5-reporting-pdf

Grounded in U5 `functional-spec.md`, `rules.md`, `requirements.md` (NFR8), `contract-summary.md` (C-09/C-10/C-17), and existing repository `pyproject.toml`/package configs.

## Quality Requirements

| ID | Requirement | Target / Constraint | Verification |
|---|---|---|---|
| NFR8.21 | Python coverage floor | Full `services/research-runtime` suite runs with pytest-cov and meets the team's ≥80% total line-coverage floor while covering U5 `u5_skeleton.py` (~95%); coverage thresholds are not lowered. | `python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests --cov=services/research-runtime/app --cov-report=term-missing --cov-fail-under=80 -q`; full suite green at ≥80%. |
| NFR8.22 | Python static quality | Changed U5 Python files pass existing Ruff, Black, and strict mypy configuration (`pyproject.toml`) without weakening rules or suppressions. | Scoped `ruff check`, `black --check`, and `mypy --config-file services/research-runtime/pyproject.toml` on `u5_skeleton.py` and U5 tests (and changed files) pass. |
| NFR8.23 | TypeScript strictness and coverage | `u2-research-api` passes strict `tsc --noEmit` and Vitest coverage with the existing config's aggregate `lines: 80` coverage threshold; V1 PDF tests remain green. Prettier/ESLint are absent/not configured in this package checkout; the missing scripts are recorded honestly rather than faked, and no thresholds are weakened. | `npm --prefix u2-research-api run typecheck` and `npm --prefix u2-research-api run test:coverage` pass; coverage output shows ≥80% lines overall/per tested files. |
| NFR8.24 | Existing CI/bundle gates preserved | U5 changes no `.github/workflows` file, no `u1-shell` source/config, and preserves the 150 KB gzip `u1-shell` bundle budget; CI ownership stays with U7 and existing gates are not weakened. | `git`/manifest review shows no CI or `u1-shell` changes; U6/U7 bundle budget check remains unchanged/within budget. |
| NFR8.25 | No new dependency or renderer regression | U5 introduces no new Python/Node dependency or second PDF renderer/library; existing `@react-pdf/renderer` path, V1 `/api/report/pdf`, and existing tests/configs remain behaviorally unchanged. | Static diff review of `package.json`/dependencies and `src/report/pdf.ts`; V1 PDF tests and full `u2-research-api` suite pass; no package/config edits. |
