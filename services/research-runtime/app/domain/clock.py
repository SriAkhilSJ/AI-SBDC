"""Clock abstraction for deterministic timestamps and monotonic durations (BR7.5)."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Protocol


class Clock(Protocol):
    def now_utc(self) -> datetime: ...
    def monotonic_ns(self) -> int: ...


class SystemClock:
    """Production UTC wall clock plus monotonic nanosecond counter."""

    def now_utc(self) -> datetime:
        return datetime.now(timezone.utc)

    def monotonic_ns(self) -> int:
        return time.monotonic_ns()
