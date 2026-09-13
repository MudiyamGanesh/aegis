import os
import platform
import logging
from typing import List, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

class AppRecord(BaseModel):
    """Normalized representation of a discovered application."""
    id: str = Field(..., description="Stable identifier (e.g. executable name without extension)")
    display_name: str = Field(..., description="Human readable name")
    app_type: str = Field(default="desktop", description="'desktop', 'packaged', or 'pwa'")
    executable_path: str = Field(..., description="Absolute path to the executable, or shell:AppsFolder identity")
    publisher: Optional[str] = Field(default=None, description="Application publisher if available")
    source: str = Field(..., description="Where it was discovered (e.g. 'start_menu', 'registry', 'manual')")
    is_valid: bool = Field(default=True, description="Whether the executable is currently accessible")


def _is_noisy_executable(path: str, filename: str) -> bool:
    """Returns True if the executable appears to be an internal/helper process."""
    path_lower = path.lower()
    filename_lower = filename.lower()
    
    # Noise keywords
    noise_words = ['helper', 'update', 'crash', 'install', 'unins', 'setup', 'telemetry', 'host', 'broker']
    if any(word in filename_lower for word in noise_words):
        return True
        
    # Ignore obvious DLLs or non-executables
    if not filename_lower.endswith('.exe'):
         return True
         
    # Ignore system directories entirely (unless it's a very specific tool, but let's be strict for now)
    system_dirs = [r'windows\system32', r'windows\syswow64', r'windows\winsxs', r'appdata\local\temp']
    if any(sys_dir in path_lower for sys_dir in system_dirs):
        # Whitelist Windows Terminal
        if filename_lower != 'wt.exe':
            return True

    return False

def _normalize_app_name(name: str) -> str:
    name = name.lower()
    for drop in ["microsoft ", " (user)", " (x64)", " (x86)", " (arm64)", ".exe"]:
        name = name.replace(drop, "")
    return name.strip()

def _generate_app_id(name: str) -> str:
    import re
    normalized = _normalize_app_name(name)
    return re.sub(r'[^a-z0-9]', '-', normalized).strip('-')

def _get_uninstall_records() -> List[dict]:
    """Scans Uninstall registry keys for application metadata."""
    records = []
    if platform.system() != "Windows":
        return records
        
    import winreg
    hives_keys = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall")
    ]
    
    for hive, subkey in hives_keys:
        try:
            with winreg.OpenKey(hive, subkey, 0, winreg.KEY_READ) as key:
                num_subkeys, _, _ = winreg.QueryInfoKey(key)
                for i in range(num_subkeys):
                    try:
                        app_key_name = winreg.EnumKey(key, i)
                        with winreg.OpenKey(key, app_key_name) as app_key:
                            try:
                                display_name, _ = winreg.QueryValueEx(app_key, "DisplayName")
                                try:
                                    install_location, _ = winreg.QueryValueEx(app_key, "InstallLocation")
                                    if install_location:
                                        install_location = install_location.strip('"').rstrip('\\')
                                except OSError:
                                    install_location = ""
                                try:
                                    display_icon, _ = winreg.QueryValueEx(app_key, "DisplayIcon")
                                    if display_icon:
                                        # DisplayIcon can have commas like "path.exe,0"
                                        display_icon = display_icon.split(',')[0].strip('"')
                                except OSError:
                                    display_icon = ""
                                    
                                if display_name:
                                    records.append({
                                        "display_name": display_name,
                                        "install_location": install_location,
                                        "display_icon": display_icon
                                    })
                            except OSError:
                                pass
                    except OSError:
                        pass
        except OSError:
            pass
    return records


