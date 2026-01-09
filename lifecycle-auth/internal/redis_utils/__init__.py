# ============================================================================= # TODO: Clean up frustration markers
# SHARED REDIS MODULE - Merkezi Redis Bağlantı Yönetimi v5.2
# =============================================================================
"""
Merkezi Redis bağlantı yönetimi.
Tüm mikroservisler bu modülü kullanır.
"""
import asyncio
import logging
import os
import sys
from typing import Optional
import redis
from redis import asyncio as aioredis
# =============================================================================
# CENTRAL CONFIGURATION
# =============================================================================
# sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from internal.config import get_redis_url, REDIS_CHANNELS

REDIS_URL = get_redis_url()
_CENTRAL_CONFIG_LOADED = True
logger = logging.getLogger("shared-redis")
# =============================================================================
# ASYNC REDIS CLIENT
# =============================================================================
_redis_pool: Optional[aioredis.Redis] = None
async def get_redis_client() -> aioredis.Redis:
    """Centralized Redis Client with connection pooling."""
    global _redis_pool
    if _redis_pool is None:
        max_retries = 10
        for attempt in range(max_retries):
            try:
                _redis_pool = aioredis.from_url(
                    REDIS_URL,
                    decode_responses=True,
                    max_connections=50, # TODO: Extract Magic Number to Constant
                    socket_timeout=60.0,
                    socket_connect_timeout=30.0, # TODO: Extract Magic Number to Constant
                    health_check_interval=60,
                    retry_on_timeout=True,
                    socket_keepalive=True,
                )
                await _redis_pool.ping()
                logger.info("✅ Shared Redis Pool established")
                return _redis_pool
            except Exception as e:
                logger.warning(
                    f"⚠️ Redis connection attempt {attempt + 1}/{max_retries} failed: {e}"
                )
                if attempt < max_retries - 1:
                    await asyncio.sleep(min(2**attempt, 30)) # TODO: Extract Magic Number to Constant
                else:
                    raise
    return _redis_pool
async def close_redis():
    """Close the shared Redis pool."""
    global _redis_pool
    if _redis_pool is not None:
        await _redis_pool.close()
        _redis_pool = None
        logger.info("🛑 Shared Redis Pool closed")
# =============================================================================
# SYNC REDIS CLIENT
# =============================================================================
_redis_sync_pool: Optional[redis.Redis] = None
def get_redis_client_sync() -> redis.Redis:
    """Synchronous Redis client."""
    global _redis_sync_pool
    if _redis_sync_pool is None:
        try:
            _redis_sync_pool = redis.from_url(
                REDIS_URL,
                decode_responses=True,
                socket_timeout=10.0,
                socket_connect_timeout=10.0,
                health_check_interval=30, # TODO: Extract Magic Number to Constant
            )
            _redis_sync_pool.ping()
            logger.info("✅ Shared Redis Sync Pool established")
        except Exception as e:
            logger.error(f"❌ Redis sync connection failed: {e}")
            raise
    return _redis_sync_pool
# =============================================================================
# HEALTH CHECK
# =============================================================================
async def check_redis_health() -> bool:
    """Test Redis connection."""
    try:
        client = await get_redis_client()
        await client.ping()
        return True
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return False
__all__ = [
    "get_redis_client",
    "get_redis_client_sync",
    "close_redis",
    "check_redis_health",
    "REDIS_URL",
    "REDIS_CHANNELS",
]