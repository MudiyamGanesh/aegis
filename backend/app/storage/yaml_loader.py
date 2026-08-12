import yaml
from pathlib import Path
from typing import Union
from pydantic import ValidationError
from app.domain.workspace import Workspace

class YAMLLoadError(Exception):
    """Exception raised for errors during YAML workspace loading."""
    pass

def load_workspace(path: Union[str, Path]) -> Workspace:
    """
    Loads a YAML workspace definition from the given path and 
    converts it into a validated Workspace domain model.
    """
    filepath = Path(path)
    if not filepath.exists():
        raise YAMLLoadError(f"Workspace file not found: {filepath}")
        
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise YAMLLoadError(f"Invalid YAML syntax: {e}")
    except Exception as e:
        raise YAMLLoadError(f"Failed to read workspace file: {e}")

    if not isinstance(data, dict):
        raise YAMLLoadError("Invalid YAML root structure: must be a dictionary")

    try:
        return Workspace(**data)
    except ValidationError as e:
        raise YAMLLoadError(f"Workspace domain validation failed:\n{e}")
