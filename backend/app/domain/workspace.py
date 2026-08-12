from pydantic import BaseModel, Field, UUID4
from typing import List, Dict, Any, Optional
from app.domain.resource import Resource
from app.domain.state import DesiredState

class Workspace(BaseModel):
    """
    Represents a logical Aegis workspace containing configuration and resources.
    """
    id: UUID4 = Field(..., description="Unique identifier for the workspace")
    name: str = Field(..., min_length=1, description="Name of the workspace")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadata about the workspace (e.g., description)")
    resources: List[Resource] = Field(default_factory=list, description="List of resources contained in the workspace")
    config: Dict[str, Any] = Field(default_factory=dict, description="Workspace level configuration")
    desired_state: DesiredState = Field(default=DesiredState.READY, description="The intended overall state of the workspace")
