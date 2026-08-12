from pydantic import BaseModel, Field, UUID4
from typing import List, Optional
from app.domain.action import Action
from app.domain.resource import Resource

class Workspace(BaseModel):
    """
    Represents a logical Aegis workspace containing configuration and resources.
    """
    id: UUID4 = Field(..., description="Unique identifier for the workspace")
    name: str = Field(..., min_length=1, description="Name of the workspace")
    description: Optional[str] = Field(None, description="Optional description of the workspace")
    actions: List[Action] = Field(default_factory=list, description="List of actions required by the workspace")
    resources: List[Resource] = Field(default_factory=list, description="List of resources contained in the workspace")
