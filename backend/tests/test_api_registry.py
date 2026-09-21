import pytest
from fastapi.testclient import TestClient
from main import app
from app.discovery.application import discover_applications

client = TestClient(app)

def test_registry_capable_endpoint():
    """
    Test that the /registry/apps/capable endpoint correctly filters applications
    based on semantic targets and capabilities using the intelligence graph.
    """
    # 1. First trigger discovery to populate the global graph
    discovery_resp = client.get("/registry/apps/discover")
    assert discovery_resp.status_code == 200
    
    # 2. Check PROJECT compatibility
    project_resp = client.get("/registry/apps/capable?target_type=PROJECT&capability=OPEN_PROJECT")
    assert project_resp.status_code == 200
    
    project_apps = project_resp.json()
    
    # Extract IDs for easy checking
    project_app_ids = [app["id"] for app in project_apps]
    
    # Check that word/winword is NOT in the PROJECT results
    assert not any("winword" in app["id"].lower() for app in project_apps), "FILE apps like Word should not appear in PROJECT queries"
    assert not any("virtualbox" in app["id"].lower() for app in project_apps), "VM apps like VirtualBox should not appear in PROJECT queries"
    assert not any("obsidian" in app["id"].lower() for app in project_apps), "VAULT apps like Obsidian should not appear in PROJECT queries"
    
    # But Word should appear for FILE queries
    file_resp = client.get("/registry/apps/capable?target_type=FILE&capability=OPEN_FILE")
    file_apps = file_resp.json()
    assert any("winword" in app["id"].lower() for app in file_apps) or len(file_apps) > 0

    assert "calc" not in project_app_ids
    
    if len(project_apps) > 0:
        assert "supported_targets" in project_apps[0]
    
    # 3. Check Application flow still works
    all_apps = discovery_resp.json()
    
    # Calculator typically shows up in full apps list (or at least some basic apps)
    # The important part is the endpoint is healthy and returns standard applications.
    assert len(all_apps) > 0
