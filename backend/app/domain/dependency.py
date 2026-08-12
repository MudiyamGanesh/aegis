from pydantic import BaseModel, Field, UUID4

class Dependency(BaseModel):
    """
    Represents an execution prerequisite where the dependent resource requires 
    the prerequisite resource to reach its desired state before it can be processed.
    """
    dependent_id: UUID4 = Field(..., description="The ID of the resource that depends on the prerequisite")
    prerequisite_id: UUID4 = Field(..., description="The ID of the resource that must be ready first")
