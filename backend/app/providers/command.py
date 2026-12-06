import os
import subprocess
from app.domain.resource import Resource
from app.domain.state import DesiredState, CurrentState
from app.providers.base import BaseProvider

# Track executed commands by ID so detect can return READY after execution
_EXECUTED_COMMANDS = set()

class CommandProvider(BaseProvider):
    """
    Executes a command safely without shell=True.
    Used for the 'Command' resource type where user intends to run custom commands in a directory.
    """

    async def validate(self, resource: Resource) -> None:
        """Validates that the resource config contains a 'command' string or list and 'cwd'."""
        if "command" not in resource.config:
            raise ValueError(f"CommandProvider requires 'command' in config for resource {resource.id}")
            
        command = resource.config["command"]
        if not isinstance(command, (str, list)):
            raise ValueError(f"'command' must be a string or list of arguments for resource {resource.id}")
            
        if isinstance(command, str) and not command.strip():
            raise ValueError(f"'command' must be a non-empty string for resource {resource.id}")

        if "cwd" in resource.config:
             cwd = resource.config["cwd"]
             if not isinstance(cwd, str) or not cwd.strip():
                 raise ValueError(f"'cwd' must be a valid directory path for resource {resource.id}")

    async def detect(self, resource: Resource) -> str:
        """
        Commands represent point-in-time actions (unless backgrounded). 
        For simple execution, we treat it as absent initially, and it reaches ready after execution.
        """
        if str(resource.id) in _EXECUTED_COMMANDS:
            return CurrentState.READY.value
        return CurrentState.ABSENT.value

    async def reconcile(self, resource: Resource, current_state: str) -> bool:
        if resource.desired_state == DesiredState.READY:
            return current_state != CurrentState.READY.value
        return False

    async def execute(self, resource: Resource) -> None:
        """Executes the command."""
        command = resource.config["command"]
        cwd = resource.config.get("cwd")

        # Parse command if it's a single string (preserve Windows backslashes)
        import shlex
        import shutil
        if isinstance(command, str):
            args = shlex.split(command, posix=(os.name != 'nt'))
        else:
            args = list(command)

        if not args:
            return

        creationflags = 0
        if os.name == 'nt':
            creationflags = subprocess.CREATE_NEW_CONSOLE
            resolved = shutil.which(args[0])
            if resolved and resolved.lower().endswith(('.cmd', '.bat')):
                args = ['cmd.exe', '/c', resolved, *args[1:]]
            elif not resolved and not os.path.exists(args[0]):
                # Fallback for Windows shell builtins (e.g. dir, echo)
                args = ['cmd.exe', '/c', *args]

        try:
            subprocess.Popen(
                args,
                cwd=cwd if cwd else None,
                creationflags=creationflags
            )
            _EXECUTED_COMMANDS.add(str(resource.id))
        except Exception as e:
            raise RuntimeError(f"Failed to execute command '{args[0]}': {e}")

    async def verify(self, resource: Resource) -> bool:
        """Assume successful launch means we're good."""
        return True

    async def stop(self, resource: Resource) -> None:
        """Stopping a fire-and-forget command is a no-op."""
        pass
