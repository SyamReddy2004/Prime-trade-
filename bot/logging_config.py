import logging
import os
from pathlib import Path

# Resolve log file path relative to the trading_bot directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_FILE_PATH = PROJECT_ROOT / "trading_bot.log"

def setup_logging(console_output: bool = True, log_level: int = logging.INFO):
    """
    Sets up the logging configuration.
    Logs are always written to trading_bot.log.
    If console_output is True, info logs are also printed to stdout.
    """
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)  # Capture everything, filter at the handler level
    
    # Remove existing handlers to avoid duplicates
    if logger.hasHandlers():
        logger.handlers.clear()
        
    # File Handler - captures debug logs and above
    file_formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s (%(filename)s:%(lineno)d) - %(message)s"
    )
    try:
        file_handler = logging.FileHandler(LOG_FILE_PATH, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    except IOError as e:
        print(f"Warning: Could not create log file at {LOG_FILE_PATH}: {e}")
        
    # Console Handler - captures info logs and above
    if console_output:
        console_formatter = logging.Formatter("[%(levelname)s] %(message)s")
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        
    # Avoid logs from other libraries (like urllib3) flooding the console/file
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    
    # Log starting entry
    logger.debug(f"Logging initialized. Log file: {LOG_FILE_PATH}")

def get_bot_logger(name: str) -> logging.Logger:
    """
    Returns a configured logger for the given name.
    """
    return logging.getLogger(name)
