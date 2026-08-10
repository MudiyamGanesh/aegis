"""
Workspace validation service for Aegis.
"""

from core.exceptions import ValidationError
from core.workspace import Workspace
from engine.action_manager import ActionManager
from engine.logger import get_logger

logger = get_logger()


class Validator:
    """
    Validates a workspace profile configuration and its actions before execution.
    """

    @staticmethod
    def validate(workspace: Workspace) -> None:
        """
        Validates the structure of the workspace and all its actions.
        
        Args:
            workspace: The Workspace instance to validate.
            
        Raises:
            ValidationError: If one or more validation checks fail.
        """
        logger.info(f"Starting validation for workspace: {workspace.name}")
        errors: list[str] = []

        if not workspace.name or not workspace.name.strip():
            errors.append("Workspace name cannot be empty.")
            
        # Support only version "1.0" or "1.0.0" (first version of Aegis targets 1.0)
        if workspace.version != "1.0" and workspace.version != "1.0.0":
            errors.append(
                f"Unsupported workspace version: '{workspace.version}'. Aegis Version 1 targets '1.0'."
            )

        for idx, action_data in enumerate(workspace.actions, 1):
            if not isinstance(action_data, dict):
                errors.append(f"Action at position {idx} must be a dictionary.")
                continue

            action_type = action_data.get("type")
            if not action_type:
                errors.append(f"Action at position {idx} is missing required 'type' field.")
                continue

            action_id = action_data.get("id", f"action_{idx}")
            action_name = action_data.get("name", f"Action {idx} ({action_type})")
            
            required_val = action_data.get("required", True)
            if not isinstance(required_val, bool):
                errors.append(
                    f"Action '{action_name}' 'required' field must be a boolean. Found: {required_val}"
                )
                required = True
            else:
                required = required_val

            parameters = action_data.get("parameters", {})
            if not isinstance(parameters, dict):
                errors.append(
                    f"Action '{action_name}' 'parameters' must be a dictionary. Found: {type(parameters).__name__}"
                )
                parameters = {}

            # Retrieve concrete action instance and execute its custom parameter validation
            try:
                action_instance = ActionManager.get_action(
                    action_type=str(action_type),
                    action_id=str(action_id),
                    name=str(action_name),
                    required=required,
                    parameters=parameters
                )
                action_instance.validate()
            except ValidationError as e:
                errors.append(f"Action '{action_name}' validation error: {str(e)}")
            except Exception as e:
                errors.append(f"Unexpected error validating action '{action_name}': {str(e)}")

        if errors:
            logger.error(f"Workspace validation failed for '{workspace.name}' with {len(errors)} error(s).")
            raise ValidationError("\n".join(errors))

        logger.info(f"Workspace validation completed successfully for '{workspace.name}'.")
