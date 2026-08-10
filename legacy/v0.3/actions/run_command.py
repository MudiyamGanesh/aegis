import subprocess
import time

from actions.base_action import BaseAction
from core.action_result import ActionResult
from core.constants import DEFAULT_TIMEOUT
from core.exceptions import ValidationError
from core.execution_context import ExecutionContext


class RunCommandAction(BaseAction):
    """
    Executes a shell command synchronously and waits for completion.
    """

    def validate(self) -> None:
        command = self.parameters.get("command")
        if not command:
            raise ValidationError(
                f"Action '{self.name}' (run_command) missing required parameter 'command'."
            )

    def execute(self, context: ExecutionContext) -> ActionResult:
        start_time = time.perf_counter()
        command = self.parameters["command"]
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=DEFAULT_TIMEOUT
            )
            duration = time.perf_counter() - start_time
            
            if result.returncode == 0:
                return ActionResult(
                    success=True,
                    message=f"Command executed successfully: {command}",
                    duration=duration
                )
            else:
                stderr_summary = result.stderr.strip() or f"Exit code {result.returncode}"
                return ActionResult(
                    success=False,
                    message=f"Command failed: {stderr_summary}",
                    duration=duration
                )
        except subprocess.TimeoutExpired:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message=f"Command execution timed out after {DEFAULT_TIMEOUT} seconds: {command}",
                duration=duration
            )
        except Exception as e:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message=f"Failed to execute command: {str(e)}",
                duration=duration
            )
