"""
Action Manager for Aegis.
"""

from typing import Type

from actions.base_action import BaseAction
from actions.launch_app import LaunchAppAction
from actions.open_file import OpenFileAction
from actions.open_folder import OpenFolderAction
from actions.open_project import OpenProjectAction
from actions.open_url import OpenURLAction
from actions.run_command import RunCommandAction
from actions.ssh import SSHAction
from actions.terminal import TerminalAction
from actions.virtualbox import VirtualBoxAction
from actions.wait import WaitAction
from core.exceptions import ValidationError


class ActionManager:
    """
    Registry for action types and creator of Action instances.
    """

    _registry: dict[str, Type[BaseAction]] = {}

    @classmethod
    def register_action(cls, action_type: str, action_class: Type[BaseAction]) -> None:
        """
        Registers an action type with its implementation class.
        """
        cls._registry[action_type] = action_class

    @classmethod
    def get_action(
        cls, action_type: str, action_id: str, name: str, required: bool, parameters: dict
    ) -> BaseAction:
        """
        Resolves the action class and instantiates it.
        
        Args:
            action_type: Registered action name (e.g., launch_app).
            action_id: Unique identifier for the action instance.
            name: Human-readable name.
            required: True if critical, False if optional.
            parameters: Dictionary of settings.
            
        Returns:
            The instantiated BaseAction object.
            
        Raises:
            ValidationError: If the action type is unsupported.
        """
        action_class = cls._registry.get(action_type)
        if not action_class:
            raise ValidationError(f"Unsupported action type: {action_type}")
        return action_class(action_id, name, required, parameters)


# Register all core Aegis action types
ActionManager.register_action("launch_app", LaunchAppAction)
ActionManager.register_action("open_project", OpenProjectAction)
ActionManager.register_action("open_folder", OpenFolderAction)
ActionManager.register_action("open_file", OpenFileAction)
ActionManager.register_action("terminal", TerminalAction)
ActionManager.register_action("run_command", RunCommandAction)
ActionManager.register_action("open_url", OpenURLAction)
ActionManager.register_action("virtualbox", VirtualBoxAction)
ActionManager.register_action("ssh", SSHAction)
ActionManager.register_action("wait", WaitAction)
