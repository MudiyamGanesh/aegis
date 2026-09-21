import os
import platform
import logging
import winreg
from enum import Enum
from typing import Optional, List, TYPE_CHECKING, Any
from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from app.domain.application import DiscoveryEvidence

logger = logging.getLogger(__name__)

class CapabilityResult(str, Enum):
    SUPPORTED = "SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    UNKNOWN = "UNKNOWN"

class CapabilityProfile(BaseModel):
    open_file: CapabilityResult = Field(default=CapabilityResult.UNKNOWN, description="Whether the app can open a file target")
    open_folder: CapabilityResult = Field(default=CapabilityResult.UNKNOWN, description="Whether the app can open a folder target")
    open_url: CapabilityResult = Field(default=CapabilityResult.UNKNOWN, description="Whether the app can handle URLs/protocols")
    file_template: Optional[str] = Field(default=None, description="Command template for opening files")
    folder_template: Optional[str] = Field(default=None, description="Command template for opening folders")
    os_evidence: List[Any] = Field(default_factory=list, description="Raw OS capability evidence")
    file_associations: List[Any] = Field(default_factory=list, description="Structured file association evidence")
    folder_handlers: List[Any] = Field(default_factory=list, description="Structured folder handler evidence")

_registry_file_evidence_cache: Optional[List['DiscoveryEvidence']] = None

def extract_executable_from_command(command: str) -> Optional[str]:
    """
    Deterministically extracts the executable path or executable name from a Windows command line.
    Handles quoted paths ("C:\...\app.exe" "%1"), unquoted paths, and arguments.
    """
    if not command or not isinstance(command, str):
        return None
    cmd = command.strip()
    if cmd.startswith('"'):
        end_idx = cmd.find('"', 1)
        if end_idx != -1:
            return cmd[1:end_idx].strip()
    # If unquoted, check if first token has .exe
    parts = cmd.split()
    if parts and parts[0].lower().endswith(".exe"):
        return parts[0]
    # Check for .exe (case-insensitive)
    lower = cmd.lower()
    exe_idx = lower.find(".exe")
    if exe_idx != -1:
        return cmd[:exe_idx + 4].strip()
    # Fallback to first argument
    return parts[0] if parts else None

def _matches_application_executable(command: str, exe_name: str, exe_path: str = "") -> bool:
    """
    Checks whether a command matches an application executable via exact path or exact filename match,
    preventing substring false positives (e.g. barcode.exe matching code.exe) and
    preventing same-basename collisions across different explicit paths (e.g. C:\AppA\foo.exe vs C:\AppB\foo.exe).
    """
    if not command:
        return False

    cmd_exe = extract_executable_from_command(command)
    if not cmd_exe:
        return False

    cmd_exe_lower = cmd_exe.lower()
    cmd_exe_basename = os.path.basename(cmd_exe_lower)

    exe_name_lower = os.path.basename(exe_name).lower() if exe_name else ""
    exe_path_lower = exe_path.lower() if exe_path else ""
    if not exe_name_lower and exe_path_lower:
        exe_name_lower = os.path.basename(exe_path_lower)

    # Packaged application handling (shell:AppsFolder)
    if exe_path_lower.startswith("shell:appsfolder\\"):
        pkg_basename = os.path.basename(exe_path_lower)
        if pkg_basename and pkg_basename == cmd_exe_basename:
            return True
        if exe_name_lower and exe_name_lower == cmd_exe_basename:
            return True
        return False

    # Check whether reliable explicit executable paths are available
    has_explicit_req_path = bool(
        exe_path_lower and (os.path.isabs(exe_path_lower) or "\\" in exe_path_lower or "/" in exe_path_lower)
    )
    has_explicit_cmd_path = bool(
        os.path.isabs(cmd_exe_lower) or "\\" in cmd_exe_lower or "/" in cmd_exe_lower
    )

    if has_explicit_req_path:
        norm_req_path = os.path.normpath(exe_path_lower)
        if has_explicit_cmd_path:
            norm_cmd_path = os.path.normpath(cmd_exe_lower)
            # If both paths are explicit, they MUST match exactly
            return norm_req_path == norm_cmd_path
        else:
            # Command has no directory path (e.g. `devenv.exe "%1"`), match on basename
            return bool(exe_name_lower and cmd_exe_basename == exe_name_lower)

    # No reliable explicit executable path for requested app: basename matching permitted
    if exe_name_lower and cmd_exe_basename == exe_name_lower:
        return True

    return False


