import pytest
from fastapi.testclient import TestClient
from app.api.app import create_app
from app.core.config import get_settings

@pytest.fixture
def client():
    """Fixture to provide a TestClient for the FastAPI app."""
    app = create_app()
    return TestClient(app)

def test_get_health(client):
    """
    Verify that the /health endpoint returns HTTP 200 and the expected JSON payload.
    """
    response = client.get("/health")
    assert response.status_code == 200
    
    data = response.json()
    settings = get_settings()
    
    assert data["status"] == "ok"
    assert data["app_name"] == settings.app_name
    assert data["app_version"] == settings.app_version
