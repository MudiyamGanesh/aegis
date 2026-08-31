import yaml
from pathlib import Path
from app.domain.workspace import Workspace

class YAMLSavedError(Exception):
    """Exception raised for errors during YAML workspace saving."""
    pass

def save_workspace(workspace: Workspace, path: Path) -> None:
    """
    Saves a Workspace domain model safely to a YAML file.
    """
    try:
        # Use mode="json" to ensure UUIDs and Enums are serialized to primitive types
        data = workspace.model_dump(mode="json")
        
        # Ensure parent directory exists
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, "w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, default_flow_style=False, sort_keys=False)
            
    except Exception as e:
        raise YAMLSavedError(f"Failed to save workspace file: {e}")
