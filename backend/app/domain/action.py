from pydantic import BaseModel, Field, UUID4
from typing import Dict, Any, List

class Action(BaseModel):
    """
    Represents a requested operation or resource within a workspace.
    """
    id: UUID4 = Field(..., description="Unique identifier for the action")
    name: str = Field(..., min_length=1, description="Human-readable name of the action")
    provider_type: str = Field(..., min_length=1, description="The type of provider required (e.g., 'virtualbox', 'ssh')")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Provider-specific configuration parameters")
    dependencies: List[UUID4] = Field(default_factory=list, description="List of action IDs that must be READY before this action can execute")
