"""Pytest fixtures: isolated PostgreSQL test schema, deterministic doubles, runtime harness."""

from __future__ import annotations

import asyncio
import io
import os
import secrets
import sys
import uuid
from collections.abc import AsyncIterator, Iterator
from typing import Any

if sys.platform == "win32":  # psycopg async requires a selector event loop on Windows
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import psycopg
import pytest

from app.config import Settings
from app.observability.logging import SafeLogger
from app.observability.metrics import MetricsRegistry
from app.persistence.migrations import apply_migrations
from tests.support.doubles import (
    DeterministicPdfRenderer,
    FakeClock,
    ScriptedProvider,
    ScriptedWebTransport,
)
from tests.support.harness import Harness, build_harness

TEST_BASE_URL = os.environ.get(
    "SBDC_TEST_DATABASE_URL",
    "postgresql://sbdc_runtime:sbdc_test@127.0.0.1:5432/sbdc_v2_test",
)

TRUNCATE_SQL = """
TRUNCATE TABLE
    research_run,
    approval_decision,
    workflow_checkpoint,
    run_event,
    idempotency_record,
    run_deletion_record,
    research_plan,
    plan_task,
    market_intelligence_execution,
    competitor_intelligence_execution,
    tool_invocation,
    evidence_record,
    claim,
    claim_evidence_link,
    audit_finding,
    rework_cycle,
    report,
    report_section,
    pdf_export,
    checkpoints,
    checkpoint_blobs,
    checkpoint_writes
RESTART IDENTITY CASCADE
"""


@pytest.fixture(scope="session")
def db_schema() -> Iterator[str]:
    schema = f"sbdc_test_{uuid.uuid4().hex[:12]}"
    asyncio.run(
        apply_migrations(TEST_BASE_URL, schema=schema, include_checkpointer=True)
    )
    try:
        yield schema
    finally:
        with psycopg.connect(TEST_BASE_URL, autocommit=True) as conn:
            conn.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')


@pytest.fixture(autouse=True)
def clean_db(db_schema: str) -> Iterator[None]:
    with psycopg.connect(
        TEST_BASE_URL,
        autocommit=True,
        options=f"-c search_path={db_schema},public",
    ) as conn:
        conn.execute(TRUNCATE_SQL)
    yield


@pytest.fixture
def base_settings(db_schema: str) -> Settings:
    return Settings(
        cursor_secret=f"test-only-{secrets.token_urlsafe(40)}",
        database_url=TEST_BASE_URL,
        database_schema=db_schema,
        pdf_adapter_secret="pdf-adapter-secret-sentinel-never-expose",
    )


@pytest.fixture
def fake_clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def provider_double() -> ScriptedProvider:
    return ScriptedProvider()


@pytest.fixture
def web_double() -> ScriptedWebTransport:
    return ScriptedWebTransport()


@pytest.fixture
def pdf_double() -> DeterministicPdfRenderer:
    return DeterministicPdfRenderer()


@pytest.fixture
def capture_logger(base_settings: Settings) -> SafeLogger:
    return SafeLogger(secret=base_settings.cursor_secret, stream=io.StringIO())


@pytest.fixture
def metrics_registry() -> MetricsRegistry:
    return MetricsRegistry()


@pytest.fixture
async def harness(
    base_settings: Settings,
    fake_clock: FakeClock,
    provider_double: ScriptedProvider,
    web_double: ScriptedWebTransport,
    pdf_double: DeterministicPdfRenderer,
    capture_logger: SafeLogger,
    metrics_registry: MetricsRegistry,
) -> AsyncIterator[Harness]:
    built = await build_harness(
        base_settings,
        provider=provider_double,
        web=web_double,
        pdf=pdf_double,
        clock=fake_clock,
        logger=capture_logger,
        metrics=metrics_registry,
    )
    try:
        yield built
    finally:
        await built.aclose()


@pytest.fixture
async def harness_factory(
    base_settings: Settings,
) -> AsyncIterator[Any]:
    created: list[Harness] = []

    async def _make(**kwargs: Any) -> Harness:
        settings = kwargs.pop("settings", base_settings)
        built = await build_harness(settings, **kwargs)
        created.append(built)
        return built

    try:
        yield _make
    finally:
        for built in created:
            await built.aclose()
