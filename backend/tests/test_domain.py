import pytest
from pydantic import ValidationError
from uuid import uuid4
from app.domain.workspace import Workspace
from app.domain.action import Action
from app.domain.state import ExecutionState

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
    """Verify that a valid Workspace can be constructed with nested Actions."""
    action_id = uuid4()
    workspace = Workspace(
        id=uuid4(),
        name="Dev Workspace",
        actions=[
            Action(id=action_id, name="Start VM", provider_type="virtualbox")
        ]
    )
    assert workspace.name == "Dev Workspace"
    assert len(workspace.actions) == 1
    assert workspace.actions[0].id == action_id

def test_workspace_invalid_name():
    """Verify that a Workspace with an empty name is rejected."""
    with pytest.raises(ValidationError):
        Workspace(id=uuid4(), name="", actions=[])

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
