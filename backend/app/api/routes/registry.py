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
    architecture: Optional[str] = None
    supported_contexts: List[str] = []
    eligibility: Optional[str] = None
    
    @classmethod
    def from_profile(cls, profile: ApplicationProfile):
        arch_val = profile.architecture.value if hasattr(profile.architecture, 'value') else str(profile.architecture or "UNKNOWN")
        
        # Derive supported Context options from Application Intelligence
        contexts = ["none"]  # Application-only is always valid
        
        # 1. Architecture-based intelligence
        if arch_val == "FOLDER_WORKSPACE":
            contexts.append("file_folder")
        elif arch_val == "BROWSER_PROFILE":
            contexts.extend(["website", "browser_website", "browser_profile_website", "browser_profile_group"])
        elif arch_val == "VAULT_KNOWLEDGE":
            contexts.extend(["vault", "file_folder"])
        elif arch_val == "MANAGED_RESOURCE":
            contexts.append("virtual_machine")
        elif arch_val == "DOCUMENT_FILE":
            contexts.extend(["file_folder", "documents"])
        elif arch_val == "APPLICATION_ONLY":
            pass # Only none
        else:
            # CapabilityProfile based fallback
            cap = getattr(profile, "capabilities", None)
            if cap:
                if getattr(cap, "open_folder", None) == "SUPPORTED":
                    contexts.append("file_folder")
                if getattr(cap, "open_file", None) == "SUPPORTED" and "file_folder" not in contexts:
                    contexts.append("file_folder")
                if getattr(cap, "open_url", None) == "SUPPORTED":
                    contexts.extend(["website", "browser_profile_website"])

        # 2. Known patterns from Step 2 application intelligence
        exe_lower = (profile.identity.executable_path or "").lower()
        name_lower = (profile.identity.display_name or "").lower()
        
        if any(b in exe_lower or b in name_lower for b in ["chrome", "edge", "firefox", "brave", "browser"]):
            for bc in ["website", "browser_profile_website", "browser_profile_group"]:
                if bc not in contexts:
                    contexts.append(bc)
        elif any(ide in exe_lower or ide in name_lower for ide in ["code", "studio", "idea", "pycharm", "antigravity", "cursor", "windsurf", "notepad"]):
            if "file_folder" not in contexts:
                contexts.append("file_folder")
        elif "obsidian" in exe_lower or "obsidian" in name_lower:
            if "vault" not in contexts:
                contexts.append("vault")
            if "file_folder" not in contexts:
                contexts.append("file_folder")
        elif any(vm in exe_lower or vm in name_lower for vm in ["virtualbox", "vmware", "vbox"]):
            if "virtual_machine" not in contexts:
                contexts.append("virtual_machine")
        elif "calc" in exe_lower or "calculator" in name_lower:
            contexts = ["none"]

        # Deduplicate while preserving order
        dedup_contexts = []
        for c in contexts:
            if c not in dedup_contexts:
                dedup_contexts.append(c)

        return cls(
            id=profile.identity.id,
            display_name=profile.identity.display_name,
            app_type=profile.identity.app_type,
            executable_path=profile.identity.executable_path,
            publisher=profile.identity.publisher,
            source=profile.evidence[0].source if profile.evidence else "unknown",
            is_valid=profile.is_valid,
            classification=profile.classification.value if hasattr(profile.classification, 'value') else str(profile.classification),
            capabilities=profile.capabilities.model_dump() if hasattr(profile.capabilities, 'model_dump') else {},
            architecture=arch_val,
            supported_contexts=dedup_contexts,
            eligibility=profile.eligibility.status.value if profile.eligibility else "UNKNOWN"
        )

class AppCandidateDTO(BaseModel):
    id: str
    display_name: str
    executable_path: str
    publisher: Optional[str] = None
    target_type: str
    capability: str
    strategy: str
    support_status: str
    confidence: float
    is_valid: bool = True
    supported_targets: List[str] = []

@router.get("/browsers")
async def list_browsers():
    """Returns a list of installed browsers and the default browser."""
    return get_browser_inventory()

@router.get("/capable", response_model=List[AppCandidateDTO])
async def list_capable_apps(target_type: str, capability: str, target_path: Optional[str] = None):
    """Returns applications capable of handling the target and capability, using the intelligence graph."""
    from app.discovery.application import app_resource_graph, discover_applications
    from app.intelligence.domain import TargetType, Capability
    from app.intelligence.graph import CompatibilityEvaluator
    
    if not app_resource_graph.indexes.applications_by_id:
        discover_applications()
        
    target_enum = TargetType(target_type.upper())
    cap_enum = Capability(capability.upper())
    
    evaluator = CompatibilityEvaluator(app_resource_graph)
    

    candidates = evaluator.find_best_candidates(target_enum, cap_enum, target_path)
    dtos = []
    for profile, record in candidates:
        dtos.append(AppCandidateDTO(
            id=profile.identity.id,
            display_name=profile.identity.display_name,
            executable_path=profile.identity.executable_path,
            publisher=profile.identity.publisher,
            target_type=record.target_type.value,
            capability=record.capability.value,
            strategy=record.strategy.value,
            support_status=record.support_status.value,
            confidence=record.confidence,
            supported_targets=[record.target_type.value]
        ))
    return dtos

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
