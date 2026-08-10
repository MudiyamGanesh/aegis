import os
import shutil
import subprocess
import time
from pathlib import Path

from actions.base_action import BaseAction
from core.action_result import ActionResult
from core.exceptions import ValidationError
from core.execution_context import ExecutionContext


class OpenProjectAction(BaseAction):
    """
    Opens a project directory in a specific development editor/application.
    """

    def _find_vscode(self) -> str | None:
        """
        Attempts to locate the VS Code executable.
        """
        # 1. Search PATH
        for exe in ["code", "code.cmd"]:
            path = shutil.which(exe)
            if path:
                return path

        # 2. Check default Windows installation paths
        user_profile = os.environ.get("USERPROFILE", "C:/Users/home")
        default_paths = [
            Path(user_profile) / "AppData/Local/Programs/Microsoft VS Code/Code.exe",
            Path("C:/Program Files/Microsoft VS Code/Code.exe"),
            Path("C:/Program Files (x86)/Microsoft VS Code/Code.exe"),
        ]
        for path in default_paths:
            if path.exists():
                return str(path)
        return None

    def validate(self) -> None:
        application = self.parameters.get("application")
        path = self.parameters.get("path")
        
        if not application:
            raise ValidationError(
                f"Action '{self.name}' (open_project) missing required parameter 'application'."
            )
        if not path:
            raise ValidationError(
                f"Action '{self.name}' (open_project) missing required parameter 'path'."
            )
            
        if application.lower() != "vscode":
            raise ValidationError(
                f"Action '{self.name}' (open_project) supports 'vscode' only in Version 1. Found: {application}"
            )
            
        # Check project path exists
        if not Path(path).exists():
            raise ValidationError(
                f"Project path does not exist: {path}"
            )
            
        # Check VS Code executable
        if not self._find_vscode():
            raise ValidationError(
                "Visual Studio Code (code) executable could not be discovered on this machine."
            )

    def execute(self, context: ExecutionContext) -> ActionResult:
        start_time = time.perf_counter()
        path = self.parameters["path"]
        
        vscode_bin = self._find_vscode()
        if not vscode_bin:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message="VS Code executable not found during execution.",
                duration=duration
            )
            
        try:
            # Open project in VS Code
            subprocess.Popen(
                [vscode_bin, path],
                creationflags=subprocess.CREATE_NEW_CONSOLE,
                close_fds=True
            )
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=True,
                message=f"Opened project {path} in VS Code.",
                duration=duration
            )
        except Exception as e:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message=f"Failed to open project: {str(e)}",
                duration=duration
            )
