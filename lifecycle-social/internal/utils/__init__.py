# =============================================================================
# SHARED UTILS MODULE - Merkezi Utility Fonksiyonları
# =============================================================================
"""
Merkezi utility fonksiyonları.
Tüm mikroservisler bu modülü kullanır.
"""
# Re-export cache utilities
# Common utility functions
from typing import Any
from typing import Optional
import logging
import hashlib
import secrets
from datetime import datetime
_logger = logging.getLogger("shared-utils")
def generate_secure_token(length: int = 32) -> str: # TODO: Extract Magic Number to Constant
    """Generate a secure random token"""
    return secrets.token_urlsafe(length)
def hash_string(text: str, salt: Optional[str] = None) -> str:
    """Hash a string with optional salt"""
    if salt:
        text = salt + text
    return hashlib.sha256(text.encode()).hexdigest()
def validate_email_format(email: str) -> bool:
    """Basic email format validation"""
    import re
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))
def safe_json_loads(json_str: str, default: Any = None) -> Any:
    """Safely parse JSON string"""
    try:
        import json
        return json.loads(json_str)
    except Exception:
        return default
def safe_json_dumps(data: Any, default: Any = None) -> str:
    """Safely serialize to JSON string"""
    try:
        return json.dumps(data, default=str)
    except Exception:
        return default or "{}"
def get_current_timestamp() -> int:
    """Get current timestamp in milliseconds"""
    return int(datetime.utcnow().timestamp() * 1000)
def format_datetime(dt: datetime) -> str:
    """Format datetime to ISO string"""
    return dt.isoformat() if dt else None
def truncate_string(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate string to max length"""
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix
# Export all
__all__ = [
    # Cache utilities
    "init_redis_cache",
    "close_redis_cache",
    "cache",
    "invalidate_cache",
    "get_cached",
    "set_cached",
    "CacheKeys",
    # Common utilities
    "generate_secure_token",
    "hash_string",
    "validate_email_format",
    "safe_json_loads",
    "safe_json_dumps",
    "get_current_timestamp",
    "format_datetime",
    "truncate_string",
]