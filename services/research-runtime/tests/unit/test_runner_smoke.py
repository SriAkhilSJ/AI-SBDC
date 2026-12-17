"""Runner-readiness smoke test: app factory + pytest-asyncio/pytest-cov collection."""

from __future__ import annotations

from app.config import Settings
from app.main import create_app


def test_runner_imports_app_factory_and_registers_v2_routes() -> None:
    settings = Settings(
        cursor_secret="smoke-test-secret-that-is-at-least-thirty-two-bytes",
        database_url="postgresql://sbdc_runtime:sbdc_test@127.0.0.1:5432/sbdc_v2_test",
        database_schema="public",
    )
    app = create_app(settings=settings, auto_drive=False)
    paths = {getattr(route, "path", "") for route in app.routes}
    assert "/api/v2/runs" in paths
    assert "/api/v2/runs/state" in paths
    assert "/api/v2/runs/translate" not in paths
    assert "/api/v2/runs/accept" not in paths
    assert not any(
        path in ("/health", "/metrics", "/api/v2/health", "/api/v2/metrics")
        for path in paths
    )


async def test_pytest_asyncio_runs_async_coroutines() -> None:
    async def answer() -> int:
        return 42

    assert await answer() == 42


def test_runner_fixtures_use_isolated_schema(base_settings: Settings) -> None:
    assert base_settings.database_schema.startswith("sbdc_test_")
    assert len(base_settings.cursor_secret.encode("utf-8")) >= 32
