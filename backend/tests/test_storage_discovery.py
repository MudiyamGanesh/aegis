import pytest
import os
from pathlib import Path
import uuid
import yaml
from app.storage.discovery import discover_workspaces

@pytest.fixture(autouse=True)
def mock_storage_env(monkeypatch, tmp_path):
    monkeypatch.setenv("AEGIS_DATA_DIR", str(tmp_path))
    storage_dir = tmp_path / "Workspaces"
    storage_dir.mkdir(parents=True, exist_ok=True)
    return storage_dir

def create_valid_workspace(storage_dir, filename, name, ws_id=None):
    ws_id = ws_id or str(uuid.uuid4())
    content = {
        "id": ws_id,
        "name": name,
        "metadata": {},
        "resources": [],
        "dependencies": [],
        "config": {}
    }
    with open(storage_dir / filename, "w") as f:
        yaml.safe_dump(content, f)

def test_discover_valid_workspaces(mock_storage_env):
    create_valid_workspace(mock_storage_env, "a.yaml", "Alpha Workspace")
    create_valid_workspace(mock_storage_env, "b.yml", "Beta Workspace") # Test .yml
    
    workspaces = discover_workspaces()
    assert len(workspaces) == 2
    assert workspaces[0][1].name == "Alpha Workspace"
    assert workspaces[1][1].name == "Beta Workspace"

def test_ignore_non_yaml_files(mock_storage_env):
    create_valid_workspace(mock_storage_env, "valid.yaml", "Valid")
    
    # Create non-yaml
    (mock_storage_env / "notes.txt").write_text("Hello world")
    
    workspaces = discover_workspaces()
    assert len(workspaces) == 1
    assert workspaces[0][1].name == "Valid"

def test_ignore_invalid_yaml_syntax(mock_storage_env):
    create_valid_workspace(mock_storage_env, "valid.yaml", "Valid")
    
    # Create broken yaml
    (mock_storage_env / "broken.yaml").write_text("invalid: [this is not valid YAML")
    
    workspaces = discover_workspaces()
    assert len(workspaces) == 1
    assert workspaces[0][1].name == "Valid"

def test_ignore_empty_yaml(mock_storage_env):
    create_valid_workspace(mock_storage_env, "valid.yaml", "Valid")
    
    # Create empty yaml
    (mock_storage_env / "empty.yaml").write_text("")
    
    workspaces = discover_workspaces()
    assert len(workspaces) == 1

def test_ignore_unrelated_yaml(mock_storage_env):
    create_valid_workspace(mock_storage_env, "valid.yaml", "Valid")
    
    # Create valid YAML but not an Aegis workspace (missing required fields)
    unrelated = {
        "name": "Some Random Tool",
        "version": 1
    }
    with open(mock_storage_env / "unrelated.yaml", "w") as f:
        yaml.safe_dump(unrelated, f)
        
    workspaces = discover_workspaces()
    assert len(workspaces) == 1
    assert workspaces[0][1].name == "Valid"

def test_ignore_directories(mock_storage_env):
    create_valid_workspace(mock_storage_env, "valid.yaml", "Valid")
    
    # Create directory with .yaml extension
    (mock_storage_env / "fake_dir.yaml").mkdir()
    
    workspaces = discover_workspaces()
    assert len(workspaces) == 1

def test_deterministic_ordering(mock_storage_env):
    # Create in random order with random filenames
    create_valid_workspace(mock_storage_env, "xyz.yaml", "Zebra")
    create_valid_workspace(mock_storage_env, "abc.yaml", "Apple")
    create_valid_workspace(mock_storage_env, "mno.yaml", "Mango")
    
    workspaces = discover_workspaces()
    assert len(workspaces) == 3
    assert workspaces[0][1].name == "Apple"
    assert workspaces[1][1].name == "Mango"
    assert workspaces[2][1].name == "Zebra"

def test_deterministic_ordering_fallback(mock_storage_env):
    # Two workspaces with the same name should fallback to sorting by filename
    create_valid_workspace(mock_storage_env, "z_file.yaml", "Duplicate Name")
    create_valid_workspace(mock_storage_env, "a_file.yaml", "Duplicate Name")
    
    workspaces = discover_workspaces()
    assert len(workspaces) == 2
    assert workspaces[0][1].name == "Duplicate Name"
    assert workspaces[0][0].name == "a_file.yaml"
    assert workspaces[1][0].name == "z_file.yaml"

def test_get_workspace_by_id_success(mock_storage_env):
    ws_id = str(uuid.uuid4())
    create_valid_workspace(mock_storage_env, "find_me.yaml", "Find Me", ws_id)
    
    # Should ignore this one
    create_valid_workspace(mock_storage_env, "other.yaml", "Other")
    
    from app.storage.discovery import get_workspace_by_id
    result = get_workspace_by_id(ws_id)
    assert result is not None
    path, ws = result
    assert ws.name == "Find Me"
    assert path.name == "find_me.yaml"

def test_get_workspace_by_id_not_found(mock_storage_env):
    create_valid_workspace(mock_storage_env, "other.yaml", "Other")
    
    from app.storage.discovery import get_workspace_by_id
    result = get_workspace_by_id(str(uuid.uuid4()))
    assert result is None

def test_get_workspace_by_id_demo(mock_storage_env, monkeypatch):
    # Need to mock get_backend_root_dir for this test since it looks in the real repo
    from app.storage.paths import get_backend_root_dir
    import shutil
    
    # Create a fake demo_workspace.yaml in a fake backend root
    fake_backend = mock_storage_env / "fake_backend"
    fake_backend.mkdir()
    
    # Patch get_backend_root_dir
    monkeypatch.setattr("app.storage.discovery.get_backend_root_dir", lambda: fake_backend)
    
    demo_content = {
        "id": str(uuid.uuid4()),
        "name": "Demo Workspace",
        "metadata": {},
        "resources": [],
        "dependencies": [],
        "config": {}
    }
    with open(fake_backend / "demo_workspace.yaml", "w") as f:
        yaml.safe_dump(demo_content, f)
        
    from app.storage.discovery import get_workspace_by_id
    result = get_workspace_by_id("demo")
    assert result is not None
    path, ws = result
    assert ws.name == "Demo Workspace"
    assert path.name == "demo_workspace.yaml"
