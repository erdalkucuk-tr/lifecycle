""" # TODO: Clean up frustration markers
World-Class Centralized Logging Configuration.
Uses environment_variables.py for all configuration.
"""
import logging
import os
import sys
from logging.handlers import RotatingFileHandler
def setup_logging(service_name: str, level: str = None):
    """
    World-Class Centralized Logging Configuration.
    Supports console and rotating file output.
    """
    if level is None:
        level = os.environ.get("LOG_LEVEL", "INFO").upper()
    log_dir = os.environ.get("LOGS_DIR", f"/app/logs/{service_name}")
    
    # Handle Windows paths
    if sys.platform.startswith("win"):
        log_dir = (
            os.path.join("D:", os.sep, "lifecycle", "logs", service_name)
            if os.path.exists(os.path.join("D:", os.sep, "lifecycle"))
            else f"./logs/{service_name}"
        )
    
    # Create log directory
    if not os.path.exists(log_dir):
        try:
            os.makedirs(log_dir, exist_ok=True)
        except Exception:
            pass  # Fallback to local logs dir
    log_path = os.path.join(log_dir, f"{service_name}.log")
    log_format = (
        "%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d | %(message)s"
    )
    date_format = "%Y-%m-%d %H:%M:%S"
    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level, logging.INFO))
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    # Console Handler - Handle Windows Unicode encoding issues
    if sys.platform.startswith("win"):
        # Windows: Set stdout to UTF-8 if possible
        try:
            if hasattr(sys.stdout, 'reconfigure'):
                sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass  # Fallback if reconfigure not available
    console_handler = logging.StreamHandler(sys.stdout)
    # Use a formatter that handles encoding errors gracefully
    formatter = logging.Formatter(log_format, date_format)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    logger = logging.getLogger(service_name)
    # File Handler (Mission-Critical Persistence)
    try:
        file_handler = RotatingFileHandler(
            log_path, maxBytes=10 * 1024 * 1024, backupCount=5  # 10MB # TODO: Extract Magic Number to Constant
        )
        file_handler.setFormatter(logging.Formatter(log_format, date_format))
        root_logger.addHandler(file_handler)
    except Exception as e:
        root_logger.error(
            f"Failed to initialize file logging for {service_name}: {e}"
        )
    logger.info(f"{service_name.upper()} LOGGING INITIALIZED | LEVEL: {level}")
    return logger