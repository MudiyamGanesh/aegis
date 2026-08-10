"""
Execution Planner for Aegis.
"""

from actions.base_action import BaseAction
from core.workspace import Workspace
from engine.action_manager import ActionManager
from engine.logger import get_logger

logger = get_logger()


class ExecutionPlanner:
    """
    Generates the sequential list of action objects to execute for a workspace.
    """

    @staticmethod
    def build_plan(workspace: Workspace) -> list[BaseAction]:
        """
        Creates an ordered execution plan containing action instances.
        
        Args:
            workspace: The Workspace instance.
            
        Returns:
            A list of instantiated actions subclassing BaseAction.
        """
        logger.info(f"Building execution plan for workspace: {workspace.name}")
        plan: list[BaseAction] = []

        for idx, action_data in enumerate(workspace.actions, 1):
            action_type = action_data["type"]
            action_id = action_data.get("id", f"action_{idx}")
            action_name = action_data.get("name", f"Action {idx} ({action_type})")
            required = action_data.get("required", True)
            parameters = action_data.get("parameters", {})

            action_instance = ActionManager.get_action(
                action_type=str(action_type),
                action_id=str(action_id),
                name=str(action_name),
                required=required,
                parameters=parameters
            )
            plan.append(action_instance)

        logger.info(f"Built execution plan with {len(plan)} actions.")
        return plan
