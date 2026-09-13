import pytest
from app.domain.resource import RetryPolicy
from app.execution.retry import RetryEvaluator, RetryOutcome


def test_evaluator_allows_first_attempt():
    policy = RetryPolicy(max_attempts=3, timeout_seconds=300.0)
    decision = RetryEvaluator.evaluate(attempt_count=0, elapsed_time=0.0, policy=policy)
    
    assert decision.can_retry is True
    assert decision.outcome == RetryOutcome.ALLOW


def test_evaluator_allows_remaining_attempts():
    policy = RetryPolicy(max_attempts=3, timeout_seconds=300.0)
    decision = RetryEvaluator.evaluate(attempt_count=1, elapsed_time=10.0, policy=policy)
    
    assert decision.can_retry is True
    assert decision.outcome == RetryOutcome.ALLOW


def test_evaluator_detects_retry_exhaustion():
    policy = RetryPolicy(max_attempts=3, timeout_seconds=300.0)
    # If 3 attempts have already occurred, the limit is exhausted.
    decision = RetryEvaluator.evaluate(attempt_count=3, elapsed_time=10.0, policy=policy)
    
    assert decision.can_retry is False
    assert decision.outcome == RetryOutcome.EXHAUSTED_ATTEMPTS
    assert "Max attempts of 3 exhausted" in decision.message


def test_evaluator_detects_timeout_exceeded():
    policy = RetryPolicy(max_attempts=5, timeout_seconds=60.0)
    # Exceeded timeout by 1 second, even with attempts remaining
    decision = RetryEvaluator.evaluate(attempt_count=1, elapsed_time=61.0, policy=policy)
    
    assert decision.can_retry is False
    assert decision.outcome == RetryOutcome.TIMEOUT_EXCEEDED
    assert "Timeout of 60.0s exceeded" in decision.message


def test_evaluator_timeout_boundary_behavior():
    policy = RetryPolicy(max_attempts=5, timeout_seconds=60.0)
    
    # Exactly on the timeout boundary should theoretically be allowed,
    # as it's not strictly greater than the timeout.
    decision = RetryEvaluator.evaluate(attempt_count=1, elapsed_time=60.0, policy=policy)
    
    assert decision.can_retry is True
    assert decision.outcome == RetryOutcome.ALLOW


def test_evaluator_both_limits_exceeded_prioritizes_timeout():
    policy = RetryPolicy(max_attempts=3, timeout_seconds=60.0)
    
    # Both limits exceeded
    decision = RetryEvaluator.evaluate(attempt_count=4, elapsed_time=65.0, policy=policy)
    
    assert decision.can_retry is False
    # The current implementation checks timeout first, which is standard
    assert decision.outcome == RetryOutcome.TIMEOUT_EXCEEDED


def test_evaluator_deterministic_results():
    policy = RetryPolicy(max_attempts=3, timeout_seconds=60.0)
    
    decisions = [
        RetryEvaluator.evaluate(attempt_count=2, elapsed_time=30.0, policy=policy)
        for _ in range(5)
    ]
    
    for decision in decisions:
        assert decision.can_retry is True
        assert decision.outcome == RetryOutcome.ALLOW


def test_default_policy_evaluation():
    policy = RetryPolicy()
    
    # Defaults are 15 attempts, 300 seconds
    assert RetryEvaluator.evaluate(attempt_count=14, elapsed_time=299.0, policy=policy).can_retry is True
    assert RetryEvaluator.evaluate(attempt_count=15, elapsed_time=299.0, policy=policy).can_retry is False
    assert RetryEvaluator.evaluate(attempt_count=1, elapsed_time=301.0, policy=policy).can_retry is False
