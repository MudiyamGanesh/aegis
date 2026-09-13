from pydantic import BaseModel, Field, UUID4
from typing import Dict, Any, Optional
from app.domain.state import DesiredState

class RetryPolicy(BaseModel):
    """
    Defines the retry and timeout constraints for a resource execution.
    """
    max_attempts: int = Field(default=15, ge=1, description="Maximum total attempts allowed to reach desired state")
    timeout_seconds: float = Field(default=300.0, gt=0, description="Maximum allowed duration in seconds before timing out")


class Resource(BaseModel):
    """
    Represents a concrete infrastructure or application unit within an Aegis workspace.
    """
    id: UUID4 = Field(..., description="Unique identifier for the resource")
    name: str = Field(..., min_length=1, description="Human-readable name of the resource")
    resource_type: str = Field(..., min_length=1, description="The type of the resource (e.g., 'vm', 'command', 'editor')")
    provider_type: str = Field(..., min_length=1, description="The provider responsible for executing or managing this resource (e.g., 'virtualbox', 'subprocess')")
    config: Dict[str, Any] = Field(default_factory=dict, description="Provider-specific configuration data for the resource")
    desired_state: DesiredState = Field(..., description="The intended state this resource should reach")
    required: bool = Field(default=True, description="Whether the failure of this resource should potentially fail the entire workspace execution")
    retry_policy: RetryPolicy = Field(default_factory=RetryPolicy, description="Retry and timeout policy for this resource")
