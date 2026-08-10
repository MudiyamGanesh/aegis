import shutil
import subprocess
import time
from pathlib import Path

from actions.base_action import BaseAction
from core.action_result import ActionResult
from core.exceptions import ValidationError
from core.execution_context import ExecutionContext


class LaunchAppAction(BaseAction):
    """
    Launches an external desktop application.
    """

    def validate(self) -> None:
        path = self.parameters.get("path")
        if not path:
            raise ValidationError(
                f"Action '{self.name}' (launch_app) missing required parameter 'path'."
            )
        
        # Check if file exists directly or is discoverable via system PATH
        if not Path(path).exists() and not shutil.which(path):
            raise ValidationError(
                f"Application executable not found or not in PATH: {path}"
            )

    def execute(self, context: ExecutionContext) -> ActionResult:
        start_time = time.perf_counter()
        path = self.parameters["path"]
        arguments = self.parameters.get("arguments", [])
        
        cmd = [path]
        if isinstance(arguments, list):
            cmd.extend([str(arg) for arg in arguments])
        elif arguments:
            cmd.append(str(arguments))
            
        try:
            # Launch detached to allow Aegis to exit independently
            subprocess.Popen(
                cmd,
                creationflags=subprocess.CREATE_NEW_CONSOLE,
                close_fds=True
            )
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=True,
                message=f"Application launched: {path}",
                duration=duration
            )
        except Exception as e:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message=f"Failed to launch application: {str(e)}",
                duration=duration
            )
