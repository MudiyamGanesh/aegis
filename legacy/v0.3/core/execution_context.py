from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from core.workspace import Workspace


@dataclass(slots=True)
class ExecutionContext:
    """
    Shared execution context passed to every action.
    """

    workspace: Workspace
    shared_data: dict[str, Any] = field(default_factory=dict)