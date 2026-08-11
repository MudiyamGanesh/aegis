from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from functools import lru_cache

class Settings(BaseSettings):
    """
    Core application configuration settings.
    Values are loaded from environment variables or a .env file.
    """
    # Application identity
    app_name: str = "Aegis"
    app_version: str = "2.0.0-dev"

    # Runtime configuration
    host: str = Field("127.0.0.1", description="Host to bind the backend server to.")
    port: int = Field(8000, description="Port to bind the backend server to.")
    log_level: str = Field("info", description="Logging level (e.g., debug, info, warn, error).")

    model_config = SettingsConfigDict(
        env_prefix="AEGIS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

@lru_cache()
def get_settings() -> Settings:
    """
    Retrieve cached application settings.
    """
    return Settings()
