from fastapi import APIRouter, HTTPException
from typing import List, Optional
from pydantic import BaseModel

from app.discovery.application import discover_applications, AppRecord as ApplicationProfile
from app.discovery.browsers import get_browser_inventory
from app.storage.registry import app_registry

router = APIRouter(prefix="/registry/apps", tags=["registry"])

# DTO for frontend compatibility
class AppRecordDTO(BaseModel):
    id: str
    display_name: str
    app_type: str
    executable_path: str
    publisher: Optional[str] = None
    source: str
    is_valid: bool
    classification: str
    capabilities: dict
    
    @classmethod
    def from_profile(cls, profile: ApplicationProfile):
        return cls(
            id=profile.identity.id,
            display_name=profile.identity.display_name,
            app_type=profile.identity.app_type,
            executable_path=profile.identity.executable_path,
            publisher=profile.identity.publisher,
            source=profile.evidence[0].source if profile.evidence else "unknown",
            is_valid=profile.is_valid,
            classification=profile.classification.value,
            capabilities=profile.capabilities.model_dump()
        )

@router.get("/browsers")
async def list_browsers():
    """Returns a list of installed browsers and the default browser."""
    return get_browser_inventory()

@router.get("/discover", response_model=List[AppRecordDTO])
async def trigger_discovery():
    """Triggers an OS-level discovery of applications."""
    profiles = discover_applications()
    return [AppRecordDTO.from_profile(p) for p in profiles]

@router.get("", response_model=List[AppRecordDTO])
@router.get("/", response_model=List[AppRecordDTO])
async def list_registered_apps():
    """Lists all applications currently in the global memory."""
    profiles = app_registry.get_all()
    return [AppRecordDTO.from_profile(p) for p in profiles]

class RegisterAppRequest(BaseModel):
    id: str
    display_name: str
    executable_path: str
    source: str = "manual"

@router.post("", response_model=AppRecordDTO)
@router.post("/", response_model=AppRecordDTO)
async def register_app(req: RegisterAppRequest):
    """Registers an application manually or from discovery into global memory."""
    try:
        from app.domain.application import ApplicationIdentity, ApplicationClassification, ApplicationArchitecture, DiscoveryEvidence
        from app.discovery.capabilities import CapabilityProfile
        
        identity = ApplicationIdentity(
            id=req.id,
            display_name=req.display_name,
            executable_path=req.executable_path,
            publisher=None,
            app_type="desktop"
        )
        
        profile = ApplicationProfile(
            identity=identity,
            classification=ApplicationClassification.USER_APPLICATION,
            architecture=ApplicationArchitecture.UNKNOWN,
            evidence=[DiscoveryEvidence(source=req.source, type="manual", value=req.executable_path, reliability=1.0, explanation="Manually registered")],
            capabilities=CapabilityProfile(),
            is_valid=True
        )
        
        registered = app_registry.register(profile)
        return AppRecordDTO.from_profile(registered)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
