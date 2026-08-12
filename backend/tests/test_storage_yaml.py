import pytest
import yaml
from uuid import uuid4
from pathlib import Path
from app.storage.yaml_loader import load_workspace, YAMLLoadError
from app.domain.state import DesiredState

@pytest.fixture
def valid_yaml_content():
    workspace_id = str(uuid4())
    res_a_id = str(uuid4())
    res_b_id = str(uuid4())
    
    return f"""
id: {workspace_id}
name: "Test Workspace"
metadata:
  description: "A test workspace"
config:
  theme: "dark"
desired_state: "ready"
resources:
  - id: {res_a_id}
    name: "Database"
    resource_type: "db"
    provider_type: "postgres"
    config:
      port: 5432
    desired_state: "ready"
  - id: {res_b_id}
    name: "API"
    resource_type: "service"
    provider_type: "docker"
    config:
      image: "my-api"
    desired_state: "ready"
dependencies:
  - dependent_id: {res_b_id}
    prerequisite_id: {res_a_id}
"""

def test_load_workspace_valid(tmp_path, valid_yaml_content):
    """Test loading a fully valid YAML workspace."""
    filepath = tmp_path / "workspace.yaml"
    filepath.write_text(valid_yaml_content)
    
    workspace = load_workspace(filepath)
    
    assert workspace.name == "Test Workspace"
    assert workspace.metadata["description"] == "A test workspace"
    assert workspace.config["theme"] == "dark"
    assert workspace.desired_state == DesiredState.READY
    
    assert len(workspace.resources) == 2
    res_a, res_b = workspace.resources
    
    assert res_a.name == "Database"
    assert res_a.resource_type == "db"
    assert res_a.provider_type == "postgres"
    assert res_a.config["port"] == 5432
    assert res_a.desired_state == DesiredState.READY
    
    assert res_b.name == "API"
    assert res_b.resource_type == "service"
    assert res_b.desired_state == DesiredState.READY
    
    assert len(workspace.dependencies) == 1
    assert workspace.dependencies[0].dependent_id == res_b.id
    assert workspace.dependencies[0].prerequisite_id == res_a.id

def test_load_workspace_missing_file(tmp_path):
    """Test handling of a non-existent file."""
    filepath = tmp_path / "missing.yaml"
    with pytest.raises(YAMLLoadError, match="Workspace file not found"):
        load_workspace(filepath)

def test_load_workspace_invalid_syntax(tmp_path):
    """Test handling of invalid YAML syntax."""
    filepath = tmp_path / "invalid_syntax.yaml"
    filepath.write_text("name: [unclosed list")
    
    with pytest.raises(YAMLLoadError, match="Invalid YAML syntax"):
        load_workspace(filepath)

def test_load_workspace_invalid_root_structure(tmp_path):
    """Test handling of YAML that parses to a list instead of a dict."""
    filepath = tmp_path / "invalid_root.yaml"
    filepath.write_text("- item1\n- item2")
    
    with pytest.raises(YAMLLoadError, match="Invalid YAML root structure"):
        load_workspace(filepath)

def test_load_workspace_missing_required_fields(tmp_path):
    """Test missing required Workspace fields."""
    filepath = tmp_path / "missing_fields.yaml"
    filepath.write_text("name: 'Only Name'")
    
    with pytest.raises(YAMLLoadError, match="Workspace domain validation failed"):
        load_workspace(filepath)

def test_load_workspace_invalid_resource(tmp_path):
    """Test invalid Resource data inside the YAML."""
    filepath = tmp_path / "invalid_resource.yaml"
    content = f"""
id: {uuid4()}
name: "Test"
resources:
  - id: {uuid4()}
    # missing name, resource_type, provider_type
"""
    filepath.write_text(content)
    
    with pytest.raises(YAMLLoadError, match="Workspace domain validation failed"):
        load_workspace(filepath)

def test_load_workspace_invalid_dependency_cycle(tmp_path):
    """Test dependency graph validation via the Workspace model."""
    res_a = str(uuid4())
    res_b = str(uuid4())
    filepath = tmp_path / "invalid_dep.yaml"
    content = f"""
id: {uuid4()}
name: "Test"
resources:
  - id: {res_a}
    name: A
    resource_type: vm
    provider_type: mock
    desired_state: ready
  - id: {res_b}
    name: B
    resource_type: vm
    provider_type: mock
    desired_state: ready
dependencies:
  - dependent_id: {res_b}
    prerequisite_id: {res_a}
  - dependent_id: {res_a}
    prerequisite_id: {res_b}
"""
    filepath.write_text(content)
    
    with pytest.raises(YAMLLoadError, match="Cyclic dependency detected"):
        load_workspace(filepath)

def test_load_workspace_invalid_desired_state(tmp_path):
    """Test that invalid DesiredState values are caught."""
    filepath = tmp_path / "invalid_state.yaml"
    content = f"""
id: {uuid4()}
name: "Test"
desired_state: "magic_state"
resources: []
"""
    filepath.write_text(content)
    
    with pytest.raises(YAMLLoadError, match="Workspace domain validation failed"):
        load_workspace(filepath)
