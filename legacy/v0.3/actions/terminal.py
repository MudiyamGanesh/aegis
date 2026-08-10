import os
import shutil
import subprocess
import time
from pathlib import Path

from actions.base_action import BaseAction
from core.action_result import ActionResult
from core.exceptions import ValidationError
from core.execution_context import ExecutionContext


class TerminalAction(BaseAction):
    """
    Launches a terminal window (Windows Terminal wt.exe with fallback to powershell.exe).
    """

    def _find_wt(self) -> str | None:
        """
        Attempts to find Windows Terminal wt.exe.
        """
        path = shutil.which("wt")
        if path:
            return path
            
        user_profile = os.environ.get("USERPROFILE", "C:/Users/home")
        wt_path = Path(user_profile) / "AppData/Local/Microsoft/WindowsApps/wt.exe"
        if wt_path.exists():
            return str(wt_path)
        return None

    def validate(self) -> None:
        path = self.parameters.get("path")
        if path and not Path(path).is_dir():
            raise ValidationError(
                f"Terminal startup directory does not exist: {path}"
            )

    def execute(self, context: ExecutionContext) -> ActionResult:
        start_time = time.perf_counter()
        path = self.parameters.get("path")
        profile = self.parameters.get("profile")
        
        wt_bin = self._find_wt()
        
        try:
            if wt_bin:
                cmd = [wt_bin]
                if profile:
                    cmd.extend(["-p", profile])
                if path:
                    cmd.extend(["-d", str(Path(path).resolve())])
                
                subprocess.Popen(
                    cmd,
                    creationflags=subprocess.CREATE_NEW_CONSOLE,
                    close_fds=True
                )
                msg = f"Launched Windows Terminal with profile={profile} in path={path}"
            else:
                # Fallback to PowerShell
                cmd = ["powershell.exe", "-NoExit"]
                cwd = str(Path(path).resolve()) if path else None
                subprocess.Popen(
                    cmd,
                    cwd=cwd,
                    creationflags=subprocess.CREATE_NEW_CONSOLE,
                    close_fds=True
                )
                msg = f"Windows Terminal not found. Fell back to powershell.exe in path={path}"
                
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=True,
                message=msg,
                duration=duration
            )
        except Exception as e:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message=f"Failed to launch terminal: {str(e)}",
                duration=duration
            )