def _get_all_registry_file_evidence() -> List['DiscoveryEvidence']:
    from app.domain.application import DiscoveryEvidence
    """Iterates HKCR once to find all shell/open/command strings associated with file extensions, building rich evidence records."""
    global _registry_file_evidence_cache
    if _registry_file_evidence_cache is not None:
        return _registry_file_evidence_cache
        
    evidence_list = []
    if platform.system() != "Windows":
        _registry_file_evidence_cache = evidence_list
        return _registry_file_evidence_cache
        
    def safe_get_cmd(key_path: str, ext: str, progid: str) -> Optional[DiscoveryEvidence]:
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, key_path) as cmd_key:
                cmd, _ = winreg.QueryValueEx(cmd_key, "")
                if cmd and isinstance(cmd, str):
                    exe = extract_executable_from_command(cmd)
                    return DiscoveryEvidence(
                        source="OS_REGISTRY",
                        type="TARGET_SUPPORT",
                        value="FILE",
                        reliability=1.0,
                        explanation=f"File association found for {ext}",
                        metadata={
                            "extension": ext,
                            "progid": progid,
                            "command": cmd,
                            "executable": exe,
                            "source_registry": f"HKCR\\{key_path}",
                            "shell_verb": "open"
                        }
                    )
        except OSError:
            pass
        return None

    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "") as hkcr:
            num_keys, _, _ = winreg.QueryInfoKey(hkcr)
            for i in range(num_keys):
                try:
                    ext = winreg.EnumKey(hkcr, i)
                    if ext.startswith('.'):
                        # Default ProgID
                        try:
                            with winreg.OpenKey(hkcr, ext) as ext_key:
                                progid, _ = winreg.QueryValueEx(ext_key, "")
                                if progid and isinstance(progid, str):
                                    ev = safe_get_cmd(f"{progid}\\shell\\open\\command", ext, progid)
                                    if ev: evidence_list.append(ev)
                        except OSError:
                            pass
                            
                        # OpenWithProgids
                        try:
                            with winreg.OpenKey(hkcr, f"{ext}\\OpenWithProgids") as owp_key:
                                num_subkeys, num_values, _ = winreg.QueryInfoKey(owp_key)
                                num_owp = max(num_values, num_subkeys)
                                for j in range(num_owp):
                                    try:
                                        progid = winreg.EnumValue(owp_key, j)[0]
                                        if progid and isinstance(progid, str):
                                            ev = safe_get_cmd(f"{progid}\\shell\\open\\command", ext, progid)
                                            if ev: evidence_list.append(ev)
                                    except OSError:
                                        pass
                        except OSError:
                            pass
                            
                    elif ext.lower() == 'applications':
                        try:
                            with winreg.OpenKey(hkcr, ext) as apps_key:
                                num_apps, _, _ = winreg.QueryInfoKey(apps_key)
                                for j in range(num_apps):
                                    app_exe = winreg.EnumKey(apps_key, j)
                                    has_supported_types = False
                                    try:
                                        with winreg.OpenKey(apps_key, f"{app_exe}\\SupportedTypes") as st_key:
                                            num_subkeys, num_st, _ = winreg.QueryInfoKey(st_key)
                                            num_entries = max(num_st, num_subkeys)
                                            for k in range(num_entries):
                                                supp_ext = None
                                                try:
                                                    supp_ext = winreg.EnumValue(st_key, k)[0]
                                                except OSError:
                                                    try:
                                                        supp_ext = winreg.EnumKey(st_key, k)
                                                    except OSError:
                                                        pass
                                                if supp_ext and isinstance(supp_ext, str) and supp_ext.startswith('.'):
                                                    ev = safe_get_cmd(f"Applications\\{app_exe}\\shell\\open\\command", supp_ext, app_exe)
                                                    if ev:
                                                        evidence_list.append(ev)
                                                        has_supported_types = True
                                    except OSError:
                                        pass
                                    if not has_supported_types:
                                        ev = safe_get_cmd(f"Applications\\{app_exe}\\shell\\open\\command", "* (Application Registration)", app_exe)
                                        if ev: evidence_list.append(ev)
                        except OSError:
                            pass
                except OSError:
                    pass
    except OSError:
        pass
        
    _registry_file_evidence_cache = evidence_list
    return _registry_file_evidence_cache

