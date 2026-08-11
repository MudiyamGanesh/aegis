import uvicorn
from app.api.app import create_app
from app.core.config import get_settings

app = create_app()

def start():
    """
    Entry point for the Aegis backend application.
    """
    settings = get_settings()
    # Start the application using Uvicorn
    uvicorn.run(
        "main:app", 
        host=settings.host, 
        port=settings.port, 
        reload=False
    )

if __name__ == "__main__":
    start()
