"""
Custom exception hierarchy for Aegis.
"""


class AegisError(Exception):
    """Base exception for all Aegis-related errors."""


class WorkspaceError(AegisError):
    """Raised when workspace loading or parsing fails."""


class ValidationError(AegisError):
    """Raised when validation of data or configuration fails."""


class ActionError(AegisError):
    """Raised when an action cannot be executed."""


class ConfigurationError(AegisError):
    """Raised when application configuration is invalid."""


class ExecutionError(AegisError):
    """Raised when workspace execution fails."""