def _check_registry_file_capability(
    exe_name: str, exe_path: str = "", app_id: Optional[str] = None
) -> tuple[CapabilityResult, Optional[str], List['DiscoveryEvidence']]:
    from app.domain.application import DiscoveryEvidence
    """Checks registry for file capability indicators using both executable name and application name."""
    if platform.system() != "Windows":
        return CapabilityResult.UNKNOWN, None, []
        
    exe_name_lower = exe_name.lower()
    
    # 1. Check HKCR\Applications\{exe_name} for explicit NoOpenWith
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, f"Applications\\{exe_name}") as app_key:
            try:
                winreg.QueryValueEx(app_key, "NoOpenWith")
                return CapabilityResult.UNSUPPORTED, None, []
            except OSError:
                pass
    except OSError:
        pass
        
    # 2. Check all gathered file association commands
    all_evidence = _get_all_registry_file_evidence()
    matched_evidence = []
    first_cmd = None
    seen_assocs = set()
    
    for ev in all_evidence:
        cmd = ev.metadata.get("command", "")
        if _matches_application_executable(cmd, exe_name, exe_path):
            ext = ev.metadata.get("extension", "")
            progid = ev.metadata.get("progid", "")
            source = ev.metadata.get("source_registry") or ev.source or ""
            verb = ev.metadata.get("shell_verb", "open")
            exe = ev.metadata.get("executable") or extract_executable_from_command(cmd) or ""
            key = (
                (app_id or "").strip().lower(),
                (ext or "").strip().lower(),
                (progid or "").strip().lower(),
                (verb or "open").strip().lower(),
                cmd.strip(),
                (exe or "").strip().lower(),
                (source or "").strip().lower()
            )
            if key not in seen_assocs:
                seen_assocs.add(key)
                metadata = dict(ev.metadata)
                if app_id:
                    metadata["application_id"] = app_id
                tagged_ev = DiscoveryEvidence(
                    source=source or ev.source,
                    type=ev.type,
                    value=ev.value,
                    reliability=ev.reliability,
                    explanation=ev.explanation,
                    metadata=metadata
                )
                matched_evidence.append(tagged_ev)
                if not first_cmd and ext != "* (Application Registration)":
                    first_cmd = cmd
                elif not first_cmd:
                    first_cmd = cmd
            
    # 3. Check HKCU\Software\Classes
    search_names = []
    if exe_name_lower and exe_name_lower.endswith(".exe"):
        search_names.append(exe_name_lower[:-4])
        
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Classes") as hkcu_classes:
            for name in search_names:
                try:
                    with winreg.OpenKey(hkcu_classes, f"{name}\\shell\\open\\command") as cmd_key:
                        cmd, _ = winreg.QueryValueEx(cmd_key, "")
                        if cmd and isinstance(cmd, str):
                            ext = "* (HKCU Class)"
                            source = f"HKCU\\Software\\Classes\\{name}\\shell\\open\\command"
                            exe = extract_executable_from_command(cmd) or ""
                            key = (
                                (app_id or "").strip().lower(),
                                ext.strip().lower(),
                                name.strip().lower(),
                                "open",
                                cmd.strip(),
                                exe.strip().lower(),
                                source.strip().lower()
                            )
                            if key not in seen_assocs:
                                seen_assocs.add(key)
                                ev = DiscoveryEvidence(
                                    source=source,
                                    type="TARGET_SUPPORT",
                                    value="FILE",
                                    reliability=1.0,
                                    explanation="HKCU Class association found",
                                    metadata={
                                        "extension": ext,
                                        "progid": name,
                                        "command": cmd,
                                        "executable": exe,
                                        "source_registry": source,
                                        "shell_verb": "open",
                                        "application_id": app_id
                                    }
                                )
                                matched_evidence.append(ev)
                                if not first_cmd:
                                    first_cmd = cmd
                except OSError:
                    pass
    except OSError:
        pass

    if matched_evidence:
        return CapabilityResult.SUPPORTED, first_cmd, matched_evidence

    return CapabilityResult.UNKNOWN, None, []

