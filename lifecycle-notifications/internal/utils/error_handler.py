from functools import wraps
"""
Standardized Error Handling Utilities
Merkezi hata yönetimi ve logging için
"""
import logging
import traceback
from typing import Optional, Callable, Any
logger = logging.getLogger("error_handler")
class LifecycleException(Exception):
    """Base exception for Lifecycle system"""
    def __init__(
        self, message: str, code: str = "UNKNOWN_ERROR", details: Optional[dict] = None
    ):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(self.message)
class DatabaseException(LifecycleException):
    """Database related exceptions"""
    pass
class ConfigException(LifecycleException):
    """Configuration related exceptions"""
    pass
class TradingException(LifecycleException):
    """Trading related exceptions"""
    pass
class APIException(LifecycleException):
    """API related exceptions"""
    pass
def handle_errors(
    operation_name: str, log_level: str = "ERROR", raise_exception: bool = False
):
    """
    Decorator for standardized error handling
    Args:
        operation_name: Name of the operation for logging
        log_level: Log level (ERROR, WARNING, INFO)
        raise_exception: Whether to re-raise the exception
    """
    def decorator(func: Callable) -> Callable:
        """Automated docstring for decorator."""
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            try:
                return await func(*args, **kwargs)
            except LifecycleException:
                # Re-raise custom exceptions as-is
                raise
            except Exception as e:
                error_msg = f"{operation_name} failed: {str(e)}"
                log_func = getattr(logger, log_level.lower(), logger.error)
                log_func(f"❌ {error_msg}")
                logger.debug(f"Traceback: {traceback.format_exc()}")
                if raise_exception:
                    if isinstance(e, (ValueError, TypeError, KeyError)):
                        raise ConfigException(error_msg, "CONFIG_ERROR")
                    elif "database" in str(e).lower() or "db" in str(e).lower():
                        raise DatabaseException(error_msg, "DATABASE_ERROR")
                    elif "api" in str(e).lower() or "trading" in str(e).lower():
                        raise TradingException(error_msg, "TRADING_ERROR")
                    else:
                        raise LifecycleException(error_msg, "UNKNOWN_ERROR")
                return None
        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            """Automated docstring for sync_wrapper."""
            try:
                return func(*args, **kwargs)
            except LifecycleException:
                raise
            except Exception as e:
                error_msg = f"{operation_name} failed: {str(e)}"
                log_func = getattr(logger, log_level.lower(), logger.error)
                log_func(f"❌ {error_msg}")
                logger.debug(f"Traceback: {traceback.format_exc()}")
                if raise_exception:
                    if isinstance(e, (ValueError, TypeError, KeyError)):
                        raise ConfigException(error_msg, "CONFIG_ERROR")
                    elif "database" in str(e).lower() or "db" in str(e).lower():
                        raise DatabaseException(error_msg, "DATABASE_ERROR")
                    elif "api" in str(e).lower() or "trading" in str(e).lower():
                        raise TradingException(error_msg, "TRADING_ERROR")
                    else:
                        raise LifecycleException(error_msg, "UNKNOWN_ERROR")
                return None
        if hasattr(func, "__call__"):
            # Check if function is async
            import asyncio
            if asyncio.iscoroutinefunction(func):
                return async_wrapper
            else:
                return sync_wrapper
        return func
    return decorator
def safe_operation(operation_name: str, default_value: Any = None):
    """
    Execute operation safely with fallback
    Args:
        operation_name: Name for logging
        default_value: Value to return on failure
    Returns:
        Result of operation or default_value on failure
    """
    def decorator(func: Callable) -> Callable:
        """Automated docstring for decorator."""
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                logger.warning(f"⚠️ {operation_name} failed, using default: {e}")
                return default_value
        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            """Automated docstring for sync_wrapper."""
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.warning(f"⚠️ {operation_name} failed, using default: {e}")
                return default_value
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    return decorator
# Export all exceptions
__all__ = [
    "LifecycleException",
    "DatabaseException",
    "ConfigException",
    "TradingException",
    "APIException",
    "handle_errors",
    "safe_operation",
]