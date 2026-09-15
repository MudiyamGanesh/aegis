import os
import platform
import logging
import winreg
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

class CapabilityResult(str, Enum):
    SUPPORTED = "SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    UNKNOWN = "UNKNOWN"

class CapabilityProfile(BaseModel):
    open_file: CapabilityResult = Field(default=CapabilityResult.UNKNOWN, description="Whether the app can open a file target")
    open_folder: CapabilityResult = Field(default=CapabilityResult.UNKNOWN, description="Whether the app can open a folder target")
    file_template: Optional[str] = Field(default=None, description="Command template for opening files")
    folder_template: Optional[str] = Field(default=None, description="Command template for opening folders")

def _check_registry_file_capability(exe_name: str, app_name: str = "") -> tuple[CapabilityResult, Optional[str]]:
    """Checks registry for file capability indicators using both executable name and application name."""
    if platform.system() != "Windows":
        return CapabilityResult.UNKNOWN
        
    exe_name_lower = exe_name.lower()
    app_name_lower = app_name.lower().replace(" ", "").replace(".exe", "")
    
    # 1. Check HKCR\\Applications\\{exe_name}    
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, f"Applications\\{exe_name}") as app_key:
            # If NoOpenWith exists, it explicitly does NOT support opening files
            try:
                winreg.QueryValueEx(app_key, "NoOpenWith")
                return CapabilityResult.UNSUPPORTED, None
            except OSError:
                pass
                
            # If shell\\open\\command exists, it supports opening files and gives us the template
            try:
                with winreg.OpenKey(app_key, r"shell\open\command") as cmd_key:
                    cmd, _ = winreg.QueryValueEx(cmd_key, "")
                    if cmd and isinstance(cmd, str):
                        return CapabilityResult.SUPPORTED, cmd
            except OSError:
                pass

            # If SupportedTypes exists, it supports opening files (but we might not get a template)
            try:
                winreg.OpenKey(app_key, "SupportedTypes")
                return CapabilityResult.SUPPORTED, None
            except OSError:
                pass
    except OSError:
        pass
        
    except OSError:
        pass
        
    # 2. Check HKCR and HKCU\\Software\\Classes for app-specific shell commands
    search_names = []
    if app_name_lower:
        search_names.append(app_name_lower)
    if exe_name_lower and exe_name_lower.endswith(".exe"):
        search_names.append(exe_name_lower[:-4])
        
    hives = [
        (winreg.HKEY_CLASSES_ROOT, ""),
        (winreg.HKEY_CURRENT_USER, r"Software\Classes")
    ]
    
    for hive, base_path in hives:
        for name in search_names:
            key_path = f"{base_path}\\{name}\\shell\\open\\command" if base_path else f"{name}\\shell\\open\\command"
            try:
                with winreg.OpenKey(hive, key_path) as cmd_key:
                    cmd, _ = winreg.QueryValueEx(cmd_key, "")
                    if cmd and isinstance(cmd, str):
                        return CapabilityResult.SUPPORTED, cmd
            except OSError:
                pass

    return CapabilityResult.UNKNOWN, None

def _check_registry_folder_capability(exe_name: str, exe_path: str) -> tuple[CapabilityResult, Optional[str]]:
    """Checks HKCR\\Directory\\shell and Background\\shell for folder handlers."""
    if platform.system() != "Windows":
        return CapabilityResult.UNKNOWN
        
    exe_name_lower = exe_name.lower()
    exe_path_lower = exe_path.lower()
    
    locations = [
        (winreg.HKEY_CLASSES_ROOT, r"Directory\shell"),
        (winreg.HKEY_CLASSES_ROOT, r"Directory\Background\shell"),
        (winreg.HKEY_CLASSES_ROOT, r"Folder\shell"),
        (winreg.HKEY_CURRENT_USER, r"Software\Classes\Directory\shell"),
        (winreg.HKEY_CURRENT_USER, r"Software\Classes\Directory\Background\shell")
    ]
    
    for hive, loc in locations:
        try:
            with winreg.OpenKey(hive, loc) as dir_key:
                num_subkeys, _, _ = winreg.QueryInfoKey(dir_key)
                for i in range(num_subkeys):
                    try:
                        sub_name = winreg.EnumKey(dir_key, i)
                        with winreg.OpenKey(dir_key, f"{sub_name}\\command") as cmd_key:
                            cmd, _ = winreg.QueryValueEx(cmd_key, "")
                            if cmd and isinstance(cmd, str):
                                cmd_lower = cmd.lower()
                                if exe_name_lower and exe_name_lower in cmd_lower:
                                    return CapabilityResult.SUPPORTED, cmd
                                if exe_path_lower and exe_path_lower in cmd_lower:
                                    return CapabilityResult.SUPPORTED, cmd
                    except OSError:
                        pass
        except OSError:
            pass
            
    return CapabilityResult.UNKNOWN, None

def evaluate_capabilities(executable_path: str, classification: str, display_name: str = "") -> CapabilityProfile:
    """
    Evaluates capabilities by checking registry evidence and reliable application-specific heuristics.
    """
    profile = CapabilityProfile()
    
    if classification != "user_app":
        # System utilities/installers are typically not meant for arbitrary project targets in Aegis
        profile.open_file = CapabilityResult.UNSUPPORTED
        profile.open_folder = CapabilityResult.UNSUPPORTED
        return profile
        
    if not executable_path:
        return profile
        
    exe_name = os.path.basename(executable_path)
    exe_name_lower = exe_name.lower()
    
    # 1. Gather Registry Evidence
    profile.open_file, profile.file_template = _check_registry_file_capability(exe_name, display_name)
    profile.open_folder, profile.folder_template = _check_registry_folder_capability(exe_name, executable_path)
    
    # 2. Apply Reliable Application-Specific Heuristics (for missing registry evidence)
    # Terminals
    if exe_name_lower in ["wt.exe", "windows terminal.exe", "alacritty.exe", "wezterm.exe", "mintty.exe", "conemu64.exe", "conemu.exe"]:
        # Terminals generally support opening a folder (working dir)
        profile.open_folder = CapabilityResult.SUPPORTED
        
    # File Explorers
    if exe_name_lower in ["explorer.exe", "files.exe"]:
        profile.open_folder = CapabilityResult.SUPPORTED
        if profile.open_file == CapabilityResult.UNKNOWN:
            profile.open_file = CapabilityResult.UNSUPPORTED
            
    # Development IDEs / Editors (e.g. IntelliJ IDEs often don't register Directory handlers globally or use dynamic ones)
    intellij_ides = ["studio64.exe", "studio.exe", "pycharm64.exe", "pycharm.exe", "idea64.exe", "idea.exe", "webstorm64.exe", "webstorm.exe", "rider64.exe", "rider.exe", "clion64.exe", "clion.exe", "phpstorm64.exe", "phpstorm.exe", "datagrip64.exe", "datagrip.exe", "rubymine64.exe", "rubymine.exe", "goland64.exe", "goland.exe", "fleet.exe"]
    editors = ["code.exe", "cursor.exe", "windsurf.exe", "zed.exe", "sublime_text.exe", "devenv.exe"]
    
    if exe_name_lower in intellij_ides or exe_name_lower in editors:
        profile.open_folder = CapabilityResult.SUPPORTED
        if profile.open_file == CapabilityResult.UNKNOWN:
            profile.open_file = CapabilityResult.SUPPORTED

    return profile
