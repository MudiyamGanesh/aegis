"""
Centralized logging system for Aegis.
"""

import logging
import sys
from pathlib import Path

from core.constants import DEFAULT_LOG_FILE, LOGS_DIR


def setup_logging(log_level: int = logging.INFO) -> None:
    """
    Initializes application-wide logging.
    
    Configures loggers to write to both the file system (under logs/)
    and standard output.
    
    Args:
        log_level: Logging level (e.g., logging.INFO).
    """
    logger = logging.getLogger("aegis")
    logger.setLevel(log_level)

    # Avoid duplicate handlers
    if logger.handlers:
        return

    # Ensure logs directory exists
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file_path = LOGS_DIR / DEFAULT_LOG_FILE

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # File Handler
    file_handler = logging.FileHandler(log_file_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)


def get_logger() -> logging.Logger:
    """
    Returns the centralized application logger.
    
    If logging has not been initialized, setup_logging is called first.
    
    Returns:
        The configured Logger instance.
    """
    logger = logging.getLogger("aegis")
    if not logger.handlers:
        setup_logging()
    return logger
