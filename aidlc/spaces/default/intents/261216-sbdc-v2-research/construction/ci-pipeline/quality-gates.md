# Quality Gates — CI Pipeline

## Required jobs (all always run)

1. `python-runtime`
   - Ruff lint passes.
   - Black format check passes.
   - Strict mypy passes (`pyproject.toml`).
   - Full pytest suite passes with `--cov-fail-under=80`.
   - Migrations apply to fresh PostgreSQL.
   - `.env` ignored/untracked.
   - No provider/application secrets.

2. `typescript-checks`
   - No path filters: changed TS package detection runs for every PR/push.
   - If no TS package changed, job reports success with no package steps.
   - If a TS package changed, it must define `typecheck`, `test:coverage`, `format:check`, and `lint`; missing scripts fail the job.
   - Changed package must pass `npm ci`, `npm run typecheck`, `npm run test:coverage`, `npm run format:check`, `npm run lint`.

3. `shell-bundle-budget`
   - `u1-shell` build succeeds.
   - Total gzip <= 150 KB (`assert-bundle-budget.mjs`).

## Release gate

A PR is merge-ready only when all three required jobs are green. Manual production approval and staging health check remain required per team deployment practice. No gate is bypassed or weakened.

## Known caveats

- `u1-shell` and `u2-research-api` currently lack some required TS scripts (`format:check`, `lint`, and `test:coverage` for `u1-shell`), so `typescript-checks` fails closed for changes to those packages until owners reconcile scripts/configs or workflow policy is updated. This is recorded honestly, not bypassed.
- Python runtime is validated on Python 3.12 in CI; local verification used Python 3.11.9.
- Black uses `--check` (no `--fast` in CI).
- No hosted accessibility/manual browser QA gate is automated; U6 records that caveat.
