from typing import List, Optional, Dict
from uuid import UUID
from enum import Enum
from dataclasses import dataclass
from app.domain.workspace import Workspace
from app.domain.resource import Resource
from app.domain.context import Context
from app.domain.runtime_state import ContextRuntimeState, ContextRuntimeStatus
from app.execution.dependency_resolver import DependencyResolver, DependencyResolutionError


class ExecutionPlanningError(Exception):
    """Raised when the execution planner fails to construct a valid plan."""
    pass


class StepExecutionDisposition(str, Enum):
    """
    Categorizes the planned execution nature of an individual ExecutionStep.
    Distinguishes:
    - already satisfied Context (e.g. CONTEXT_MATCH)
    - execution required (e.g. APP_NOT_RUNNING or DIFFERENT_CONTEXT)
    - execution blocked because Context is unknown (CONTEXT_UNKNOWN)
    - dependency-ordered execution (default sequential order)
    """
    DEPENDENCY_ORDERED = "dependency_ordered"
    ALREADY_SATISFIED = "already_satisfied"
    EXECUTION_REQUIRED = "execution_required"
    EXECUTION_BLOCKED = "execution_blocked"


# Aliases for semantic clarity
PlannedExecutionDisposition = StepExecutionDisposition
PlannedExecutionState = StepExecutionDisposition


@dataclass(frozen=True)
class ExecutionStep:
    """
    Represents a single deterministic step in an execution plan.
    Explicitly preserves the configured Context and dependency-ordered execution properties.
    """
    resource: Resource
    required: bool
    context: Optional[Context] = None
    order_index: int = 0
    disposition: StepExecutionDisposition = StepExecutionDisposition.DEPENDENCY_ORDERED

    @property
    def is_context_aware(self) -> bool:
        """Returns True if the planned resource has an associated Context."""
        return self.context is not None or (self.resource is not None and self.resource.get_context() is not None)

    def distinguish_execution(
        self,
        context_state: Optional[ContextRuntimeState] = None
    ) -> StepExecutionDisposition:
        """
        Distinguishes the execution disposition of this planned resource given an observed ContextRuntimeState:
        - already satisfied Context (CONTEXT_MATCH)
        - execution required (APP_NOT_RUNNING or DIFFERENT_CONTEXT)
        - execution blocked because Context is unknown (CONTEXT_UNKNOWN)
        - dependency-ordered execution (default / when runtime state is not evaluated or resource is application-only)
        """
        if not self.is_context_aware or context_state is None:
            return StepExecutionDisposition.DEPENDENCY_ORDERED

        if context_state.status == ContextRuntimeStatus.CONTEXT_MATCH:
            return StepExecutionDisposition.ALREADY_SATISFIED
        elif context_state.status == ContextRuntimeStatus.CONTEXT_UNKNOWN:
            return StepExecutionDisposition.EXECUTION_BLOCKED
        elif context_state.status in (ContextRuntimeStatus.APP_NOT_RUNNING, ContextRuntimeStatus.DIFFERENT_CONTEXT):
            return StepExecutionDisposition.EXECUTION_REQUIRED
            
        return StepExecutionDisposition.DEPENDENCY_ORDERED

    @property
    def is_satisfied(self) -> bool:
        """Returns True if the step is marked already satisfied."""
        return self.disposition == StepExecutionDisposition.ALREADY_SATISFIED

    @property
    def is_executable(self) -> bool:
        """Returns True if execution can proceed (not blocked)."""
        return self.disposition != StepExecutionDisposition.EXECUTION_BLOCKED

    @property
    def is_blocked(self) -> bool:
        """Returns True if execution is blocked due to unknown context."""
        return self.disposition == StepExecutionDisposition.EXECUTION_BLOCKED


@dataclass(frozen=True)
class ExecutionPlan:
    """
    An immutable execution plan containing an ordered sequence of execution steps.
    Preserves dependency ordering and configured Contexts.
    """
    steps: List[ExecutionStep]

    @property
    def is_empty(self) -> bool:
        return len(self.steps) == 0

    @property
    def context_aware_steps(self) -> List[ExecutionStep]:
        """Returns all steps configured with a Context."""
        return [s for s in self.steps if s.is_context_aware]

    @property
    def application_only_steps(self) -> List[ExecutionStep]:
        """Returns all steps configured without a Context."""
        return [s for s in self.steps if not s.is_context_aware]

    def get_step(self, resource_id: UUID) -> Optional[ExecutionStep]:
        """Finds an execution step by resource ID."""
        for s in self.steps:
            if s.resource.id == resource_id:
                return s
        return None


class ExecutionPlanner:
    """
    Builds a deterministic execution plan for a Workspace by utilizing the DependencyResolver.
    
    Preserves resource configuration, dependency ordering, and configured Contexts.
    Consumes resource configuration and existing dependency information only.
    Does NOT perform execution or runtime detection.
    """
    
    @staticmethod
    def plan(
        workspace: Workspace,
        context_states: Optional[Dict[UUID, ContextRuntimeState]] = None
    ) -> ExecutionPlan:
        """
        Creates a deterministic, dependency-ordered execution plan from the provided workspace.
        
        Args:
            workspace: The declarative workspace to plan.
            context_states: Optional mapping of resource IDs to observed ContextRuntimeState.
                           Does not perform detection; consumes provided states if available.
                           
        Returns:
            An ExecutionPlan containing ordered ExecutionSteps with preserved Context.
            
        Raises:
            ExecutionPlanningError: If planning fails or resource references are unresolvable.
        """
        try:
            ordered_ids = DependencyResolver.resolve(workspace)
        except DependencyResolutionError as e:
            raise ExecutionPlanningError(f"Failed to resolve dependencies: {str(e)}") from e
            
        resource_map = {res.id: res for res in workspace.resources}
        steps = []
        
        for idx, res_id in enumerate(ordered_ids):
            if res_id not in resource_map:
                raise ExecutionPlanningError(
                    f"Planning error: Resolved dependency ID not found in workspace: {res_id}"
                )
            res = resource_map[res_id]
            ctx = res.get_context()
            
            # Determine disposition if context_states were provided
            disp = StepExecutionDisposition.DEPENDENCY_ORDERED
            if context_states and res_id in context_states:
                ctx_state = context_states[res_id]
                if ctx is not None:
                    if ctx_state.status == ContextRuntimeStatus.CONTEXT_MATCH:
                        disp = StepExecutionDisposition.ALREADY_SATISFIED
                    elif ctx_state.status == ContextRuntimeStatus.CONTEXT_UNKNOWN:
                        disp = StepExecutionDisposition.EXECUTION_BLOCKED
                    elif ctx_state.status in (ContextRuntimeStatus.APP_NOT_RUNNING, ContextRuntimeStatus.DIFFERENT_CONTEXT):
                        disp = StepExecutionDisposition.EXECUTION_REQUIRED

            steps.append(ExecutionStep(
                resource=res,
                required=res.required,
                context=ctx,
                order_index=idx,
                disposition=disp
            ))
            
        return ExecutionPlan(steps=steps)
