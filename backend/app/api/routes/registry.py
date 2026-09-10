from fastapi import APIRouter, HTTPException
from typing import List
from pydantic import BaseModel

from app.discovery.application import discover_applications, AppRecord
from app.storage.registry import app_registry

router = APIRouter(prefix="/registry/apps", tags=["registry"])

@router.get("/discover", response_model=List[AppRecord])
async def trigger_discovery():
    """Triggers an OS-level discovery of applications."""
    return discover_applications()

@router.get("", response_model=List[AppRecord])
@router.get("/", response_model=List[AppRecord])
async def list_registered_apps():
    """Lists all applications currently in the global memory."""
    return app_registry.get_all()

class RegisterAppRequest(BaseModel):
    id: str
    display_name: str
    executable_path: str
    source: str = "manual"

@router.post("", response_model=AppRecord)
@router.post("/", response_model=AppRecord)
async def register_app(req: RegisterAppRequest):
    """Registers an application manually or from discovery into global memory."""
    try:
        record = AppRecord(
            id=req.id,
            display_name=req.display_name,
            executable_path=req.executable_path,
            source=req.source
        )
        return app_registry.register(record)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
