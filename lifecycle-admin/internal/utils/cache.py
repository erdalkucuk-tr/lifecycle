"""
Redis Caching Utilities for Performance Optimization
"""
import logging
import json
import functools
from typing import Optional, Callable, Any
logger = logging.getLogger("cache_utils")
# Redis client (will be initialized in main.py)
redis_client: Optional[aioredis.Redis] = None
async def init_redis_cache():
    """Initialize Redis cache client"""
    global redis_client
    try:
        redis_client = await get_redis_client()
    except Exception as e:
        logger.error(f"⚠️ Redis cache initialization failed: {e}")
        redis_client = None
async def close_redis_cache():
    """Close Redis cache client"""
    # redis_client is read from module scope
    if redis_client:
        await redis_client.close()
#         print("✅ Redis cache closed")
def cache(
    expire: int = 60, key_prefix: str = "cache", key_builder: Optional[Callable] = None
):
    """
    Cache decorator for async functions
    Args:
        expire: Cache expiration in seconds
        key_prefix: Prefix for cache keys
        key_builder: Custom function to build cache key
    Usage:
        @cache(expire=300)
        async def get_ticker_data(symbol: str):
            return await fetch_from_binance(symbol)
    """
    def decorator(func: Callable) -> Callable:
        """Automated docstring for decorator."""
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            # If Redis not available, call function directly
            if not redis_client:
                return await func(*args, **kwargs)
            # Build cache key
            if key_builder:
                cache_key = key_builder(*args, **kwargs)
            else:
                # Default key builder
                func_name = func.__name__
                args_str = "_".join(str(arg) for arg in args)
                kwargs_str = "_".join(f"{k}={v}" for k, v in sorted(kwargs.items()))
                cache_key = f"{key_prefix}:{func_name}:{args_str}:{kwargs_str}"
            try:
                # Try to get from cache
                cached_value = await redis_client.get(cache_key)
                if cached_value:
                    return json.loads(cached_value)
                # Call function and cache result
                result = await func(*args, **kwargs)
                await redis_client.setex(
                    cache_key, expire, json.dumps(result, default=str)
                )
                return result
            except Exception as e:
                # Fallback to direct call
                return await func(*args, **kwargs)
        return wrapper
    return decorator
async def invalidate_cache(pattern: str):
    """
    Invalidate cache keys matching pattern
    Args:
        pattern: Redis key pattern (e.g., "cache:get_ticker_data:*")
    """
    if not redis_client:
        return
    try:
        cursor = 0
        while True:
            cursor, keys = await redis_client.scan(cursor, match=pattern, count=100)
            if keys:
                await redis_client.delete(*keys)
            if cursor == 0:
                break
    except Exception as e:
        logger.warning(f"Cache invalidation error: {e}")
async def get_cached(key: str) -> Optional[Any]:
    """Get value from cache"""
    if not redis_client:
        return None
    try:
        value = await redis_client.get(key)
        return json.loads(value) if value else None
    except Exception:
        return None
async def set_cached(key: str, value: Any, expire: int = 60):
    """Set value in cache"""
    if not redis_client:
        return
    try:
        await redis_client.setex(key, expire, json.dumps(value, default=str))
    except Exception as e:
        logger.warning(f"Cache set error: {e}")
# Specific cache utilities
class CacheKeys:
    """Predefined cache keys"""
    _TICKER_DATA = "cache:ticker:{symbol}"
    _USER_PORTFOLIO = "cache:portfolio:{user_id}"
    _BOT_STATUS = "cache:bot_status:{user_id}"
    _PERFORMANCE_STATS = "cache:performance:{user_id}"
    _SYSTEM_STATUS = "cache:system_status"
    _ACTIVE_COINS = "cache:active_coins"
    @staticmethod
    def ticker(symbol: str) -> str:
        """Automated docstring for ticker."""
        return CacheKeys.TICKER_DATA.format(symbol=symbol)
    @staticmethod
    def portfolio(user_id: int) -> str:
        """Automated docstring for portfolio."""
        return CacheKeys.USER_PORTFOLIO.format(user_id=user_id)
    @staticmethod
    def bot_status(user_id: int) -> str:
        """Automated docstring for bot_status."""
        return CacheKeys.BOT_STATUS.format(user_id=user_id)
    @staticmethod
    def performance(user_id: int) -> str:
        """Automated docstring for performance."""
        return CacheKeys.PERFORMANCE_STATS.format(user_id=user_id)