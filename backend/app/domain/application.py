from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from app.discovery.capabilities import CapabilityProfile

class ApplicationArchitecture(str, Enum):
    FOLDER_WORKSPACE = "FOLDER_WORKSPACE"
    VAULT_KNOWLEDGE = "VAULT_KNOWLEDGE"
    DOCUMENT_FILE = "DOCUMENT_FILE"
    MANAGED_RESOURCE = "MANAGED_RESOURCE"
    APPLICATION_ONLY = "APPLICATION_ONLY"
    MEDIA_PROJECT_FILE = "MEDIA_PROJECT_FILE"
    BROWSER_PROFILE = "BROWSER_PROFILE"
    UNKNOWN = "UNKNOWN"

class ApplicationClassification(str, Enum):
    USER_APPLICATION = "USER_APPLICATION"
    SYSTEM_UTILITY = "SYSTEM_UTILITY"
    ADMINISTRATIVE_TOOL = "ADMINISTRATIVE_TOOL"
    SUPPORT_COMPONENT = "SUPPORT_COMPONENT"
    BACKGROUND_COMPONENT = "BACKGROUND_COMPONENT"
    AUXILIARY_RESOURCE = "AUXILIARY_RESOURCE"
    UNKNOWN = "UNKNOWN"

class DiscoveryEvidence(BaseModel):
    source: str
    type: str
    value: str
    reliability: float
    explanation: Optional[str] = None

class ApplicationIdentity(BaseModel):
    id: str
    display_name: str
    executable_path: str
    publisher: Optional[str] = None
    app_type: str = "desktop"

class ApplicationProfile(BaseModel):
    identity: ApplicationIdentity
    classification: ApplicationClassification
    architecture: ApplicationArchitecture
    evidence: List[DiscoveryEvidence] = Field(default_factory=list)
    is_valid: bool = True
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    # Kept for Prompt 1 compatibility before full Capability model is built
    capabilities: CapabilityProfile = Field(default_factory=CapabilityProfile)
