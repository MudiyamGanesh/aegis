"""
Main CLI entry point and engine wrapper for Aegis.
"""

import argparse
import sys
from pathlib import Path
from typing import Any

from core.constants import WORKSPACES_DIR
from engine.workspace_engine import WorkspaceEngine


def print_callback(event_type: str, event_data: Any) -> None:
    """
    Console status callback for CLI execution mode.
    """
    if event_type == "load_start":
        print("Loading workspace profile...")
    elif event_type == "load_success":
        print(f"Workspace loaded: {event_data.name}")
    elif event_type == "validation_start":
        print("Validating environment prerequisites...")
    elif event_type == "validation_success":
        print("Validation succeeded. Commencing action execution.\n")
    elif event_type == "action_start":
        _, name = event_data
        print(f" Running: {name}...", end="", flush=True)
    elif event_type == "action_success":
        _, _, duration = event_data
        print(f" [OK] ({duration:.2f}s)")
    elif event_type == "action_warning":
        _, _, message, duration = event_data
        print(f" [WARN] ({duration:.2f}s) - {message}")
    elif event_type == "action_failed":
        _, _, message, duration = event_data
        print(f" [FAIL] ({duration:.2f}s) - {message}")
    elif event_type == "workspace_success":
        print(f"\nSuccess: Workspace initialized in {event_data:.2f} seconds.")
    elif event_type == "workspace_failed":
        print(f"\nFailure: Workspace execution failed: {event_data}", file=sys.stderr)


def main() -> None:
    """
    Command line parser that starts the GUI or runs the workspace in CLI mode.
    """
    parser = argparse.ArgumentParser(description="Aegis Workspace Orchestration Engine")
    parser.add_argument(
        "workspace",
        nargs="?",
        help="Name or path of the workspace profile to execute."
    )
    args = parser.parse_args()

    if not args.workspace:
        # Launch standard GUI
        import launcher
        launcher.main()
        return

    # CLI Execution Mode
    workspace_input = args.workspace
    workspace_path = Path(workspace_input)

    # Resolve by profile name in workspaces directory if local path does not exist
    if not workspace_path.exists():
        workspace_path = WORKSPACES_DIR / f"{workspace_input}.yaml"

    if not workspace_path.exists():
        print(f"Error: Workspace profile '{workspace_input}' not found.", file=sys.stderr)
        sys.exit(1)

    print(f"Aegis Orchestrator starting: {workspace_path.resolve()}\n")
    engine = WorkspaceEngine()
    engine.execute(workspace_path, print_callback)


if __name__ == "__main__":
    main()
