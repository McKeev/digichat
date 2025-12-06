"""
Logging Configuration for DigiChat
Provides structured, colorized logging for better debugging and monitoring.
"""

import logging
import os

import colorlog
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def setup_logger(name: str) -> logging.Logger:
    """
    Configure and return a logger with colored output.

    Args:
        name: Name of the logger (usually __name__ of the calling module)

    Returns:
        Configured logger instance
    """
    # Get log level from environment or default to INFO
    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()

    # Create logger
    logger = colorlog.getLogger(name)
    logger.setLevel(getattr(logging, log_level))

    # Avoid duplicate handlers
    if logger.handlers:
        return logger

    # Create console handler with colored output
    handler = colorlog.StreamHandler()
    handler.setLevel(getattr(logging, log_level))

    # Create formatter
    formatter = colorlog.ColoredFormatter(
        '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        log_colors={
            'DEBUG': 'cyan',
            'INFO': 'green',
            'WARNING': 'light_red',
            'ERROR': 'red',
            'CRITICAL': 'red,bg_white',
        }
    )

    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger
