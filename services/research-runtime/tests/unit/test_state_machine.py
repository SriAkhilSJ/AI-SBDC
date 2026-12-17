"""Unit tests for the closed lifecycle state machine and history mapping (BR2.1, BR2.2, BR2.4)."""

from __future__ import annotations

import pytest

from app.domain import state_machine as sm
from app.observability.errors import AppError


def test_all_legal_transitions_are_accepted_and_history_mapped() -> None:
    """AC1.3.1/AC1.6.1: every documented legal transition is allowed and maps history status."""
    legal = {
        ("submitted", "planning"),
        ("planning", "awaiting_approval"),
        ("planning", "failed"),
        ("awaiting_approval", "executing"),
        ("awaiting_approval", "rejected"),
        ("executing", "auditing"),
        ("executing", "failed"),
        ("auditing", "reworking"),
        ("auditing", "completed"),
        ("auditing", "completed_with_limitations"),
        ("auditing", "stopped_with_limitations"),
        ("auditing", "failed"),
        ("reworking", "auditing"),
        ("reworking", "stopped_with_limitations"),
        ("reworking", "failed"),
    }
    for current, next_state in legal:
        assert sm.can_transition(current, next_state), (current, next_state)
        assert sm.assert_transition(current, next_state) == next_state
        assert sm.history_status_for(next_state) in sm.HISTORY_STATUS_MAP.values()


def test_illegal_transitions_raise_invalid_state_409_without_change() -> None:
    """BR2.1: illegal transitions raise 409 invalid_state and terminal states are immutable."""
    illegal = [
        ("submitted", "awaiting_approval"),
        ("submitted", "completed"),
        ("planning", "executing"),
        ("awaiting_approval", "completed"),
        ("executing", "completed"),
        ("auditing", "planning"),
        ("reworking", "completed"),
        ("completed", "executing"),
        ("failed", "planning"),
        ("rejected", "executing"),
        ("stopped_with_limitations", "auditing"),
        ("completed_with_limitations", "failed"),
    ]
    for current, next_state in illegal:
        assert not sm.can_transition(current, next_state)
        with pytest.raises(AppError) as excinfo:
            sm.assert_transition(current, next_state)
        assert excinfo.value.code == "invalid_state"
        assert excinfo.value.status_code == 409
        assert excinfo.value.retryable is False


def test_history_status_mapping_is_exact_for_every_state() -> None:
    """BR2.2: submitted/planning -> Planning, awaiting -> Awaiting approval, terminal labels exact."""
    expected = {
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
    assert set(sm.ALL_STATES) == set(expected)
    for state, label in expected.items():
        assert sm.history_status_for(state) == label
    with pytest.raises(AppError):
        sm.history_status_for("cancelled")


def test_active_and_terminal_sets_match_contract() -> None:
    """BR1.5/BR2.1: active states include submitted; terminal states are closed set."""
    assert sm.ACTIVE_STATES == {
        "submitted",
        "planning",
        "awaiting_approval",
        "executing",
        "auditing",
        "reworking",
    }
    assert sm.TERMINAL_STATES == {
        "completed",
        "completed_with_limitations",
        "stopped_with_limitations",
        "failed",
        "rejected",
    }
    assert sm.ACTIVE_STATES.isdisjoint(sm.TERMINAL_STATES)
    for state in sm.ACTIVE_STATES:
        assert sm.is_active(state) and not sm.is_terminal(state)
    for state in sm.TERMINAL_STATES:
        assert sm.is_terminal(state) and not sm.is_active(state)
    for state in sm.TERMINAL_STATES:
        assert sm.LEGAL_TRANSITIONS[state] == frozenset()


def test_retry_allowed_only_for_failed_planning_stage() -> None:
    """BR3.4: retry_allowed true only when lifecycle failed AND failure_stage planning."""
    assert sm.retry_allowed_for("failed", "planning") is True
    assert sm.retry_allowed_for("failed", "execution") is False
    assert sm.retry_allowed_for("failed", None) is False
    assert sm.retry_allowed_for("stopped_with_limitations", "planning") is False
    assert sm.retry_allowed_for("completed", "planning") is False


def test_terminal_event_type_mapping_covers_terminal_states() -> None:
    """BR3.5: terminal event taxonomy is closed and maps terminal states exactly."""
    assert sm.terminal_event_type_for("completed") == "run_completed"
    assert sm.terminal_event_type_for("completed_with_limitations") == "run_completed"
    assert sm.terminal_event_type_for("stopped_with_limitations") == "run_stopped"
    assert sm.terminal_event_type_for("failed") == "run_failed"
    assert sm.terminal_event_type_for("rejected") == "run_rejected"
    assert sm.terminal_event_type_for("executing") is None
    assert sm.terminal_event_type_for("submitted") is None


def test_failure_metadata_requires_allowlisted_code_and_stage_for_failed_and_stopped() -> (
    None
):
    """BR2.3: failed/stopped require allowlisted failure_code and failure_stage."""
    sm.validate_failure_metadata("failed", "plan_failed", "planning")
    sm.validate_failure_metadata(
        "stopped_with_limitations", "provider_unavailable", "execution"
    )
    sm.validate_failure_metadata("completed", None, None)
    for state, code, stage in [
        ("failed", None, "planning"),
        ("failed", "not_a_code", "planning"),
        ("stopped_with_limitations", "source_blocked", "not_a_stage"),
        ("stopped_with_limitations", "source_blocked", None),
    ]:
        with pytest.raises(AppError) as excinfo:
            sm.validate_failure_metadata(state, code, stage)
        assert excinfo.value.code == "invalid_state"


def test_validate_state_rejects_unknown_and_accepts_all_known() -> None:
    """BR2.1: unknown lifecycle state is rejected with safe invalid_state."""
    for state in sm.ALL_STATES:
        assert sm.validate_state(state) == state
    with pytest.raises(AppError) as excinfo:
        sm.validate_state("cancelled")
    assert excinfo.value.code == "invalid_state"
    assert sm.terminal_event_type_for("failed") in {"run_failed", "plan_failed"}
