import pytest
from pydantic import ValidationError
from uuid import uuid4
from app.domain.workspace import Workspace
from app.domain.action import Action
from app.domain.resource import Resource
from app.domain.state import ExecutionState, DesiredState

def test_execution_state_enum():
    """Verify that ExecutionState contains expected values."""
    assert ExecutionState.PENDING == "pending"
    assert ExecutionState.READY == "ready"
    assert ExecutionState.FAILED == "failed"

def test_action_valid():
    """Verify that a valid Action can be constructed and serializes correctly."""
    action_id = uuid4()
    action = Action(
        id=action_id,
        name="Start VM",
        provider_type="virtualbox",
        parameters={"vm_name": "ubuntu"},
        dependencies=[]
    )
    assert action.name == "Start VM"
    assert action.provider_type == "virtualbox"
    
    # Verify predictable serialization
    data = action.model_dump(mode='json')
    assert data["id"] == str(action_id)
    assert data["parameters"]["vm_name"] == "ubuntu"

def test_action_invalid_name():
    """Verify that an Action with an empty name is rejected."""
    with pytest.raises(ValidationError):
        Action(id=uuid4(), name="", provider_type="virtualbox")

def test_workspace_valid():
    """Verify that a valid Workspace can be constructed with nested Resources."""
    resource_id = uuid4()
    workspace = Workspace(
        id=uuid4(),
        name="Dev Workspace",
        metadata={"description": "Test environment"},
        config={"theme": "dark"},
        desired_state="ready",
        resources=[
            Resource(
                id=resource_id,
                name="Start VM",
                resource_type="vm",
                provider_type="virtualbox",
                config={},
                desired_state="ready"
            )
        ]
    )
    assert workspace.name == "Dev Workspace"
    assert workspace.metadata["description"] == "Test environment"
    assert workspace.config["theme"] == "dark"
    assert workspace.desired_state == "ready"
    assert len(workspace.resources) == 1
    assert workspace.resources[0].id == resource_id
    
    # Test serialization
    data = workspace.model_dump(mode='json')
    assert data["name"] == "Dev Workspace"
    assert data["metadata"]["description"] == "Test environment"
    assert data["resources"][0]["name"] == "Start VM"

def test_workspace_invalid_name():
    """Verify that a Workspace with an empty name is rejected."""
    with pytest.raises(ValidationError):
        Workspace(id=uuid4(), name="", resources=[])

def test_action_dependencies_serialization():
    """Verify that Action dependencies correctly store and serialize UUIDs."""
    dep_id = uuid4()
    action = Action(
        id=uuid4(),
        name="SSH Command",
        provider_type="ssh",
        dependencies=[dep_id]
    )
    assert action.dependencies[0] == dep_id
    
    data = action.model_dump(mode='json')
    assert data["dependencies"][0] == str(dep_id)
