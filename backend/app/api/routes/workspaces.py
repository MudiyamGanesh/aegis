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
from app.domain.resource import Resource
from app.domain.state import DesiredState
from app.storage.paths import get_workspace_storage_dir
from app.storage.discovery import discover_workspaces, get_workspace_by_id

router = APIRouter(prefix="/workspaces", tags=["workspaces"])

# In-memory store for active websockets for a workspace
# In a real app this would use Redis/PubSub, but this is FVS
active_connections: Dict[str, List[WebSocket]] = {}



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
    resources: list[dict] | None = None

@router.put("/{workspace_id}")
async def update_workspace(workspace_id: str, req: EditWorkspaceRequest):
    name = req.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Workspace name cannot be empty")
        
    lookup_result = get_workspace_by_id(workspace_id)
    if not lookup_result:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    target_path, target_ws = lookup_result
        
    # Update properties
    target_ws.name = name
    if req.description:
        target_ws.metadata["description"] = req.description.strip()
    elif "description" in target_ws.metadata:
        del target_ws.metadata["description"]
        
    if req.resources is not None:
        new_resources = []
        for r_data in req.resources:
            res_id = r_data.get("id")
            try:
                res_uuid = uuid.UUID(str(res_id))
            except (ValueError, TypeError):
                res_uuid = uuid.uuid4()
                
            try:
                desired_state_enum = DesiredState(str(r_data.get("desired_state", "")).strip())
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid desired state: {r_data.get('desired_state')}")
                
            try:
                new_resources.append(Resource(
                    id=res_uuid,
                    name=str(r_data.get("name", "")).strip(),
                    resource_type=str(r_data.get("resource_type", "")).strip(),
                    provider_type=str(r_data.get("provider_type", "intent")).strip(),
                    desired_state=desired_state_enum,
                    config=r_data.get("config", {})
                ))
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))
                
        target_ws.resources = new_resources
        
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
    lookup_result = get_workspace_by_id(workspace_id)
    if not lookup_result:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    target_path, _ = lookup_result
        
    try:
        target_path.unlink(missing_ok=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete workspace: {str(e)}")
        
    return {"status": "deleted"}


@router.get("/{workspace_id}")
async def get_workspace(workspace_id: str):
    lookup_result = get_workspace_by_id(workspace_id)
    if not lookup_result:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    _, ws = lookup_result
    return json.loads(ws.model_dump_json())

class CreateResourceRequest(BaseModel):
    name: str = Field(..., min_length=1)
    resource_type: str = Field(..., min_length=1)
    provider_type: str = Field(default="intent", min_length=1)
    desired_state: str = Field(..., min_length=1)
    config: Dict[str, str | list | dict] = Field(default_factory=dict)

@router.post("/{workspace_id}/resources")
async def add_resource(workspace_id: str, req: CreateResourceRequest):
    lookup_result = get_workspace_by_id(workspace_id)
    if not lookup_result:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    target_path, target_ws = lookup_result
    
    try:
        desired_state_enum = DesiredState(req.desired_state.strip())
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid desired state: {req.desired_state}")
    
    try:
        new_resource = Resource(
            id=uuid.uuid4(),
            name=req.name.strip(),
            resource_type=req.resource_type.strip(),
            provider_type=req.provider_type.strip(),
            desired_state=desired_state_enum,
            config=req.config
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    target_ws.resources.append(new_resource)
    
    try:
        save_workspace(target_ws, target_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    return json.loads(new_resource.model_dump_json())

@router.put("/{workspace_id}/resources/{resource_id}")
async def update_resource(workspace_id: str, resource_id: str, req: CreateResourceRequest):
    lookup_result = get_workspace_by_id(workspace_id)
    if not lookup_result:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    target_path, target_ws = lookup_result
    
    # Locate existing resource
    target_resource = None
    for res in target_ws.resources:
        if str(res.id) == resource_id:
            target_resource = res
            break
            
    if not target_resource:
        raise HTTPException(status_code=404, detail="Resource not found")
        
    try:
        desired_state_enum = DesiredState(req.desired_state.strip())
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid desired state: {req.desired_state}")
        
    # Validation is partly handled by Pydantic Resource but we'll apply it directly
    try:
        # Update in place to preserve UUID and other potential fields
        target_resource.name = req.name.strip()
        target_resource.resource_type = req.resource_type.strip()
        target_resource.provider_type = req.provider_type.strip()
        target_resource.desired_state = desired_state_enum
        target_resource.config = req.config
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    try:
        save_workspace(target_ws, target_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    return json.loads(target_resource.model_dump_json())

@router.post("/{workspace_id}/execute")
async def execute_workspace(workspace_id: str):
    lookup_result = get_workspace_by_id(workspace_id)
    if not lookup_result:
        raise HTTPException(status_code=404, detail="Workspace not found")
        
    _, workspace = lookup_result
    
    # Define an event callback that broadcasts to websockets
    async def broadcast_event(event_data: dict):
        if workspace_id in active_connections:
            for connection in active_connections[workspace_id]:
                try:
                    await connection.send_json(event_data)
                except Exception:
                    pass

    orchestrator = get_orchestrator(event_callback=broadcast_event)
    
    try:
        from app.execution.intent_resolver import IntentResolver
        resolved_ws = IntentResolver.resolve_workspace(workspace)
        result = await orchestrator.orchestrate(resolved_ws)
        
        return {
            "status": result.status.value,
            "workspace_name": result.workspace_name,
            "resource_results": {
                str(res_id): {
                    "resource_name": res_result.resource_name,
                    "status": res_result.status.value,
                    "message": res_result.message
                }
                for res_id, res_result in result.resource_results.items()
            }
        }
    except Exception as e:
        await broadcast_event({
            "type": "ORCHESTRATION_ERROR",
            "data": {"error": str(e)}
        })
        raise HTTPException(status_code=500, detail=f"Execution failed: {str(e)}")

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
