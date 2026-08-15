import pytest
from app.domain.state import CurrentState, DesiredState
from app.state.reconciler import StateReconciler, ReconciliationAction


def test_ready_to_ready_produces_no_action():
    decision = StateReconciler.decide(CurrentState.READY, DesiredState.READY)
    assert decision.action == ReconciliationAction.NO_ACTION_REQUIRED
    assert not decision.needs_action
    assert decision.current_state == CurrentState.READY
    assert decision.desired_state == DesiredState.READY


def test_running_to_running_produces_no_action():
    decision = StateReconciler.decide(CurrentState.RUNNING, DesiredState.RUNNING)
    assert decision.action == ReconciliationAction.NO_ACTION_REQUIRED
    assert not decision.needs_action


def test_stopped_to_running_produces_action_required():
    decision = StateReconciler.decide(CurrentState.STOPPED, DesiredState.RUNNING)
    assert decision.action == ReconciliationAction.ACTION_REQUIRED
    assert decision.needs_action
    assert decision.current_state == CurrentState.STOPPED
    assert decision.desired_state == DesiredState.RUNNING


def test_running_to_stopped_produces_action_required():
    decision = StateReconciler.decide(CurrentState.RUNNING, DesiredState.STOPPED)
    assert decision.action == ReconciliationAction.ACTION_REQUIRED
    assert decision.needs_action


def test_absent_to_present_produces_action_required():
    decision = StateReconciler.decide(CurrentState.ABSENT, DesiredState.PRESENT)
    assert decision.action == ReconciliationAction.ACTION_REQUIRED
    assert decision.needs_action


def test_absent_to_ready_produces_action_required():
    decision = StateReconciler.decide(CurrentState.ABSENT, DesiredState.READY)
    assert decision.action == ReconciliationAction.ACTION_REQUIRED
    assert decision.needs_action


def test_starting_to_running_remains_action_required():
    decision = StateReconciler.decide(CurrentState.STARTING, DesiredState.RUNNING)
    assert decision.action == ReconciliationAction.ACTION_REQUIRED
    assert decision.needs_action


def test_stopping_to_stopped_remains_action_required():
    decision = StateReconciler.decide(CurrentState.STOPPING, DesiredState.STOPPED)
    assert decision.action == ReconciliationAction.ACTION_REQUIRED
    assert decision.needs_action


def test_unavailable_produces_action_required():
    # If it's unavailable, but we want it READY, it's action required
    decision = StateReconciler.decide(CurrentState.UNAVAILABLE, DesiredState.READY)
    assert decision.action == ReconciliationAction.ACTION_REQUIRED
    assert decision.needs_action
    
    # If it's unavailable, but we want it PRESENT, it's action required
    decision = StateReconciler.decide(CurrentState.UNAVAILABLE, DesiredState.PRESENT)
    assert decision.action == ReconciliationAction.ACTION_REQUIRED
    assert decision.needs_action


def test_repeated_reconciliation_calls_produce_identical_results():
    for _ in range(5):
        decision = StateReconciler.decide(CurrentState.STOPPED, DesiredState.RUNNING)
        assert decision.action == ReconciliationAction.ACTION_REQUIRED
        assert decision.needs_action
