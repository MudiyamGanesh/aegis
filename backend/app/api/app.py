from fastapi import FastAPI

def create_app() -> FastAPI:
    """
    Creates and configures the FastAPI application instance.
    """
    app = FastAPI(
        title="Aegis",
        description="Aegis 2.0 Local Orchestration Backend",
        version="2.0.0-dev",
    )
    
    # Placeholder for future routers and middleware
    
    return app
