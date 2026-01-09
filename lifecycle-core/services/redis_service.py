"""
Redis Service - Redis Client Helper
Provides async Redis client for lifecycle-core services.
"""
import os
import sys
import logging
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
_logger = logging.getLogger("redis-service")
# Import directly from internal.redis_utils
from internal.redis_utils import get_redis_client as _get_shared_client, close_redis as _close_shared
async def get_redis_client():
    """Get centralized async Redis client."""
    return await _get_shared_client()
async def close_redis_client():
    """Close Redis client connection."""
    await _close_shared()