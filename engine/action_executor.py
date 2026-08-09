"""
Action Executor for Aegis.
"""

from typing import Any, Callable

from actions.base_action import BaseAction
from core.action_result import ActionResult
from core.exceptions import ExecutionError
from core.execution_context import ExecutionContext
from engine.logger import get_logger

logger = get_logger()


class ActionExecutor:
    """
    Executes a sequence of actions and handles their outcomes.
    """

    def __init__(self, status_callback: Callable[[str, Any], None] | None = None):
        """
        Initializes the executor with an optional status callback.
        
        Args:
            status_callback: A function that receives (event_name, event_data) 
                             updates to communicate execution status to the UI.
        """
        self.status_callback = status_callback

    def execute(self, plan: list[BaseAction], context: ExecutionContext) -> list[ActionResult]:
        """
        Runs the actions in the plan sequentially.
        
        Args:
            plan: The list of BaseAction objects to execute.
            context: Shared ExecutionContext.
            
        Returns:
            A list of ActionResult objects.
            
        Raises:
            ExecutionError: If a required action fails.
        """
        results: list[ActionResult] = []
        logger.info(f"Starting execution of {len(plan)} actions.")

        for idx, action in enumerate(plan):
            if self.status_callback:
                self.status_callback("action_start", (idx, action.name))

            logger.info(f"Executing action {idx+1}/{len(plan)}: '{action.name}' (ID: {action.id})")
            
            try:
                result = action.execute(context)
            except Exception as e:
                logger.exception(f"Unhandled exception during execution of action '{action.name}'")
                result = ActionResult(
                    success=False,
                    message=f"Action crashed with exception: {str(e)}",
                    duration=0.0
                )

            results.append(result)
            
            log_msg = (
                f"Action '{action.name}' finished in {result.duration:.2f}s. "
                f"Status: {'SUCCESS' if result.success else 'FAILURE'} - Message: {result.message}"
            )
            
            if result.success:
                logger.info(log_msg)
                if self.status_callback:
                    self.status_callback("action_success", (idx, action.name, result.duration))
            else:
                if action.required:
                    logger.error(f"{log_msg} (Action is REQUIRED)")
                    if self.status_callback:
                        self.status_callback(
                            "action_failed", (idx, action.name, result.message, result.duration)
                        )
                    raise ExecutionError(f"Required action '{action.name}' failed: {result.message}")
                else:
                    logger.warning(f"{log_msg} (Action is OPTIONAL)")
                    if self.status_callback:
                        self.status_callback(
                            "action_warning", (idx, action.name, result.message, result.duration)
                        )

        logger.info("Execution plan completed successfully.")
        return results
