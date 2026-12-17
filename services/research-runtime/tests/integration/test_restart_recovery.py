"""Integration tests for startup readiness, recovery scanner, and process restart behaviour."""

from __future__ import annotations

import io
import json
from contextlib import redirect_stdout
from dataclasses import replace
from datetime import timedelta

import httpx
import pytest

from app.config import ConfigError
from app.domain.cursor import capability_digest, generate_capability
from app.domain.entities import ResearchRun, RunDeletionRecord
from app.main import create_app
from app.orchestrator.deletion import ALL_CATEGORIES
from tests.support.doubles import FakeClock
from tests.support.harness import (
    DEFAULT_CREATE_PAYLOAD,
    Harness,
    bearer_headers,
    build_runtime,
    create_run,
    create_run_token,
    json_headers,
    new_idempotency_key,
)


async def test_startup_readiness_fails_closed_for_unreachable_or_unmigrated_database_safely(
    base_settings, capture_logger, metrics_registry, fake_clock
) -> None:
    """NFR7.4: readiness checks secrets/DB/schema and fails closed with safe diagnostics."""
    bad_schema = replace(base_settings, database_schema="missing_schema_abc")
    runtime, *_ = await build_runtime(
        bad_schema,
        clock=fake_clock,
        logger=capture_logger,
        metrics=metrics_registry,
        start=False,
    )
    with pytest.raises(ConfigError) as excinfo:
        await runtime.startup(verify_readiness=True)
    message = str(excinfo.value)
    assert excinfo.value.key == "SBDC_DATABASE_URL"
    assert "migrations" in message
    assert bad_schema.cursor_secret not in message
    assert "sbdc_test" not in message
    records = capture_logger.captured_records()
    assert records and records[-1]["event"] == "startup_config_error"
    assert bad_schema.cursor_secret not in json.dumps(records, default=str)
    await runtime.shutdown()


async def test_lifespan_startup_runs_recovery_scanner_for_nonterminal_runs_and_pending_deletions(
    base_settings, fake_clock, capture_logger, metrics_registry
) -> None:
    """NFR2.2/NFR2.4: startup recovery resumes pending nonterminal runs and pending deletion records."""
    from app.domain.cursor import capability_digest
    from app.domain.entities import ResearchRun, RunDeletionRecord
    from app.domain.cursor import generate_capability
    from app.main import create_app
    import httpx

    runtime1, provider1, web1, pdf1 = await build_runtime(
        base_settings,
        clock=fake_clock,
        logger=capture_logger,
        metrics=metrics_registry,
        start=True,
    )
    app1 = create_app(runtime=runtime1, recover_on_startup=False)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app1), base_url="http://testserver"
    ) as client1:
        token = await create_run_token(client1)
    await runtime1.advance(token)  # awaiting approval (nonterminal)
    # Seed an interrupted deletion record for a second terminal run.
    now = fake_clock.now_utc()
    deleted_token = generate_capability()
    await runtime1.repos.runs.create_run(
        ResearchRun(
            run_id=deleted_token,
            idea_text="deleted idea",
            objectives="",
            constraints="",
            place="York",
            lifecycle_state="rejected",
            history_status="Rejected",
            created_at=now,
            updated_at=now,
        )
    )
    await runtime1.repos.deletions.create(
        RunDeletionRecord(
            deletion_id="del_recover_1",
            capability_digest=capability_digest(
                base_settings.cursor_secret, deleted_token
            ),
            run_id=deleted_token,
            state="in_progress",
            deleted_categories=[],
            remaining_categories=[
                "run",
                "plan",
                "approvals",
                "checkpoints",
                "events",
                "evidence",
                "claims",
                "tool_invocations",
                "worker_executions",
                "audit_findings",
                "rework_cycles",
                "report",
                "report_sections",
                "pdf_exports",
            ],
            delete_idempotency_key=None,
            started_at=now,
            updated_at=now,
        )
    )
    await runtime1.shutdown()

    runtime2, provider2, web2, pdf2 = await build_runtime(
        base_settings,
        provider=provider1,
        web=web1,
        pdf=pdf1,
        clock=FakeClock(wall=fake_clock.wall + timedelta(seconds=3), mono_ns=5),
        logger=capture_logger,
        metrics=metrics_registry,
        start=True,
    )
    app2 = create_app(runtime=runtime2, recover_on_startup=True)
    async with app2.router.lifespan_context(app2):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app2), base_url="http://testserver"
        ) as client2:
            state = await client2.get(
                "/api/v2/runs/state", headers=bearer_headers(token)
            )
            assert state.status_code == 200
            assert state.json()["lifecycle_state"] == "awaiting_approval"
            assert await runtime2.repos.runs.get_run(deleted_token) is None
            assert (
                await runtime2.repos.deletions.get_by_digest(
                    capability_digest(base_settings.cursor_secret, deleted_token)
                )
                is not None
            )
    assert provider2.plan_calls == 1  # awaiting run was not re-planned during recovery
    assert web2.search_calls == []


