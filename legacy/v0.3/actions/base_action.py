from abc import ABC, abstractmethod

from core.action_result import ActionResult
from core.execution_context import ExecutionContext


class BaseAction(ABC):
    """
    Base class for all Aegis actions.
    """

    def __init__(self, action_id: str, name: str, required: bool, parameters: dict):
        """
        Initializes the action.

        Args:
            action_id: Unique identifier for the action.
            name: Human-readable name of the action.
            required: True if execution should abort on failure, False otherwise.
            parameters: Action-specific configurations.
        """
        self.id = action_id
        self.name = name
        self.required = required
        self.parameters = parameters

    @abstractmethod
    def validate(self) -> None:
        """
        Validates action parameters and environment prerequisites.
        
        Raises:
            ValidationError: If validation fails.
        """
        pass

    @abstractmethod
    def execute(self, context: ExecutionContext) -> ActionResult:
        """
        Executes the action.
        
        Args:
            context: Shared execution context.
            
        Returns:
            ActionResult representing the outcome of the action.
        """
        pass
