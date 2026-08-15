from enum import Enum
from dataclasses import dataclass
from app.domain.resource import Resource
from app.domain.state import CurrentState, DesiredState
from app.state.detector import ResourceDetector, StateDetectionError
from app.state.comparator import StateComparator


class VerificationStatus(str, Enum):
    VERIFIED = "verified"
    VERIFICATION_FAILED = "verification_failed"


@dataclass
class VerificationResult:
    status: VerificationStatus
    current_state: CurrentState
    desired_state: DesiredState
    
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
        
        return VerificationResult(
            status=status,
            current_state=current_state,
            desired_state=resource.desired_state
        )