async def test_default_create_app_lifespan_recovers_stuck_run_and_pending_deletion_and_unblocks_admission(
    base_settings, fake_clock, capture_logger, metrics_registry
) -> None:
    """R-01/BR1.5/NFR2.4: default create_app() lifespan resumes a stuck active run and pending deletion; new admission succeeds."""
    runtime1, provider1, web1, pdf1 = await build_runtime(
        base_settings,
        clock=fake_clock,
        logger=capture_logger,
        metrics=metrics_registry,
        start=True,
    )
    app1 = create_app(runtime=runtime1, recover_on_startup=False)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app1), base_url="http://testserver"
    ) as client1:
        token = await create_run_token(client1)
        await runtime1.advance(token)
        approve = await client1.post(
            "/api/v2/runs/plan/approve",
            headers=json_headers(token, new_idempotency_key()),
            content="{}",
        )
        assert approve.status_code == 200
    # Run is now stuck in executing (never advanced before shutdown).
    stuck = await runtime1.repos.runs.get_run(token)
    assert stuck is not None and stuck.lifecycle_state == "executing"
    now = fake_clock.now_utc()
    deleted_token = generate_capability()
    await runtime1.repos.runs.create_run(
        ResearchRun(
            run_id=deleted_token,
            idea_text="deleted idea",
            objectives="",
            constraints="",
            place="York",
            lifecycle_state="rejected",
            history_status="Rejected",
            created_at=now,
            updated_at=now,
        )
    )
    await runtime1.repos.deletions.create(
        RunDeletionRecord(
            deletion_id="del_factory_recover_1",
            capability_digest=capability_digest(
                base_settings.cursor_secret, deleted_token
            ),
            run_id=deleted_token,
            state="in_progress",
            deleted_categories=[],
            remaining_categories=list(ALL_CATEGORIES),
            delete_idempotency_key=None,
            started_at=now,
            updated_at=now,
        )
    )
    await runtime1.shutdown()

    runtime2, provider2, web2, pdf2 = await build_runtime(
        base_settings,
        provider=provider1,
        web=web1,
        pdf=pdf1,
        clock=FakeClock(wall=fake_clock.wall + timedelta(seconds=5), mono_ns=100),
        logger=capture_logger,
        metrics=metrics_registry,
        auto_drive=False,
        start=True,
    )
    # Omit recover_on_startup: the factory default must run startup recovery.
    app2 = create_app(runtime=runtime2)
    async with app2.router.lifespan_context(app2):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app2), base_url="http://testserver"
        ) as client2:
            state = await client2.get(
                "/api/v2/runs/state", headers=bearer_headers(token)
            )
            assert state.status_code == 200, state.text
            assert state.json()["lifecycle_state"] == "completed"
            assert await runtime2.repos.runs.get_run(deleted_token) is None
            assert (
                await runtime2.repos.deletions.get_by_digest(
                    capability_digest(base_settings.cursor_secret, deleted_token)
                )
                is not None
            )
            # Per-run in-process maps are released after terminal/deleted completion.
            assert token not in runtime2.orchestrator._anchors
            assert token not in runtime2.orchestrator._advance_locks
            assert token not in runtime2.wakeups._events
            assert deleted_token not in runtime2.orchestrator._anchors
            assert not runtime2.gateway._command_locks
            assert not runtime2.deletion._command_locks
            created = await create_run(
                client2,
                payload={**DEFAULT_CREATE_PAYLOAD, "place": "Bath"},
                key=new_idempotency_key(),
            )
            assert created.status_code == 201, created.text
            assert not runtime2.gateway._command_locks
    assert provider2.plan_calls == 1
    assert provider2.synthesis_calls == 2


