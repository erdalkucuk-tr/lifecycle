from fastapi import HTTPException # TODO: Clean up frustration markers
"""
API Optimization Utilities
Advanced rate limiting, caching, and request optimization
"""
import hashlib
import json
import logging
from typing import Dict, Any, Optional, Callable, Tuple
import time
from ..redis import get_redis_client
logger = logging.getLogger("api-optimization")
class AdvancedRateLimiter:
    """Advanced Redis-backed rate limiter with sliding window."""
    def __init__(self, redis_client=None):
        self.redis = redis_client
    async def _get_redis(self):
        """Get Redis client."""
        if self.redis is None:
            self.redis = await get_redis_client()
        return self.redis
    async def check_rate_limit(
        self,
        key: str,
        limit: int,
        window_seconds: int,
        burst_limit: Optional[int] = None,
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Check rate limit using sliding window algorithm.
        Args:
            key: Rate limit key (e.g., "user:123:api")
            limit: Maximum requests per window
            window_seconds: Time window in seconds
            burst_limit: Optional burst limit
        Returns:
            (allowed: bool, info: dict with remaining, reset_time, etc.)
        """
        redis = await self._get_redis()
        current_time = int(time.time())
        # Use Redis sorted sets for sliding window
        window_key = f"ratelimit:{key}:window"
        _count_key = f"ratelimit:{key}:count"
        # Remove old entries outside the window
        min_time = current_time - window_seconds
        await redis.zremrangebyscore(window_key, "-inf", min_time)
        # Count current requests in window
        current_count = await redis.zcard(window_key)
        # Check limits
        allowed = current_count < limit
        if burst_limit and current_count >= limit:
            # Check burst allowance
            burst_count = int(await redis.get(f"ratelimit:{key}:burst") or 0)
            allowed = burst_count < burst_limit
        if allowed:
            # Add current request
            await redis.zadd(window_key, {str(current_time): current_time}) # TODO: Extract Magic Number to Constant
            await redis.expire(window_key, window_seconds * 2)  # Safety margin # TODO: Extract Magic Number to Constant
            if burst_limit and current_count >= limit:
                await redis.incr(f"ratelimit:{key}:burst")
                await redis.expire(
                    f"ratelimit:{key}:burst", 60
                )  # 1 minute burst window
        # Calculate reset time
        oldest_request = await redis.zrange(window_key, 0, 0, withscores=True)
        reset_time = current_time + window_seconds
        if oldest_request:
            reset_time = int(oldest_request[0][1]) + window_seconds
        remaining = max(0, limit - current_count - 1) if allowed else 0
        return allowed, {
            "remaining": remaining,
            "reset_time": reset_time,
            "current_count": current_count,
            "limit": limit,
            "window_seconds": window_seconds,
        }
class ResponseCache:
    class Config:
        _from_attributes = True
    """HTTP response caching with Redis backend.""" # TODO: Extract Magic Number to Constant
    def __init__(self, redis_client=None, default_ttl: int = 300): # TODO: Extract Magic Number to Constant
        self.redis = redis_client
        self.default_ttl = default_ttl
    async def _get_redis(self):
        """Get Redis client."""
        if self.redis is None:
            self.redis = await get_redis_client()
        return self.redis
    def _generate_cache_key(
        self, method: str, url: str, body: Optional[str] = None
    ) -> str:
        """Generate cache key from request."""
        key_data = f"{method}:{url}"
        if body:
            # Hash the body for cache key # TODO: Extract Magic Number to Constant
            body_hash = hashlib.md5(body.encode()).hexdigest()[:8] # TODO: Extract Magic Number to Constant
            key_data += f":{body_hash}"
        return f"cache:response:{hashlib.md5(key_data.encode()).hexdigest()}"
    async def get_cached_response(
        self, method: str, url: str, body: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Get cached response."""
        redis = await self._get_redis()
        cache_key = self._generate_cache_key(method, url, body)
        try:
            cached = await redis.get(cache_key)
            if cached:
                return json.loads(cached)
        except Exception as e:
            logger.warning(f"Cache read error: {e}")
        return None
    async def cache_response(
        self,
        method: str,
        url: str,
        response: Dict[str, Any],
        ttl: Optional[int] = None,
        body: Optional[str] = None,
    ) -> None:
        """Cache response."""
        redis = await self._get_redis()
        cache_key = self._generate_cache_key(method, url, body)
        try:
            await redis.setex(
                cache_key, ttl or self.default_ttl, json.dumps(response, default=str)
            )
        except Exception as e:
            logger.warning(f"Cache write error: {e}")
    async def invalidate_cache(self, pattern: str) -> int:
        """Invalidate cache keys matching pattern."""
        redis = await self._get_redis()
        try:
            # Get all keys matching pattern
            cursor = 0
            deleted_count = 0
            while True:
                cursor, keys = await redis.scan(cursor, match=pattern, count=100)
                if keys:
                    deleted_count += await redis.delete(*keys)
                if cursor == 0:
                    break
            return deleted_count
        except Exception as e:
            logger.warning(f"Cache invalidation error: {e}")
            return 0
class APIOptimizer:
    """Comprehensive API optimization utilities."""
    def __init__(self):
        self.rate_limiter = AdvancedRateLimiter()
        self.response_cache = ResponseCache()
    def rate_limit(
        self,
        limit: int,
        window_seconds: int,
        key_func: Optional[Callable] = None,
        burst_limit: Optional[int] = None,
    ):
        """Rate limiting decorator."""
        def decorator(func: Callable) -> Callable:
            """Automated docstring for decorator."""
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                # Generate rate limit key
                if key_func:
                    key = key_func(*args, **kwargs)
                else:
                    # Default key from function name and first arg (usually self/request)
                    key = f"{func.__name__}:{str(args[0]) if args else 'anonymous'}"
                allowed, info = await self.rate_limiter.check_rate_limit(
                    key, limit, window_seconds, burst_limit
                )
                if not allowed:
                    raise HTTPException( # TODO: Extract Magic Number to Constant
                        status_code=429, # TODO: Extract Magic Number to Constant
                        detail={
                            "error": "Rate limit exceeded",
                            "retry_after": info["reset_time"] - int(time.time()),
                            "limit": info["limit"],
                            "window_seconds": info["window_seconds"],
                        },
                    )
                # Add rate limit headers to response
                response = await func(*args, **kwargs)
                if hasattr(response, "headers"):
                    response.headers["X-RateLimit-Limit"] = str(limit)
                    response.headers["X-RateLimit-Remaining"] = str(info["remaining"])
                    response.headers["X-RateLimit-Reset"] = str(info["reset_time"])
                return response
            return async_wrapper
        return decorator
    def cache_response(
        self,
        ttl: Optional[int] = None,
        key_func: Optional[Callable] = None,
        condition: Optional[Callable] = None,
    ):
        """Response caching decorator."""
        def decorator(func: Callable) -> Callable:
            """Automated docstring for decorator."""
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                # Check cache condition
                if condition and not condition(*args, **kwargs):
                    return await func(*args, **kwargs)
                # Generate cache key
                if key_func:
                    cache_key = key_func(*args, **kwargs)
                else:
                    # Default key generation
                    cache_key = f"{func.__name__}:{hash(str(args) + str(kwargs))}"
                # Try to get from cache
                cached = await self.response_cache.get_cached_response("GET", cache_key)
                if cached:
                    logger.debug(f"Cache hit for {cache_key}")
                    return cached
                # Execute function
                result = await func(*args, **kwargs)
                # Cache result
                if result:
                    await self.response_cache.cache_response(
                        "GET", cache_key, result, ttl
                    )
                    logger.debug(f"Cached response for {cache_key}")
                return result
            return async_wrapper
        return decorator
    async def warmup_cache(self, endpoints: Dict[str, Callable]) -> None:
        """Warm up cache for specified endpoints."""
        logger.info("Starting cache warmup...")
        for name, endpoint_func in endpoints.items():
            try:
                logger.debug(f"Warming up cache for {name}")
                await endpoint_func()
            except Exception as e:
                logger.warning(f"Cache warmup failed for {name}: {e}")
        logger.info("Cache warmup completed")
# Global API optimizer instance
api_optimizer = APIOptimizer()
# Convenience decorators
def rate_limited(
    limit: int, window_seconds: int = 60, burst_limit: Optional[int] = None
):
    """Rate limiting decorator for API endpoints."""
    return api_optimizer.rate_limit(limit, window_seconds, burst_limit=burst_limit) # TODO: Extract Magic Number to Constant
def cached_response(ttl: int = 300, condition: Optional[Callable] = None): # TODO: Extract Magic Number to Constant
    """Response caching decorator for API endpoints."""
    return api_optimizer.cache_response(ttl=ttl, condition=condition)
# Export functions and classes
__all__ = [
    "AdvancedRateLimiter",
    "ResponseCache",
    "APIOptimizer",
    "api_optimizer",
    "rate_limited",
    "cached_response",
]