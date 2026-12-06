from pathlib import Path
from typing import List
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.core.config import Settings, get_settings
from app.storage.discovery import discover_workspaces
from app.storage.paths import get_workspace_storage_dir

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """
    Response model for the health and status endpoint.
    """
    status: str
    app_name: str
    app_version: str


class DiagnosticsResponse(BaseModel):
    """
    Response model for application diagnostics and runtime telemetry.
    """
    status: str
    app_name: str
    app_version: str
    workspace_count: int
    workspace_storage_dir: str
    recent_logs: List[str]


@router.get("/health", response_model=HealthResponse)
def get_health(settings: Settings = Depends(get_settings)):
    """
    Returns the basic health status of the backend process.
    """
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        app_version=settings.app_version
    )


@router.get("/diagnostics", response_model=DiagnosticsResponse)
def get_diagnostics(settings: Settings = Depends(get_settings)):
    """
    Returns runtime diagnostics, workspace storage details, and recent log lines.
    """
    storage_dir = get_workspace_storage_dir()
    workspaces = discover_workspaces()
    recent_logs: List[str] = []

    log_file = Path("diagnostic.log")
    if log_file.exists():
        try:
            lines = log_file.read_text(encoding="utf-8", errors="replace").splitlines()
            recent_logs = lines[-50:]
        except Exception:
            recent_logs = []

    return DiagnosticsResponse(
        status="ok",
        app_name=settings.app_name,
        app_version=settings.app_version,
        workspace_count=len(workspaces),
        workspace_storage_dir=str(storage_dir),
        recent_logs=recent_logs,
    )
