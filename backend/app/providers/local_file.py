import os
from app.domain.resource import Resource
from app.domain.state import DesiredState
from app.providers.base import BaseProvider


class LocalFileProvider(BaseProvider):
    """
    A simple provider that manages a local file on disk.
    Used for demonstrating execution in the First Vertical Slice.
    """

    async def validate(self, resource: Resource) -> None:
        """Validates that the resource config contains a 'path'."""
        if "path" not in resource.config:
            raise ValueError(f"LocalFileProvider requires 'path' in config for resource {resource.id}")
        
        path = resource.config["path"]
        if not isinstance(path, str) or not path.strip():
            raise ValueError(f"'path' must be a non-empty string for resource {resource.id}")

    async def detect(self, resource: Resource) -> str:
        """Checks if the file exists."""
        path = resource.config["path"]
        if os.path.exists(path):
            return "ready"
        return "absent"

    async def reconcile(self, resource: Resource, current_state: str) -> bool:
        """Compares current state to desired state."""
        # For simplicity, if desired is READY, we want 'ready'. 
        # If desired is ABSENT, we want 'absent'.
        # DesiredState is an Enum (e.g. DesiredState.READY)
        expected = "ready" if resource.desired_state == DesiredState.READY else "absent"
        return current_state != expected

    async def execute(self, resource: Resource) -> None:
        """Creates the file."""
        path = resource.config["path"]
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        
        # Touch the file
        with open(path, 'a'):
            os.utime(path, None)

    async def verify(self, resource: Resource) -> bool:
        """Verifies the file exists (if desired state is READY)."""
        path = resource.config["path"]
        expected_exists = resource.desired_state == DesiredState.READY
        return os.path.exists(path) == expected_exists

    async def stop(self, resource: Resource) -> None:
        """Deletes the file."""
        path = resource.config["path"]
        if os.path.exists(path):
            os.remove(path)
