import pytest
from app.domain.state import CurrentState, DesiredState
from app.state.comparator import StateComparator, ComparisonStatus


def test_matching_states_are_satisfied():
    result = StateComparator.compare(CurrentState.READY, DesiredState.READY)
    assert result.status == ComparisonStatus.SATISFIED
    assert result.is_satisfied
    
    result = StateComparator.compare(CurrentState.RUNNING, DesiredState.RUNNING)
    assert result.is_satisfied


def test_clearly_differing_states_require_action():
    result = StateComparator.compare(CurrentState.STOPPED, DesiredState.RUNNING)
    assert result.status == ComparisonStatus.ACTION_REQUIRED
    assert not result.is_satisfied
    
    result = StateComparator.compare(CurrentState.RUNNING, DesiredState.STOPPED)
    assert not result.is_satisfied


def test_absent_vs_present_ready_requires_action():
    result = StateComparator.compare(CurrentState.ABSENT, DesiredState.READY)
    assert not result.is_satisfied
    
    result = StateComparator.compare(CurrentState.ABSENT, DesiredState.PRESENT)
    assert not result.is_satisfied


def test_stopped_vs_running_requires_action():
    result = StateComparator.compare(CurrentState.STOPPED, DesiredState.RUNNING)
    assert not result.is_satisfied


def test_transient_states_require_action_unless_exactly_matched():
    # If the engine wants it to be RUNNING, and it's currently STARTING, it's not satisfied yet.
    result = StateComparator.compare(CurrentState.STARTING, DesiredState.RUNNING)
    assert not result.is_satisfied
    
    # If it wants it STOPPED, and it's currently STOPPING, it's not satisfied yet.
    result = StateComparator.compare(CurrentState.STOPPING, DesiredState.STOPPED)
    assert not result.is_satisfied


def test_desired_present_accepts_various_active_states():
    # If desired is PRESENT, then READY, RUNNING, STOPPED, STARTING, STOPPING should satisfy it.
    valid_present_states = [
        CurrentState.PRESENT,
        CurrentState.READY,
        CurrentState.RUNNING,
        CurrentState.STOPPED,
        CurrentState.STARTING,
        CurrentState.STOPPING,
    ]
    
    for state in valid_present_states:
        result = StateComparator.compare(state, DesiredState.PRESENT)
        assert result.is_satisfied, f"Expected {state} to satisfy DesiredState.PRESENT"


def test_desired_present_rejects_absent_and_unavailable():
    result = StateComparator.compare(CurrentState.ABSENT, DesiredState.PRESENT)
    assert not result.is_satisfied

    result = StateComparator.compare(CurrentState.UNAVAILABLE, DesiredState.PRESENT)
    assert not result.is_satisfied


def test_deterministic_repeated_comparison():
    # It has no side effects and returns same status repeatedly
    for _ in range(5):
        result = StateComparator.compare(CurrentState.READY, DesiredState.READY)
        assert result.is_satisfied
