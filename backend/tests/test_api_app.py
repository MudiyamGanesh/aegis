from fastapi import FastAPI
from app.api.app import create_app

def test_create_app_initializes_fastapi():
    """
    Verifies that the FastAPI application is instantiated correctly with the expected metadata.
    """
    app = create_app()
    
    assert isinstance(app, FastAPI)
    assert app.title == "Aegis"
    assert app.description == "Aegis 2.0 Local Orchestration Backend"
    assert app.version == "2.0.0-dev"
