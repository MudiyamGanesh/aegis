import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from pathlib import Path
import json
import uuid

from app.api.app import create_app
from app.api.routes.workspaces import router

app = create_app()
client = TestClient(app)

@pytest.fixture
def mock_workspace_yaml(tmp_path):
    ws_id = str(uuid.uuid4())
    yaml_content = f"""
id: "{ws_id}"
name: "Test Workspace"
metadata:
  description: "Test description"
resources:
  - id: "{uuid.uuid4()}"
    name: "test_res"
    resource_type: "application"
    provider_type: "generic_application"
    desired_state: "running"
    config: {{}}
dependencies: []
config: {{}}
    """
    file_path = tmp_path / "test_workspace.yaml"
    file_path.write_text(yaml_content)
    return file_path, ws_id

@patch("app.api.routes.workspaces.get_base_dir")
def test_list_workspaces_empty(mock_get_base_dir, tmp_path):
    # Mock base_dir to point to empty tmp_path
    mock_get_base_dir.return_value = tmp_path
    
    response = client.get("/workspaces")
    assert response.status_code == 200
    assert response.json() == []

@patch("app.api.routes.workspaces.get_base_dir")
def test_list_workspaces_with_data(mock_get_base_dir, tmp_path, mock_workspace_yaml):
    yaml_file, ws_id = mock_workspace_yaml
    # Mock base_dir to point to tmp_path containing our mock yaml
    mock_get_base_dir.return_value = tmp_path
    
    response = client.get("/workspaces")
    assert response.status_code == 200
    
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == ws_id
    assert data[0]["name"] == "Test Workspace"
    assert data[0]["description"] == "Test description"
    assert data[0]["resourceCount"] == 1

@patch("app.api.routes.workspaces.get_base_dir")
def test_get_workspace_by_id(mock_get_base_dir, tmp_path, mock_workspace_yaml):
    yaml_file, ws_id = mock_workspace_yaml
    mock_get_base_dir.return_value = tmp_path
    
    response = client.get(f"/workspaces/{ws_id}")
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == ws_id
    assert data["name"] == "Test Workspace"
    assert len(data["resources"]) == 1

@patch("app.api.routes.workspaces.get_base_dir")
def test_get_workspace_not_found(mock_get_base_dir, tmp_path):
    mock_get_base_dir.return_value = tmp_path
    response = client.get("/workspaces/invalid-id")
    assert response.status_code == 404
