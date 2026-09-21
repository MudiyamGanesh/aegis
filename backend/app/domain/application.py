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

class WorkspaceEligibility(str, Enum):
    ELIGIBLE = "ELIGIBLE"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    UNKNOWN = "UNKNOWN"

class EligibilityDecision(BaseModel):
    status: WorkspaceEligibility = WorkspaceEligibility.UNKNOWN
    score: float = 0.0
    reasons: List[str] = Field(default_factory=list)
    positive_evidence: List[str] = Field(default_factory=list)
    negative_evidence: List[str] = Field(default_factory=list)

class DiscoveryEvidence(BaseModel):
    source: str
    type: str
    value: str
    reliability: float
    explanation: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class FileAssociationEvidence(BaseModel):
    application_id: Optional[str] = None
    extension: str
    prog_id: Optional[str] = None
    command: str
    executable: Optional[str] = None
    source: str
    verb: str = "open"
    reliability: float = 1.0

    def get_dedup_key(self) -> tuple:
        return (
            (self.application_id or "").strip().lower(),
            (self.extension or "").strip().lower(),
            (self.prog_id or "").strip().lower(),
            (self.verb or "open").strip().lower(),
            self.command.strip(),
            (self.executable or "").strip().lower(),
            (self.source or "").strip().lower()
        )

    def to_discovery_evidence(self) -> DiscoveryEvidence:
        return DiscoveryEvidence(
            source=self.source or "OS_REGISTRY",
            type="TARGET_SUPPORT",
            value="FILE",
            reliability=self.reliability,
            explanation=f"File association found for {self.extension}" + (f" ({self.prog_id})" if self.prog_id else ""),
            metadata={
                "extension": self.extension,
                "progid": self.prog_id,
                "command": self.command,
                "executable": self.executable,
                "source_registry": self.source,
                "shell_verb": self.verb,
                "application_id": self.application_id,
            }
        )

class FolderHandlerEvidence(BaseModel):
    application_id: Optional[str] = None
    verb: str
    command: str
    executable: Optional[str] = None
    source: str
    reliability: float = 1.0

    def get_dedup_key(self) -> tuple:
        return (
            (self.application_id or "").strip().lower(),
            (self.verb or "open").strip().lower(),
            self.command.strip(),
            (self.executable or "").strip().lower(),
            (self.source or "").strip().lower()
        )

    def to_discovery_evidence(self) -> DiscoveryEvidence:
        return DiscoveryEvidence(
            source=self.source or "OS_REGISTRY",
            type="TARGET_SUPPORT",
            value="FOLDER",
            reliability=self.reliability,
            explanation=f"Folder shell handler found ({self.verb})",
            metadata={
                "extension": "* (Folder)",
                "progid": f"FolderShell_{self.verb}",
                "command": self.command,
                "executable": self.executable,
                "source_registry": self.source,
                "shell_verb": self.verb,
                "application_id": self.application_id,
            }
        )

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
    
    # Structured Windows application evidence
    file_associations: List[FileAssociationEvidence] = Field(default_factory=list)
    folder_handlers: List[FolderHandlerEvidence] = Field(default_factory=list)
    
    # Temporarily holds rich OS evidence before transformation into CapabilityEvidence
    os_evidence: List[DiscoveryEvidence] = Field(default_factory=list)
    
    # Workspace eligibility decision
    eligibility: Optional[EligibilityDecision] = None
