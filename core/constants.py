"""
Application-wide constants for Aegis.

This module defines immutable values shared across the project.
"""

from pathlib import Path

# ============================================================================
# Application Information
# ============================================================================

APP_NAME = "Aegis"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "A Lightweight Workspace Orchestration Engine"

# ============================================================================
# Workspace Configuration
# ============================================================================

WORKSPACE_FILE_EXTENSION = ".yaml"
SUPPORTED_WORKSPACE_VERSION = "1.0"

# ============================================================================
# Directory Structure
# ============================================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

ASSETS_DIR = PROJECT_ROOT / "assets"
LOGS_DIR = PROJECT_ROOT / "logs"
WORKSPACES_DIR = PROJECT_ROOT / "workspaces"

# ============================================================================
# Logging
# ============================================================================

DEFAULT_LOG_FILE = "aegis.log"

# ============================================================================
# Timeouts
# ============================================================================

DEFAULT_TIMEOUT = 30  # Seconds

# ============================================================================
# Exit Codes
# ============================================================================

EXIT_SUCCESS = 0
EXIT_FAILURE = 1