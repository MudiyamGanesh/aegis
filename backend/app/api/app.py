from fastapi import FastAPI
from app.api.routes import health, workspaces
from app.core.config import get_settings

def create_app() -> FastAPI:
    """
    Creates and configures the FastAPI application instance.
    """
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        description="Aegis 2.0 Local Orchestration Backend",
        version=settings.app_version,
    )
    
    # Register routers
    app.include_router(health.router)
    app.include_router(workspaces.router)
    from app.api.routes import registry, context
    app.include_router(registry.router)
    app.include_router(context.router)
    
    return app
