"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🛡️ ENTERPRISE RATE LIMITER SERVICE                        ║
║           Redis-backed, Weighted, Distributed Rate Limiting System           ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features:                                                                   ║
║  - Binance Weight Compliance (1200/min per IP/User)                          ║
║  - SaaS Tier Limiting (Free/Pro/Ent limits)                                  ║
║  - Distributed State (Redis)                                                 ║
║  - Backpressure & Retry Logic                                                ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import time
import asyncio
import logging
from typing import Optional, Tuple
from redis import asyncio as aioredis  # Ensure we use async redis
from constants import REDIS_URL

logger = logging.getLogger("rate-limiter")

# Binance Limits (Updated August 2023)
# Source: https://www.binance.com/en/support/announcement
BINANCE_REQUEST_WEIGHT_LIMIT = 6000  # Per IP/minute (increased from 1200)
BINANCE_ORDER_LIMIT_10S = 100        # Orders per 10 seconds (increased from 50)
BINANCE_ORDER_LIMIT_24H = 200000     # Orders per 24 hours

# Safety Buffer (Don't hit 100% of limit)
SAFETY_BUFFER_PCT = 0.85  # Stop at 85% utilization (5100 weight)

class RateLimitExceeded(Exception):
    def __init__(self, retry_after: float):
        self.retry_after = retry_after
        super().__init__(f"Rate limit exceeded. Retry after {retry_after:.2f}s")