async def test_documented_factory_create_app_with_env_runs_startup_recovery_by_default(
    base_settings, fake_clock, capture_logger, metrics_registry, monkeypatch
) -> None:
    """R-01: documented `create_app()` factory path with env settings runs startup recovery by default."""
    runtime1, provider1, web1, pdf1 = await build_runtime(
        base_settings,
        clock=fake_clock,
        logger=capture_logger,
        metrics=metrics_registry,
        start=True,
    )
    app1 = create_app(runtime=runtime1, recover_on_startup=False)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app1), base_url="http://testserver"
    ) as client1:
        token = await create_run_token(client1)
        await runtime1.advance(token)  # awaiting_approval non-terminal
    now = fake_clock.now_utc()
    deleted_token = generate_capability()
    await runtime1.repos.runs.create_run(
        ResearchRun(
            run_id=deleted_token,
            idea_text="deleted idea via factory",
            objectives="",
            constraints="",
            place="Leeds",
            lifecycle_state="rejected",
            history_status="Rejected",
            created_at=now,
            updated_at=now,
        )
    )
    digest = capability_digest(base_settings.cursor_secret, deleted_token)
    await runtime1.repos.deletions.create(
        RunDeletionRecord(
            deletion_id="del_factory_env_1",
            capability_digest=digest,
            run_id=deleted_token,
            state="in_progress",
            deleted_categories=[],
            remaining_categories=list(ALL_CATEGORIES),
            delete_idempotency_key=None,
            started_at=now,
            updated_at=now,
        )
    )
    await runtime1.shutdown()

    for key in (
        "SBDC_PROVIDER_API_KEY",
        "SBDC_PROVIDER_BASE_URL",
        "SBDC_PROVIDER_MODEL",
        "SBDC_RUNTIME_BASE_URL",
        "SBDC_ALLOWED_ORIGIN",
        "SBDC_PDF_ADAPTER_SECRET",
        "SBDC_PDF_RENDERER_URL",
        "SBDC_WEB_TRANSPORT",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("SBDC_CURSOR_SECRET", base_settings.cursor_secret)
    monkeypatch.setenv("SBDC_DATABASE_URL", base_settings.database_url)
    monkeypatch.setenv("SBDC_DATABASE_SCHEMA", base_settings.database_schema)

    buffer = io.StringIO()
    with redirect_stdout(buffer):
        app = create_app()  # documented factory path: no runtime or recovery flags
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://testserver"
            ) as client:
                state = await client.get(
                    "/api/v2/runs/state", headers=bearer_headers(token)
                )
                assert state.status_code == 200, state.text
                assert state.json()["lifecycle_state"] == "awaiting_approval"
                assert await app.state.runtime.repos.runs.get_run(deleted_token) is None
                assert (
                    await app.state.runtime.repos.deletions.get_by_digest(digest)
                    is not None
                )
    records = [
        json.loads(line)
        for line in buffer.getvalue().splitlines()
        if line.strip().startswith("{")
    ]
    assert any(
        record.get("event") == "recovery_completed"
        and int(record.get("event_count", 0)) >= 1
        for record in records
    )


async def test_restart_recovery_handles_multiple_pending_deletions_and_expired_cleanup(
    base_settings, harness_factory, fake_clock
) -> None:
    """NFR2.4: recovery resumes all in_progress/incomplete deletions and sweeps expired records."""
    harness: Harness = await harness_factory(clock=fake_clock)
    token = await create_run_token(harness.client)
    await harness.runtime.advance(token)
    approve = await harness.client.post(
        "/api/v2/runs/plan/approve",
        headers=json_headers(token, new_idempotency_key()),
        content="{}",
    )
    assert approve.status_code == 200
    await harness.runtime.advance(token)
    original = harness.runtime.u5._repo.delete_pdf_exports

    async def _fail(*args, **kwargs):
        raise RuntimeError("fail pdf delete")

    harness.runtime.u5._repo.delete_pdf_exports = _fail  # type: ignore[method-assign]
    key = new_idempotency_key()
    partial = await harness.client.post(
        "/api/v2/runs/delete",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": key},
    )
    assert partial.status_code == 503
    harness.runtime.u5._repo.delete_pdf_exports = original  # type: ignore[method-assign]
    await harness.aclose()

    second: Harness = await harness_factory(
        provider=harness.provider,
        web=harness.web,
        pdf=harness.pdf,
        clock=fake_clock,
    )
    result = await second.runtime.recover_startup()
    assert any(item.endswith(":completed") for item in result["deletions"])
    assert await second.runtime.repos.runs.get_run(token) is None
    replay = await second.client.post(
        "/api/v2/runs/delete",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": key},
    )
    assert replay.status_code == 200
