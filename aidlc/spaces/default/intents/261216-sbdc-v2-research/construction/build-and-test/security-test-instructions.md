# Security Test Instructions — AI-SBDC V2

## Scope

Security validation covers authentication/authorization boundaries, secret redaction, browser storage/XSS/CSP controls, safe tool URL validation, report/PDF ownership and eligibility, deletion privacy, and CI/static secret checks. No live network or provider keys.

## Commands

1. Python security/redaction/deletion:
   `SBDC_TEST_DATABASE_URL=postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_deletion.py services/research-runtime/tests/unit/test_validation.py services/research-runtime/tests/unit/test_observability.py services/research-runtime/tests/unit/test_research_tooling.py services/research-runtime/tests/unit/test_pdf_adapter_boundary.py -q`
   Expected: pass; sentinel absence from logs/events/responses; unsafe URLs blocked before transport.

2. U7 qualification security/static:
   `SBDC_TEST_DATABASE_URL=... python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/qualification -q`
   Expected: 29 passed (with shared 55432 PostgreSQL and env).

3. V2 PDF endpoint security:
   `cd u2-research-api && npx vitest run tests/v2-pdf-route.spec.ts`
   Expected: auth 401 variants, malformed 400, oversized 413, schema 422, renderer failure 503; no secret/raw run ID in logs.

4. Frontend security tests:
   `npm --prefix u1-shell test -- tests/v2/Security.test.ts`
   Expected: 7 files / 77 V2 tests pass, including history persistence/reopen/delete, CSP/XSS-source scan, credential-storage negatives, safe text rendering, and URL sanitization.

5. Static CI checks:
   - `.github/workflows/ci.yml` YAML parses; jobs `python-runtime`, `typescript-checks`, `shell-bundle-budget`; no path filters; no provider/application secrets.
   - Env templates contain names only; `.env` ignored/untracked.
   - No hardcoded provider secrets or public health route in runtime/CI sources.

## Security controls verified

- Capability is stored only in same-origin `localStorage` under `sbdc.v2.history`, never rendered, never placed in URL/query, and sent only as `Authorization: Bearer` to runtime origin.
- History entry removed only after successful `POST /runs/delete` 200.
- Strict CSP with no third-party scripts/fonts/iframes; React text rendering only; http/https-only evidence links.
- Safe tool URL validation blocks private/link-local/CGNAT/metadata/mapped IPs and unsafe schemes before transport; redirect chains revalidated.
- Report/PDF ownership and eligibility revalidated server-side; renderer failure returns explicit 503 `pdf_unavailable`, no false success.
- U4 max two rework cycles enforced by repository + SQL CHECK constraints.
- U5 deletion reports partial failure honestly and retries converge.
- CI uses test-only generated cursor secret; no provider/application secrets.
- TS tooling gap recorded honestly: `u2-research-api` lacks `format:check`/`lint` scripts and `u1-shell` lacks `test:coverage`; CI `typescript-checks` fails closed until scripts are reconciled.
