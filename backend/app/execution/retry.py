from enum import Enum
from dataclasses import dataclass
from app.domain.resource import RetryPolicy


class RetryOutcome(str, Enum):
    ALLOW = "allow"
    EXHAUSTED_ATTEMPTS = "exhausted_attempts"
    TIMEOUT_EXCEEDED = "timeout_exceeded"


@dataclass(frozen=True)
class RetryDecision:
    outcome: RetryOutcome
    message: str
    
    @property
    def can_retry(self) -> bool:
        return self.outcome == RetryOutcome.ALLOW


class RetryEvaluator:
    """
    Evaluates whether an execution attempt can proceed based on the resource's retry policy,
    elapsed time, and previous attempts.
    
    This is purely a policy evaluation component and performs no actual sleeping or state detection.
    """
    
    @staticmethod
    def evaluate(attempt_count: int, elapsed_time: float, policy: RetryPolicy) -> RetryDecision:
        """
        Evaluates the retry policy constraints.
        
        Args:
            attempt_count: The number of execution attempts that have *already* occurred.
            elapsed_time: The time in seconds since the first execution attempt began.
            policy: The RetryPolicy containing limits.
            
        Returns:
            A RetryDecision detailing whether another attempt is permitted.
        """
        if elapsed_time > policy.timeout_seconds:
            return RetryDecision(
                outcome=RetryOutcome.TIMEOUT_EXCEEDED,
                message=f"Timeout of {policy.timeout_seconds}s exceeded (elapsed: {elapsed_time:.2f}s)."
            )
            
        if attempt_count >= policy.max_attempts:
            return RetryDecision(
                outcome=RetryOutcome.EXHAUSTED_ATTEMPTS,
                message=f"Max attempts of {policy.max_attempts} exhausted."
            )
            
        return RetryDecision(
            outcome=RetryOutcome.ALLOW,
            message="Retry allowed."
        )
