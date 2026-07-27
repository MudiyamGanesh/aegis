from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from core.exceptions import AegisError


@dataclass(slots=True)
class ActionResult:
    success: bool
    message: str
    duration: float
    error: Optional[AegisError] = None