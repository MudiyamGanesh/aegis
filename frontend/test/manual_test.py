import requests
import json

base_url = "http://127.0.0.1:8000/api/v1/workspaces"

# 1. Create Workspace
print("Creating workspace...")
res = requests.post(base_url, json={"name": "Test 2", "description": ""})
print(res.text)
if res.status_code == 200:
    ws_id = res.json()["id"]
    print(f"Created workspace with ID: {ws_id}")

    # 2. Add Resource
    print("Adding resource...")
    res = requests.post(f"{base_url}/{ws_id}/resources", json={
        "name": "My Browser",
        "resource_type": "browser",
        "provider_type": "profile",
        "desired_state": "ready",
        "config": {"url": "https://google.com"}
    })
    print("Resource added:", res.text)

    # 3. Get Workspace
    print("Getting workspace...")
    res = requests.get(f"{base_url}/{ws_id}")
    print("Get workspace returned:", res.text)

# 4. List Workspaces
print("Listing workspaces...")
res = requests.get(base_url)
print(res.text)
