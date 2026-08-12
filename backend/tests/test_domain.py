import pytest
from pydantic import ValidationError
from uuid import uuid4
from app.domain.workspace import Workspace
from app.domain.resource import Resource
from app.domain.dependency import Dependency
from app.domain.state import ExecutionState, DesiredState

def test_execution_state_enum():
    """Verify that ExecutionState contains expected values."""
    assert ExecutionState.PENDING == "pending"
    assert ExecutionState.READY == "ready"
    assert ExecutionState.FAILED == "failed"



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



def test_workspace_dependency_valid():
    """Verify that a valid Dependency can be added between two Resources."""
    res_a_id = uuid4()
    res_b_id = uuid4()
    
    workspace = Workspace(
        id=uuid4(),
        name="Valid Deps",
        resources=[
            Resource(id=res_a_id, name="A", resource_type="vm", provider_type="mock", desired_state="ready"),
            Resource(id=res_b_id, name="B", resource_type="cmd", provider_type="mock", desired_state="ready")
        ],
        dependencies=[
            Dependency(dependent_id=res_b_id, prerequisite_id=res_a_id)
        ]
    )
    assert len(workspace.dependencies) == 1
    assert workspace.dependencies[0].dependent_id == res_b_id
    
    data = workspace.model_dump(mode='json')
    assert data["dependencies"][0]["dependent_id"] == str(res_b_id)

def test_workspace_dependency_self_reject():
    """Verify that a Resource cannot depend on itself."""
    res_a_id = uuid4()
    with pytest.raises(ValidationError, match="Self-dependency is not allowed"):
        Workspace(
            id=uuid4(),
            name="Self Dep",
            resources=[
                Resource(id=res_a_id, name="A", resource_type="vm", provider_type="mock", desired_state="ready")
            ],
            dependencies=[
                Dependency(dependent_id=res_a_id, prerequisite_id=res_a_id)
            ]
        )

def test_workspace_dependency_duplicate_reject():
    """Verify that duplicate dependencies are rejected."""
    res_a_id = uuid4()
    res_b_id = uuid4()
    with pytest.raises(ValidationError, match="Duplicate dependency relationship"):
        Workspace(
            id=uuid4(),
            name="Duplicate Dep",
            resources=[
                Resource(id=res_a_id, name="A", resource_type="vm", provider_type="mock", desired_state="ready"),
                Resource(id=res_b_id, name="B", resource_type="cmd", provider_type="mock", desired_state="ready")
            ],
            dependencies=[
                Dependency(dependent_id=res_b_id, prerequisite_id=res_a_id),
                Dependency(dependent_id=res_b_id, prerequisite_id=res_a_id)
            ]
        )

def test_workspace_dependency_missing_reject():
    """Verify that dependencies referencing non-existent resources are rejected."""
    res_a_id = uuid4()
    res_missing_id = uuid4()
    with pytest.raises(ValidationError, match="missing from workspace"):
        Workspace(
            id=uuid4(),
            name="Missing Dep",
            resources=[
                Resource(id=res_a_id, name="A", resource_type="vm", provider_type="mock", desired_state="ready")
            ],
            dependencies=[
                Dependency(dependent_id=res_a_id, prerequisite_id=res_missing_id)
            ]
        )

def test_workspace_dependency_cycle_reject():
    """Verify that cyclic dependencies are rejected."""
    res_a_id = uuid4()
    res_b_id = uuid4()
    with pytest.raises(ValidationError, match="Cyclic dependency detected"):
        Workspace(
            id=uuid4(),
            name="Cyclic Dep",
            resources=[
                Resource(id=res_a_id, name="A", resource_type="vm", provider_type="mock", desired_state="ready"),
                Resource(id=res_b_id, name="B", resource_type="cmd", provider_type="mock", desired_state="ready")
            ],
            dependencies=[
                Dependency(dependent_id=res_b_id, prerequisite_id=res_a_id),
                Dependency(dependent_id=res_a_id, prerequisite_id=res_b_id)
            ]
        )
