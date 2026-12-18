"""U7 static security, environment hygiene, configuration and CI gate qualification.

Traceability: NFR1.1, NFR1.4-NFR1.7, NFR5.5, NFR8.7-NFR8.11; AT-09; U7 CI/packaging.
These tests inspect repository-relative files only; they need no network or secrets.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

from app.adapters.research_tooling import (
    RawFetchResponse,
    ResearchTooling,
    ToolCallError,
)
from tests.support.doubles import ScriptedWebTransport

REPO_ROOT = Path(__file__).resolve().parents[4]


def _read(relative_path: str) -> str:
    return (REPO_ROOT / relative_path).read_text(encoding="utf-8")


def _env_names(relative_path: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in _read(relative_path).splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        values[name.strip()] = value.strip()
    return values


def test_ci_workflow_has_always_run_required_jobs_without_path_filters_or_live_secrets() -> (
    None
):
    """NFR8.10/NFR8.11: ci.yml always runs python-runtime, typescript-checks, shell-bundle-budget; no filters/secrets."""
    ci_path = REPO_ROOT / ".github" / "workflows" / "ci.yml"
    assert ci_path.is_file()
    ci = ci_path.read_text(encoding="utf-8")

    assert "pull_request:" in ci and "push:" in ci
    assert "paths:" not in ci
    assert "paths-ignore:" not in ci
    for job in ("python-runtime:", "typescript-checks:", "shell-bundle-budget:"):
        assert job in ci

    # Python runtime gate: Python 3.12, ephemeral PostgreSQL, migrations, strict lint/format/mypy, coverage >= 80%.
    assert 'python-version: "3.12"' in ci
    assert "postgres:" in ci
    assert "pg_isready" in ci
    assert (
        "python -m app.persistence.migrations" in ci
        or "app.persistence.migrations" in ci
    )
    assert "ruff check" in ci
    assert "black --check" in ci
    assert "mypy" in ci
    assert "--cov-fail-under=80" in ci
    assert "pytest" in ci

    # TypeScript gate: fail-closed script presence check, then exact coverage/typecheck/format/lint commands.
    assert "package.json" in ci
    for script in ("typecheck", "test:coverage", "format:check", "lint"):
        assert script in ci
    assert "npm run test:coverage" in ci
    assert "npm run format:check" in ci
    assert "npm run lint" in ci

    # Shell bundle budget gate uses the real failing 150 KB gzip budget script (never removed/weakened).
    assert "assert-bundle-budget.mjs" in ci
    assert "npm run build" in ci
    assert "150" in _read("u1-shell/scripts/assert-bundle-budget.mjs")

    # No provider/application secrets in the deterministic CI workflow.
    assert re.search(r"\$\{\{\s*secrets\.", ci) is None
    assert "SBDC_PROVIDER_API_KEY" not in ci
    assert "SBDC_PDF_ADAPTER_SECRET" not in ci
    assert "VELONA_API_KEY" not in ci
    assert not re.search(r"sk-[A-Za-z0-9]{8,}", ci)
    # Existing live workflows stay present and untouched by CI logic.
    assert (REPO_ROOT / ".github" / "workflows" / "live-smoke.yml").is_file()
    assert (REPO_ROOT / ".github" / "workflows" / "live-proof.yml").is_file()
    assert "live-smoke.yml" not in ci and "live-proof.yml" not in ci


def test_env_templates_contain_names_only_and_env_files_are_gitignored() -> None:
    """NFR1.1: .env.example files hold names/safe placeholders only; real env files are ignored and untracked."""
    runtime_env = _env_names("services/research-runtime/.env.example")
    for required_name in (
        "SBDC_CURSOR_SECRET",
        "SBDC_DATABASE_URL",
        "SBDC_PROVIDER_API_KEY",
        "SBDC_PROVIDER_BASE_URL",
        "SBDC_PROVIDER_MODEL",
        "SBDC_RUNTIME_BASE_URL",
        "SBDC_ALLOWED_ORIGIN",
        "SBDC_PDF_ADAPTER_SECRET",
        "SBDC_PDF_RENDERER_URL",
    ):
        assert required_name in runtime_env, required_name
    for name, value in runtime_env.items():
        if name == "SBDC_WEB_TRANSPORT":
            assert value == "unavailable"
        else:
            assert value == "", f"{name} must be an empty placeholder"
        assert not re.search(r"sk-[A-Za-z0-9]{8,}", value)

    api_env = _env_names("u2-research-api/.env.example")
    assert api_env.get("VELONA_API_KEY") == ""
    assert not any(
        re.search(r"sk-[A-Za-z0-9]{8,}", value) for value in api_env.values()
    )

    runtime_ignore = _read("services/research-runtime/.gitignore")
    for pattern in (
        ".env",
        ".env.*",
        "!.env.example",
        ".venv/",
        "__pycache__/",
        "coverage/",
        ".coverage",
    ):
        assert pattern in runtime_ignore

    ignored = subprocess.run(
        ["git", "check-ignore", "-q", "services/research-runtime/.env"],
        cwd=REPO_ROOT,
        check=False,
    )
    assert ignored.returncode == 0

    tracked = subprocess.run(
        ["git", "ls-files"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    for path in tracked:
        name = Path(path).name
        if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
            pytest.fail(f"tracked env file must not be committed: {path}")


def test_runtime_and_ci_sources_contain_no_hardcoded_provider_secrets_and_no_public_health_route() -> (
    None
):
    """NFR1.1/FR19/C-01: no committed provider keys, no public health/metrics routes, key-only startup diagnostics."""
    runtime_files = list(
        (REPO_ROOT / "services" / "research-runtime" / "app").rglob("*.py")
    )
    assert runtime_files
    secret_pattern = re.compile(r"(sk-[A-Za-z0-9]{8,}|AKIA[0-9A-Z]{16})")
    for path in runtime_files:
        text = path.read_text(encoding="utf-8")
        assert not secret_pattern.search(text), path
    routes_text = _read("services/research-runtime/app/api/routes.py")
    assert "/health" not in routes_text and "/metrics" not in routes_text
    assert "@router." in routes_text

    # Run-scoped route paths remain run-agnostic (no /runs/{run_id} path parameter).
    assert re.search(r"/runs/\{[^}]+\}", routes_text) is None
    assert '"/runs/state"' in routes_text

    config_text = _read("services/research-runtime/app/config.py")
    assert "SBDC_CURSOR_SECRET" in config_text
    assert "SBDC_PROVIDER_API_KEY" in config_text
    assert "SBDC_PDF_ADAPTER_SECRET" in config_text
    assert "ConfigError" in config_text


@pytest.mark.parametrize(
    "unsafe_url",
    [
        "file:///etc/passwd",
        "ftp://example.com/resource",
        "javascript:alert(1)",
        "data:text/html,hello",
        "http://127.0.0.1/admin",
        "http://169.254.169.254/latest/meta-data",
        "http://10.0.0.5/internal",
        "http://localhost:8000/api/v2/runs",
        "https://example.com/path#fragment",
        "https://user:pass@example.com/",
        "http://example.com:8080/",
    ],
)
async def test_safe_tool_permissions_block_unsafe_and_private_targets_before_transport(
    unsafe_url: str,
) -> None:
    """FR19/AT-10 tool-permission negative: unsafe URLs never reach the web transport."""
    transport = ScriptedWebTransport()

    def _resolver(_hostname: str) -> list[str]:
        return ["93.184.216.34"]

    tooling = ResearchTooling(transport=transport, resolver=_resolver)
    with pytest.raises(ToolCallError) as raised:
        await tooling.fetch(unsafe_url)
    assert raised.value.code == "source_blocked"
    assert raised.value.retryable is False
    assert transport.fetch_calls == []
    assert transport.search_calls == []


async def test_safe_tool_permissions_block_private_dns_resolution_and_redirect_to_private() -> (
    None
):
    """FR19: private resolved address and redirect-to-private are rejected before any private request."""
    transport = ScriptedWebTransport()

    def _resolver(hostname: str) -> list[str]:
        if hostname.startswith("private"):
            return ["10.1.2.3"]
        return ["93.184.216.34"]

    tooling = ResearchTooling(transport=transport, resolver=_resolver)
    with pytest.raises(ToolCallError):
        await tooling.fetch("https://private.example.com/page")
    assert transport.fetch_calls == []

    transport.pages["https://public.example.com/start"] = RawFetchResponse(
        status_code=302,
        headers={"Location": "http://192.168.1.10/secret"},
        content_type="text/plain",
    )
    with pytest.raises(ToolCallError) as raised:
        await tooling.fetch("https://public.example.com/start")
    assert raised.value.code == "source_blocked"
    assert all("192.168.1.10" not in url for url, _timeout in transport.fetch_calls)


def test_ts_packages_required_gate_scripts_and_u1_bundle_script_exist_or_fail_closed() -> (
    None
):
    """NFR8.7-NFR8.11: CI checks required scripts fail-closed; bundle-budget script and threshold are real."""
    for package in ("u1-shell", "u2-research-api", "u3-contracts"):
        manifest: dict[str, Any] = json.loads(_read(f"{package}/package.json"))
        assert manifest["scripts"].get("typecheck")
        assert manifest["scripts"].get("test") or manifest["scripts"].get(
            "test:coverage"
        )
    budget_script = _read("u1-shell/scripts/assert-bundle-budget.mjs")
    assert "150 * 1024" in budget_script
    assert "process.exit(1)" in budget_script
    assert "assert-bundle-budget.mjs" in _read("u1-shell/package.json")
    ci = _read(".github/workflows/ci.yml")
    assert "Missing required scripts" in ci
    assert "exit 1" in ci
