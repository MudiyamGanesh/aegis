import logging
from pathlib import Path
from typing import List, Tuple, Optional

from app.domain.workspace import Workspace
from app.storage.paths import get_workspace_storage_dir, get_backend_root_dir
from app.storage.yaml_loader import load_workspace, YAMLLoadError

logger = logging.getLogger(__name__)

def discover_workspaces() -> List[Tuple[Path, Workspace]]:
    """
    Scans the workspace storage directory for valid YAML workspace definitions.
    Returns a list of (Path, Workspace) tuples, ordered alphabetically by workspace name.
    """
    base_dir = get_workspace_storage_dir()
    workspaces = []
    
    if not base_dir.exists():
        return workspaces
        
    # Support both .yaml and .yml
    candidates = list(base_dir.glob("*.yaml")) + list(base_dir.glob("*.yml"))
    
    for file_path in candidates:
        if not file_path.is_file():
            continue
            
        try:
            ws = load_workspace(file_path)
            workspaces.append((file_path, ws))
        except YAMLLoadError as e:
            # Safely ignore invalid or unrelated YAML files
            logger.debug(f"Skipping invalid workspace file {file_path}: {e}")
        except Exception as e:
            logger.warning(f"Unexpected error parsing {file_path}: {e}")
            
    # Deterministic ordering: Alphabetical by workspace name, fallback to filename
    workspaces.sort(key=lambda item: (item[1].name.lower(), item[0].name.lower()))
    
    return workspaces

def get_workspace_by_id(workspace_id: str) -> Optional[Tuple[Path, Workspace]]:
    """
    Locates a workspace and its source YAML file using the Workspace UUID.
    Returns (Path, Workspace) if found, else None.
    """
    discovered = discover_workspaces()
    for path, ws in discovered:
        if str(ws.id) == workspace_id:
            return path, ws
            
    # Backward compatibility for FVS hardcoded ID
    if workspace_id == "demo":
        demo_path = get_backend_root_dir() / "demo_workspace.yaml"
        if demo_path.exists():
            try:
                ws = load_workspace(demo_path)
                return demo_path, ws
            except Exception as e:
                logger.warning(f"Failed to load demo workspace: {e}")
                
    return None
