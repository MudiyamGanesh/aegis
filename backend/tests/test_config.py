import pytest
from pydantic import ValidationError
from app.core.config import Settings, get_settings

def test_default_settings():
    """Verify that configuration loads with sensible defaults."""
    settings = Settings()
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000
    assert settings.log_level == "info"
    assert settings.app_name == "Aegis"
    assert settings.app_version == "2.0.0-dev"

def test_environment_override(monkeypatch):
    """Verify that environment variables can override configuration defaults."""
    monkeypatch.setenv("AEGIS_HOST", "0.0.0.0")
    monkeypatch.setenv("AEGIS_PORT", "9090")
    monkeypatch.setenv("AEGIS_LOG_LEVEL", "debug")
    
    # Instantiate directly to bypass lru_cache for testing
    settings = Settings()
    assert settings.host == "0.0.0.0"
    assert settings.port == 9090
    assert settings.log_level == "debug"

def test_invalid_port(monkeypatch):
    """Verify that invalid types are rejected by validation."""
    monkeypatch.setenv("AEGIS_PORT", "not-a-number")
    
    with pytest.raises(ValidationError):
        Settings()

def test_get_settings_is_cached():
    """Verify that get_settings() returns a cached instance."""
    settings_1 = get_settings()
    settings_2 = get_settings()
    assert settings_1 is settings_2
