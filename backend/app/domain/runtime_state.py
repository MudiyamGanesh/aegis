from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from app.domain.application import DiscoveryEvidence
from app.domain.context import ContextIdentity


class ContextRuntimeStatus(str, Enum):
    """
    Explicit runtime states reflecting what Windows machine evidence currently observes.
    Maintains clean separation from configured Context.
    """
    APP_NOT_RUNNING = "APP_NOT_RUNNING"
    CONTEXT_MATCH = "CONTEXT_MATCH"
    DIFFERENT_CONTEXT = "DIFFERENT_CONTEXT"
    CONTEXT_UNKNOWN = "CONTEXT_UNKNOWN"

    @property
    def is_match(self) -> bool:
        return self == ContextRuntimeStatus.CONTEXT_MATCH

    @property
    def is_not_running(self) -> bool:
        return self == ContextRuntimeStatus.APP_NOT_RUNNING

    @property
    def is_different(self) -> bool:
        return self == ContextRuntimeStatus.DIFFERENT_CONTEXT

    @property
    def is_unknown(self) -> bool:
        return self == ContextRuntimeStatus.CONTEXT_UNKNOWN


class ContextRuntimeState(BaseModel):
    """
    Represents the observed runtime state of an application with respect to its configured Context.
    Contains explicit provenance and evidence from Windows processes, window titles, or CLI commands.
    """
    status: ContextRuntimeStatus
    app_running: bool
    configured_identity: Optional[str] = None
    observed_identity: Optional[str] = None
    observed_title: Optional[str] = None
    observed_cmdline: Optional[List[str]] = None
    evidence: List[DiscoveryEvidence] = Field(default_factory=list)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    details: Dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def app_not_running(
        cls,
        configured_identity: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> "ContextRuntimeState":
        return cls(
            status=ContextRuntimeStatus.APP_NOT_RUNNING,
            app_running=False,
            configured_identity=configured_identity,
            confidence=1.0,
            details=details or {}
        )

    @classmethod
    def context_match(
        cls,
        configured_identity: str,
        observed_title: Optional[str] = None,
        observed_cmdline: Optional[List[str]] = None,
        evidence: Optional[List[DiscoveryEvidence]] = None,
        confidence: float = 1.0,
        details: Optional[Dict[str, Any]] = None
    ) -> "ContextRuntimeState":
        return cls(
            status=ContextRuntimeStatus.CONTEXT_MATCH,
            app_running=True,
            configured_identity=configured_identity,
            observed_identity=configured_identity,
            observed_title=observed_title,
            observed_cmdline=observed_cmdline,
            evidence=evidence or [],
            confidence=confidence,
            details=details or {}
        )

    @classmethod
    def different_context(
        cls,
        configured_identity: Optional[str] = None,
        observed_identity: Optional[str] = None,
        observed_title: Optional[str] = None,
        observed_cmdline: Optional[List[str]] = None,
        evidence: Optional[List[DiscoveryEvidence]] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> "ContextRuntimeState":
        return cls(
            status=ContextRuntimeStatus.DIFFERENT_CONTEXT,
            app_running=True,
            configured_identity=configured_identity,
            observed_identity=observed_identity,
            observed_title=observed_title,
            observed_cmdline=observed_cmdline,
            evidence=evidence or [],
            confidence=1.0,
            details=details or {}
        )

    @classmethod
    def context_unknown(
        cls,
        configured_identity: Optional[str] = None,
        observed_title: Optional[str] = None,
        observed_cmdline: Optional[List[str]] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> "ContextRuntimeState":
        return cls(
            status=ContextRuntimeStatus.CONTEXT_UNKNOWN,
            app_running=True,
            configured_identity=configured_identity,
            observed_title=observed_title,
            observed_cmdline=observed_cmdline,
            confidence=0.0,
            details=details or {}
        )
