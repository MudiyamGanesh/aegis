from enum import Enum
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field
from app.domain.application import DiscoveryEvidence

class TargetType(str, Enum):
    APPLICATION = "APPLICATION"
    FOLDER = "FOLDER"
    FILE = "FILE"
    PROJECT = "PROJECT"
    VAULT = "VAULT"
    URL = "URL"
    VIRTUAL_MACHINE = "VIRTUAL_MACHINE"
    UNKNOWN = "UNKNOWN"

class LaunchStrategy(str, Enum):
    PATH_ARGUMENT = "PATH_ARGUMENT"
    FILE_ASSOCIATION = "FILE_ASSOCIATION"
    SHELL_VERB = "SHELL_VERB"
    URI_PROTOCOL = "URI_PROTOCOL"
    CLI_COMMAND = "CLI_COMMAND"
    MANAGED_RESOURCE_COMMAND = "MANAGED_RESOURCE_COMMAND"
    GUI_PROJECT_SELECTOR = "GUI_PROJECT_SELECTOR"
    UNKNOWN = "UNKNOWN"

class Capability(str, Enum):
    LAUNCH_APPLICATION = "LAUNCH_APPLICATION"
    OPEN_FOLDER = "OPEN_FOLDER"
    OPEN_FILE = "OPEN_FILE"
    OPEN_PROJECT = "OPEN_PROJECT"
    OPEN_VAULT = "OPEN_VAULT"
    OPEN_URL = "OPEN_URL"
    START_MANAGED_RESOURCE = "START_MANAGED_RESOURCE"
    UNKNOWN = "UNKNOWN"

class SupportStatus(str, Enum):
    SUPPORTED = "SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    UNKNOWN = "UNKNOWN"

class EvidenceReliability(float, Enum):
    VERY_HIGH = 1.0
    HIGH = 0.8
    MEDIUM = 0.5
    LOW_MEDIUM = 0.3
    LOW = 0.1
    NONE = 0.0

class CapabilityEvidence(DiscoveryEvidence):
    """
    Evidence specifically representing support for a capability or target.
    Inherits from DiscoveryEvidence to remain conceptually aligned.
    """
    # weight allows scaling evidence dynamically (e.g. negative evidence = -1.0)
    weight: float = 1.0

class RelationshipRecord(BaseModel):
    """
    A unified record representing how an application interacts with a particular target type.
    """
    application_id: str
    target_type: TargetType
    capability: Capability
    strategy: LaunchStrategy
    support_status: SupportStatus
    confidence: float
    evidence: List[CapabilityEvidence] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
