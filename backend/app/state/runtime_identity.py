import os
import sys
import ctypes
import re
import urllib.parse
from typing import Optional, List, Dict, Any, Tuple, Callable
import psutil

from app.domain.context import (
    Context,
    ContextType,
    ContextIdentity,
    canonicalize_windows_path,
    canonicalize_url,
    resolve_context_identity
)
from app.domain.runtime_state import ContextRuntimeStatus, ContextRuntimeState
from app.domain.application import (
    ApplicationProfile,
    ApplicationIdentity,
    ApplicationArchitecture,
    DiscoveryEvidence
)
from app.discovery.capabilities import _matches_application_executable


def _default_process_provider() -> List[Dict[str, Any]]:
    """Gathers running processes with exe and cmdline using psutil."""
    procs = []
    try:
        for proc in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
            try:
                info = proc.info
                procs.append({
                    "pid": info.get("pid"),
                    "name": info.get("name") or "",
                    "exe": info.get("exe") or "",
                    "cmdline": info.get("cmdline") or []
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
    except Exception:
        pass
    return procs


def _default_window_provider() -> List[Tuple[int, str, Optional[int]]]:
    """
    Enumerates visible top-level Windows windows.
    Returns list of (hwnd, window_title, pid).
    """
    windows = []
    if sys.platform != "win32":
        return windows

    try:
        user32 = ctypes.windll.user32
        EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def callback(hwnd, lParam):
            if user32.IsWindowVisible(hwnd):
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buff = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buff, length + 1)
                    pid = ctypes.c_ulong()
                    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                    windows.append((hwnd, buff.value, pid.value))
            return True

        user32.EnumWindows(EnumWindowsProc(callback), 0)
    except Exception:
        pass
    return windows


def _extract_browser_profile(cmdline: List[str], window_title: Optional[str] = None) -> Optional[str]:
    """
    Extracts browser profile name/directory from command line arguments or window title.
    Returns None if profile cannot be reliably observed.
    """
    # 1. Inspect cmdline for Chromium --profile-directory
    for idx, arg in enumerate(cmdline):
        if arg.startswith("--profile-directory="):
            val = arg.split("=", 1)[1].strip('"').strip("'")
            if val:
                return val
        elif arg == "--profile-directory" and idx + 1 < len(cmdline):
            val = cmdline[idx + 1].strip('"').strip("'")
            if val:
                return val
        elif arg.startswith("-profile=") or arg.startswith("-P="):
            val = arg.split("=", 1)[1].strip('"').strip("'")
            if val:
                return val
        elif arg in ("-profile", "-P") and idx + 1 < len(cmdline):
            val = cmdline[idx + 1].strip('"').strip("'")
            if val:
                return val

    # 2. Inspect window title if formatted with profile e.g. "Work - Google Chrome" or "... (Work) - Google Chrome"
    if window_title:
        match_paren = re.search(r"\(([^)]+)\)\s*-\s*(?:Google Chrome|Microsoft Edge|Brave|Chromium|Firefox)", window_title, re.IGNORECASE)
        if match_paren:
            return match_paren.group(1).strip()

        match_bracket = re.search(r"\[([^\]]+)\]\s*-\s*(?:Google Chrome|Microsoft Edge|Brave|Chromium|Firefox)", window_title, re.IGNORECASE)
        if match_bracket:
            return match_bracket.group(1).strip()

    return None


def _extract_browser_group(cmdline: List[str], window_title: Optional[str] = None) -> Optional[str]:
    """
    Extracts browser group from command line or window title.
    Returns None if group cannot be reliably observed.
    """
    for idx, arg in enumerate(cmdline):
        if arg.startswith("--group="):
            return arg.split("=", 1)[1].strip('"').strip("'")
        elif arg == "--group" and idx + 1 < len(cmdline):
            return cmdline[idx + 1].strip('"').strip("'")

    if window_title:
        # Check for window title starting with group e.g. "Dev Tabs - Google Chrome"
        parts = [p.strip() for p in window_title.split(" - ") if p.strip()]
        if len(parts) >= 2:
            candidate = parts[0]
            if not _is_generic_browser_title(candidate):
                return candidate
        match_bracket = re.search(r"\[([^\]]+)\]", window_title)
        if match_bracket:
            return match_bracket.group(1).strip()

    return None


def _is_generic_browser_title(title: str) -> bool:
    """Checks if a browser window title or segment is generic/uninformative."""
    norm = title.strip().lower()
    return norm in (
        "google chrome", "chrome", "microsoft edge", "edge", "brave", "firefox", "chromium",
        "new tab", "untitled", "about:blank", "settings", "extensions", "history"
    )


class RuntimeIdentityDetector:
    """
    Determines whether an application's currently observed runtime state corresponds
    to its configured Context bundle using structured Windows evidence.
    """

    def __init__(
        self,
        process_provider: Optional[Callable[[], List[Dict[str, Any]]]] = None,
        window_provider: Optional[Callable[[], List[Tuple[int, str, Optional[int]]]]] = None
    ):
        self._process_provider = process_provider or _default_process_provider
        self._window_provider = window_provider or _default_window_provider

    def _extract_app_info(
        self,
        application: Any
    ) -> Tuple[str, str, str, ApplicationArchitecture]:
        """
        Extracts executable_path, display_name, app_id, and architecture from application parameter.
        """
        executable_path = ""
        display_name = ""
        app_id = ""
        architecture = ApplicationArchitecture.UNKNOWN

        if hasattr(application, "identity"):
            executable_path = getattr(application.identity, "executable_path", "")
            display_name = getattr(application.identity, "display_name", "")
            app_id = getattr(application.identity, "id", "")
            architecture = getattr(application, "architecture", ApplicationArchitecture.UNKNOWN)
        elif hasattr(application, "executable_path"):
            executable_path = getattr(application, "executable_path", "")
            display_name = getattr(application, "display_name", "")
            app_id = getattr(application, "id", "")
        elif isinstance(application, dict):
            executable_path = application.get("executable_path") or application.get("executable") or ""
            display_name = application.get("display_name") or application.get("name") or ""
            app_id = application.get("id") or application.get("app_id") or ""
            arch_val = application.get("architecture")
            if arch_val:
                try:
                    architecture = ApplicationArchitecture(arch_val)
                except ValueError:
                    pass
        elif isinstance(application, str):
            if "\\" in application or "/" in application or application.endswith(".exe"):
                executable_path = application
                display_name = os.path.splitext(os.path.basename(application))[0]
            else:
                app_id = application
                from app.storage.registry import app_registry
                rec = app_registry.get(app_id)
                if rec:
                    executable_path = rec.identity.executable_path
                    display_name = rec.identity.display_name
                    architecture = rec.architecture

        return executable_path, display_name, app_id, architecture

    def evaluate_runtime_state(
        self,
        application: Any,
        context: Optional[Context] = None,
        extra_processes: Optional[List[Dict[str, Any]]] = None
    ) -> ContextRuntimeState:
        """
        Evaluates the runtime machine evidence for the given application and context.

        Returns one of:
        - APP_NOT_RUNNING
        - CONTEXT_MATCH
        - DIFFERENT_CONTEXT
        - CONTEXT_UNKNOWN
        """
        executable_path, display_name, app_id, architecture = self._extract_app_info(application)

        configured_identity = context.canonical_id if context else None

        # 1. Collect running processes matching application executable
        all_procs = self._process_provider()
        if extra_processes:
            # Verified tracked processes take precedence over system scans
            extra_pids = {ep.get("pid") for ep in extra_processes if ep.get("pid")}
            all_procs = [p for p in all_procs if p.get("pid") not in extra_pids]
            all_procs.extend(extra_processes)

        matching_procs = []
        norm_expected_exe = canonicalize_windows_path(executable_path) if executable_path else ""
        expected_basename = os.path.basename(executable_path).lower() if executable_path else ""

        for p in all_procs:
            proc_exe = p.get("exe") or ""
            proc_name = p.get("name") or ""
            proc_cmdline = p.get("cmdline") or []

            matched = False
            if norm_expected_exe and proc_exe:
                if canonicalize_windows_path(proc_exe) == norm_expected_exe:
                    matched = True

            if not matched and expected_basename:
                if proc_name.lower() == expected_basename or os.path.basename(proc_exe).lower() == expected_basename:
                    matched = True

            if not matched and executable_path and proc_cmdline:
                cmd_str = " ".join(proc_cmdline)
                if _matches_application_executable(cmd_str, expected_basename, executable_path):
                    matched = True

            if matched:
                matching_procs.append(p)

        # If no running processes match the application -> APP_NOT_RUNNING
        if not matching_procs:
            return ContextRuntimeState.app_not_running(
                configured_identity=configured_identity,
                details={"executable": executable_path, "display_name": display_name}
            )

        # Application IS running
        # If no context was configured (application-only resource)
        if context is None:
            matched_cmdline = matching_procs[0].get("cmdline") if matching_procs else []
            return ContextRuntimeState.context_match(
                configured_identity="application_only",
                observed_cmdline=matched_cmdline,
                evidence=[
                    DiscoveryEvidence(
                        source="WINDOWS_PROCESS",
                        type="APPLICATION_RUNNING",
                        value="APPLICATION_ONLY",
                        reliability=1.0,
                        explanation="Application process is running without target context requirement."
                    )
                ],
                details={"matching_pids": [p.get("pid") for p in matching_procs]}
            )

        # Evaluate Context evidence
        matched_pids = {p.get("pid") for p in matching_procs if p.get("pid")}

        # 2. Collect visible window titles for matching processes
        all_windows = self._window_provider()
        app_windows = []
        for hwnd, title, pid in all_windows:
            if not title or not title.strip():
                continue
            # If PID matches, or window title contains the app display name or app basename
            if pid and pid in matched_pids:
                app_windows.append((hwnd, title.strip(), pid))
            elif display_name and display_name.lower() in title.lower():
                app_windows.append((hwnd, title.strip(), pid))
            elif expected_basename and os.path.splitext(expected_basename)[0] in title.lower():
                app_windows.append((hwnd, title.strip(), pid))

        # Check Context-specific evidence
        return self._evaluate_context_evidence(
            context=context,
            matching_procs=matching_procs,
            app_windows=app_windows,
            display_name=display_name,
            architecture=architecture
        )

    def _evaluate_context_evidence(
        self,
        context: Context,
        matching_procs: List[Dict[str, Any]],
        app_windows: List[Tuple[int, str, Optional[int]]],
        display_name: str,
        architecture: ApplicationArchitecture
    ) -> ContextRuntimeState:
        """
        Evaluates command line arguments and window titles against configured context.
        """
        configured_identity = context.canonical_id
        ctype = context.context_type

        collected_evidence: List[DiscoveryEvidence] = []
        different_candidates: List[str] = []
        observed_titles = [t for _, t, _ in app_windows]

        # -------------------------------------------------------------
        # 1. FILE / FOLDER Context Evaluation
        # -------------------------------------------------------------
        if ctype in (ContextType.FILE_FOLDER, ContextType.FILE, ContextType.FOLDER) and context.path:
            norm_target = canonicalize_windows_path(context.path, context.is_folder)
            target_base = os.path.basename(context.path.strip('"')).lower()

            for proc in matching_procs:
                cmdline = proc.get("cmdline") or []
                proc_exe_canon = canonicalize_windows_path(proc.get("exe") or "")

                for idx, arg in enumerate(cmdline):
                    arg_clean = arg.strip('"').strip("'")
                    if not arg_clean or idx == 0 or arg_clean.lower().endswith(".exe"):
                        continue
                    arg_norm = canonicalize_windows_path(arg_clean)
                    if arg_norm == norm_target:
                        collected_evidence.append(
                            DiscoveryEvidence(
                                source="PROCESS_CMDLINE",
                                type="CONTEXT_EVIDENCE",
                                value=configured_identity,
                                reliability=1.0,
                                explanation=f"Target path '{norm_target}' matched process command line argument."
                            )
                        )
                        return ContextRuntimeState.context_match(
                            configured_identity=configured_identity,
                            observed_cmdline=cmdline,
                            evidence=collected_evidence,
                            details={"matched_arg": arg, "pid": proc.get("pid")}
                        )
                    elif (os.path.isabs(arg_clean) or ":\\" in arg_clean or ":/" in arg_clean) and arg_norm != norm_target:
                        if arg_norm != proc_exe_canon:
                            different_candidates.append(arg_clean)

            for hwnd, title, pid in app_windows:
                title_lower = title.lower()
                if norm_target in title_lower or context.path.lower() in title_lower:
                    collected_evidence.append(
                        DiscoveryEvidence(
                            source="WINDOW_TITLE",
                            type="CONTEXT_EVIDENCE",
                            value=configured_identity,
                            reliability=0.9,
                            explanation=f"Full target path found in window title '{title}'."
                        )
                    )
                    return ContextRuntimeState.context_match(
                        configured_identity=configured_identity,
                        observed_title=title,
                        evidence=collected_evidence,
                        details={"hwnd": hwnd, "pid": pid}
                    )

                if target_base and re.search(rf"\b{re.escape(target_base)}\b", title_lower):
                    collected_evidence.append(
                        DiscoveryEvidence(
                            source="WINDOW_TITLE",
                            type="CONTEXT_EVIDENCE",
                            value=configured_identity,
                            reliability=0.8,
                            explanation=f"Target name '{target_base}' matched in window title '{title}'."
                        )
                    )
                    return ContextRuntimeState.context_match(
                        configured_identity=configured_identity,
                        observed_title=title,
                        evidence=collected_evidence,
                        details={"hwnd": hwnd, "pid": pid}
                    )

                if " - " in title:
                    prefix = title.split(" - ")[0].strip()
                    if prefix and prefix.lower() != target_base and prefix.lower() != display_name.lower():
                        if prefix.lower() not in ("welcome", "untitled", "get started", "settings", "start page"):
                            different_candidates.append(prefix)

        # -------------------------------------------------------------
        # 2. VAULT Context Evaluation
        # -------------------------------------------------------------
        elif ctype == ContextType.VAULT:
            vault_name = context.vault_name
            if not vault_name and context.path:
                vault_name = os.path.basename(context.path.strip('"'))
            vault_name_lower = (vault_name or "").strip().lower()

            norm_vault_path = canonicalize_windows_path(context.path, is_folder=True) if context.path else ""

            # Check cmdline for vault path or name
            for proc in matching_procs:
                cmdline = proc.get("cmdline") or []
                for idx, arg in enumerate(cmdline):
                    if idx == 0:
                        continue
                    arg_clean = arg.strip('"').strip("'")
                    arg_norm = canonicalize_windows_path(arg_clean)
                    if norm_vault_path and arg_norm == norm_vault_path:
                        collected_evidence.append(
                            DiscoveryEvidence(
                                source="PROCESS_CMDLINE",
                                type="CONTEXT_EVIDENCE",
                                value=configured_identity,
                                reliability=1.0,
                                explanation=f"Vault path '{norm_vault_path}' matched in command line."
                            )
                        )
                        return ContextRuntimeState.context_match(
                            configured_identity=configured_identity,
                            observed_cmdline=cmdline,
                            evidence=collected_evidence
                        )
                    elif vault_name_lower and vault_name_lower in arg.lower():
                        collected_evidence.append(
                            DiscoveryEvidence(
                                source="PROCESS_CMDLINE",
                                type="CONTEXT_EVIDENCE",
                                value=configured_identity,
                                reliability=0.9,
                                explanation=f"Vault name '{vault_name}' matched in command line."
                            )
                        )
                        return ContextRuntimeState.context_match(
                            configured_identity=configured_identity,
                            observed_cmdline=cmdline,
                            evidence=collected_evidence
                        )

            # Check window title for vault name
            for hwnd, title, pid in app_windows:
                title_lower = title.lower()
                if vault_name_lower and re.search(rf"\b{re.escape(vault_name_lower)}\b", title_lower):
                    collected_evidence.append(
                        DiscoveryEvidence(
                            source="WINDOW_TITLE",
                            type="CONTEXT_EVIDENCE",
                            value=configured_identity,
                            reliability=0.9,
                            explanation=f"Vault name '{vault_name}' matched in window title '{title}'."
                        )
                    )
                    return ContextRuntimeState.context_match(
                        configured_identity=configured_identity,
                        observed_title=title,
                        evidence=collected_evidence
                    )
                elif " - " in title and "obsidian" in title_lower:
                    diff_vault = title.split(" - ")[0].strip()
                    if diff_vault.lower() != vault_name_lower:
                        different_candidates.append(diff_vault)

        # -------------------------------------------------------------
        # 3. VIRTUAL MACHINE Context Evaluation
        # -------------------------------------------------------------
        elif ctype == ContextType.VIRTUAL_MACHINE and context.vm_name:
            norm_vm = context.vm_name.strip().lower()
            for proc in matching_procs:
                cmdline = proc.get("cmdline") or []
                for idx, arg in enumerate(cmdline):
                    if idx == 0:
                        continue
                    if arg.strip().lower() == norm_vm:
                        collected_evidence.append(
                            DiscoveryEvidence(
                                source="PROCESS_CMDLINE",
                                type="CONTEXT_EVIDENCE",
                                value=configured_identity,
                                reliability=1.0,
                                explanation=f"Target VM '{norm_vm}' matched command line argument."
                            )
                        )
                        return ContextRuntimeState.context_match(
                            configured_identity=configured_identity,
                            observed_cmdline=cmdline,
                            evidence=collected_evidence
                        )

            for hwnd, title, pid in app_windows:
                title_lower = title.lower()
                if norm_vm in title_lower:
                    collected_evidence.append(
                        DiscoveryEvidence(
                            source="WINDOW_TITLE",
                            type="CONTEXT_EVIDENCE",
                            value=configured_identity,
                            reliability=0.9,
                            explanation=f"VM name '{norm_vm}' matched in window title '{title}'."
                        )
                    )
                    return ContextRuntimeState.context_match(
                        configured_identity=configured_identity,
                        observed_title=title,
                        evidence=collected_evidence
                    )
                if "[running]" in title_lower or "oracle vm virtualbox" in title_lower:
                    vm_match = re.search(r"^(.*?)\s*\[Running\]", title, re.IGNORECASE)
                    if vm_match:
                        diff_vm = vm_match.group(1).strip()
                        if diff_vm.lower() != norm_vm:
                            different_candidates.append(diff_vm)

        # -------------------------------------------------------------
        # 4. BROWSER + WEBSITE Context Evaluation
        # -------------------------------------------------------------
        elif ctype in (ContextType.WEBSITE, ContextType.BROWSER_WEBSITE) and context.url:
            canon_target_url = canonicalize_url(context.url)
            parsed = urllib.parse.urlparse(context.url if "://" in context.url else f"https://{context.url}")
            host = (parsed.netloc or "").lower().split(":")[0]
            path = (parsed.path or "").strip("/")
            domain_name = ""
            if host:
                parts = host.split(".")
                domain_name = parts[-2] if len(parts) >= 2 else parts[0]

            def _url_matches_title(t: str) -> bool:
                t_lower = t.lower()
                if not t_lower or _is_generic_browser_title(t_lower):
                    return False
                if host and host in t_lower:
                    return True
                if path and len(path) > 2 and path.lower() in t_lower:
                    return True
                if domain_name and domain_name not in ("www", "com", "org", "net", "io", "app", "dev"):
                    for p in t.split(" - "):
                        if not _is_generic_browser_title(p):
                            if re.search(rf"\b{re.escape(domain_name)}\b", p.lower()):
                                return True
                return False

            for proc in matching_procs:
                cmdline = proc.get("cmdline") or []
                for idx, arg in enumerate(cmdline):
                    if idx == 0:
                        continue
                    if canonicalize_url(arg) == canon_target_url or context.url.lower() in arg.lower():
                        collected_evidence.append(
                            DiscoveryEvidence(
                                source="PROCESS_CMDLINE",
                                type="CONTEXT_EVIDENCE",
                                value=configured_identity,
                                reliability=1.0,
                                explanation=f"Target URL '{canon_target_url}' matched command line argument."
                            )
                        )
                        return ContextRuntimeState.context_match(
                            configured_identity=configured_identity,
                            observed_cmdline=cmdline,
                            evidence=collected_evidence
                        )
                    elif re.match(r"^https?://", arg, re.IGNORECASE) and canonicalize_url(arg) != canon_target_url:
                        different_candidates.append(arg)

            for hwnd, title, pid in app_windows:
                if _url_matches_title(title):
                    collected_evidence.append(
                        DiscoveryEvidence(
                            source="WINDOW_TITLE",
                            type="CONTEXT_EVIDENCE",
                            value=configured_identity,
                            reliability=0.8,
                            explanation=f"URL/website matched window title '{title}'."
                        )
                    )
                    return ContextRuntimeState.context_match(
                        configured_identity=configured_identity,
                        observed_title=title,
                        evidence=collected_evidence
                    )
                # If window title shows another specific website domain
                for part in title.split(" - "):
                    if "." in part and not _is_generic_browser_title(part):
                        part_clean = part.strip().lower()
                        if host and host not in part_clean:
                            different_candidates.append(f"website:{part_clean}")

        # -------------------------------------------------------------
        # 5. BROWSER + PROFILE + WEBSITE Context Evaluation
        # -------------------------------------------------------------
        elif ctype == ContextType.BROWSER_PROFILE_WEBSITE and context.url and context.profile:
            canon_target_url = canonicalize_url(context.url)
            parsed = urllib.parse.urlparse(context.url if "://" in context.url else f"https://{context.url}")
            host = (parsed.netloc or "").lower().split(":")[0]
            path = (parsed.path or "").strip("/")
            domain_name = ""
            if host:
                parts = host.split(".")
                domain_name = parts[-2] if len(parts) >= 2 else parts[0]

            def _url_matches_title_prof(t: str) -> bool:
                t_lower = t.lower()
                if not t_lower or _is_generic_browser_title(t_lower):
                    return False
                if host and host in t_lower:
                    return True
                if path and len(path) > 2 and path.lower() in t_lower:
                    return True
                if domain_name and domain_name not in ("www", "com", "org", "net", "io", "app", "dev"):
                    for p in t.split(" - "):
                        if not _is_generic_browser_title(p):
                            if re.search(rf"\b{re.escape(domain_name)}\b", p.lower()):
                                return True
                return False

            configured_profile = context.profile.strip().lower()

            # Rule: Do not claim a profile match from URL/title evidence alone
            # when the profile cannot be reliably observed.
            profile_observed = False
            profile_matched = False

            # Inspect cmdline and titles for profile
            for proc in matching_procs:
                cmdline = proc.get("cmdline") or []
                obs_prof = _extract_browser_profile(cmdline)
                if obs_prof:
                    profile_observed = True
                    if obs_prof.strip().lower() == configured_profile:
                        profile_matched = True
                    else:
                        different_candidates.append(f"profile:{obs_prof}")

            for hwnd, title, pid in app_windows:
                obs_prof = _extract_browser_profile([], title)
                if obs_prof:
                    profile_observed = True
                    if obs_prof.strip().lower() == configured_profile:
                        profile_matched = True
                    else:
                        different_candidates.append(f"profile:{obs_prof}")

            # If profile was reliably observed to match, now check URL
            if profile_matched:
                url_matched = False
                for proc in matching_procs:
                    cmdline = proc.get("cmdline") or []
                    for idx, arg in enumerate(cmdline):
                        if idx == 0:
                            continue
                        if canonicalize_url(arg) == canon_target_url or context.url.lower() in arg.lower():
                            url_matched = True
                            break
                    if url_matched:
                        break

                if not url_matched:
                    for hwnd, title, pid in app_windows:
                        if _url_matches_title_prof(title):
                            url_matched = True
                            break

                if url_matched:
                    collected_evidence.append(
                        DiscoveryEvidence(
                            source="BROWSER_EVIDENCE",
                            type="CONTEXT_EVIDENCE",
                            value=configured_identity,
                            reliability=1.0,
                            explanation=f"Profile '{context.profile}' and URL '{canon_target_url}' both matched."
                        )
                    )
                    return ContextRuntimeState.context_match(
                        configured_identity=configured_identity,
                        observed_title=observed_titles[0] if observed_titles else None,
                        evidence=collected_evidence
                    )

        # -------------------------------------------------------------
        # 6. BROWSER + PROFILE + GROUP Context Evaluation
        # -------------------------------------------------------------
        elif ctype == ContextType.BROWSER_PROFILE_GROUP and context.group:
            configured_group = context.group.strip().lower()
            configured_profile = (context.profile or "").strip().lower()

            # Rule: Do not claim a group match unless runtime evidence can actually establish the configured group.
            group_observed = False
            group_matched = False

            for proc in matching_procs:
                cmdline = proc.get("cmdline") or []
                obs_group = _extract_browser_group(cmdline)
                if obs_group:
                    group_observed = True
                    if obs_group.strip().lower() == configured_group:
                        group_matched = True
                    else:
                        different_candidates.append(f"group:{obs_group}")

            for hwnd, title, pid in app_windows:
                obs_group = _extract_browser_group([], title)
                if obs_group:
                    group_observed = True
                    if obs_group.strip().lower() == configured_group:
                        group_matched = True
                    else:
                        different_candidates.append(f"group:{obs_group}")

            if group_matched:
                # Check profile if configured
                prof_mismatch = False
                if configured_profile:
                    for proc in matching_procs:
                        obs_prof = _extract_browser_profile(proc.get("cmdline", []))
                        if obs_prof and obs_prof.strip().lower() != configured_profile:
                            prof_mismatch = True
                            different_candidates.append(f"profile:{obs_prof}")
                    for hwnd, title, pid in app_windows:
                        obs_prof = _extract_browser_profile([], title)
                        if obs_prof and obs_prof.strip().lower() != configured_profile:
                            prof_mismatch = True
                            different_candidates.append(f"profile:{obs_prof}")

                if not prof_mismatch:
                    collected_evidence.append(
                        DiscoveryEvidence(
                            source="BROWSER_EVIDENCE",
                            type="CONTEXT_EVIDENCE",
                            value=configured_identity,
                            reliability=1.0,
                            explanation=f"Group '{context.group}' reliably matched."
                        )
                    )
                    return ContextRuntimeState.context_match(
                        configured_identity=configured_identity,
                        observed_title=observed_titles[0] if observed_titles else None,
                        evidence=collected_evidence
                    )

        # -------------------------------------------------------------
        # 7. DOCUMENT(S) Context Evaluation
        # -------------------------------------------------------------
        elif ctype == ContextType.DOCUMENTS:
            docs = context.documents or ([context.path] if context.path else [])
            for doc in docs:
                doc_base = os.path.basename(doc).strip().lower()
                if doc_base:
                    for hwnd, title, pid in app_windows:
                        if doc_base in title.lower():
                            collected_evidence.append(
                                DiscoveryEvidence(
                                    source="WINDOW_TITLE",
                                    type="CONTEXT_EVIDENCE",
                                    value=configured_identity,
                                    reliability=0.85,
                                    explanation=f"Document '{doc_base}' matched in window title '{title}'."
                                )
                            )
                            return ContextRuntimeState.context_match(
                                configured_identity=configured_identity,
                                observed_title=title,
                                evidence=collected_evidence
                            )

        # -------------------------------------------------------------
        # 8. DIFFERENT_CONTEXT Evaluation
        # -------------------------------------------------------------
        if different_candidates:
            observed_diff = different_candidates[0]
            collected_evidence.append(
                DiscoveryEvidence(
                    source="OBSERVED_EVIDENCE",
                    type="DIFFERENT_CONTEXT",
                    value=observed_diff,
                    reliability=0.8,
                    explanation=f"Application is active with a different context: '{observed_diff}'."
                )
            )
            return ContextRuntimeState.different_context(
                configured_identity=configured_identity,
                observed_identity=observed_diff,
                observed_title=observed_titles[0] if observed_titles else None,
                evidence=collected_evidence,
                details={"different_candidates": different_candidates}
            )

        # -------------------------------------------------------------
        # 9. CONTEXT_UNKNOWN Evaluation
        # -------------------------------------------------------------
        # Process is running, but Windows evidence does NOT confirm or refute the context.
        # CRITICAL: Must NEVER be treated as APP_NOT_RUNNING or CONTEXT_MATCH.
        return ContextRuntimeState.context_unknown(
            configured_identity=configured_identity,
            observed_title=observed_titles[0] if observed_titles else None,
            details={
                "matching_pids": [p.get("pid") for p in matching_procs],
                "windows_checked": len(app_windows)
            }
        )
