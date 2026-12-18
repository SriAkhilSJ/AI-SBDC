# Security Design - u7-security-qualification

Grounded in `nfr-requirements/security-requirements.md` (NFR1.30-NFR1.32), `nfr-requirements/observability-requirements.md` (NFR7.30), `functional-spec.md` (WF-1, WF-2), `rules.md` (BR8.1, BR8.4, BR8.5, BR8.8), `contract-summary.md` (C-01/S-01, C-10, C-11, C-12, C-22), and `nfr-design-questions.md` (Q1 = A).

## Design Summary

U7 performs defense-in-depth verification without adding a new trust boundary or changing runtime security code. It uses real runtime HTTP/ASGI and repository ports with deterministic external doubles; static repository/workflow scans verify packaging hygiene; and any runtime defect is reported to the owning Unit instead of patched in U7 source.

## Secret, Environment, and Packaging Hygiene (NFR1.30)

- `test_security_config_ci_static.py` parses `.github/workflows/ci.yml` and asserts: PR-to-main/push-to-main triggers, no `paths`/`paths-ignore`, required jobs present, Python 3.12, ephemeral PostgreSQL service with healthcheck, migrations command, Ruff/Black/mypy strict, `--cov-fail-under=80`, changed-package script presence check with exact commands, bundle-budget script, no GitHub `secrets.*` expression, no provider/PDF/Vercel secret env names, and no `sk-`-like value. Existing `live-smoke.yml`/`live-proof.yml` must exist and are not referenced/called by `ci.yml`.
- Env templates: runtime `.env.example` must name all required runtime provider/database/cursor/frontend/PDF variables with empty values except the reserved `SBDC_WEB_TRANSPORT=unavailable`; existing `u2-research-api/.env.example` must keep `VELONA_API_KEY` empty; no value may match a provider-key pattern.
- Ignore/tracking: runtime `.gitignore` contains `.env`, `.env.*`, `!.env.example`, `.venv/`, `__pycache__/`, `coverage/`, `.coverage`; `git check-ignore -q services/research-runtime/.env` succeeds; `git ls-files` contains no `.env`/`.env.*` except `.env.example`.
- Source/route scan: runtime `app/**/*.py` contains no `sk-`/`AKIA` literal; `app/api/routes.py` contains no `/health` or `/metrics` route and no run ID path parameter (`/runs/{...}`), while documented `/api/v2/runs/...` routes exist; `app/config.py` retains key-name-only `ConfigError` startup validation.

## Integrated Security Negative Design (NFR1.31)

- **Authorization negatives:** via real ASGI client, request `/api/v2/runs/state` with no header, malformed bearer, non-bearer scheme, and unknown 43-char capability; every response must be 401 `unauthorized_run` with no `run_id` data. A second completed run's token returns only its own place/inputs and never includes the other token.
- **Input validation negatives:** create-run requests with empty/whitespace idea, missing place, blank place, unknown extra field, malformed JSON, and non-UUID idempotency key must return 422/400 safe error envelopes with allowlisted code, no raw input echo, no capability/traceback, and no new run row; blank place must include field error `place` code `place_required`.
- **Redaction negatives:** captured logger records must contain only `ALLOWED_LOG_FIELDS`; concatenated captured logs must not contain run tokens, cursor secret, raw idea text, or `Traceback`; error responses must not echo raw input/capability/stack traces.
- **Tool permission negatives:** call real `ResearchTooling.fetch` with parameterized unsafe URLs (`file://`, `ftp://`, `javascript:`, `data:`, loopback `127.0.0.1`, metadata `169.254.169.254`, RFC1918 `10.0.0.5`, `localhost`, fragment, userinfo, non-80/443 port) and fake public resolver; every call raises `ToolCallError` code `source_blocked`/`retryable=False` with zero transport calls. Also test private DNS resolution returning `10.1.2.3` and a public page returning 302 Location to `http://192.168.1.10/secret`; fetch must fail blocked and never call transport with the private address.
- **No silent fallback/fabrication:** AT-07/AT-10 tests assert explicit provider/source limitation outcomes, no fourth rework cycle, no fabricated competitor evidence, no report/PDF for stopped outcomes, and no live provider/PDF transport invocation (monkeypatched live methods raise if called).

## Run Isolation Design (NFR1.32)

- Concurrent `create_run` calls are gathered with `asyncio.gather`; exactly one 201 and one 409 `conflict` with `recovery_action=resume` are returned and exactly one run row exists.
- Two sequential completed runs are checked through their own bearer capabilities: inputs/report IDs differ, evidence rows and run events carry only their own `run_id` and are disjoint across runs, plans have different plan IDs, foreign report export returns 404 `not_found`, a run-A claim linked to run-B evidence stays `unsupported` with no links, and deleting run A leaves run B reachable.
- U7 reads/writes only through existing HTTP gateway and repository ports; no direct cross-Unit SQL is added in tests, and no runtime baseline configuration/secret is changed.

## Security Handoff and Verification

- U1/U3 own runtime auth/validation/tooling implementations; U5 owns the C-10 PDF secret and Vercel endpoint; U6 owns browser-storage/CSP/XSS tests for its documented local-history exception. U7 consumes C-22 contracts and doubles only.
- Verification: `tests/qualification/test_security_config_ci_static.py` and security/negative tests in `test_at01_at10_qualification.py`; full inherited U1/U3 suites remain green; no runtime source modified by U7.

## Traceability

- NFR1.30 -> secret/env/packaging hygiene.
- NFR1.31 -> integrated security negative qualification.
- NFR1.32 -> run isolation and repository-port scoping.
- NFR7.30 -> allowlisted logs/safe errors (see `observability-design.md`).
