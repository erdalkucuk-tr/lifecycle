from typing import Optional
from typing import Tuple
from decimal import Decimal
"""
Enterprise Rate Limiter Service - Redis-backed Rate Limiting
Uses centralized config from shared/config/central_config.py
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import time
import asyncio
import logging
from redis import asyncio as aioredis
from internal.config import RATE_LIMITER_CONFIG
from services.redis_service import get_redis_client
BINANCE_REQUEST_WEIGHT_LIMIT = RATE_LIMITER_CONFIG["BINANCE_REQUEST_WEIGHT_LIMIT"]
BINANCE_ORDER_LIMIT_10S = RATE_LIMITER_CONFIG["BINANCE_ORDER_LIMIT_10S"]
_BINANCE_ORDER_LIMIT_24H = RATE_LIMITER_CONFIG["BINANCE_ORDER_LIMIT_24H"]
SAFETY_BUFFER_PCT = RATE_LIMITER_CONFIG["SAFETY_BUFFER_PCT"]
logger = logging.getLogger("rate-limiter")
class RateLimitExceeded(Exception):
    def __init__(self, retry_after: float):
        self.retry_after = retry_after
        super().__init__(f"Rate limit exceeded. Retry after {retry_after:.2f}s")
class RateLimiter:
    def __init__(self):
        self._redis: Optional[aioredis.Redis] = None
        self._connected = False
    async def _get_redis(self) -> aioredis.Redis:
        if not self._connected or self._redis is None:
            self._redis = await get_redis_client()
            self._connected = True
        return self._redis
    async def limit_hit(
        self, key: str, limit: int, window: int, weight: int = 1
    ) -> Tuple[bool, float]:
        try:
            r = await self._get_redis()
            now = time.time()
            bucket = int(now // window)
            bucket_key = f"{key}:{bucket}"
            async with r.pipeline(transaction=True) as pipe:
                pipe.incrby(bucket_key, weight)
                pipe.expire(bucket_key, window + 10)
                results = await pipe.execute()
                current_val = results[0]
                if current_val > (limit * SAFETY_BUFFER_PCT):
                    logger.warning(
                        f"Rate Limit Warning: {key} at {current_val}/{limit}"
                    )
                if current_val > limit:
                    return False, Decimal(str(window))
                return True, 0.0
        except Exception as e:
            logger.error(f"Rate Limiter Error: {e}")
            return True, 0.0
    async def wait_for_token(self, key: str, limit: int, window: int, weight: int = 1):
        while True:
            allowed, wait_time = await self.limit_hit(key, limit, window, weight)
            if allowed:
                return
            wait = max(0.1, min(wait_time, 1.0)) # TODO: Extract Magic Number to Constant
            await asyncio.sleep(wait if wait_time <= 5 else wait_time) # TODO: Extract Magic Number to Constant
class BinanceRateLimiter:
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.limiter = _get_limiter()
        self.key_prefix = f"rl:binance:{user_id}"
    async def check_request(self, weight: int = 1):
        await self.limiter.wait_for_token(
            f"{self.key_prefix}:req", BINANCE_REQUEST_WEIGHT_LIMIT, 60, weight
        )
    async def check_order(self):
        await self.limiter.wait_for_token(
            f"{self.key_prefix}:ord10s", BINANCE_ORDER_LIMIT_10S, 10, 1
        )
class GlobalSystemLimiter:
    LIMIT_PER_MINUTE = RATE_LIMITER_CONFIG["SYSTEM_LIMIT_PER_MINUTE"]
    LIMIT_PER_HOUR = RATE_LIMITER_CONFIG["SYSTEM_LIMIT_PER_HOUR"]
    LIMIT_PER_DAY = RATE_LIMITER_CONFIG["SYSTEM_LIMIT_PER_DAY"]
    def __init__(self):
        self.limiter = _get_limiter()
        self.key_prefix = "rl:binance:SYSTEM"
    async def check_analysis_request(self, weight: int = 1):
        await self._check_global_limit(weight, "analysis")
    async def check_trade_request(self, weight: int = 1):
        await self._check_global_limit(weight, "trade")
    async def _check_global_limit(self, weight: int, category: str):
        if await self.is_in_cooldown():
            raise Exception("System in cooldown - requests blocked")
        await self.limiter.wait_for_token(
            f"{self.key_prefix}:global:min", self.LIMIT_PER_MINUTE, 60, weight
        )
    async def is_in_cooldown(self) -> bool:
        try:
            r = await self.limiter._get_redis()
            return await r.exists(f"{self.key_prefix}:cooldown") > 0
        except Exception:
            return False
    async def trigger_cooldown(self, seconds: int):
        try:
            r = await self.limiter._get_redis()
            await r.set(f"{self.key_prefix}:cooldown", "1", ex=seconds)
            logger.warning(f"COOLDOWN ACTIVATED for {seconds}s")
        except Exception as e:
            logger.error(f"trigger_cooldown failed: {e}")
    async def get_usage_stats(self) -> dict:
        return {"status": "active", "limit_per_minute": self.LIMIT_PER_MINUTE}
_limiter_instance = None
_global_limiter_instance = None
def _get_limiter() -> RateLimiter:
    global _limiter_instance
    if _limiter_instance is None:
        _limiter_instance = RateLimiter()
    return _limiter_instance
def get_binance_limiter(user_id: str) -> BinanceRateLimiter:
    """Automated docstring for get_binance_limiter."""
    return BinanceRateLimiter(user_id)
def get_global_limiter() -> GlobalSystemLimiter:
    """Automated docstring for get_global_limiter."""
    global _global_limiter_instance
    if _global_limiter_instance is None:
        _global_limiter_instance = GlobalSystemLimiter()
    return _global_limiter_instance
_rate_limiter = _get_limiter()
global_limiter = get_global_limiter()