from enum import Enum
from dataclasses import dataclass
from typing import Optional
from app.domain.resource import Resource
from app.domain.state import CurrentState, DesiredState
from app.state.detector import ResourceDetector, StateDetectionError
from app.state.comparator import StateComparator
from app.domain.runtime_state import ContextRuntimeStatus


class VerificationStatus(str, Enum):
    VERIFIED = "verified"
    VERIFICATION_FAILED = "verification_failed"


@dataclass
class VerificationResult:
    status: VerificationStatus
    current_state: CurrentState
    desired_state: DesiredState
    reason: Optional[str] = None
    
    @property
    def is_verified(self) -> bool:
        """Returns True if the resource state matches the desired state."""
        return self.status == VerificationStatus.VERIFIED


class StateVerificationError(Exception):
    """Raised when the verifier encounters an error during state verification."""
    pass


class ResourceVerifier:
    """
    Verifies that a resource has successfully achieved its desired state.
    
    This layer consumes the ResourceDetector and StateComparator to determine
    whether a post-execution state matches the declared intent. It performs no execution.
    """
    
    def __init__(self, detector: ResourceDetector):
        self._detector = detector
        
    async def verify(self, resource: Resource) -> VerificationResult:
        """
        Determines if the resource's current state satisfies its desired state.
        
        Args:
            resource: The Resource to verify.
            
        Returns:
            A VerificationResult indicating success or failure along with state context.
            
        Raises:
            StateVerificationError: If state detection fails during verification.
        """
        try:
            current_state = await self._detector.detect_state(resource)
        except StateDetectionError as e:
            raise StateVerificationError(f"Verification failed due to detection error for resource '{resource.name}': {str(e)}") from e
            
        comparison_result = StateComparator.compare(current_state, resource.desired_state)
        
        status = VerificationStatus.VERIFIED if comparison_result.is_satisfied else VerificationStatus.VERIFICATION_FAILED
        reason = None if comparison_result.is_satisfied else f"Current state {current_state} does not satisfy desired state {resource.desired_state}."

        # An Application + Context resource is satisfied ONLY when its configured Context is confirmed active (CONTEXT_MATCH)
        if resource.get_context() is not None and resource.provider_type not in ("local_file", "browser"):
            if status == VerificationStatus.VERIFIED:
                context_state = await self._detector.detect_context_state(resource)
                if context_state is None:
                    status = VerificationStatus.VERIFICATION_FAILED
                    reason = "Context verification failed: runtime context state could not be detected (returned None)."
                elif context_state.status != ContextRuntimeStatus.CONTEXT_MATCH:
                    status = VerificationStatus.VERIFICATION_FAILED
                    reason = f"Context verification failed: status is '{context_state.status.value}' (expected CONTEXT_MATCH)."
        
        return VerificationResult(
            status=status,
            current_state=current_state,
            desired_state=resource.desired_state,
            reason=reason
        )
