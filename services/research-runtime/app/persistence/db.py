"""Bounded psycopg 3 async pool and transaction/unit-of-work helpers (NFR4.7, NFR2.1).

Rationale: one small pool per process with short transactions; autocommit
connections let `conn.transaction()` express explicit BEGIN/COMMIT or nested
savepoints, which the deletion coordinator uses for per-category cleanup.
"""

from __future__ import annotations

import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from contextvars import ContextVar
from typing import Any

from psycopg import AsyncConnection, errors
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.config import ConfigError

_SCHEMA_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_CURRENT_CONN: ContextVar[AsyncConnection[Any] | None] = ContextVar(
    "sbdc_current_connection", default=None
)


def validate_schema_name(schema: str) -> str:
    if not _SCHEMA_RE.match(schema):
        raise ConfigError("SBDC_DATABASE_SCHEMA", "a simple SQL schema identifier")
    return schema


class Database:
    """Thin wrapper around psycopg AsyncConnectionPool scoped to one schema."""

    def __init__(
        self,
        conninfo: str,
        *,
        schema: str = "public",
        min_size: int = 1,
        max_size: int = 5,
        checkout_timeout: float = 5.0,
    ) -> None:
        self.conninfo = conninfo
        self.schema = validate_schema_name(schema)
        self._min_size = min_size
        self._max_size = max_size
        self._checkout_timeout = checkout_timeout
        self._opened = False
        self._pool = AsyncConnectionPool(
            conninfo=self.conninfo,
            min_size=self._min_size,
            max_size=self._max_size,
            open=False,
            timeout=self._checkout_timeout,
            kwargs={
                "autocommit": True,
                "row_factory": dict_row,
                "options": f"-c search_path={self.schema},public",
            },
        )

    @property
    def pool(self) -> AsyncConnectionPool:
        return self._pool

    async def open(self) -> None:
        if self._opened:
            return
        try:
            await self._pool.open(wait=True, timeout=self._checkout_timeout)
        except Exception as exc:  # pragma: no cover - defensive mapping
            try:
                await self._pool.close()
            except Exception:
                pass
            raise ConfigError(
                "SBDC_DATABASE_URL", "a reachable PostgreSQL connection URL"
            ) from exc
        self._opened = True

    async def close(self) -> None:
        if self._opened:
            await self._pool.close()
            self._opened = False

    @asynccontextmanager
    async def connection(self) -> AsyncIterator[AsyncConnection[Any]]:
        async with self.pool.connection() as conn:
            yield conn

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[AsyncConnection[Any]]:
        """Open a transaction (or nested savepoint) and bind it to the current context."""

        ambient = _CURRENT_CONN.get()
        if ambient is not None:
            async with ambient.transaction():
                yield ambient
            return
        async with self.pool.connection() as conn:
            token = _CURRENT_CONN.set(conn)
            try:
                async with conn.transaction():
                    yield conn
            finally:
                _CURRENT_CONN.reset(token)

    @asynccontextmanager
    async def use_connection(
        self, conn: AsyncConnection[Any] | None
    ) -> AsyncIterator[AsyncConnection[Any]]:
        """Reuse an ambient bound connection/transaction, or open a short transaction."""

        target = conn if conn is not None else _CURRENT_CONN.get()
        if target is not None:
            yield target
            return
        async with self.transaction() as owned:
            yield owned

    @property
    def ambient_connection(self) -> AsyncConnection[Any] | None:
        return _CURRENT_CONN.get()

    async def ping(self) -> None:
        async with self.connection() as conn:
            await conn.execute("SELECT 1")


def is_lock_timeout_error(exc: BaseException) -> bool:
    return (
        isinstance(exc, errors.LockNotAvailable)
        or getattr(exc, "sqlstate", None) == "55P03"
    )


def is_unique_violation(exc: BaseException) -> bool:
    return (
        isinstance(exc, errors.UniqueViolation)
        or getattr(exc, "sqlstate", None) == "23505"
    )
