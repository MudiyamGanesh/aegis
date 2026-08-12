from pydantic import BaseModel, Field, UUID4, model_validator
from typing import List, Dict, Any, Optional
from app.domain.resource import Resource
from app.domain.state import DesiredState
from app.domain.dependency import Dependency

class Workspace(BaseModel):
    """
    Represents a logical Aegis workspace containing configuration and resources.
    """
    id: UUID4 = Field(..., description="Unique identifier for the workspace")
    name: str = Field(..., min_length=1, description="Name of the workspace")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadata about the workspace (e.g., description)")
    resources: List[Resource] = Field(default_factory=list, description="List of resources contained in the workspace")
    dependencies: List[Dependency] = Field(default_factory=list, description="List of execution dependencies between resources")
    config: Dict[str, Any] = Field(default_factory=dict, description="Workspace level configuration")
    desired_state: DesiredState = Field(default=DesiredState.READY, description="The intended overall state of the workspace")

    @model_validator(mode='after')
    def validate_dependencies(self) -> "Workspace":
        resource_ids = {res.id for res in self.resources}
        
        seen_deps = set()
        graph = {res.id: [] for res in self.resources}
        
        for dep in self.dependencies:
            # 1. Self dependency
            if dep.dependent_id == dep.prerequisite_id:
                raise ValueError(f"Self-dependency is not allowed: {dep.dependent_id}")
            
            # 3. Missing resources
            if dep.dependent_id not in resource_ids:
                raise ValueError(f"Dependent resource missing from workspace: {dep.dependent_id}")
            if dep.prerequisite_id not in resource_ids:
                raise ValueError(f"Prerequisite resource missing from workspace: {dep.prerequisite_id}")
            
            # 2. Duplicate dependencies
            dep_pair = (dep.dependent_id, dep.prerequisite_id)
            if dep_pair in seen_deps:
                raise ValueError(f"Duplicate dependency relationship: {dep_pair}")
            seen_deps.add(dep_pair)
            
            graph[dep.dependent_id].append(dep.prerequisite_id)
            
        # 4. Cycle detection (DFS)
        visited = set()
        rec_stack = set()
        
        def visit(node):
            if node in rec_stack:
                raise ValueError(f"Cyclic dependency detected involving resource: {node}")
            if node in visited:
                return
            visited.add(node)
            rec_stack.add(node)
            for neighbor in graph.get(node, []):
                visit(neighbor)
            rec_stack.remove(node)
            
        for node in graph:
            visit(node)
            
        return self
