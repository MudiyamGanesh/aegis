from uuid import UUID
from typing import List, Dict
from collections import defaultdict
from app.domain.workspace import Workspace


class DependencyResolutionError(Exception):
    """Raised when the dependency resolver encounters an invalid graph or cycle."""
    pass


class DependencyResolver:
    """
    Determines a valid, dependency-respecting execution order for resources in a Workspace.
    
    This layer receives an already-validated Workspace and performs a deterministic 
    topological sort. It produces an ordering sequence for the Execution Engine.
    """
    
    @staticmethod
    def resolve(workspace: Workspace) -> List[UUID]:
        """
        Resolves the execution order for all resources in the workspace.
        
        Args:
            workspace: The declarative workspace containing resources and dependencies.
            
        Returns:
            A list of Resource UUIDs representing a valid deterministic execution order.
            
        Raises:
            DependencyResolutionError: If the input graph is inconsistent or contains a cycle.
        """
        # Adjacency list: prerequisite -> list of dependents
        graph: Dict[UUID, List[UUID]] = defaultdict(list)
        
        # In-degree map: dependent -> count of remaining prerequisites
        in_degree: Dict[UUID, int] = {res.id: 0 for res in workspace.resources}
        valid_ids = set(in_degree.keys())
        
        for dep in workspace.dependencies:
            if dep.dependent_id not in valid_ids or dep.prerequisite_id not in valid_ids:
                raise DependencyResolutionError(f"Dependency references unknown resource(s): {dep}")
                
            graph[dep.prerequisite_id].append(dep.dependent_id)
            in_degree[dep.dependent_id] += 1
            
        # Stable sorting key: the original index of the resource in the workspace definition
        resource_order = {res.id: idx for idx, res in enumerate(workspace.resources)}
        
        # Initial queue of independent resources
        zero_in_degree = [node for node, degree in in_degree.items() if degree == 0]
        # Sort to guarantee determinism
        zero_in_degree.sort(key=lambda nid: resource_order[nid])
        
        execution_order: List[UUID] = []
        
        while zero_in_degree:
            current = zero_in_degree.pop(0)
            execution_order.append(current)
            
            new_zeros = []
            for dependent in graph[current]:
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    new_zeros.append(dependent)
                    
            # Sort newly available dependents to preserve deterministic behavior
            new_zeros.sort(key=lambda nid: resource_order[nid])
            zero_in_degree.extend(new_zeros)
            
        if len(execution_order) != len(workspace.resources):
            raise DependencyResolutionError(
                "Failed to resolve execution order: Unresolvable cycle detected in dependency graph."
            )
            
        return execution_order
