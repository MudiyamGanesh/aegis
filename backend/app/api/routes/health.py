from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.core.config import Settings, get_settings

router = APIRouter(tags=["health"])

class HealthResponse(BaseModel):
    """
    Response model for the health and status endpoint.
    """
    status: str
    app_name: str
    app_version: str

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
