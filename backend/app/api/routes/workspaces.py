import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
from typing import Dict, List, Tuple
from pydantic import BaseModel, Field
import json
import re
import uuid

from app.storage.yaml_loader import load_workspace
from app.storage.yaml_saver import save_workspace
from app.core.dependencies import get_orchestrator
from app.domain.workspace import Workspace
from app.storage.paths import get_workspace_storage_dir, get_backend_root_dir

router = APIRouter(prefix="/workspaces", tags=["workspaces"])

# In-memory store for active websockets for a workspace
# In a real app this would use Redis/PubSub, but this is FVS
active_connections: Dict[str, List[WebSocket]] = {}

def discover_workspaces() -> List[Tuple[Path, Workspace]]:
    """Scans the workspace storage directory for valid YAML workspace definitions."""
    base_dir = get_workspace_storage_dir()
    workspaces = []
    
    if not base_dir.exists():
        return workspaces
        
    for yaml_file in base_dir.glob("*.yaml"):
        try:
            ws = load_workspace(yaml_file)
            workspaces.append((yaml_file, ws))
        except Exception:
            # Safely ignore invalid yaml files
            pass
            
    return workspaces

@router.get("")
@router.get("/")
async def list_workspaces():
    discovered = discover_workspaces()
    result = []
    for _, ws in discovered:
        result.append({
            "id": str(ws.id),
            "name": ws.name,
            "description": ws.metadata.get("description", ""),
            "resourceCount": len(ws.resources)
        })
    return result

class CreateWorkspaceRequest(BaseModel):
    name: str = Field(..., min_length=1)
    description: str = ""

@router.post("")
@router.post("/")
async def create_workspace(req: CreateWorkspaceRequest):
    # Validate name is not empty or just whitespace
    name = req.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Workspace name cannot be empty")
        
    # Generate unique ID
    ws_id = uuid.uuid4()
    
    # Generate safe filename
    safe_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', name.lower())
    # Add short hash to prevent collision
    file_suffix = str(ws_id).split('-')[0]
    filename = f"{safe_name}_{file_suffix}.yaml"
    
    filepath = get_workspace_storage_dir() / filename
    
    # Create domain object
    workspace = Workspace(
        id=ws_id,
        name=name,
        metadata={"description": req.description.strip()} if req.description else {},
        resources=[],
        dependencies=[],
        config={}
    )
    
    # Save to yaml
    try:
        save_workspace(workspace, filepath)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    # Return lightweight summary
    return {
        "id": str(workspace.id),
        "name": workspace.name,
        "description": workspace.metadata.get("description", ""),
        "resourceCount": 0
    }

class EditWorkspaceRequest(BaseModel):
    name: str = Field(..., min_length=1)
    description: str = ""

@router.put("/{workspace_id}")
async def update_workspace(workspace_id: str, req: EditWorkspaceRequest):
    name = req.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Workspace name cannot be empty")
        
    discovered = discover_workspaces()
    
    target_ws = None
    target_path = None
    
    for path, ws in discovered:
        if str(ws.id) == workspace_id:
            target_ws = ws
            target_path = path
            break
            
    # Backward compatibility for FVS hardcoded ID
    if not target_ws and workspace_id == "demo":
        demo_path = get_backend_root_dir() / "demo_workspace.yaml"
        if demo_path.exists():
            target_ws = load_workspace(demo_path)
            target_path = demo_path
            
    if not target_ws or not target_path:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    # Update properties
    target_ws.name = name
    if req.description:
        target_ws.metadata["description"] = req.description.strip()
    elif "description" in target_ws.metadata:
        del target_ws.metadata["description"]
        
    # Save back to the exact same file
    try:
        save_workspace(target_ws, target_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    return {
        "id": str(target_ws.id),
        "name": target_ws.name,
        "description": target_ws.metadata.get("description", ""),
        "resourceCount": len(target_ws.resources)
    }


@router.delete("/{workspace_id}")
async def delete_workspace(workspace_id: str):
    discovered = discover_workspaces()
    
    target_path = None
    for path, ws in discovered:
        if str(ws.id) == workspace_id:
            target_path = path
            break
            
    # Backward compatibility for FVS hardcoded ID
    if not target_path and workspace_id == "demo":
        demo_path = get_backend_root_dir() / "demo_workspace.yaml"
        if demo_path.exists():
            target_path = demo_path
            
    if not target_path:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    try:
        target_path.unlink(missing_ok=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete workspace: {str(e)}")
        
    return {"status": "deleted"}


@router.get("/{workspace_id}")
async def get_workspace(workspace_id: str):
    discovered = discover_workspaces()
    for _, ws in discovered:
        if str(ws.id) == workspace_id:
            return json.loads(ws.model_dump_json())
            
    # Backward compatibility for FVS hardcoded ID
    if workspace_id == "demo":
        path = get_backend_root_dir() / "demo_workspace.yaml"
        if path.exists():
            ws = load_workspace(path)
            return json.loads(ws.model_dump_json())

    raise HTTPException(status_code=404, detail="Workspace not found")

@router.post("/{workspace_id}/execute")
async def execute_workspace(workspace_id: str):
    workspace = None
    discovered = discover_workspaces()
    for _, ws in discovered:
        if str(ws.id) == workspace_id:
            workspace = ws
            break
            
    # Backward compatibility for FVS hardcoded ID
    if not workspace and workspace_id == "demo":
        path = get_backend_root_dir() / "demo_workspace.yaml"
        if path.exists():
            workspace = load_workspace(path)
            
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Define an event callback that broadcasts to websockets
    async def broadcast_event(event_data: dict):
        if workspace_id in active_connections:
            for connection in active_connections[workspace_id]:
                try:
                    await connection.send_json(event_data)
                except Exception:
                    pass

    # We shouldn't block the HTTP response waiting for full execution
    # Start it as a background task
    async def run_orchestration():
        orchestrator = get_orchestrator(event_callback=broadcast_event)
        try:
            await orchestrator.orchestrate(workspace)
        except Exception as e:
            await broadcast_event({
                "type": "ORCHESTRATION_ERROR",
                "data": {"error": str(e)}
            })

    asyncio.create_task(run_orchestration())
    
    return {"message": "Execution started"}

@router.websocket("/{workspace_id}/events")
async def websocket_endpoint(websocket: WebSocket, workspace_id: str):
    await websocket.accept()
    if workspace_id not in active_connections:
        active_connections[workspace_id] = []
    active_connections[workspace_id].append(websocket)
    
    try:
        while True:
            # Keep connection alive, wait for client messages (if any) or disconnect
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        active_connections[workspace_id].remove(websocket)
        if not active_connections[workspace_id]:
            del active_connections[workspace_id]
