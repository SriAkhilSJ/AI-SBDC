"""Async runtime/API harness used by BDD, integration, and E2E tests."""

from __future__ import annotations

import io
import uuid
from dataclasses import dataclass
from typing import Any

import httpx

from app.adapters.research_tooling import ResearchTooling
from app.config import Settings
from app.domain.clock import Clock
from app.main import create_app
from app.observability.logging import SafeLogger
from app.observability.metrics import MetricsRegistry
from app.runtime import Runtime
from tests.support.doubles import (
    DeterministicPdfRenderer,
    FakeClock,
    ScriptedProvider,
    ScriptedWebTransport,
    jitter_zero,
    noop_sleep,
    public_resolver,
)


def new_idempotency_key() -> str:
    return str(uuid.uuid4())


def bearer_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def json_headers(token: str | None = None, key: str | None = None) -> dict[str, str]:
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    if key is not None:
        headers["Idempotency-Key"] = key
    return headers


DEFAULT_CREATE_PAYLOAD: dict[str, str] = {
    "idea": "A neighbourhood solar panel maintenance subscription for small shops.",
    "objectives": "Estimate demand and identify local competitors.",
    "constraints": "Low budget and a six-week pilot.",
    "place": "Bristol, United Kingdom",
}


@dataclass
class Harness:
    runtime: Runtime
    app: Any
    client: httpx.AsyncClient
    provider: ScriptedProvider
    web: ScriptedWebTransport
    pdf: DeterministicPdfRenderer
    clock: Clock
    settings: Settings
    logger: SafeLogger
    metrics: MetricsRegistry

    async def aclose(self) -> None:
        try:
            await self.client.aclose()
        finally:
            await self.runtime.shutdown()


async def build_runtime(
    settings: Settings,
    *,
    provider: Any | None = None,
    web: ScriptedWebTransport | None = None,
    pdf: DeterministicPdfRenderer | None = None,
    clock: Clock | None = None,
    logger: SafeLogger | None = None,
    metrics: MetricsRegistry | None = None,
    auto_drive: bool = False,
    tooling: Any | None = None,
    resolver: Any | None = None,
    delete_port_overrides: dict[str, Any] | None = None,
    start: bool = True,
) -> tuple[Runtime, ScriptedProvider, ScriptedWebTransport, DeterministicPdfRenderer]:
    provider_double = provider if provider is not None else ScriptedProvider()
    web_double = web if web is not None else ScriptedWebTransport()
    pdf_double = pdf if pdf is not None else DeterministicPdfRenderer()
    clock_obj = clock if clock is not None else FakeClock()
    logger_obj = (
        logger
        if logger is not None
        else SafeLogger(secret=settings.cursor_secret, stream=io.StringIO())
    )
    metrics_obj = metrics if metrics is not None else MetricsRegistry()
    if tooling is None:
        tooling = ResearchTooling(
            transport=web_double,
            resolver=resolver or public_resolver,
            clock=clock_obj,
            sleep_fn=noop_sleep,
            jitter_fn=jitter_zero,
        )
    runtime = Runtime(
        settings,
        clock=clock_obj,
        provider=provider_double,
        tooling=tooling,
        pdf_renderer=pdf_double,
        auto_drive=auto_drive,
        metrics=metrics_obj,
        logger=logger_obj,
        delete_port_overrides=delete_port_overrides,
    )
    if start:
        await runtime.startup(verify_readiness=False)
    return runtime, provider_double, web_double, pdf_double


async def build_harness(
    settings: Settings,
    *,
    provider: Any | None = None,
    web: ScriptedWebTransport | None = None,
    pdf: DeterministicPdfRenderer | None = None,
    clock: Clock | None = None,
    logger: SafeLogger | None = None,
    metrics: MetricsRegistry | None = None,
    auto_drive: bool = False,
    tooling: Any | None = None,
    resolver: Any | None = None,
    delete_port_overrides: dict[str, Any] | None = None,
) -> Harness:
    runtime, provider_double, web_double, pdf_double = await build_runtime(
        settings,
        provider=provider,
        web=web,
        pdf=pdf,
        clock=clock,
        logger=logger,
        metrics=metrics,
        auto_drive=auto_drive,
        tooling=tooling,
        resolver=resolver,
        delete_port_overrides=delete_port_overrides,
        start=True,
    )
    app = create_app(runtime=runtime, recover_on_startup=False)
    client = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    )
    return Harness(
        runtime=runtime,
        app=app,
        client=client,
        provider=provider_double,
        web=web_double,
        pdf=pdf_double,
        clock=runtime.clock,
        settings=runtime.settings,
        logger=runtime.logger,
        metrics=runtime.metrics,
    )


async def create_run(
    client: httpx.AsyncClient,
    *,
    payload: dict[str, Any] | None = None,
    key: str | None = None,
    content_type: str = "application/json",
) -> httpx.Response:
    headers = {
        "Content-Type": content_type,
        "Idempotency-Key": key or new_idempotency_key(),
    }
    return await client.post(
        "/api/v2/runs",
        headers=headers,
        content=__import__("json").dumps(
            payload if payload is not None else DEFAULT_CREATE_PAYLOAD
        ),
    )


async def create_run_token(client: httpx.AsyncClient, **kwargs: Any) -> str:
    response = await create_run(client, **kwargs)
    assert response.status_code == 201, response.text
    return str(response.json()["run_id"])


async def drive_until_awaiting_approval(harness: Harness, token: str) -> None:
    await harness.runtime.advance(token)
    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.status_code == 200
    assert state.json()["lifecycle_state"] == "awaiting_approval"


async def approve_and_drive_to_idle(harness: Harness, token: str) -> dict[str, Any]:
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200, approve.text
    await harness.runtime.advance(token)
    state = await harness.client.get(
        "/api/v2/runs/state", headers=bearer_headers(token)
    )
    assert state.status_code == 200, state.text
    return dict(state.json())
