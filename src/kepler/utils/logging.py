"""Logging configuration for Kepler."""

import logging
import sys
from pathlib import Path
from datetime import datetime


def setup_logging(kepler_home: Path, debug: bool = False) -> logging.Logger:
    """Configure logging for Kepler.

    Args:
        kepler_home: Path to ~/.kepler/ directory.
        debug: Enable debug logging.

    Returns:
        Configured logger.
    """
    # Create logs directory
    logs_dir = kepler_home / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    # Create log file with timestamp
    log_file = logs_dir / f"kepler-{datetime.now().strftime('%Y%m%d')}.log"

    # Configure root logger
    logger = logging.getLogger("kepler")
    logger.setLevel(logging.DEBUG if debug else logging.INFO)

    # Remove existing handlers
    logger.handlers.clear()

    # File handler - detailed logs
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    # Console handler - errors only (won't interfere with TUI)
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.ERROR)
    console_formatter = logging.Formatter("%(levelname)s: %(message)s")
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance.

    Args:
        name: Logger name (typically __name__).

    Returns:
        Logger instance.
    """
    return logging.getLogger(f"kepler.{name}")
