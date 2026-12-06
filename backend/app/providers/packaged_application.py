import os
import subprocess
import ctypes
from app.domain.resource import Resource
from app.domain.state import DesiredState, CurrentState
from app.providers.base import BaseProvider


def _get_window_titles():
    """Returns a list of visible window titles using ctypes."""
    titles = []
    
    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int))
    
    def callback(hwnd, lParam):
        if ctypes.windll.user32.IsWindowVisible(hwnd):
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                ctypes.windll.user32.GetWindowTextW(hwnd, buff, length + 1)
                titles.append(buff.value)
        return True

    ctypes.windll.user32.EnumWindows(EnumWindowsProc(callback), 0)
    return titles


class PackagedApplicationProvider(BaseProvider):
    """
    Provider that launches and tracks a packaged Windows application (UWP/PWA).
    Because these applications often launch via a shell handler (shell:AppsFolder)
    that doesn't return a long-lived PID, this provider detects state by matching
    the application's display name against active window titles.
    """

    async def validate(self, resource: Resource) -> None:
        """Validates the configuration."""
        if "executable" not in resource.config:
            raise ValueError(f"PackagedApplicationProvider requires 'executable' in config for resource {resource.id}")
        
        executable = resource.config["executable"]
        if not isinstance(executable, str) or not executable.strip():
            raise ValueError(f"'executable' must be a non-empty string for resource {resource.id}")

    async def detect(self, resource: Resource) -> str:
        """Detects if the packaged application is running via window titles or process."""
        app_name = resource.config.get("display_name", resource.name).lower()
        executable = resource.config.get("executable", "").lower()

        if "windowsterminal" in executable or app_name == "terminal":
            try:
                proc = subprocess.run(
                    ["tasklist", "/FI", "IMAGENAME eq WindowsTerminal.exe", "/NH"],
                    capture_output=True,
                    text=True,
                    timeout=3,
                )
                if "windowsterminal.exe" in proc.stdout.lower():
                    return CurrentState.RUNNING.value
            except Exception:
                pass

        titles = _get_window_titles()
        for title in titles:
            title_lower = title.lower()
            # UWP/PWA apps typically have their app name at the start of the main window title.
            # We use startswith to avoid false positives like "Aegis - Google Calendar - Google Chrome"
            if title_lower.startswith(app_name):
                return CurrentState.RUNNING.value

        return CurrentState.STOPPED.value

    async def reconcile(self, resource: Resource, current_state: str) -> bool:
        """Reconciliation decision: RUNNING vs STOPPED/ABSENT."""
        if resource.desired_state == DesiredState.RUNNING:
            return current_state != CurrentState.RUNNING.value
        elif resource.desired_state in (DesiredState.STOPPED, DesiredState.ABSENT):
            return current_state == CurrentState.RUNNING.value
            
        return current_state != resource.desired_state.value

    async def execute(self, resource: Resource) -> None:
        """Launches the packaged application using the Windows Shell."""
        executable = resource.config["executable"]
        
        try:
            # We don't need creationflags because explorer manages the UWP window
            subprocess.Popen(["explorer.exe", executable])
        except Exception as e:
            raise RuntimeError(f"Failed to launch packaged application {executable}: {e}")

    async def verify(self, resource: Resource) -> bool:
        """Verifies if the application successfully launched and is running."""
        current_state = await self.detect(resource)
        
        if resource.desired_state == DesiredState.RUNNING:
            return current_state == CurrentState.RUNNING.value
        elif resource.desired_state in (DesiredState.STOPPED, DesiredState.ABSENT):
            return current_state != CurrentState.RUNNING.value
            
        return current_state == resource.desired_state.value

    async def stop(self, resource: Resource) -> None:
        """Stopping packaged apps via generic provider is a best effort or no-op without a PID."""
        pass
