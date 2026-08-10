"""
Workspace Engine coordinator for Aegis.
"""

import threading
import time
from pathlib import Path
from typing import Any, Callable

from core.exceptions import AegisError
from core.execution_context import ExecutionContext
from engine.action_executor import ActionExecutor
from engine.execution_planner import ExecutionPlanner
from engine.logger import get_logger, setup_logging
from engine.validator import Validator
from engine.workspace_loader import load_workspace

logger = get_logger()


class WorkspaceEngine:
    """
    Main orchestration coordinator for loading and executing workspaces.
    """

    def __init__(self) -> None:
        # Initialize logging
        setup_logging()

    def execute(self, workspace_path: Path, status_callback: Callable[[str, Any], None]) -> None:
        """
        Executes a workspace sequence synchronously.
        
        Args:
            workspace_path: Absolute path to the YAML profile.
            status_callback: Status notification callback.
        """
        start_time = time.perf_counter()
        logger.info(f"Starting workspace orchestration: {workspace_path.name}")
        
        try:
            # 1. Load Workspace
            if status_callback:
                status_callback("load_start", None)
            workspace = load_workspace(workspace_path)
            if status_callback:
                status_callback("load_success", workspace)

            # 2. Validate Workspace & Actions
            if status_callback:
                status_callback("validation_start", None)
            Validator.validate(workspace)
            if status_callback:
                status_callback("validation_success", None)

            # 3. Build Execution Plan
            plan = ExecutionPlanner.build_plan(workspace)

            # 4. Create Execution Context
            context = ExecutionContext(workspace=workspace)

            # 5. Execute Actions
            executor = ActionExecutor(status_callback=status_callback)
            executor.execute(plan, context)

            # 6. Complete
            total_duration = time.perf_counter() - start_time
            logger.info(f"Workspace '{workspace.name}' initialized in {total_duration:.2f}s.")
            if status_callback:
                status_callback("workspace_success", total_duration)

        except AegisError as e:
            logger.error(f"Workspace initialization aborted: {str(e)}")
            if status_callback:
                status_callback("workspace_failed", str(e))
        except Exception as e:
            logger.exception("Unexpected engine error during execution")
            if status_callback:
                status_callback("workspace_failed", f"Unexpected system error: {str(e)}")

    def execute_async(
        self, workspace_path: Path, status_callback: Callable[[str, Any], None]
    ) -> threading.Thread:
        """
        Spawns a background thread to execute the workspace profile asynchronously.
        
        Args:
            workspace_path: Absolute path to the profile.
            status_callback: Callback to receive execution updates.
            
        Returns:
            The started Thread instance.
        """
        thread = threading.Thread(
            target=self.execute,
            args=(workspace_path, status_callback),
            daemon=True,
            name="AegisEngineThread"
        )
        thread.start()
        return thread
