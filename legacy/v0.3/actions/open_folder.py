import os
import time
from pathlib import Path

from actions.base_action import BaseAction
from core.action_result import ActionResult
from core.exceptions import ValidationError
from core.execution_context import ExecutionContext


class OpenFolderAction(BaseAction):
    """
    Opens a directory/folder in Windows File Explorer.
    """

    def validate(self) -> None:
        path = self.parameters.get("path")
        if not path:
            raise ValidationError(
                f"Action '{self.name}' (open_folder) missing required parameter 'path'."
            )
        if not Path(path).is_dir():
            raise ValidationError(
                f"Folder path does not exist or is not a directory: {path}"
            )

    def execute(self, context: ExecutionContext) -> ActionResult:
        start_time = time.perf_counter()
        path = self.parameters["path"]
        
        try:
            os.startfile(Path(path))
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=True,
                message=f"Opened folder: {path}",
                duration=duration
            )
        except Exception as e:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message=f"Failed to open folder: {str(e)}",
                duration=duration
            )