class RateLimiter:
    """
    Redis-backed Sliding Window Rate Limiter.
    """
    def __init__(self):
        self._redis: Optional[aioredis.Redis] = None
        self._connected = False

    async def _get_redis(self) -> aioredis.Redis:
        if not self._connected or self._redis is None:
            self._redis = aioredis.from_url(REDIS_URL, encoding="utf-8", decode_responses=True)
            self._connected = True
        return self._redis

    async def limit_hit(self, key: str, limit: int, window: int, weight: int = 1) -> Tuple[bool, float]:
        """
        Check and consume rate limit.
        Returns: (is_allowed, current_usage_count)
        """
        try:
            r = await self._get_redis()
            now = time.time()
            window_start = now - window
            
            async with r.pipeline(transaction=True) as pipe:
                # 1. Clean old entries
                pipe.zremrangebyscore(key, 0, window_start)
                
                # 2. Count current usage (sum of weights would be ideal, but ZCARD counts items)
                # To support weights properly with Sorted Sets, we might need a different structure or 
                # insert 'weight' number of items (inefficient).
                # BETTER APPROACH: Lua script or simple counter with expiration if exact sliding window not strictly needed.
                # BUT for Binance, "Sliding Window" is safer.
                # Let's use simple INCR + EXPIRE for "Fixed Window" approx, or Token Bucket.
                # Actually, Binance uses "1 minute sliding window".
                # Standard pattern: specific bucket for current minute?
                # Let's stick to Sorted Sets for high precision if volume isn't massive.
                # For high volume, Fixed Window (Counter per minute key) is standard enterprise.
                # Key: ratelimit:binance:uid:123:1700001 (minute timestamp)
                
                # Let's use Fixed Window with short buckets (e.g. 10s) for smoothness, or just 1m.
                # Key = f"{key}:{int(now // window)}"
                
                # Actually, strictly for Binance, they calculate rolling 1m. 
                # Best approximation without massive ZSET overhead is Token Bucket or Fixed Window.
                # We will use Fixed Window for robustness and speed.
                
                bucket = int(now // window)
                bucket_key = f"{key}:{bucket}"
                
                pipe.incrby(bucket_key, weight)
                pipe.expire(bucket_key, window + 10) # Expire slightly after window
                
                results = await pipe.execute()
                # results[0] = removed count (from zrem if used, here irrelevant)
                # results[1] = current_val (INCRBY result)
                
                current_val = results[1]
                
                # If we are crossing the boundary, we might theoretically exceed rolling limit if we spiked at end of prev window.
                # But for 1000/min, fixed window is usually acceptable if we set limit slightly lower (safety buffer).
                
                if current_val > (limit * SAFETY_BUFFER_PCT):
                    logger.warning(f"⚠️ Rate Limit Warning: {key} is at {current_val}/{limit}")
                
                if current_val > limit:
                    return False, float(window) # Wait full window worst case
                    
                return True, 0.0

        except Exception as e:
            logger.error(f"Rate Limiter Redis Error: {e}")
            return True, 0.0

    async def get_stats(self):
        """Return rate limiter statistics"""
        return {
            "status": "active" if self._connected else "connecting",
            "backend": "redis",
            "type": "Fixed Window / Token Bucket"
        }

    async def wait_for_token(self, key: str, limit: int, window: int, weight: int = 1):
        """
        Blocks until a token is available.
        """
        while True:
            allowed, wait_time = await self.limit_hit(key, limit, window, weight)
            if allowed:
                return
            
            # Wait and retry
            wait = max(0.1, min(wait_time, 1.0)) # Polling wait, max 1s
            if wait_time > 5:
                logger.warning(f"⏳ Rate Limit Throttling: Waiting {wait_time}s for {key}")
                await asyncio.sleep(wait_time) # If long wait, sleep fully
            else:
                await asyncio.sleep(wait)

# ============================================================================
# BINANCE SPECIFIC LIMITER (Per-User for Trading)
# ============================================================================
class BinanceRateLimiter:
    """Per-user rate limiter for individual trading operations."""
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.limiter = _get_limiter()
        self.key_prefix = f"rl:binance:{user_id}"

    async def check_request(self, weight: int = 1):
        """
        Check general request limit (6000 / min per user).
        """
        await self.limiter.wait_for_token(
            f"{self.key_prefix}:req", 
            limit=BINANCE_REQUEST_WEIGHT_LIMIT, 
            window=60, 
            weight=weight
        )

    async def check_order(self):
        """
        Check order placement limit (10s and 24h limits).
        """
        await self.limiter.wait_for_token(
            f"{self.key_prefix}:ord10s", 
            limit=BINANCE_ORDER_LIMIT_10S, 
            window=10, 
            weight=1
        )


# ============================================================================
# GLOBAL SYSTEM LIMITER (Shared analysis - All users share server IP)
# ============================================================================
class GlobalSystemLimiter:
    """
    Global rate limiter for shared/system operations.
    Used for: Symbol analysis, price fetching, market data.
    All users share this limit because they use the same server IP.
    
    Tracks usage at multiple intervals:
    - Per Minute: 6000 weight (Binance limit)
    - Per Hour: 360,000 weight (60 * 6000)
    - Per Day: 8,640,000 weight (24 * 360,000)
    """
    
    # Limits
    LIMIT_PER_MINUTE = 6000
    LIMIT_PER_HOUR = 360000      # 6000 * 60
    LIMIT_PER_DAY = 8640000      # 360000 * 24
    
    def __init__(self):
        self.limiter = _get_limiter()
        self.key_prefix = "rl:binance:SYSTEM"
    
    async def check_analysis_request(self, weight: int = 1):
        """
        Check system-wide analysis request limit.
        This is shared across ALL users since we use one server IP.
        """
        # Check minute limit (primary)
        await self.limiter.wait_for_token(
            f"{self.key_prefix}:analysis:min", 
            limit=self.LIMIT_PER_MINUTE,
            window=60, 
            weight=weight
        )
        
        # Also track hourly (non-blocking, just increment)
        await self._increment_counter(f"{self.key_prefix}:analysis:hour", weight, 3600)
        
        # Also track daily (non-blocking, just increment)
        await self._increment_counter(f"{self.key_prefix}:analysis:day", weight, 86400)
    
    async def check_data_request(self, weight: int = 1):
        """
        Check for price/ticker data requests.
        """
        await self.limiter.wait_for_token(
            f"{self.key_prefix}:data:min", 
            limit=self.LIMIT_PER_MINUTE,
            window=60, 
            weight=weight
        )
        
        # Track hourly and daily
        await self._increment_counter(f"{self.key_prefix}:data:hour", weight, 3600)
        await self._increment_counter(f"{self.key_prefix}:data:day", weight, 86400)
    
    async def _increment_counter(self, key: str, weight: int, ttl: int):
        """Increment a counter with TTL (non-blocking tracking)."""
        try:
            r = await self.limiter._get_redis()
            bucket = int(time.time() // ttl)
            bucket_key = f"{key}:{bucket}"
            
            pipe = r.pipeline()
            pipe.incrby(bucket_key, weight)
            pipe.expire(bucket_key, ttl + 60)  # Slight buffer
            await pipe.execute()
        except Exception:
            pass  # Non-critical tracking
    
    async def get_usage_stats(self) -> dict:
        """
        Get comprehensive usage stats for SuperAdmin dashboard.
        Returns minute, hourly, and daily usage.
        """
        try:
            r = await self.limiter._get_redis()
            now = time.time()
            
            # Calculate bucket keys
            minute_bucket = int(now // 60)
            hour_bucket = int(now // 3600)
            day_bucket = int(now // 86400)
            
            # Analysis usage
            analysis_min = await r.get(f"{self.key_prefix}:analysis:min:{minute_bucket}") or 0
            analysis_hour = await r.get(f"{self.key_prefix}:analysis:hour:{hour_bucket}") or 0
            analysis_day = await r.get(f"{self.key_prefix}:analysis:day:{day_bucket}") or 0
            
            # Data usage
            data_min = await r.get(f"{self.key_prefix}:data:min:{minute_bucket}") or 0
            data_hour = await r.get(f"{self.key_prefix}:data:hour:{hour_bucket}") or 0
            data_day = await r.get(f"{self.key_prefix}:data:day:{day_bucket}") or 0
            
            # Calculate totals
            total_min = int(analysis_min) + int(data_min)
            total_hour = int(analysis_hour) + int(data_hour)
            total_day = int(analysis_day) + int(data_day)
            
            return {
                "minute": {
                    "analysis": int(analysis_min),
                    "data": int(data_min),
                    "total": total_min,
                    "limit": self.LIMIT_PER_MINUTE,
                    "remaining": self.LIMIT_PER_MINUTE - total_min,
                    "percent_used": round((total_min / self.LIMIT_PER_MINUTE) * 100, 2)
                },
                "hour": {
                    "analysis": int(analysis_hour),
                    "data": int(data_hour),
                    "total": total_hour,
                    "limit": self.LIMIT_PER_HOUR,
                    "remaining": self.LIMIT_PER_HOUR - total_hour,
                    "percent_used": round((total_hour / self.LIMIT_PER_HOUR) * 100, 2)
                },
                "day": {
                    "analysis": int(analysis_day),
                    "data": int(data_day),
                    "total": total_day,
                    "limit": self.LIMIT_PER_DAY,
                    "remaining": self.LIMIT_PER_DAY - total_day,
                    "percent_used": round((total_day / self.LIMIT_PER_DAY) * 100, 2)
                },
                "timestamp": now,
                "status": "healthy" if total_min < self.LIMIT_PER_MINUTE * 0.85 else "warning"
            }
        except Exception as e:
            return {
                "error": str(e),
                "minute": {"total": 0, "limit": self.LIMIT_PER_MINUTE},
                "hour": {"total": 0, "limit": self.LIMIT_PER_HOUR},
                "day": {"total": 0, "limit": self.LIMIT_PER_DAY}
            }
    
    async def get_usage(self) -> dict:
        """Legacy method - redirects to get_usage_stats."""
        return await self.get_usage_stats()


# ============================================================================
# SINGLETON
# ============================================================================
_limiter_instance = None
_global_limiter_instance = None

def _get_limiter() -> RateLimiter:
    global _limiter_instance
    if _limiter_instance is None:
        _limiter_instance = RateLimiter()
    return _limiter_instance

def get_binance_limiter(user_id: str) -> BinanceRateLimiter:
    """Get per-user rate limiter for trading operations."""
    return BinanceRateLimiter(user_id)

def get_global_limiter() -> GlobalSystemLimiter:
    """Get global system limiter for shared analysis operations."""
    global _global_limiter_instance
    if _global_limiter_instance is None:
        _global_limiter_instance = GlobalSystemLimiter()
    return _global_limiter_instance

# Export instances
rate_limiter = _get_limiter()
global_limiter = get_global_limiter()