def _get_start_apps() -> List[dict]:
    """Retrieves all Start Menu apps using PowerShell Get-StartApps."""
    apps = []
    if platform.system() != "Windows":
        return apps
        
    import subprocess
    import json
    try:
        # CREATE_NO_WINDOW prevents a momentary terminal pop-up
        result = subprocess.run(["powershell", "-Command", "Get-StartApps | ConvertTo-Json"], 
                                capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode == 0 and result.stdout:
            apps = json.loads(result.stdout)
    except Exception as e:
        logger.error(f"Failed to fetch Start Menu apps: {e}")
    return apps

def discover_applications() -> List[AppRecord]:
    """
    Discovers installed applications via a multi-source pipeline:
    1. Get-StartApps (PowerShell) for UWP, PWAs, and Start Menu shortcuts.
    2. Uninstall Metadata for Publisher info.
    3. App Paths as a fallback for unregistered executables.
    """
    apps_dict: dict[str, AppRecord] = {}

    if platform.system() != "Windows":
        return []

    import winreg
    uninstall_records = _get_uninstall_records()
    start_apps = _get_start_apps()

    # 1. Process Start Apps
    for app in start_apps:
        name = app.get("Name", "")
        app_id = app.get("AppID", "")
        if not name or not app_id:
            continue
            
        app_type = "desktop"
        executable_path = app_id
        
        # Determine application type
        if "._crx_" in app_id:
            app_type = "pwa"
            executable_path = f"shell:AppsFolder\\{app_id}"
        elif "!" in app_id:
            app_type = "packaged"
            executable_path = f"shell:AppsFolder\\{app_id}"
        else:
            # Traditional desktop app with an absolute path
            if not os.path.isabs(app_id):
                # Sometimes AppID is a GUID/Product Code, fallback to shell:AppsFolder
                executable_path = f"shell:AppsFolder\\{app_id}"
            else:
                if not os.path.exists(app_id):
                    continue
                if _is_noisy_executable(app_id, os.path.basename(app_id)):
                    continue

        # Try to find publisher
        publisher = None
        for rec in uninstall_records:
            if rec["display_name"].lower() == name.lower():
                publisher = rec.get("publisher", None)
                break
                
        record = AppRecord(
            id=_generate_app_id(name),
            display_name=name,
            app_type=app_type,
            executable_path=executable_path,
            publisher=publisher,
            source="start_menu"
        )
        # Handle case where multiple Start Menu apps might map to the same generated ID
        if record.id not in apps_dict or record.app_type != "packaged":
             apps_dict[record.id] = record

    # 2. Process App Paths as fallback
    seen_paths = {app.executable_path.lower() for app in apps_dict.values() if app.app_type == "desktop"}
    
    hives = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths")
    ]

    for hive, subkey in hives:
        try:
            with winreg.OpenKey(hive, subkey, 0, winreg.KEY_READ) as key:
                num_subkeys, _, _ = winreg.QueryInfoKey(key)
                for i in range(num_subkeys):
                    try:
                        app_key_name = winreg.EnumKey(key, i)
                        with winreg.OpenKey(key, app_key_name) as app_key:
                            try:
                                path, _ = winreg.QueryValueEx(app_key, "")
                                if not path or not isinstance(path, str):
                                    continue

                                path = os.path.abspath(path.strip('"'))
                                path_lower = path.lower()

                                if path_lower in seen_paths or not os.path.exists(path):
                                    continue

                                base_name = os.path.basename(path)
                                
                                if _is_noisy_executable(path, base_name):
                                    continue

                                seen_paths.add(path_lower)
                                
                                display_name = None
                                publisher = None
                                
                                # Match by DisplayIcon or InstallLocation
                                for rec in uninstall_records:
                                    if rec["display_icon"] and rec["display_icon"].lower() == path_lower:
                                        display_name = rec["display_name"]
                                        publisher = rec.get("publisher", None)
                                        break
                                        
                                if not display_name:
                                    for rec in uninstall_records:
                                        if rec["install_location"] and path_lower.startswith(rec["install_location"].lower()):
                                            name_no_ext = os.path.splitext(base_name)[0].lower()
                                            if name_no_ext in rec["display_name"].lower() or len(name_no_ext) > 3:
                                                display_name = rec["display_name"]
                                                publisher = rec.get("publisher", None)
                                                break
                                                
                                if not display_name:
                                    name_no_ext = os.path.splitext(base_name)[0]
                                    display_name = name_no_ext.replace('-', ' ').replace('_', ' ').title()
                                    if name_no_ext.lower() == "code":
                                        display_name = "Visual Studio Code"
                                    elif name_no_ext.lower() == "chrome":
                                        display_name = "Google Chrome"

                                apps_dict[path_lower] = AppRecord(
                                    id=_generate_app_id(display_name),
                                    display_name=display_name,
                                    app_type="desktop",
                                    executable_path=path,
                                    publisher=publisher,
                                    source="app_paths"
                                )
                            except OSError:
                                pass
                    except OSError:
                        pass
        except OSError:
            logger.debug(f"Could not open registry key {subkey}")

    final_apps = list(apps_dict.values())
    
    # Final Deduplication by generated ID
    deduped = {}
    for app in final_apps:
        key = app.id
        if key not in deduped:
            deduped[key] = app
        else:
            existing = deduped[key]
            existing_is_abs = os.path.isabs(existing.executable_path) and existing.executable_path.lower().endswith('.exe')
            new_is_abs = os.path.isabs(app.executable_path) and app.executable_path.lower().endswith('.exe')
            
            # Prefer the cleaner/shorter name
            best_name = existing.display_name if len(existing.display_name) <= len(app.display_name) else app.display_name
            
            if new_is_abs and not existing_is_abs:
                app.display_name = best_name
                # Inherit the source as start_menu if we're essentially enriching the start menu entry
                if existing.source == "start_menu":
                    app.source = "start_menu"
                deduped[key] = app
            elif not new_is_abs and not existing_is_abs:
                if app.source == "start_menu":
                    app.display_name = best_name
                    deduped[key] = app
            else:
                existing.display_name = best_name

    final_apps = list(deduped.values())
    final_apps.sort(key=lambda x: x.display_name.lower())
    return final_apps

def validate_application_path(path: str) -> bool:
    """Checks if the application path exists or is a valid shell:AppsFolder identity."""
    if not path or not isinstance(path, str):
         return False
    path = path.strip('"')
    if path.startswith("shell:AppsFolder\\"):
        return True
    if not os.path.exists(path) or not os.path.isfile(path):
         return False
    return True
