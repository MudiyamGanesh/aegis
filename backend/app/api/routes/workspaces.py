import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
from typing import Dict, List
import json

from app.storage.yaml_loader import load_workspace
from app.core.dependencies import get_orchestrator
from app.domain.workspace import Workspace

router = APIRouter(prefix="/workspaces", tags=["workspaces"])

# In-memory store for active websockets for a workspace
# In a real app this would use Redis/PubSub, but this is FVS
active_connections: Dict[str, List[WebSocket]] = {}

def get_demo_workspace_path() -> Path:
    # Look for demo_workspace.yaml in backend root
    base_dir = Path(__file__).parent.parent.parent.parent
    path = base_dir / "demo_workspace.yaml"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Demo workspace not found")
    return path

@router.get("/{workspace_id}")
async def get_workspace(workspace_id: str):
    if workspace_id != "demo":
        raise HTTPException(status_code=404, detail="Only 'demo' workspace is supported in FVS")
    
    path = get_demo_workspace_path()
    workspace = load_workspace(path)
    
    # Return as dict, handling UUIDs and Enums
    # A simple json.loads(workspace.model_dump_json()) works cleanly
    return json.loads(workspace.model_dump_json())

@router.post("/{workspace_id}/execute")
async def execute_workspace(workspace_id: str):
    if workspace_id != "demo":
        raise HTTPException(status_code=404, detail="Only 'demo' workspace is supported in FVS")
        
    path = get_demo_workspace_path()
    workspace = load_workspace(path)
    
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
