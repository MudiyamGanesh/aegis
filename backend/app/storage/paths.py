import os
import platform
from pathlib import Path

def get_aegis_data_dir() -> Path:
    """Gets the base data directory for Aegis user data."""
    # Support test overrides
    override = os.environ.get("AEGIS_DATA_DIR")
    if override:
        return Path(override)
        
    if platform.system() == "Windows":
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "Aegis"
            
    # Fallback for non-Windows or missing APPDATA
    return Path.home() / ".aegis"

def get_workspace_storage_dir() -> Path:
    """Gets the dedicated directory for storing user workspace YAML files."""
    storage_dir = get_aegis_data_dir() / "Workspaces"
    storage_dir.mkdir(parents=True, exist_ok=True)
    return storage_dir
    
def get_backend_root_dir() -> Path:
    """Gets the root directory of the backend repository (for demo/fixture fallback)."""
    # __file__ is backend/app/storage/paths.py
    return Path(__file__).parent.parent.parent
