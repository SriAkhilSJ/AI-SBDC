"""Coordinated run deletion, tombstones, and crash recovery (BR6.1, BR5.1, C-18 to C-21).

Rationale: revocation is persisted before any cleanup so no operation can keep
working on a deletion target; cleanup runs in one transaction holding the
deletion record row lock with bounded `lock_timeout`, each U2–U5 provider and
U1 category runs under its own savepoint, partial failures return uncached 503
`deletion_incomplete`, and a completed tombstone is kept for 24h for same-key
200 replay.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from app.config import Settings
from app.domain.clock import Clock, SystemClock
from app.domain.cursor import (
    capability_digest,
    hash_delete_idempotency_key,
    is_valid_capability_shape,
)
from app.domain.entities import DeletionResult, RunDeletionRecord
from app.domain.idempotency import (
    admission_lock_key,
    ensure_aware_utc,
    is_expired,
    validate_idempotency_key,
)
from app.observability.errors import (
    AppError,
    conflict,
    deletion_incomplete,
    unauthorized_run,
)
from app.observability.logging import SafeLogger
from app.observability.metrics import MetricsRegistry
from app.persistence.db import (
    Database,
    is_lock_timeout_error,
    is_unique_violation,
)

ALL_CATEGORIES: tuple[str, ...] = (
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
)

PROVIDER_CATEGORIES: dict[str, tuple[str, ...]] = {
    "U2": ("plan",),
    "U3": ("worker_executions", "tool_invocations", "claims", "evidence"),
    "U4": ("audit_findings", "rework_cycles"),
    "U5": ("pdf_exports", "report_sections", "report"),
}

U1_CATEGORIES: tuple[str, ...] = ("approvals", "checkpoints", "events", "run")
_MAX_COMMAND_LOCKS = 256


def ordered_categories(categories: Any) -> list[str]:
    present = set(categories)
    return [category for category in ALL_CATEGORIES if category in present]


def _iso(value: datetime) -> str:
    return ensure_aware_utc(value).isoformat()


@dataclass
class _Resolution:
    action: str
    record: RunDeletionRecord | None = None
    run_id: str | None = None


class DeletionCoordinator:
    """U1 deletion coordinator over U2–U5 deleteByRun ports and U1-owned rows."""

    def __init__(
        self,
        db: Database,
        *,
        settings: Settings,
        repos: Any,
        clock: Clock | None = None,
        u2_port: Any,
        u3_port: Any,
        u4_port: Any,
        u5_port: Any,
        delete_port_overrides: dict[str, Any] | None = None,
        metrics: MetricsRegistry | None = None,
        logger: SafeLogger | None = None,
        wakeups: Any | None = None,
        on_run_removed: Any | None = None,
    ) -> None:
        self._db = db
        self._settings = settings
        self._repos = repos
        self._clock: Clock = clock or SystemClock()
        self._metrics = metrics
        self._logger = logger
        self._wakeups = wakeups
        self._on_run_removed = on_run_removed
        overrides = delete_port_overrides or {}
        # FK-safe fixed order: U5 (reports) and U4 (findings -> claims) before U3
        # (claims/links/evidence/workers) before U2 (plan tasks referenced by workers).
        self._providers: list[tuple[str, Any]] = [
            ("U5", overrides.get("U5") or u5_port),
            ("U4", overrides.get("U4") or u4_port),
            ("U3", overrides.get("U3") or u3_port),
            ("U2", overrides.get("U2") or u2_port),
        ]
        self._command_locks: dict[str, asyncio.Lock] = {}

    def _lock_for(self, key: str) -> asyncio.Lock:
        lock = self._command_locks.get(key)
        if lock is None:
            if len(self._command_locks) >= _MAX_COMMAND_LOCKS:
                self._prune_idle_locks()
            lock = asyncio.Lock()
            self._command_locks[key] = lock
        return lock

    def _prune_idle_locks(self) -> None:
        for key, lock in list(self._command_locks.items()):
            if len(self._command_locks) < _MAX_COMMAND_LOCKS:
                break
            if not lock.locked() and not getattr(lock, "_waiters", None):
                self._command_locks.pop(key, None)

    def _release_lock(self, key: str) -> None:
        lock = self._command_locks.get(key)
        if (
            lock is not None
            and not lock.locked()
            and not getattr(lock, "_waiters", None)
        ):
            self._command_locks.pop(key, None)

    @asynccontextmanager
    async def _scope_lock(self, key: str) -> AsyncIterator[None]:
        lock = self._lock_for(key)
        try:
            async with lock:
                yield
        finally:
            self._release_lock(key)

    async def _resolve_initial(self, digest: str, capability: str) -> _Resolution:
        """Read authorization state, lazily purging expired completed tombstones."""

        now = self._clock.now_utc()
        async with self._db.transaction() as conn:
            cur = await conn.execute(
                "SELECT * FROM run_deletion_record WHERE capability_digest = %s",
                (digest,),
            )
            record_row = await cur.fetchone()
            record = (
                RunDeletionRecord(**dict(record_row))
                if record_row is not None
                else None
            )
            cur = await conn.execute(
                "SELECT run_id FROM research_run WHERE run_id = %s", (capability,)
            )
            run_row = await cur.fetchone()
            if record is not None and record.state == "completed":
                if record.purge_after is not None and is_expired(
                    record.purge_after, now
                ):
                    await conn.execute(
                        "DELETE FROM run_deletion_record WHERE deletion_id = %s",
                        (record.deletion_id,),
                    )
                    return _Resolution(action="unauthorized")
                return _Resolution(action="completed", record=record)
            if run_row is None:
                if record is not None:
                    # Pending tombstone without a run row is resolved by digest.
                    return _Resolution(
                        action="resume", record=record, run_id=record.run_id
                    )
                return _Resolution(action="unauthorized", record=record)
            if record is not None:
                return _Resolution(
                    action="resume", record=record, run_id=str(run_row["run_id"])
                )
            return _Resolution(action="new", record=None, run_id=str(run_row["run_id"]))

    async def _persist_revocation(
        self, digest: str, capability: str, key_hash: str | None = None
    ) -> str | None:
        """Durable revocation transaction before cleanup; returns run_id (if any)."""

        now = self._clock.now_utc()
        async with self._db.transaction() as conn:
            await conn.execute(
                "SELECT pg_advisory_xact_lock(%s)", (admission_lock_key(),)
            )
            cur = await conn.execute(
                "SELECT * FROM research_run WHERE run_id = %s FOR UPDATE",
                (capability,),
            )
            run_row = await cur.fetchone()
            cur = await conn.execute(
                "SELECT * FROM run_deletion_record WHERE capability_digest = %s",
                (digest,),
            )
            existing_row = await cur.fetchone()
            if existing_row is None:
                record = RunDeletionRecord(
                    deletion_id=f"del_{uuid.uuid4().hex}",
                    capability_digest=digest,
                    run_id=str(run_row["run_id"]) if run_row is not None else None,
                    state="in_progress",
                    deleted_categories=[],
                    remaining_categories=list(ALL_CATEGORIES),
                    delete_idempotency_key=key_hash,
                    started_at=now,
                    updated_at=now,
                    completed_at=None,
                    purge_after=None,
                )
                await self._repos.deletions.create(record)
            if run_row is not None:
                run_id = str(run_row["run_id"])
                await self._repos.runs.update_run_fields(
                    run_id,
                    {"deletion_state": "in_progress", "updated_at": now},
                )
                if self._wakeups is not None:
                    self._wakeups.notify(run_id)
                return run_id
            return (
                str(existing_row["run_id"])
                if existing_row is not None and existing_row["run_id"] is not None
                else None
            )

    async def _cleanup_by_digest(
        self,
        digest: str,
        *,
        key_hash: str | None,
        capability: str | None = None,
    ) -> tuple[str, RunDeletionRecord]:
        """Serialized cleanup transaction with per-provider/per-category savepoints."""

        async with self._db.transaction() as conn:
            await conn.execute("SET LOCAL lock_timeout = '5000ms'")
            cur = await conn.execute(
                "SELECT * FROM run_deletion_record WHERE capability_digest = %s FOR UPDATE",
                (digest,),
            )
            record_row = await cur.fetchone()
            if record_row is None:
                raise unauthorized_run()
            record = RunDeletionRecord(**dict(record_row))
            if record.state == "completed":
                return "already_completed", record
            run_id = record.run_id
            if run_id is not None:
                cur = await conn.execute(
                    "SELECT * FROM research_run WHERE run_id = %s FOR UPDATE", (run_id,)
                )
                await cur.fetchone()
            deleted: set[str] = set(record.deleted_categories)
            remaining: set[str] = set(record.remaining_categories)
            if not remaining:
                remaining = set(ALL_CATEGORIES)

            for provider_key, port in self._providers:
                owned = set(PROVIDER_CATEGORIES[provider_key])
                if run_id is None:
                    remaining |= owned
                    continue
                try:
                    async with self._db.transaction():
                        result: DeletionResult = await port.delete_by_run(run_id)
                    deleted_provider = set(result.deleted_categories) & owned
                    if result.complete:
                        deleted |= owned
                        remaining -= owned
                    else:
                        deleted |= deleted_provider
                        remaining -= deleted_provider
                        reported_remaining = set(result.remaining_categories)
                        if reported_remaining:
                            remaining |= reported_remaining & owned
                        else:
                            remaining |= owned - deleted_provider
                except Exception:
                    remaining |= owned

            if run_id is not None and remaining <= set(U1_CATEGORIES):
                u1_ops: list[tuple[str, Any]] = [
                    ("approvals", self._repos.runs.delete_approvals),
                    ("checkpoints", self._repos.runs.delete_checkpoints),
                    ("events", self._repos.runs.delete_events),
                ]

                async def delete_run_and_idempotency(target_run_id: str) -> None:
                    await self._repos.idempotency.delete_run_scoped(target_run_id)
                    await self._repos.runs.delete_run_row(target_run_id)

                for category, operation in u1_ops:
                    if category not in remaining:
                        continue
                    try:
                        async with self._db.transaction():
                            await operation(run_id)
                        deleted.add(category)
                        remaining.discard(category)
                    except Exception:
                        remaining.add(category)
                if "run" in remaining:
                    try:
                        async with self._db.transaction():
                            await delete_run_and_idempotency(run_id)
                        deleted.add("run")
                        remaining.discard("run")
                    except Exception:
                        remaining.add("run")

            # Ensure categories never reported that are outside the canonical enum.
            deleted_ordered = ordered_categories(deleted)
            remaining_ordered = ordered_categories(remaining)
            if not remaining_ordered:
                completed_at = self._clock.now_utc()
                purge_after = completed_at + timedelta(hours=24)
                updated = await self._repos.deletions.update_fields(
                    record.deletion_id,
                    {
                        "state": "completed",
                        "run_id": None,
                        "deleted_categories": deleted_ordered,
                        "remaining_categories": [],
                        "delete_idempotency_key": (
                            key_hash
                            if key_hash is not None
                            else record.delete_idempotency_key
                        ),
                        "updated_at": completed_at,
                        "completed_at": completed_at,
                        "purge_after": purge_after,
                    },
                )
                if self._wakeups is not None and run_id is not None:
                    self._wakeups.notify(run_id)
                    self._wakeups.discard(run_id)
                if self._on_run_removed is not None and run_id is not None:
                    self._on_run_removed(run_id)
                if self._logger is not None:
                    self._logger.log(
                        "deletion_progress",
                        stage="deletion",
                        step="completed",
                        status="completed",
                    )
                return "completed", updated
            updated = await self._repos.deletions.update_fields(
                record.deletion_id,
                {
                    "state": "incomplete",
                    "deleted_categories": deleted_ordered,
                    "remaining_categories": remaining_ordered,
                    "updated_at": self._clock.now_utc(),
                },
            )
            if run_id is not None:
                cur = await conn.execute(
                    "SELECT run_id FROM research_run WHERE run_id = %s", (run_id,)
                )
                if await cur.fetchone() is not None:
                    await self._repos.runs.update_run_fields(
                        run_id,
                        {
                            "deletion_state": "incomplete",
                            "updated_at": self._clock.now_utc(),
                        },
                    )
            if self._logger is not None:
                self._logger.log(
                    "deletion_progress",
                    stage="deletion",
                    step="incomplete",
                    status="incomplete",
                )
            return "incomplete", updated

    @staticmethod
    def _delete_result(record: RunDeletionRecord) -> dict[str, Any]:
        return {
            "status": "deleted",
            "deleted_categories": ordered_categories(record.deleted_categories),
            "deleted_at": _iso(record.completed_at or record.updated_at),
        }

    def _handle_completed_tombstone(
        self, record: RunDeletionRecord, raw_key: str | None
    ) -> dict[str, Any]:
        if raw_key is None:
            raise unauthorized_run()
        expected = record.delete_idempotency_key
        if expected is None:
            raise unauthorized_run()
        candidate = hash_delete_idempotency_key(self._settings.cursor_secret, raw_key)
        if candidate != expected:
            raise unauthorized_run()
        return self._delete_result(record)

    async def delete_run(
        self, capability: str | None, raw_idempotency_key: str | None
    ) -> dict[str, Any]:
        if not capability or not is_valid_capability_shape(capability):
            raise unauthorized_run()
        secret = self._settings.cursor_secret
        digest = capability_digest(secret, capability)
        lock_key = f"delete:{digest}"
        async with self._scope_lock(lock_key):
            resolution = await self._resolve_initial(digest, capability)
            if resolution.action == "unauthorized":
                raise unauthorized_run()
            if resolution.action == "completed" and resolution.record is not None:
                return self._handle_completed_tombstone(
                    resolution.record, raw_idempotency_key
                )
            canonical_key = validate_idempotency_key(raw_idempotency_key)
            key_hash = hash_delete_idempotency_key(secret, canonical_key)
            if resolution.action == "new":
                try:
                    await self._persist_revocation(digest, capability, key_hash)
                except AppError:
                    raise
                except Exception as exc:
                    if is_lock_timeout_error(exc) or is_unique_violation(exc):
                        raise conflict(
                            "Another deletion request is already in progress.",
                            retryable=True,
                            recovery_action="retry",
                        ) from None
                    raise deletion_incomplete(list(ALL_CATEGORIES)) from None
            try:
                state, record = await self._cleanup_by_digest(
                    digest, key_hash=key_hash, capability=capability
                )
            except AppError:
                raise
            except Exception as exc:
                if is_lock_timeout_error(exc):
                    raise conflict(
                        "Another deletion request is already in progress.",
                        retryable=True,
                        recovery_action="retry",
                    ) from None
                remaining: list[str] = list(ALL_CATEGORIES)
                try:
                    async with self._db.transaction():
                        pending = await self._repos.deletions.get_by_digest(digest)
                        if pending is not None and pending.state != "completed":
                            now = self._clock.now_utc()
                            updated = await self._repos.deletions.update_fields(
                                pending.deletion_id,
                                {
                                    "state": "incomplete",
                                    "updated_at": now,
                                },
                            )
                            remaining = ordered_categories(
                                updated.remaining_categories or ALL_CATEGORIES
                            )
                            if pending.run_id is not None:
                                existing_run = await self._repos.runs.get_run(
                                    pending.run_id
                                )
                                if existing_run is not None:
                                    await self._repos.runs.update_run_fields(
                                        pending.run_id,
                                        {
                                            "deletion_state": "incomplete",
                                            "updated_at": now,
                                        },
                                    )
                except Exception:
                    remaining = list(ALL_CATEGORIES)
                raise deletion_incomplete(remaining) from None
            if state == "already_completed":
                return self._handle_completed_tombstone(record, raw_idempotency_key)
            if state == "completed":
                return self._delete_result(record)
            raise deletion_incomplete(ordered_categories(record.remaining_categories))

    async def resume_pending_deletions(self) -> list[str]:
        """Startup/recovery scan: resume in_progress/incomplete cleanup by digest."""

        outcomes: list[str] = []
        pending = await self._repos.deletions.list_pending()
        for record in pending:
            digest = record.capability_digest
            lock_key = f"delete:{digest}"
            async with self._scope_lock(lock_key):
                try:
                    state, updated = await self._cleanup_by_digest(
                        digest, key_hash=None
                    )
                    outcomes.append(f"{record.deletion_id}:{state}")
                except AppError:
                    outcomes.append(f"{record.deletion_id}:unauthorized")
                except Exception as exc:
                    if is_lock_timeout_error(exc):
                        outcomes.append(f"{record.deletion_id}:busy")
                        continue
                    outcomes.append(f"{record.deletion_id}:incomplete")
        return outcomes

    async def sweep_expired(self, now: datetime | None = None) -> dict[str, int]:
        """Purge expired completed tombstones and expired idempotency records."""

        current = now or self._clock.now_utc()
        purged_tombstones = 0
        purged_idempotency = 0
        expired = await self._repos.deletions.list_expired_completed(current)
        for record in expired:
            async with self._db.transaction():
                await self._repos.deletions.delete_by_id(record.deletion_id)
            purged_tombstones += 1
        async with self._db.transaction():
            purged_idempotency = await self._repos.idempotency.delete_expired(current)
        return {
            "tombstones": purged_tombstones,
            "idempotency_records": purged_idempotency,
        }
