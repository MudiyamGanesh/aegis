from enum import Enum
from dataclasses import dataclass
from app.domain.state import CurrentState, DesiredState


class ComparisonStatus(str, Enum):
    SATISFIED = "satisfied"
    ACTION_REQUIRED = "action_required"


@dataclass
class StateComparisonResult:
    status: ComparisonStatus
    
    @property
    def is_satisfied(self) -> bool:
        """Returns True if the desired state is already met."""
        return self.status == ComparisonStatus.SATISFIED


class StateComparator:
    """
    Compares the CurrentState of a resource against its DesiredState.
    
    This layer is deterministic and purely evaluates state models. 
    It contains no side effects, provider invocations, or execution logic.
    """
    
    @staticmethod
    def compare(current: CurrentState, desired: DesiredState) -> StateComparisonResult:
        """
        Determines if the current state satisfies the desired state.
        
        Args:
            current: The detected runtime state of the resource.
            desired: The declared intended state of the resource.
            
        Returns:
            A StateComparisonResult indicating whether an action is required.
        """
        # Exact match is always satisfied
        if current.value == desired.value:
            return StateComparisonResult(status=ComparisonStatus.SATISFIED)
            
        # PRESENT is a broader desired state. If a resource is READY, RUNNING, 
        # STOPPED, STARTING, or STOPPING, it is conceptually "present".
        if desired == DesiredState.PRESENT:
            if current in (
                CurrentState.PRESENT,
                CurrentState.READY,
                CurrentState.RUNNING,
                CurrentState.STOPPED,
                CurrentState.STARTING,
                CurrentState.STOPPING,
            ):
                return StateComparisonResult(status=ComparisonStatus.SATISFIED)
                
        # In all other scenarios where current and desired diverge,
        # a transition or wait action is required from the execution layer.
        # Examples: 
        # current=STOPPED, desired=RUNNING -> ACTION_REQUIRED
        # current=STARTING, desired=RUNNING -> ACTION_REQUIRED (wait/poll)
        # current=RUNNING, desired=ABSENT -> ACTION_REQUIRED
        return StateComparisonResult(status=ComparisonStatus.ACTION_REQUIRED)
