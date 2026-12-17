"""Bounded in-process metrics registry for deterministic tests (NFR7.3).

Rationale: counters and histograms are local diagnostics only, never durable
truth and never labeled with raw run ids, user input, URLs, or secrets. No
public HTTP metrics endpoint is exposed.
"""

from __future__ import annotations

import threading
from collections import Counter, defaultdict
from typing import Any


class MetricsRegistry:
    """Thread-safe in-process counters and bounded histograms."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: Counter[tuple[str, tuple[tuple[str, str], ...]]] = Counter()
        self._durations: dict[tuple[str, tuple[tuple[str, str], ...]], list[int]] = (
            defaultdict(list)
        )
        self._max_samples = 1000

    @staticmethod
    def _labels(labels: dict[str, Any]) -> tuple[tuple[str, str], ...]:
        allowed_names = {
            "stage",
            "step",
            "transition",
            "from_state",
            "to_state",
            "error_code",
            "status",
            "outcome",
            "operation",
            "tool_name",
        }
        items: list[tuple[str, str]] = []
        for key in sorted(labels):
            if key in allowed_names and labels[key] is not None:
                items.append((key, str(labels[key])))
        return tuple(items)

    def increment(self, name: str, amount: int = 1, **labels: Any) -> None:
        key = (name, self._labels(labels))
        with self._lock:
            self._counters[key] += amount

    def record_error(self, error_code: str) -> None:
        self.increment("errors_total", error_code=error_code)

    def record_transition(self, from_state: str, to_state: str) -> None:
        self.increment(
            "state_transitions_total",
            transition=f"{from_state}->{to_state}",
            from_state=from_state,
            to_state=to_state,
        )

    def record_tool_status(self, status: str) -> None:
        self.increment("tool_invocations_total", status=status)

    def record_outcome(self, outcome: str) -> None:
        self.increment("run_outcomes_total", outcome=outcome)

    def record_event(self, *, run_id: str | None = None) -> None:
        # Run ids are intentionally never labels; aggregate count only.
        self.increment("events_appended_total")

    def observe_duration_ms(self, name: str, duration_ms: int, **labels: Any) -> None:
        value = max(0, int(duration_ms))
        key = (name, self._labels(labels))
        with self._lock:
            samples = self._durations[key]
            if len(samples) < self._max_samples:
                samples.append(value)

    def counter_value(self, name: str, **labels: Any) -> int:
        key = (name, self._labels(labels))
        with self._lock:
            return int(self._counters.get(key, 0))

    def histogram_samples(self, name: str, **labels: Any) -> list[int]:
        key = (name, self._labels(labels))
        with self._lock:
            return list(self._durations.get(key, []))

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            counters = {
                f"{name}:{dict(labels).__repr__()}": value
                for (name, labels), value in self._counters.items()
            }
            histograms = {
                f"{name}:{dict(labels).__repr__()}": {
                    "count": len(values),
                    "max": max(values) if values else 0,
                    "sum": sum(values),
                }
                for (name, labels), values in self._durations.items()
            }
        return {"counters": counters, "histograms": histograms}

    def reset(self) -> None:
        with self._lock:
            self._counters.clear()
            self._durations.clear()
