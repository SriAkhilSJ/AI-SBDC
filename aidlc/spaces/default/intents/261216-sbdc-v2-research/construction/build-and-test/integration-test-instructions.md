# Integration Test Instructions — AI-SBDC V2

## Scope

Integration tests validate cross-unit behavior through shared PostgreSQL, EventSink, SSE/SSE client contracts, report composition + PDF export, deletion, and restart recovery. Unit-scoped tests already passed; this file records the integrated commands and expected gates.

## Commands (workspace root unless noted)

1. Python full integrated suite:
   `SBDC_TEST_DATABASE_URL=postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests --cov=services/research-runtime/app --cov-report=term-missing --cov-fail-under=80 -q`
   Expected: all tests pass; coverage >=80%.

2. U5 report/PDF/deletion integrated regression:
   `SBDC_TEST_DATABASE_URL=... python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd/test_auditor_outcomes_report.py services/research-runtime/tests/unit/test_auditor.py services/research-runtime/tests/e2e/test_u1_walking_skeleton_e2e.py services/research-runtime/tests/unit/test_deletion.py -q`
   Expected: pass.

3. U7 qualification integrated:
   `SBDC_TEST_DATABASE_URL=... python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/qualification -q`
   Expected: 29 passed.

4. TypeScript API integrated:
   `cd u2-research-api && npm run typecheck && npm run test:coverage`
   Expected: typecheck clean; 105 tests passed; >=80% lines.

5. Frontend integrated:
   `npm --prefix u1-shell run typecheck && npm --prefix u1-shell test && npm --prefix u1-shell run build`
   Expected: typecheck clean; 158 tests passed; bundle <=150 KB gzip.

## Cross-unit integration checks

- RunGateway SSE cursor replay/reconnect/dedup uses opaque run-bound cursor and `Last-Event-ID`, never capability in URL.
- Report composition persists exactly four sections and emits `report_section_delta` x4 then `report_completed`.
- PDF export eligibility re-validates lifecycle/report ownership; renderer failure yields 503 `pdf_unavailable` and persisted failed status; retry succeeds.
- U4 max two rework cycles enforced by repository + schema; third attempt returns `invalid_state`.
- U5/U4 deletion removes only owned rows and reports partial failure honestly with retry convergence.
- Restart recovery preserves run state and avoids duplicate U3 work (AT-04).
- History index persists only whitelisted capability+label+status and removes entry only after successful delete 200.
- Strict CSP/no third-party scripts/fonts; no provider credentials in browser storage.

## Environment notes

- Shared PostgreSQL must be started on port 55432 with user `sbdc_runtime`, password `sbdc_test`, database `sbdc_v2_test`.
- Default port 5432 service cluster uses different credentials and is not the test target.
- No API keys or live network calls are used in deterministic tests.
