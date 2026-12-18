# Pull Request: AI-SBDC V2

Branch: `v2-architecture-baseline` → `main`

## Summary
AI-SBDC V2 implements an evidence-driven agentic research platform across seven units (U1–U7), with deterministic local tests, CI workflow, and AI-DLC stage records.

## Changes
- U1: runtime foundation (FastAPI, LangGraph, PostgreSQL, ports).
- U2: director planning and approval deepening.
- U3: research workers/evidence registry.
- U4: evidence auditor and outcome classification.
- U5: report composition and V2 PDF export endpoint.
- U6: Research Desk V2 UI integration (screens, SSE, history, CSP/browser-storage controls).
- U7: security qualification tests and CI workflow.
- Build/Test and CI Pipeline stage records.

## Verification
- Python full suite: 328 passed, 91.81% line coverage.
- U2: 19 passed.
- U3: 93 passed.
- U4: 12 passed.
- U5: 30 Python + 20 TypeScript passed.
- U6: 158 frontend tests passed; typecheck clean; bundle 84,414 B gzip.
- U7: 29 qualification tests pass with shared PostgreSQL 55432 and env.
- TypeScript API: 105 passed, 90.81% lines, typecheck clean.
- Ruff/Black/mypy strict pass on changed Python files (Black `--fast` on host Python 3.11).
- CI YAML parses; jobs `python-runtime`, `typescript-checks`, `shell-bundle-budget`; no path filters; no provider/application secrets.

## Known caveats
- Host Python 3.11.9; CI must independently verify Python 3.12+.
- `u1-shell` now has `format:check` via Prettier and `test:coverage` via Vitest v8; ESLint is not configured because it cannot parse the installed TypeScript version, so CI treats `format:check` as optional and runs it only when present.
- `u2-research-api` still lacks `format:check` and `lint` scripts; CI treats them as optional. Strict `tsc --noEmit` and Vitest coverage are the available TypeScript gates.
- Live provider/web research is not enabled (`SBDC_WEB_TRANSPORT=unavailable`); deterministic tests only.
- Backend not started on this Windows host due event-loop limitation; tests used shared PostgreSQL.
- Manual accessibility browser QA not executed.

## Merge checklist
- [ ] Python 3.12 CI green.
- [ ] Full real end-to-end research cycle with real services.
- [ ] Restart recovery and safe deletion verified live.
- [ ] Open PR to `main` after CI green.
- [ ] Manual production approval and staging health check.
