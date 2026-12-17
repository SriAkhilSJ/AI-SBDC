"""Pinned langgraph-checkpoint-postgres PostgresSaver adapter (BR3.8, FR17).

Rationale: the graph checkpointer is always backed by the same PostgreSQL
database/schema via `AsyncPostgresSaver`; no in-memory saver or fallback is
permitted. `thread_id` is one opaque generated value per run.
"""

from __future__ import annotations

from typing import Any, cast

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg_pool import AsyncConnectionPool

from app.persistence.db import Database


def build_postgres_saver(database: Database) -> AsyncPostgresSaver:
    """Create a PostgresSaver bound to the runtime's shared connection pool."""

    pool: AsyncConnectionPool = database.pool
    return AsyncPostgresSaver(cast(Any, pool))


async def setup_postgres_saver(database: Database) -> None:
    """Initialize package-managed checkpoint tables (called by migration/setup or tests)."""

    saver = build_postgres_saver(database)
    await saver.setup()


def checkpointer_config(thread_id: str) -> dict[str, Any]:
    return {"configurable": {"thread_id": thread_id}}
