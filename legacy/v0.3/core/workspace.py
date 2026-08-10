from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Workspace:
    """
    Represents a workspace loaded from a YAML profile.
    """

    name: str
    description: str
    version: str
    actions: list[dict[str, Any]] = field(default_factory=list)