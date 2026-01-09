"""
LIFECYCLE-NOTIFICATIONS REDIS MANAGER - Shared Redis Integration v5.2
Merkezi internal/redis modülünü kullanır.
"""

import sys
import os

# =============================================================================
# SHARED REDIS INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "shared"))

# Import from shared redis module (internal/redis/__init__.py)
from redis import (
    get_redis_client,
    get_redis_client_sync,
    close_redis,
    check_redis_health,
    REDIS_URL,
    REDIS_CHANNELS,
    CENTRAL_CONFIG_LOADED,
)

__all__ = [
    "get_redis_client",
    "get_redis_client_sync",
    "close_redis",
    "check_redis_health",
    "REDIS_URL",
    "REDIS_CHANNELS",
    "CENTRAL_CONFIG_LOADED",
]
