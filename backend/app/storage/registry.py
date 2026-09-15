import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
import os

from app.storage.paths import get_aegis_data_dir
from app.discovery.application import AppRecord, validate_application_path

logger = logging.getLogger(__name__)

class ApplicationRegistry:
    """
    Global memory for applications.
    Stores user-configured and discovered valid application paths
    so they don't need to be repeatedly configured across workspaces.
    """
    def __init__(self):
        self._registry_file = get_aegis_data_dir() / "registry.json"
        self._apps: Dict[str, AppRecord] = {}
        self._load()

    def _recover_stale_app(self, app_record: AppRecord) -> bool:
        """Attempts to rediscover the application if the path becomes stale."""
        from app.discovery.application import discover_applications
        try:
            discovered = discover_applications()
            for app in discovered:
                # Match by ID or exact display name
                if app.identity.id == app_record.identity.id or app.identity.display_name.lower() == app_record.identity.display_name.lower():
                    app_record.identity.executable_path = app.identity.executable_path
                    app_record.is_valid = True
                    return True
        except Exception as e:
            logger.error(f"Failed to recover stale app {app_record.identity.id}: {e}")
        return False

    def _load(self):
        if not self._registry_file.exists():
            return
        
        try:
            with open(self._registry_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                
            needs_save = False
            for k, v in data.items():
                try:
                    app_record = AppRecord(**v)
                except Exception as e:
                    logger.warning(f"Skipping old registry entry {k}: {e}")
                    needs_save = True
                    continue
                
                # Check if it's still valid
                if not validate_application_path(app_record.identity.executable_path):
                    if self._recover_stale_app(app_record):
                        needs_save = True
                        self._apps[k] = app_record
                    else:
                        needs_save = True # Needs save because we are omitting this invalid app
                else:
                    app_record.is_valid = True
                    self._apps[k] = app_record
                
            if needs_save:
                self._save()
                
        except Exception as e:
            logger.error(f"Failed to load application registry: {e}")

    def _save(self):
        try:
            self._registry_file.parent.mkdir(parents=True, exist_ok=True)
            data = {k: v.model_dump() for k, v in self._apps.items()}
            
            # Atomic write pattern could be used here, but simple open is fine for this phase
            with open(self._registry_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save application registry: {e}")

    def get_all(self) -> List[AppRecord]:
        """Returns all registered applications."""
        needs_save = False
        invalid_keys = []
        for k, app in self._apps.items():
             if not validate_application_path(app.identity.executable_path):
                 if self._recover_stale_app(app):
                     needs_save = True
                 else:
                     invalid_keys.append(k)
             else:
                 app.is_valid = True
                 
        for k in invalid_keys:
            del self._apps[k]
            needs_save = True
        
        if needs_save:
            self._save()
            
        return list(self._apps.values())

    def get(self, app_id: str) -> Optional[AppRecord]:
        """Gets a specific application by ID."""
        app = self._apps.get(app_id)
        if app:
             if not validate_application_path(app.identity.executable_path):
                 if self._recover_stale_app(app):
                     self._save()
                 else:
                     del self._apps[app_id]
                     self._save()
                     return None
             else:
                 app.is_valid = True
        return app

    def register(self, app_record: AppRecord) -> AppRecord:
        """
        Registers or updates an application record.
        Must be valid to be registered.
        """
        if not validate_application_path(app_record.identity.executable_path):
            raise ValueError(f"Executable path is invalid or inaccessible: {app_record.identity.executable_path}")
            
        app_record.is_valid = True
        self._apps[app_record.identity.id] = app_record
        self._save()
        return app_record

    def remove(self, app_id: str) -> bool:
        """Removes an application from the registry."""
        if app_id in self._apps:
            del self._apps[app_id]
            self._save()
            return True
        return False

# Global instance
app_registry = ApplicationRegistry()
