import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
from typing import Dict, List, Tuple
import json

from app.storage.yaml_loader import load_workspace
from app.core.dependencies import get_orchestrator
from app.domain.workspace import Workspace

router = APIRouter(prefix="/workspaces", tags=["workspaces"])

# In-memory store for active websockets for a workspace
# In a real app this would use Redis/PubSub, but this is FVS
active_connections: Dict[str, List[WebSocket]] = {}

def get_base_dir() -> Path:
    return Path(__file__).parent.parent.parent.parent

def discover_workspaces() -> List[Tuple[Path, Workspace]]:
    """Scans the base directory for valid YAML workspace definitions."""
    base_dir = get_base_dir()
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

@router.get("/{workspace_id}")
async def get_workspace(workspace_id: str):
    discovered = discover_workspaces()
    for _, ws in discovered:
        if str(ws.id) == workspace_id:
            return json.loads(ws.model_dump_json())
            
    # Backward compatibility for FVS hardcoded ID
    if workspace_id == "demo":
        path = get_base_dir() / "demo_workspace.yaml"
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
        path = get_base_dir() / "demo_workspace.yaml"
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
