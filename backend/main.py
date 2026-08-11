import uvicorn
from app.api.app import create_app

app = create_app()

def start():
    """
    Entry point for the Aegis backend application.
    """
    # Start the application using Uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

if __name__ == "__main__":
    start()
