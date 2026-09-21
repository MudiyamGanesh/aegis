from enum import Enum
from dataclasses import dataclass
from typing import Optional
from app.domain.state import CurrentState, DesiredState
from app.domain.runtime_state import ContextRuntimeState, ContextRuntimeStatus
from app.domain.resource import Resource
from app.state.comparator import StateComparator


class ReconciliationAction(str, Enum):
    NO_ACTION_REQUIRED = "no_action_required"
    ACTION_REQUIRED = "action_required"


@dataclass
class ReconciliationDecision:
    action: ReconciliationAction
    current_state: CurrentState
    desired_state: DesiredState
    context_state: Optional[ContextRuntimeState] = None
    reason: Optional[str] = None
    can_execute: bool = True
    
    @property
    def is_executable(self) -> bool:
        """Returns True if the decision permits safe provider execution."""
        return self.can_execute

    @property
    def needs_action(self) -> bool:
        """Returns True if a logical state transition or launch is required."""
        return self.action == ReconciliationAction.ACTION_REQUIRED

    @property
    def is_satisfied(self) -> bool:
        """Returns True if the resource state is already satisfied without action."""
        return self.action == ReconciliationAction.NO_ACTION_REQUIRED


class StateReconciler:
    """
    Produces a deterministic reconciliation decision by comparing CurrentState,
    DesiredState, and optional ContextRuntimeState.
    
    Rules:
    - For Context-aware resources:
      * APP_NOT_RUNNING -> ACTION_REQUIRED (action required to open application and context)
      * CONTEXT_MATCH   -> NO_ACTION_REQUIRED (context is already active)
      * DIFFERENT_CONTEXT -> ACTION_REQUIRED (action required to open configured context; do not close other)
      * CONTEXT_UNKNOWN -> ACTION_REQUIRED (explicit safe decision; never treat as match)
    - For Application-only resources:
      * Preserves application-level runtime detection: a running application is not launched again.
    """
    
    @staticmethod
    def decide(
        current: CurrentState,
        desired: DesiredState,
        context_state: Optional[ContextRuntimeState] = None,
        resource: Optional[Resource] = None
    ) -> ReconciliationDecision:
        """
        Determines the required reconciliation action.
        
        Args:
            current: The detected runtime state.
            desired: The declared intended state.
            context_state: The optional observed Context runtime state.
            resource: The optional Resource being evaluated.
            
        Returns:
            A ReconciliationDecision containing the required action and state context.
        """
        # If context_state is explicitly provided, evaluate Context runtime semantics
        if context_state is not None:
            return StateReconciler.decide_context(context_state, desired=desired, current=current)

        # If resource has a configured Context but context_state was not passed
        if resource is not None and resource.get_context() is not None:
            if desired == DesiredState.RUNNING:
                # In Aegis, for context-aware resources, provider.detect() returns RUNNING
                # strictly when CONTEXT_MATCH is confirmed.
                if current == CurrentState.RUNNING:
                    return ReconciliationDecision(
                        action=ReconciliationAction.NO_ACTION_REQUIRED,
                        current_state=current,
                        desired_state=desired,
                        reason="Configured context is active (derived from running state)."
                    )
                else:
                    return ReconciliationDecision(
                        action=ReconciliationAction.ACTION_REQUIRED,
                        current_state=current,
                        desired_state=desired,
                        reason="Context is not confirmed active; action required."
                    )

        # Standard Application-only comparison
        comparison_result = StateComparator.compare(current, desired)
        
        if comparison_result.is_satisfied:
            return ReconciliationDecision(
                action=ReconciliationAction.NO_ACTION_REQUIRED,
                current_state=current,
                desired_state=desired,
                reason="Application is already in desired state."
            )
            
        return ReconciliationDecision(
            action=ReconciliationAction.ACTION_REQUIRED,
            current_state=current,
            desired_state=desired,
            reason="Current state does not satisfy desired state; action required."
        )

    @staticmethod
    def decide_context(
        context_state: ContextRuntimeState,
        desired: DesiredState = DesiredState.RUNNING,
        current: Optional[CurrentState] = None
    ) -> ReconciliationDecision:
        """
        Evaluates a ContextRuntimeState directly against the desired state.
        
        Guarantees:
        - APP_NOT_RUNNING -> ACTION_REQUIRED
        - CONTEXT_MATCH -> NO_ACTION_REQUIRED (if desired is RUNNING)
        - DIFFERENT_CONTEXT -> ACTION_REQUIRED (open context without terminating other)
        - CONTEXT_UNKNOWN -> ACTION_REQUIRED (safe decision; never treat as match)
        """
        status = context_state.status
        eff_current = current or (CurrentState.RUNNING if context_state.app_running else CurrentState.STOPPED)

        if status == ContextRuntimeStatus.CONTEXT_MATCH:
            if desired == DesiredState.RUNNING:
                return ReconciliationDecision(
                    action=ReconciliationAction.NO_ACTION_REQUIRED,
                    current_state=eff_current,
                    desired_state=desired,
                    context_state=context_state,
                    reason="Configured context is active and matched."
                )
            elif desired in (DesiredState.STOPPED, DesiredState.ABSENT):
                return ReconciliationDecision(
                    action=ReconciliationAction.ACTION_REQUIRED,
                    current_state=eff_current,
                    desired_state=desired,
                    context_state=context_state,
                    reason="Context is running but desired state is stopped/absent."
                )

        elif status == ContextRuntimeStatus.APP_NOT_RUNNING:
            return ReconciliationDecision(
                action=ReconciliationAction.ACTION_REQUIRED,
                current_state=eff_current,
                desired_state=desired,
                context_state=context_state,
                reason="Application is not running; action required to open application and context."
            )

        elif status == ContextRuntimeStatus.DIFFERENT_CONTEXT:
            return ReconciliationDecision(
                action=ReconciliationAction.ACTION_REQUIRED,
                current_state=eff_current,
                desired_state=desired,
                context_state=context_state,
                reason="Different context is currently active; action required to open configured context."
            )

        elif status == ContextRuntimeStatus.CONTEXT_UNKNOWN:
            # CONTEXT_UNKNOWN must remain safe; never convert to MATCH or satisfied,
            # and must not allow execution because context identity is not safely known.
            return ReconciliationDecision(
                action=ReconciliationAction.ACTION_REQUIRED,
                current_state=eff_current,
                desired_state=desired,
                context_state=context_state,
                can_execute=False,
                reason="Context runtime identity is unverified/unknown; action required but execution is not safe."
            )

        # Fallback
        return ReconciliationDecision(
            action=ReconciliationAction.ACTION_REQUIRED,
            current_state=eff_current,
            desired_state=desired,
            context_state=context_state,
            reason=f"Context status '{status}' requires action."
        )
