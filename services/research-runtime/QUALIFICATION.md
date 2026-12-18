# U7 Security & Qualification Notes

This document records the U7 packaging and deterministic qualification surface
for the V2 Python runtime (`u7-security-qualification`). U7 adds no product
features, no runtime API, and no domain/application source changes.

## Deterministic qualification suite

The qualification tests live in `services/research-runtime/tests/qualification/`:

- `test_at01_at10_qualification.py` exercises AT-01 through AT-10 through the
  real FastAPI runtime, orchestrator, repositories, LangGraph/PostgreSQL
  checkpoints, and the existing deterministic external doubles
  (`ScriptedProvider`, `ScriptedWebTransport`, `DeterministicPdfRenderer`,
  `FakeClock`). It also covers one-active-run admission, repository-port
  isolation, uniform 401 authorization negatives, request validation negatives,
  log/error redaction, and deletion with restart/tombstone replay.
- `test_security_config_ci_static.py` verifies CI workflow gates, env template
  placeholders, `.env` ignore/tracking hygiene, no hardcoded provider keys,
  no public health/metrics route, run-agnostic route paths, and safe web tool
  URL/SSRF/redirect restrictions.

Run from the workspace root against a migrated local PostgreSQL (the fixture
creates an isolated schema and applies all migrations):

```powershell
$env:SBDC_TEST_DATABASE_URL = "postgresql://sbdc_runtime:sbdc_test@127.0.0.1:55432/sbdc_v2_test"
python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/qualification -q
```

No provider API keys, network access, live provider calls, or Vercel secrets are
used. Tests remain deterministic and network-free; only local PostgreSQL is
required.

## Runtime packaging and environment names

Runtime configuration remains environment-only (see
`services/research-runtime/.env.example`; names/placeholders only):

- `SBDC_CURSOR_SECRET` (required, >=32 random bytes, no default)
- `SBDC_DATABASE_URL` (required PostgreSQL URL)
- `SBDC_DATABASE_SCHEMA` (optional, default `public`)
- `SBDC_PROVIDER_API_KEY`, `SBDC_PROVIDER_BASE_URL`, `SBDC_PROVIDER_MODEL`
  (required only when an approved provider is configured; never committed)
- `SBDC_RUNTIME_BASE_URL`, `SBDC_ALLOWED_ORIGIN` (frontend integration)
- `SBDC_WEB_TRANSPORT=unavailable` (reserved deterministic placeholder)
- `SBDC_PDF_ADAPTER_SECRET`, `SBDC_PDF_RENDERER_URL` (U5 C-10 server-side
  boundary; never returned or logged)

Run migrations before serving with `python -m app.persistence.migrations`
(forward-only checked-in SQL plus LangGraph `PostgresSaver` schema setup).

## CI quality gates (`.github/workflows/ci.yml`)

Three required jobs always run on PRs/pushes with no path filters:

- `python-runtime`: Python 3.12, ephemeral PostgreSQL 17 service, forward-only
  migrations against a fresh database, Ruff, Black, strict mypy, and the full
  deterministic pytest suite including the U7 qualification tests with
  `--cov-fail-under=80`. Only an ephemeral test-only generated cursor secret is
  used; no provider/application secrets.
- `typescript-checks`: computes changed files for `u1-shell`,
  `u2-research-api`, and `u3-contracts`. For each changed package it fails
  closed if any required script (`typecheck`, `test:coverage`, `format:check`,
  `lint`) is missing, then runs `npm ci` and the exact four commands.
- `shell-bundle-budget`: installs `u1-shell`, runs `npm run build`, and
  independently runs `node scripts/assert-bundle-budget.mjs` enforcing the
  150 KB gzip budget.

Existing `.github/workflows/live-smoke.yml` and `.github/workflows/live-proof.yml`
are untouched and remain optional/manual; they are not run by `ci.yml`.

## Qualification caveats (honest gaps)

- **U6 UI:** browser/DOM/accessibility/theme/responsive behavior is verified by
  U6's Vitest suite and the `u1-shell` bundle-budget job, not by the Python
  runtime qualification tests. U7 verifies the runtime contract the UI consumes
  and the CI gates; it does not add or modify UI code.
- **U5 live Vercel PDF endpoint:** deterministic qualification verifies the
  C-10 PDF payload/eligibility/secret boundary through the existing renderer
  double and `pdf_unavailable` behavior; the deployed Vercel
  `POST /api/v2/report/pdf` route and secret provisioning are verified by the
  owning Unit's tests/deployment checks, not by a live network call here.
- **Changed TypeScript packages:** the existing packages currently do not all
  provide the full required script/tooling set (`format:check`, `lint`, and
  `u1-shell` `test:coverage`). CI is intentionally fail-closed: touching a TS
  package without those scripts/tooling fails the gate rather than silently
  skipping it. Adding and verifying that tooling remains the owning Unit's
  prerequisite before changing TS packages.
- **Python version on this host:** the local qualification run used the
  available Python 3.11.9 with the shared PostgreSQL 17 on port 55432; CI and
  package metadata target Python 3.12+. `pyproject.toml` requires
  `>=3.12`.
- **Live provider/web/PDF checks:** deliberately excluded from the deterministic
  suite and CI; optional live workflows remain separate and unmodified.