def _check_registry_folder_capability(
    exe_name: str, exe_path: str, app_id: Optional[str] = None
) -> tuple[CapabilityResult, Optional[str], List['DiscoveryEvidence']]:
    from app.domain.application import DiscoveryEvidence
    """Checks HKCR\\Directory\\shell and Background\\shell for folder handlers."""
    if platform.system() != "Windows":
        return CapabilityResult.UNKNOWN, None, []
        
    locations = [
        (winreg.HKEY_CLASSES_ROOT, r"Directory\shell"),
        (winreg.HKEY_CLASSES_ROOT, r"Directory\Background\shell"),
        (winreg.HKEY_CLASSES_ROOT, r"Folder\shell"),
        (winreg.HKEY_CURRENT_USER, r"Software\Classes\Directory\shell"),
        (winreg.HKEY_CURRENT_USER, r"Software\Classes\Directory\Background\shell")
    ]
    
    matched_evidence = []
    first_cmd = None
    seen_handlers = set()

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
                                if _matches_application_executable(cmd, exe_name, exe_path):
                                    source = f"{loc}\\{sub_name}\\command"
                                    exe = extract_executable_from_command(cmd) or ""
                                    key = (
                                        (app_id or "").strip().lower(),
                                        sub_name.strip().lower(),
                                        cmd.strip(),
                                        exe.strip().lower(),
                                        source.strip().lower()
                                    )
                                    if key not in seen_handlers:
                                        seen_handlers.add(key)
                                        if not first_cmd:
                                            first_cmd = cmd
                                        ev = DiscoveryEvidence(
                                            source=source,
                                            type="TARGET_SUPPORT",
                                            value="FOLDER",
                                            reliability=1.0,
                                            explanation=f"Folder shell integration found ({sub_name})",
                                            metadata={
                                                "extension": "* (Folder)",
                                                "progid": f"FolderShell_{sub_name}",
                                                "command": cmd,
                                                "executable": exe,
                                                "source_registry": source,
                                                "shell_verb": sub_name,
                                                "application_id": app_id
                                            }
                                        )
                                        matched_evidence.append(ev)
                    except OSError:
                        pass
        except OSError:
            pass

    if matched_evidence:
        return CapabilityResult.SUPPORTED, first_cmd, matched_evidence
            
    return CapabilityResult.UNKNOWN, None, []

def evaluate_capabilities(
    executable_path: str, classification: str, display_name: str = "", app_id: Optional[str] = None
) -> CapabilityProfile:
    """
    Evaluates capabilities by checking registry evidence and reliable application-specific heuristics.
    """
    from app.domain.application import ApplicationClassification, FileAssociationEvidence, FolderHandlerEvidence
    profile = CapabilityProfile()
    
    if classification != ApplicationClassification.USER_APPLICATION.value:
        # System utilities/installers are typically not meant for arbitrary project targets in Aegis
        profile.open_file = CapabilityResult.UNSUPPORTED
        profile.open_folder = CapabilityResult.UNSUPPORTED
        return profile
        
    if not executable_path:
        return profile
        
    exe_name = os.path.basename(executable_path)
    exe_name_lower = exe_name.lower()
    
    # 1. Gather Registry Evidence
    profile.open_file, profile.file_template, file_evidence = _check_registry_file_capability(
        exe_name, executable_path, app_id=app_id
    )
    profile.open_folder, profile.folder_template, folder_evidence = _check_registry_folder_capability(
        exe_name, executable_path, app_id=app_id
    )
    
    profile.os_evidence.extend(file_evidence)
    profile.os_evidence.extend(folder_evidence)

    # Structured Windows application evidence
    profile.file_associations = [
        FileAssociationEvidence(
            application_id=app_id or ev.metadata.get("application_id"),
            extension=ev.metadata.get("extension", ""),
            prog_id=ev.metadata.get("progid"),
            command=ev.metadata.get("command", ""),
            executable=ev.metadata.get("executable") or extract_executable_from_command(ev.metadata.get("command", "")),
            source=ev.metadata.get("source_registry", "OS_REGISTRY"),
            verb=ev.metadata.get("shell_verb", "open"),
            reliability=ev.reliability
        )
        for ev in file_evidence
    ]

    profile.folder_handlers = [
        FolderHandlerEvidence(
            application_id=app_id or ev.metadata.get("application_id"),
            verb=ev.metadata.get("shell_verb", "open"),
            command=ev.metadata.get("command", ""),
            executable=ev.metadata.get("executable") or extract_executable_from_command(ev.metadata.get("command", "")),
            source=ev.metadata.get("source_registry", "OS_REGISTRY"),
            reliability=ev.reliability
        )
        for ev in folder_evidence
    ]
    
    # Simple check for URL protocol handlers
    if platform.system() == "Windows":
        try:
            # Many apps register a ProgID or URL Protocol matching their name
            app_name_lower = display_name.lower().replace(" ", "")
            if app_name_lower:
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, app_name_lower) as key:
                    winreg.QueryValueEx(key, "URL Protocol")
                    profile.open_url = CapabilityResult.SUPPORTED
        except OSError:
            pass
    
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

