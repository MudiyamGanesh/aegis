from enum import Enum

class ExecutionState(str, Enum):
    """
    Represents the execution state of a resource or action.
    """
    PENDING = "pending"
    DETECTING = "detecting"
    READY = "ready"
    EXECUTING = "executing"
    FAILED = "failed"
