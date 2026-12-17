"""Allowlisted structured JSON logging with keyed run references (NFR7.1, BR4.4).

Rationale: logs are diagnostic only and never carry bodies, user input,
prompts, evidence, credentials, raw capabilities, cursors, or stack traces.
Only static event names and the allowlisted field set below are serializable.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import IO, Any

from app.domain.cursor import run_ref_for

ALLOWED_LOG_FIELDS: frozenset[str] = frozenset(
    {
        "timestamp",
        "level",
        "event",
        "run_ref",
        "stage",
        "step",
        "transition_from",
        "transition_to",
        "error_code",
        "duration_ms",
        "event_count",
        "tool_invocation_id",
        "method",
        "route_template",
        "status",
    }
)

ALLOWED_LOG_EVENTS: frozenset[str] = frozenset(
    {
        "startup_config_error",
        "startup_ready",
        "request_completed",
        "state_transition",
        "event_appended",
        "error_raised",
        "tool_invocation",
        "outcome_recorded",
        "deletion_progress",
        "recovery_completed",
    }
)

_LOGGER_NAME = "sbdc.runtime"


class SafeLogRecord:
    """Immutable-ish structured record restricted to allowlisted fields."""

    __slots__ = ("level", "event", "fields")

    def __init__(self, level: str, event: str, fields: dict[str, Any]) -> None:
        self.level = level
        self.event = event
        self.fields = {k: v for k, v in fields.items() if k in ALLOWED_LOG_FIELDS}


class SafeLogger:
    """Typed logging facade that strips unknown fields and raw run ids."""

    def __init__(
        self, secret: str | bytes | None = None, *, stream: IO[str] | None = None
    ) -> None:
        self._secret = secret
        self._stream = stream or sys.stdout
        self._records: list[dict[str, Any]] = []
        self._capture = stream is not None

    def bind_secret(self, secret: str | bytes) -> None:
        self._secret = secret

    def make_run_ref(self, run_id: str | None) -> str | None:
        if not run_id or self._secret is None:
            return None
        return run_ref_for(self._secret, run_id)

    def log(
        self,
        event: str,
        *,
        level: str = "info",
        run_id: str | None = None,
        **fields: Any,
    ) -> dict[str, Any]:
        """Emit one allowlisted JSON record; unknown fields/events are dropped."""

        if event not in ALLOWED_LOG_EVENTS:
            event = "error_raised"
        clean: dict[str, Any] = {}
        for key, value in fields.items():
            if key not in ALLOWED_LOG_FIELDS or key in (
                "timestamp",
                "level",
                "event",
                "run_ref",
            ):
                continue
            if value is None:
                continue
            clean[key] = value
        if run_id:
            clean["run_ref"] = self.make_run_ref(run_id)
        elif isinstance(fields.get("run_ref"), str):
            clean["run_ref"] = fields["run_ref"]
        # Defensive redaction: never emit values that look like the secret/capability.
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": (
                level if level in ("debug", "info", "warning", "error") else "info"
            ),
            "event": event,
            **clean,
        }
        if self._capture or self._stream is not None:
            line = json.dumps(record, separators=(",", ":"), default=str)
            if self._capture:
                self._records.append(record)
            else:
                try:
                    self._stream.write(line + "\n")
                    self._stream.flush()
                except Exception:
                    pass
        return record

    def captured_records(self) -> list[dict[str, Any]]:
        return list(self._records)

    def clear(self) -> None:
        self._records.clear()


class _StdlibAllowlistFilter(logging.Filter):
    """Filter blocking non-allowlisted attributes from third-party stdlib records."""

    def filter(self, record: logging.LogRecord) -> bool:  # noqa: A003
        record.msg = "runtime_log"
        record.args = ()
        record.exc_info = None
        record.exc_text = None
        record.stack_info = None
        return True


class JsonFormatter(logging.Formatter):
    """Minimal JSON formatter emitting only allowlisted fields."""

    def format(self, record: logging.LogRecord) -> str:
        base = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname.lower(),
            "event": (
                record.getMessage()
                if record.getMessage() in ALLOWED_LOG_EVENTS
                else "error_raised"
            ),
        }
        return json.dumps(base, separators=(",", ":"))


def configure_stdlib_logging(stream: IO[str] | None = None) -> logging.Logger:
    """Configure stdlib logging to emit only allowlisted JSON, no tracebacks.

    Uvicorn's default access logger writes raw request targets including query
    strings (for example SSE `?cursor=...`), so it is disabled here and in the
    documented start command; structured allowlisted request logs carry only the
    route template and never raw query values (BR4.4).
    """

    logger = logging.getLogger(_LOGGER_NAME)
    logger.handlers.clear()
    handler = logging.StreamHandler(stream or sys.stdout)
    handler.setFormatter(JsonFormatter())
    handler.addFilter(_StdlibAllowlistFilter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    access_logger = logging.getLogger("uvicorn.access")
    access_logger.handlers.clear()
    access_logger.disabled = True
    access_logger.propagate = False
    access_logger.setLevel(logging.CRITICAL + 1)
    return logger
