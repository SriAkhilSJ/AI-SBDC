"""Runtime wiring for the single-process U1 modular monolith (NFR2, NFR4, NFR7).

Rationale: one Uvicorn process owns one bounded psycopg async pool, one
PostgresSaver-backed LangGraph graph, one EventSink/wakeup registry, and all
skeleton adapters wired behind their declared ports. Startup is fail-closed:
secrets, database connectivity, applied schema, and PostgresSaver tables are
checked before serving; startup recovery resumes non-terminal runs and pending
deletions.
"""

from __future__ import annotations

from typing import Any

from app.adapters.provider_gateway import (
    ProviderGateway,
    UnconfiguredProvider,
    provider_from_config_values,
)
from app.adapters.research_tooling import ResearchTooling, UnavailableWebTransport
from app.adapters.u2_skeleton import U2Planner
from app.adapters.u3_skeleton import U3Workers
from app.adapters.u4_skeleton import EvidenceAuditor
from app.adapters.u5_skeleton import HttpPdfRenderer, U5ReportService
from app.config import ConfigError, Settings, load_settings
from app.domain.clock import Clock, SystemClock
from app.observability.logging import SafeLogger
from app.observability.metrics import MetricsRegistry
from app.orchestrator.deletion import DeletionCoordinator
from app.orchestrator.events import EventSink, WakeupRegistry
from app.orchestrator.gateway import RunGateway
from app.orchestrator.service import ResearchOrchestrator
from app.persistence.db import Database
from app.persistence.migrations import check_ready
from app.persistence.repositories import RepositoryBundle


class Runtime:
    """Owns all wired components for one runtime process."""

    def __init__(
        self,
        settings: Settings,
        *,
        clock: Clock | None = None,
        provider: ProviderGateway | UnconfiguredProvider | Any | None = None,
        tooling: ResearchTooling | None = None,
        pdf_renderer: Any | None = None,
        auto_drive: bool = False,
        metrics: MetricsRegistry | None = None,
        logger: SafeLogger | None = None,
        delete_port_overrides: dict[str, Any] | None = None,
    ) -> None:
        self.settings = settings
        self.clock: Clock = clock or SystemClock()
        self.metrics = metrics or MetricsRegistry()
        self.logger = logger or SafeLogger(secret=settings.cursor_secret)
        self.wakeups = WakeupRegistry()
        self.db = Database(
            settings.database_url,
            schema=settings.database_schema,
        )
        self.repos = RepositoryBundle(self.db)
        self.event_sink = EventSink(
            self.repos.runs,
            clock=self.clock,
            metrics=self.metrics,
            logger=self.logger,
            wakeups=self.wakeups,
        )
        if provider is not None:
            self.provider: Any = provider
        else:
            self.provider = provider_from_config_values(
                api_key=settings.provider_api_key,
                base_url=settings.provider_base_url,
                model=settings.provider_model,
            )
        if tooling is None:
            # U1 defers the live public-web transport to u3-research-workers-evidence;
            # the only accepted U1 setting is `unavailable`, which fails honestly
            # instead of inventing an unapproved data source or fabricated evidence.
            tooling = ResearchTooling(
                transport=UnavailableWebTransport(), clock=self.clock
            )
        self.tooling: ResearchTooling = tooling
        self.u2 = U2Planner(self.db, clock=self.clock, metrics=self.metrics)
        self.u3 = U3Workers(
            self.db,
            tooling=self.tooling,
            provider=self.provider,
            clock=self.clock,
            event_sink=self.event_sink,
            metrics=self.metrics,
        )
        self.u4 = EvidenceAuditor(
            self.db,
            evidence_port=self.u3,
            clock=self.clock,
            event_sink=self.event_sink,
        )
        renderer = pdf_renderer or HttpPdfRenderer(
            url=settings.pdf_renderer_url, secret=settings.pdf_adapter_secret
        )
        self.u5 = U5ReportService(
            self.db,
            evidence_port=self.u3,
            clock=self.clock,
            event_sink=self.event_sink,
            pdf_renderer=renderer,
        )
        self.orchestrator = ResearchOrchestrator(
            settings=settings,
            db=self.db,
            repos=self.repos,
            clock=self.clock,
            event_sink=self.event_sink,
            provider=self.provider,
            u2=self.u2,
            u3=self.u3,
            u4=self.u4,
            u5=self.u5,
            metrics=self.metrics,
            logger=self.logger,
            wakeups=self.wakeups,
            auto_drive=auto_drive,
        )
        self.deletion = DeletionCoordinator(
            self.db,
            settings=settings,
            repos=self.repos,
            clock=self.clock,
            u2_port=self.u2,
            u3_port=self.u3,
            u4_port=self.u4,
            u5_port=self.u5,
            delete_port_overrides=delete_port_overrides,
            metrics=self.metrics,
            logger=self.logger,
            wakeups=self.wakeups,
            on_run_removed=self.orchestrator.release_run_state,
        )
        self.gateway = RunGateway(
            settings=settings,
            db=self.db,
            repos=self.repos,
            clock=self.clock,
            event_sink=self.event_sink,
            orchestrator=self.orchestrator,
            u2=self.u2,
            u3=self.u3,
            u4=self.u4,
            u5=self.u5,
            deletion_coordinator=self.deletion,
            metrics=self.metrics,
            logger=self.logger,
        )
        self._started = False

    async def startup(self, *, verify_readiness: bool = True) -> None:
        if self._started:
            return
        try:
            await self.db.open()
            if verify_readiness:
                await check_ready(
                    self.settings.database_url,
                    schema=self.settings.database_schema,
                )
        except ConfigError:
            await self.db.close()
            self.logger.log(
                "startup_config_error",
                level="error",
                status="config_error",
            )
            raise
        except Exception as exc:
            await self.db.close()
            self.logger.log(
                "startup_config_error",
                level="error",
                status="config_error",
            )
            raise ConfigError(
                "SBDC_DATABASE_URL",
                "a reachable migrated PostgreSQL database with PostgresSaver tables",
            ) from exc
        self._started = True
        self.logger.log("startup_ready", status="ready")

    async def shutdown(self) -> None:
        try:
            await self.orchestrator.shutdown()
        finally:
            await self.db.close()
            self._started = False

    async def recover_startup(self) -> dict[str, Any]:
        deletion_outcomes = await self.deletion.resume_pending_deletions()
        swept = await self.deletion.sweep_expired()
        resumed = await self.orchestrator.recover_pending_runs()
        self.logger.log(
            "recovery_completed",
            stage="recovery",
            event_count=len(resumed),
            status="recovered",
        )
        return {
            "deletions": deletion_outcomes,
            "swept": swept,
            "resumed_runs": resumed,
        }

    async def advance(self, run_id: str) -> dict[str, Any]:
        return await self.orchestrator.advance_until_idle(run_id)


def build_runtime_from_env(
    *,
    env: dict[str, str] | None = None,
    auto_drive: bool = True,
    logger: SafeLogger | None = None,
) -> Runtime:
    settings = load_settings(env)
    return Runtime(settings, auto_drive=auto_drive, logger=logger)
