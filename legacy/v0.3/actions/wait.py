import time

from actions.base_action import BaseAction
from core.action_result import ActionResult
from core.exceptions import ValidationError
from core.execution_context import ExecutionContext


class WaitAction(BaseAction):
    """
    Pauses execution for a specified duration in seconds.
    """

    def validate(self) -> None:
        seconds = self.parameters.get("seconds")
        if seconds is None:
            raise ValidationError(
                f"Action '{self.name}' (wait) missing required parameter 'seconds'."
            )
        try:
            seconds_int = int(seconds)
            if seconds_int < 0:
                raise ValueError()
            self.parameters["seconds"] = seconds_int
        except (ValueError, TypeError):
            raise ValidationError(
                f"Wait duration 'seconds' must be a non-negative integer. Found: {seconds}"
            )

    def execute(self, context: ExecutionContext) -> ActionResult:
        start_time = time.perf_counter()
        seconds = self.parameters["seconds"]
        
        try:
            # Sleep in 100ms intervals to keep execution interruptible if needed
            steps = int(seconds * 10)
            for _ in range(steps):
                time.sleep(0.1)
                
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=True,
                message=f"Waited for {seconds} seconds.",
                duration=duration
            )
        except Exception as e:
            duration = time.perf_counter() - start_time
            return ActionResult(
                success=False,
                message=f"Wait interrupted: {str(e)}",
                duration=duration
            )
