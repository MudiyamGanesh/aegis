import os
import time
from pathlib import Path

from actions.base_action import BaseAction
from core.action_result import ActionResult
from core.exceptions import ValidationError
from core.execution_context import ExecutionContext


class OpenFileAction(BaseAction):
    """
    Opens a specific file using the operating system's default registered application.
    """

    def validate(self) -> None:
        path = self.parameters.get("path")
        if not path:
            raise ValidationError(
                f"Action '{self.name}' (open_file) missing required parameter 'path'."
            )
        if not Path(path).is_file():
            raise ValidationError(
                f"File path does not exist or is not a file: {path}"
            )

    def execute(self, context: ExecutionContext) -> ActionResult:
        start_time = time.perf_counter()
        path = self.parameters["path"]
        
        try:
            os.startfile(Path(path))
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=True,
                message=f"Opened file: {path}",
                duration=duration
            )
        except Exception as e:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message=f"Failed to open file: {str(e)}",
                duration=duration
            )
