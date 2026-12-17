"""Closed run lifecycle state machine and history mapping (BR2.1, BR2.2, BR2.4).

Rationale: legal transitions are centralized in one pure validator; terminal
states are immutable and any invalid transition raises `409 invalid_state`.
"""

from __future__ import annotations

from collections.abc import Mapping

from app.observability.errors import invalid_state

ACTIVE_STATES: frozenset[str] = frozenset(
    {
        "submitted",
        "planning",
        "awaiting_approval",
        "executing",
        "auditing",
        "reworking",
    }
)

TERMINAL_STATES: frozenset[str] = frozenset(
    {
        "completed",
        "completed_with_limitations",
        "stopped_with_limitations",
        "failed",
        "rejected",
    }
)

ALL_STATES: frozenset[str] = ACTIVE_STATES | TERMINAL_STATES

HISTORY_STATUS_MAP: dict[str, str] = {
    "submitted": "Planning",
    "planning": "Planning",
    "awaiting_approval": "Awaiting approval",
    "executing": "In progress",
    "auditing": "In progress",
    "reworking": "In progress",
    "completed": "Completed",
    "completed_with_limitations": "Completed with limitations",
    "stopped_with_limitations": "Stopped with limitations",
    "rejected": "Rejected",
    "failed": "Failed",
}

LEGAL_TRANSITIONS: Mapping[str, frozenset[str]] = {
    "submitted": frozenset({"planning"}),
    "planning": frozenset({"awaiting_approval", "failed"}),
    "awaiting_approval": frozenset({"executing", "rejected"}),
    "executing": frozenset({"auditing", "failed"}),
    "auditing": frozenset(
        {
            "reworking",
            "completed",
            "completed_with_limitations",
            "stopped_with_limitations",
            "failed",
        }
    ),
    "reworking": frozenset({"auditing", "stopped_with_limitations", "failed"}),
    "completed": frozenset(),
    "completed_with_limitations": frozenset(),
    "stopped_with_limitations": frozenset(),
    "failed": frozenset(),
    "rejected": frozenset(),
}

ALLOWED_FAILURE_CODES: frozenset[str] = frozenset(
    {
        "validation_error",
        "plan_failed",
        "provider_unavailable",
        "provider_timeout",
        "rate_limited",
        "source_blocked",
        "source_timeout",
        "pdf_unavailable",
        "internal_error",
    }
)

ALLOWED_FAILURE_STAGES: frozenset[str] = frozenset(
    {"planning", "execution", "auditing", "reporting"}
)


def validate_state(state: str) -> str:
    if state not in ALL_STATES:
        raise invalid_state("The run state is not recognized.")
    return state


def history_status_for(state: str) -> str:
    validate_state(state)
    return HISTORY_STATUS_MAP[state]


def is_terminal(state: str) -> bool:
    return state in TERMINAL_STATES


def is_active(state: str) -> bool:
    return state in ACTIVE_STATES


def can_transition(current: str, next_state: str) -> bool:
    if current not in LEGAL_TRANSITIONS or next_state not in ALL_STATES:
        return False
    return next_state in LEGAL_TRANSITIONS[current]


def assert_transition(current: str, next_state: str) -> str:
    """Validate a transition or raise `409 invalid_state`."""

    if not can_transition(current, next_state):
        raise invalid_state("This action is not valid for the run's current state.")
    return next_state


def retry_allowed_for(state: str, failure_stage: str | None) -> bool:
    return state == "failed" and failure_stage == "planning"


def terminal_event_type_for(state: str) -> str | None:
    return {
        "completed": "run_completed",
        "completed_with_limitations": "run_completed",
        "stopped_with_limitations": "run_stopped",
        "failed": "run_failed",
        "rejected": "run_rejected",
    }.get(state)


def validate_failure_metadata(
    state: str, failure_code: str | None, failure_stage: str | None
) -> None:
    if state in ("failed", "stopped_with_limitations"):
        if not failure_code or failure_code not in ALLOWED_FAILURE_CODES:
            raise invalid_state(
                "A safe failure code is required for this terminal state."
            )
        if not failure_stage or failure_stage not in ALLOWED_FAILURE_STAGES:
            raise invalid_state(
                "A safe failure stage is required for this terminal state."
            )
