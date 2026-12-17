# AI-SBDC V2 Research Runtime (U1 walking skeleton)

Single-process Python modular monolith: FastAPI `/api/v2` HTTP/SSE gateway,
LangGraph orchestration with a PostgreSQL `PostgresSaver` checkpointer, durable
PostgreSQL repositories, and minimal real U2–U5 skeleton adapters behind
declared in-process ports. External LLM provider, public-web, and PDF renderer
boundaries are replaceable by deterministic doubles for tests.

## Prerequisites

- Python 3.12+ and `pip`
- Local PostgreSQL 16+ reachable at `SBDC_DATABASE_URL`

From the workspace root:

```powershell
python -m pip install -r services/research-runtime/requirements-dev.txt
# or: python -m pip install -e "services/research-runtime[dev]"
```

## Configuration

Configuration is loaded only from environment variables (see `.env.example`
for names; never commit real values). Startup fails closed with a safe
diagnostic when a required key is missing or malformed.

- `SBDC_CURSOR_SECRET` — required, at least 32 random bytes, no default.
- `SBDC_DATABASE_URL` — required PostgreSQL connection string for `sbdc_v2`.
- `SBDC_DATABASE_SCHEMA` — optional schema name (default `public`).
- `SBDC_PROVIDER_API_KEY`, `SBDC_PROVIDER_BASE_URL`, `SBDC_PROVIDER_MODEL` —
  approved provider configuration; validated only when configured.
- `SBDC_RUNTIME_BASE_URL` — public runtime base URL (`http://127.0.0.1:8000/api/v2`).
- `SBDC_ALLOWED_ORIGIN` — single explicit frontend origin (no wildcard) if CORS is needed.
- `SBDC_PDF_ADAPTER_SECRET` — optional server-side U5 boundary secret; never logged or returned.
- `SBDC_PDF_RENDERER_URL` — optional C-10 PDF renderer endpoint
  (`https://<frontend-host>/api/v2/report/pdf`); leave unset in U1 to keep PDF
  export explicitly unavailable (503 `pdf_unavailable`). The U5/C-10 report
  boundary owns this integration.
- `SBDC_WEB_TRANSPORT` — reserved U1 key. Only `unavailable` is accepted: the
  live public-web transport (pinned resolved-address read-only fetch) is
  deferred for U1 to owner `u3-research-workers-evidence`; mandatory workers
  fail honestly with no fabricated evidence rather than using an unapproved
  data source.

## Migrations and checkpointer setup

Run the forward-only SQL migration command and LangGraph `PostgresSaver` schema
setup before serving (use the migration role/owner for this command):

```powershell
$env:SBDC_DATABASE_URL = "postgresql://<user>:<password>@127.0.0.1:5432/sbdc_v2"
python -m app.persistence.migrations
```

To target a non-public schema, also set `SBDC_DATABASE_SCHEMA=<schema>`.

## Run the service

From `services/research-runtime` (binds loopback `127.0.0.1:8000` by default; single worker):

```powershell
$env:SBDC_CURSOR_SECRET = "<32+ random bytes>"
$env:SBDC_DATABASE_URL = "postgresql://<runtime-role>:<password>@127.0.0.1:5432/sbdc_v2"
python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

No public health or metrics route is exposed; startup performs a fail-closed
readiness check (secrets, database connectivity, applied schema and
`PostgresSaver` tables) and runs the recovery scanner for non-terminal runs and
pending deletions (`create_app()` runs recovery by default; tests may opt out
with `recover_on_startup=False`). Uvicorn access logging is disabled in the
documented command, in `python -m app.main`, and by the runtime logging setup so
SSE cursor query strings are never written to access logs; structured
allowlisted request logs record only the route template.

## Tests and quality checks (workspace root)

The default suite is deterministic and network-free: provider, public-web, and
PDF boundaries use deterministic doubles; only local PostgreSQL is required.
Tests use `SBDC_TEST_DATABASE_URL` when set, otherwise
`postgresql://sbdc_runtime:sbdc_test@127.0.0.1:5432/sbdc_v2_test`. The fixture
creates an isolated schema, applies migrations, and truncates rows per test.

```powershell
python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit/test_runner_smoke.py -q
python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/bdd -q
python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/unit -q
python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/integration -q
python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests --cov=services/research-runtime/app --cov-report=term-missing --cov-fail-under=80 -q
python -m pytest -c services/research-runtime/pyproject.toml services/research-runtime/tests/e2e/test_u1_walking_skeleton_e2e.py -q
python -m ruff check services/research-runtime
python -m black --check services/research-runtime
python -m mypy --config-file services/research-runtime/pyproject.toml services/research-runtime/app
```

The E2E command (`tests/e2e/test_u1_walking_skeleton_e2e.py`) is the U1
construction verification command.
