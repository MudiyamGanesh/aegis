import pytest
from pydantic import ValidationError
from uuid import uuid4
from app.domain.resource import Resource

def test_resource_valid():
    """Verify that a valid Resource can be constructed and serializes correctly."""
    resource_id = uuid4()
    resource = Resource(
        id=resource_id,
        name="Backend Service",
        resource_type="subprocess",
        provider_type="local_process",
        config={"command": "python main.py"}
    )
    
    assert resource.name == "Backend Service"
    assert resource.resource_type == "subprocess"
    assert resource.provider_type == "local_process"
    
    # Verify predictable serialization
    data = resource.model_dump(mode='json')
    assert data["id"] == str(resource_id)
    assert data["config"]["command"] == "python main.py"

def test_resource_invalid_name():
    """Verify that a Resource with an empty name is rejected."""
    with pytest.raises(ValidationError):
        Resource(
            id=uuid4(), 
            name="", 
            resource_type="vm", 
            provider_type="virtualbox"
        )

def test_resource_invalid_types():
    """Verify that a Resource with empty identifying types is rejected."""
    with pytest.raises(ValidationError):
        Resource(
            id=uuid4(), 
            name="My Resource", 
            resource_type="", 
            provider_type="virtualbox"
        )
        
    with pytest.raises(ValidationError):
        Resource(
            id=uuid4(), 
            name="My Resource", 
            resource_type="vm", 
            provider_type=""
        )
