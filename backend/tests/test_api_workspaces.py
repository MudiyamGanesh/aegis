import pytest
from fastapi.testclient import TestClient
from pathlib import Path
import json
import uuid
import os

from app.api.app import create_app
from app.api.routes.workspaces import router

app = create_app()
client = TestClient(app)

@pytest.fixture(autouse=True)
def mock_storage_env(monkeypatch, tmp_path):
    """Automatically mock the storage directory using AEGIS_DATA_DIR env var for all tests."""
    monkeypatch.setenv("AEGIS_DATA_DIR", str(tmp_path))
    # Paths will resolve to tmp_path / "Workspaces"
    return tmp_path / "Workspaces"

@pytest.fixture
def mock_workspace_yaml(mock_storage_env):
    mock_storage_env.mkdir(parents=True, exist_ok=True)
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
    file_path = mock_storage_env / "test_workspace.yaml"
    file_path.write_text(yaml_content)
    return file_path, ws_id

def test_list_workspaces_empty(mock_storage_env):
    response = client.get("/workspaces")
    assert response.status_code == 200
    assert response.json() == []

def test_list_workspaces_with_data(mock_workspace_yaml):
    yaml_file, ws_id = mock_workspace_yaml
    response = client.get("/workspaces")
    assert response.status_code == 200
    
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == ws_id
    assert data[0]["name"] == "Test Workspace"
    assert data[0]["description"] == "Test description"
    assert data[0]["resourceCount"] == 1

def test_get_workspace_by_id(mock_workspace_yaml):
    yaml_file, ws_id = mock_workspace_yaml
    response = client.get(f"/workspaces/{ws_id}")
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == ws_id
    assert data["name"] == "Test Workspace"
    assert len(data["resources"]) == 1

def test_get_workspace_not_found():
    response = client.get("/workspaces/invalid-id")
    assert response.status_code == 404

def test_create_workspace_success(mock_storage_env):
    # 1. Create a workspace
    response = client.post("/workspaces", json={
        "name": "My New Workspace",
        "description": "A test description"
    })
    
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "My New Workspace"
    assert data["description"] == "A test description"
    assert data["resourceCount"] == 0
    assert "id" in data
    
    # 2. Verify file was created
    yaml_files = list(mock_storage_env.glob("*.yaml"))
    assert len(yaml_files) == 1
    assert "my_new_workspace" in yaml_files[0].name
    
    # 3. Verify it's discoverable
    list_response = client.get("/workspaces")
    assert len(list_response.json()) == 1
    assert list_response.json()[0]["id"] == data["id"]

def test_create_workspace_empty_name(mock_storage_env):
    response = client.post("/workspaces", json={
        "name": "   ",
        "description": "Empty name test"
    })
    
    assert response.status_code == 400
    assert "empty" in response.json()["detail"]
    
    # Verify no file was created
    if mock_storage_env.exists():
        yaml_files = list(mock_storage_env.glob("*.yaml"))
        assert len(yaml_files) == 0

def test_update_workspace_success(mock_storage_env):
    # Create first
    create_resp = client.post("/workspaces", json={
        "name": "Old Name",
        "description": "Old Description"
    })
    ws_id = create_resp.json()["id"]
    
    # Now update
    update_resp = client.put(f"/workspaces/{ws_id}", json={
        "name": "New Name",
        "description": "New Description"
    })
    
    assert update_resp.status_code == 200
    data = update_resp.json()
    assert data["name"] == "New Name"
    assert data["description"] == "New Description"
    
    # Verify it updated in the file but didn't create a new one
    yaml_files = list(mock_storage_env.glob("*.yaml"))
    assert len(yaml_files) == 1
    
    # Read the yaml file directly to confirm
    import yaml
    with open(yaml_files[0], "r") as f:
        saved_data = yaml.safe_load(f)
        assert saved_data["name"] == "New Name"
        assert saved_data["metadata"]["description"] == "New Description"

def test_update_workspace_not_found():
    response = client.put("/workspaces/invalid-id", json={
        "name": "New Name",
        "description": "New Description"
    })
    assert response.status_code == 404

def test_delete_workspace_success(mock_storage_env):
    # Create first
    create_resp = client.post("/workspaces", json={
        "name": "To Be Deleted",
        "description": "Will be removed"
    })
    ws_id = create_resp.json()["id"]
    
    # Ensure it exists
    yaml_files = list(mock_storage_env.glob("*.yaml"))
    assert len(yaml_files) == 1
    
    # Now delete
    delete_resp = client.delete(f"/workspaces/{ws_id}")
    assert delete_resp.status_code == 200
    assert delete_resp.json()["status"] == "deleted"
    
    # Verify file is gone
    yaml_files = list(mock_storage_env.glob("*.yaml"))
    assert len(yaml_files) == 0
    
    # Verify no longer discoverable
    list_response = client.get("/workspaces")
    assert len(list_response.json()) == 0

def test_delete_workspace_not_found():
    response = client.delete("/workspaces/invalid-id")
    assert response.status_code == 404
