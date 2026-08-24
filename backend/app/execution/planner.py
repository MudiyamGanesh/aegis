from typing import List
from dataclasses import dataclass
from app.domain.workspace import Workspace
from app.domain.resource import Resource
from app.execution.dependency_resolver import DependencyResolver, DependencyResolutionError


class ExecutionPlanningError(Exception):
    """Raised when the execution planner fails to construct a valid plan."""
    pass


@dataclass(frozen=True)
class ExecutionStep:
    """Represents a single deterministic step in an execution plan."""
    resource: Resource
    required: bool


@dataclass(frozen=True)
class ExecutionPlan:
    """
    An immutable execution plan containing an ordered sequence of execution steps.
    Preserves dependency ordering.
    """
    steps: List[ExecutionStep]


class ExecutionPlanner:
    """
    Builds a deterministic execution plan for a Workspace by utilizing the DependencyResolver.
    
    This layer bridges topological dependency resolution and the upcoming execution orchestration,
    without executing anything itself.
    """
    
    @staticmethod
    def plan(workspace: Workspace) -> ExecutionPlan:
        """
        Creates an execution plan from the provided workspace.
        
        Args:
            workspace: The declarative workspace to plan.
            
        Returns:
            An ExecutionPlan containing ordered ExecutionSteps.
            
        Raises:
            ExecutionPlanningError: If planning fails or resource references are unresolvable.
        """
        try:
            ordered_ids = DependencyResolver.resolve(workspace)
        except DependencyResolutionError as e:
            raise ExecutionPlanningError(f"Failed to resolve dependencies: {str(e)}") from e
            
        resource_map = {res.id: res for res in workspace.resources}
        steps = []
        
        for res_id in ordered_ids:
            if res_id not in resource_map:
                raise ExecutionPlanningError(
                    f"Planning error: Resolved dependency ID not found in workspace: {res_id}"
                )
            res = resource_map[res_id]
            steps.append(ExecutionStep(resource=res, required=res.required))
            
        return ExecutionPlan(steps=steps)
