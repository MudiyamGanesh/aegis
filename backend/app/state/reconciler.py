from enum import Enum
from dataclasses import dataclass
from app.domain.state import CurrentState, DesiredState
from app.state.comparator import StateComparator


class ReconciliationAction(str, Enum):
    NO_ACTION_REQUIRED = "no_action_required"
    ACTION_REQUIRED = "action_required"


@dataclass
class ReconciliationDecision:
    action: ReconciliationAction
    current_state: CurrentState
    desired_state: DesiredState
    
    @property
    def needs_action(self) -> bool:
        """Returns True if a logical state transition or wait is required."""
        return self.action == ReconciliationAction.ACTION_REQUIRED


class StateReconciler:
    """
    Produces a deterministic reconciliation decision by comparing CurrentState and DesiredState.
    
    This layer consumes the StateComparator but preserves the context (current and desired states)
    for subsequent orchestration layers. It does not perform execution, polling, or 
    provider invocations.
    """
    
    @staticmethod
    def decide(current: CurrentState, desired: DesiredState) -> ReconciliationDecision:
        """
        Determines the required reconciliation action.
        
        Args:
            current: The detected runtime state.
            desired: The declared intended state.
            
        Returns:
            A ReconciliationDecision containing the required action and state context.
        """
        comparison_result = StateComparator.compare(current, desired)
        
        if comparison_result.is_satisfied:
            return ReconciliationDecision(
                action=ReconciliationAction.NO_ACTION_REQUIRED,
                current_state=current,
                desired_state=desired
            )
            
        return ReconciliationDecision(
            action=ReconciliationAction.ACTION_REQUIRED,
            current_state=current,
            desired_state=desired
        )
