"""
Workspace loader module for Aegis.
"""

from pathlib import Path
from typing import Any
import yaml

from core.constants import WORKSPACES_DIR, WORKSPACE_FILE_EXTENSION
from core.exceptions import WorkspaceError
from core.workspace import Workspace
from engine.logger import get_logger

logger = get_logger()


def discover_workspaces() -> list[Path]:
    """
    Scans the workspaces directory for YAML profiles.
    
    Returns:
        A list of Path objects pointing to workspace profiles.
    """
    if not WORKSPACES_DIR.exists():
        logger.warning(f"Workspaces directory {WORKSPACES_DIR} does not exist.")
        return []
    
    # Discover YAML files and sort alphabetically by file name
    profiles = list(WORKSPACES_DIR.glob(f"*{WORKSPACE_FILE_EXTENSION}"))
    profiles.sort(key=lambda p: p.stem.lower())
    logger.info(f"Discovered {len(profiles)} workspace profiles.")
    return profiles


def load_workspace(file_path: Path) -> Workspace:
    """
    Loads and parses a workspace profile from a YAML file.
    
    Args:
        file_path: Path to the workspace configuration file.
        
    Returns:
        A parsed Workspace instance.
        
    Raises:
        WorkspaceError: If parsing or loading fails.
    """
    logger.info(f"Loading workspace profile: {file_path}")
    if not file_path.exists():
        raise WorkspaceError(f"Workspace file not found: {file_path}")
        
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        logger.error(f"YAML parsing error in {file_path}: {e}")
        raise WorkspaceError(f"Failed to parse YAML configuration: {e}")
    except Exception as e:
        logger.error(f"Error reading workspace file {file_path}: {e}")
        raise WorkspaceError(f"Failed to read workspace file: {e}")
        
    if not data:
        raise WorkspaceError(f"Workspace profile {file_path.name} is empty.")
        
    # Extract required metadata
    name = data.get("name")
    version = data.get("version")
    description = data.get("description", "")
    actions = data.get("actions", [])
    
    if not name:
        raise WorkspaceError(f"Workspace profile is missing required 'name' field.")
    if not version:
        raise WorkspaceError(f"Workspace profile is missing required 'version' field.")
    if not isinstance(actions, list):
        raise WorkspaceError(f"Workspace 'actions' field must be a list, found {type(actions).__name__}.")
        
    workspace = Workspace(
        name=str(name),
        description=str(description),
        version=str(version),
        actions=actions
    )
    logger.info(f"Successfully loaded workspace '{name}' with {len(actions)} actions.")
    return workspace
