"""Forward-only SQL migration runner and pinned PostgresSaver schema setup.

Rationale: schema evolution is explicit SQL applied before serving; the
LangGraph checkpoint tables are created in the same database/schema by the
pinned `langgraph-checkpoint-postgres` package. Startup readiness verifies the
applied schema and checkpoint tables without printing connection secrets.
"""

from __future__ import annotations

import asyncio
import os
import re
import sys
from pathlib import Path
from typing import Any, cast

from psycopg import AsyncConnection
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.config import ConfigError

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "migrations"
_SCHEMA_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

REQUIRED_APP_TABLES: tuple[str, ...] = (
    "research_run",
    "approval_decision",
    "workflow_checkpoint",
    "run_event",
    "idempotency_record",
    "run_deletion_record",
    "research_plan",
    "plan_task",
    "market_intelligence_execution",
    "competitor_intelligence_execution",
    "tool_invocation",
    "evidence_record",
    "claim",
    "claim_evidence_link",
    "audit_finding",
    "rework_cycle",
    "report",
    "report_section",
    "pdf_export",
)

REQUIRED_CHECKPOINT_TABLES: tuple[str, ...] = (
    "checkpoints",
    "checkpoint_blobs",
    "checkpoint_writes",
    "checkpoint_migrations",
)


async def _setup_postgres_saver(conninfo: str, schema: str) -> None:
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

    pool = AsyncConnectionPool(
        conninfo=conninfo,
        min_size=1,
        max_size=1,
        open=False,
        kwargs={
            "autocommit": True,
            "row_factory": dict_row,
            "options": f"-c search_path={schema},public",
        },
    )
    try:
        await pool.open(wait=True, timeout=5.0)
        saver = AsyncPostgresSaver(cast(Any, pool))
        await saver.setup()
    finally:
        await pool.close()


async def apply_migrations(
    database_url: str,
    *,
    schema: str = "public",
    include_checkpointer: bool = True,
    migrations_dir: Path | None = None,
) -> list[str]:
    """Apply pending forward-only SQL migrations and checkpointer schema; idempotent."""

    if not _SCHEMA_RE.match(schema):
        raise ConfigError("SBDC_DATABASE_SCHEMA", "a simple SQL schema identifier")
    directory = migrations_dir or MIGRATIONS_DIR
    files = sorted(directory.glob("*.sql"))
    applied: list[str] = []
    conn = await AsyncConnection.connect(
        database_url, autocommit=True, row_factory=dict_row
    )
    try:
        await conn.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        await conn.execute(f"SET search_path TO {schema}, public")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """)
        for path in files:
            version = path.stem
            cur = await conn.execute(
                "SELECT version FROM schema_migrations WHERE version = %s", (version,)
            )
            exists = await cur.fetchone()
            if exists:
                continue
            sql_text = path.read_text(encoding="utf-8")
            async with conn.transaction():
                await conn.execute(sql_text)
                await conn.execute(
                    "INSERT INTO schema_migrations (version) VALUES (%s) "
                    "ON CONFLICT (version) DO NOTHING",
                    (version,),
                )
            applied.append(version)
    finally:
        await conn.close()
    if include_checkpointer:
        await _setup_postgres_saver(database_url, schema)
    return applied


async def missing_ready_tables(conn: AsyncConnection[Any]) -> list[str]:
    """Return table names (app or checkpointer) missing from the current search_path."""

    missing: list[str] = []
    for table in REQUIRED_APP_TABLES + REQUIRED_CHECKPOINT_TABLES:
        cur = await conn.execute("SELECT to_regclass(%s) AS reg", (table,))
        row = await cur.fetchone()
        if row is None or row["reg"] is None:
            missing.append(table)
    return missing


async def check_ready(database_url: str, *, schema: str = "public") -> None:
    """Readiness gate: connectivity + applied schema/checkpointer tables fail closed."""

    if not _SCHEMA_RE.match(schema):
        raise ConfigError("SBDC_DATABASE_SCHEMA", "a simple SQL schema identifier")
    try:
        conn = await AsyncConnection.connect(
            database_url,
            autocommit=True,
            row_factory=dict_row,
            options=f"-c search_path={schema},public",
        )
    except Exception as exc:
        raise ConfigError(
            "SBDC_DATABASE_URL", "a reachable PostgreSQL connection URL"
        ) from exc
    try:
        cur = await conn.execute("SELECT to_regclass('schema_migrations') AS reg")
        row = await cur.fetchone()
        if row is None or row["reg"] is None:
            raise ConfigError(
                "SBDC_DATABASE_URL",
                "a migrated PostgreSQL schema (run python -m app.persistence.migrations)",
            )
        missing = await missing_ready_tables(conn)
        if missing:
            raise ConfigError(
                "SBDC_DATABASE_URL",
                "a migrated PostgreSQL schema with LangGraph PostgresSaver tables "
                "(run python -m app.persistence.migrations)",
            )
    finally:
        await conn.close()


async def _main_async() -> int:
    env = os.environ
    database_url = (env.get("SBDC_DATABASE_URL") or "").strip()
    schema = (env.get("SBDC_DATABASE_SCHEMA") or "public").strip()
    try:
        if not database_url:
            raise ConfigError("SBDC_DATABASE_URL", "a postgresql:// connection URL")
        applied = await apply_migrations(database_url, schema=schema)
    except ConfigError as exc:
        print(exc.safe_message, file=sys.stderr)
        return 1
    except Exception:
        print(
            "Migration failed; check SBDC_DATABASE_URL and database availability.",
            file=sys.stderr,
        )
        return 1
    if applied:
        print("Applied migrations: " + ", ".join(applied))
    else:
        print("Migrations already up to date.")
    return 0


def main() -> None:
    raise SystemExit(asyncio.run(_main_async()))


if __name__ == "__main__":
    main()
