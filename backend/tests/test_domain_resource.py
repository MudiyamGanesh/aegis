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
        config={"command": "python main.py"},
        desired_state="ready"
    )
    
    assert resource.name == "Backend Service"
    assert resource.resource_type == "subprocess"
    assert resource.provider_type == "local_process"
    
    # Verify predictable serialization
    data = resource.model_dump(mode='json')
    assert data["id"] == str(resource_id)
    assert data["config"]["command"] == "python main.py"
    assert data["desired_state"] == "ready"

def test_resource_invalid_name():
    """Verify that a Resource with an empty name is rejected."""
    with pytest.raises(ValidationError):
        Resource(
            id=uuid4(), 
            name="", 
            resource_type="vm", 
            provider_type="virtualbox",
            desired_state="ready"
        )

def test_resource_invalid_types():
    """Verify that a Resource with empty identifying types is rejected."""
    with pytest.raises(ValidationError):
        Resource(
            id=uuid4(), 
            name="My Resource", 
            resource_type="", 
            provider_type="virtualbox",
            desired_state="ready"
        )
        
    with pytest.raises(ValidationError):
        Resource(
            id=uuid4(), 
            name="My Resource", 
            resource_type="vm", 
            provider_type="",
            desired_state="ready"
        )

def test_resource_invalid_desired_state():
    """Verify that a Resource rejects an unsupported desired state."""
    with pytest.raises(ValidationError):
        Resource(
            id=uuid4(), 
            name="My Resource", 
            resource_type="vm", 
            provider_type="virtualbox",
            desired_state="magic_state"
        )


def test_resource_required_default_and_override():
    """Verify that a Resource is required by default, and can be overridden."""
    resource_id = uuid4()
    
    # Default behavior
    resource_default = Resource(
        id=resource_id,
        name="Backend Service",
        resource_type="subprocess",
        provider_type="local_process",
        desired_state="ready"
    )
    assert resource_default.required is True
    
    # Override behavior
    resource_optional = Resource(
        id=resource_id,
        name="Backend Service Optional",
        resource_type="subprocess",
        provider_type="local_process",
        desired_state="ready",
        required=False
    )
    assert resource_optional.required is False
