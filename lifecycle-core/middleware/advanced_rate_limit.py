from typing import Optional, Callable
import time
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
class AdvancedRateLimiter:
    """
    Advanced rate limiter with multiple strategies
    """
    def __init__(self, redis_client=None):
        self.redis = redis_client
        self.memory_store = defaultdict(list)  # Fallback to memory
        self.burst_store = defaultdict(int)
    async def check_rate_limit(
        self, key: str, limit: int, window: int, burst_limit: Optional[int] = None
    ) -> tuple[bool, dict]:
        """
        Check if request is within rate limit
        Args:
            key: Unique identifier (IP, user_id, etc.)
            limit: Number of requests allowed
            window: Time window in seconds
            burst_limit: Maximum burst requests (optional)
        Returns:
            (allowed, info_dict)
        """
        now = time.time()
        if self.redis:
            return await self._check_redis(key, limit, window, burst_limit, now)
        else:
            return self._check_memory(key, limit, window, burst_limit, now)
    async def _check_redis(
        self, key: str, limit: int, window: int, burst_limit: Optional[int], now: float
    ):
        """Redis-based rate limiting"""
        redis_key = f"ratelimit:{key}"
        # Get current count
        pipe = self.redis.pipeline()
        pipe.zremrangebyscore(redis_key, 0, now - window)
        pipe.zcard(redis_key)
        pipe.zadd(redis_key, {str(now): now})
        pipe.expire(redis_key, window)
        results = await pipe.execute()
        current_count = results[1]
        # Check burst limit
        if burst_limit:
            burst_key = f"burst:{key}"
            burst_count = await self.redis.incr(burst_key)
            await self.redis.expire(burst_key, 1)  # 1 second window
            if burst_count > burst_limit:
                return False, {
                    "limit": limit,
                    "remaining": 0,
                    "reset": int(now + window),
                    "retry_after": 1,
                    "reason": "burst_limit_exceeded",
                }
        # Check rate limit
        allowed = current_count <= limit
        remaining = max(0, limit - current_count)
        return allowed, {
            "limit": limit,
            "remaining": remaining,
            "reset": int(now + window),
            "retry_after": window if not allowed else 0,
        }
    def _check_memory(
        self, key: str, limit: int, window: int, burst_limit: Optional[int], now: float
    ):
        """Memory-based rate limiting (fallback)"""
        # Clean old entries
        self.memory_store[key] = [
            timestamp
            for timestamp in self.memory_store[key]
            if now - timestamp < window
        ]
        # Check burst
        if burst_limit:
            recent_requests = sum(1 for t in self.memory_store[key] if now - t < 1)
            if recent_requests >= burst_limit:
                return False, {
                    "limit": limit,
                    "remaining": 0,
                    "reset": int(now + window),
                    "retry_after": 1,
                    "reason": "burst_limit_exceeded",
                }
        # Check rate limit
        current_count = len(self.memory_store[key])
        allowed = current_count < limit
        if allowed:
            self.memory_store[key].append(now)
        remaining = max(0, limit - current_count - 1)
        return allowed, {
            "limit": limit,
            "remaining": remaining,
            "reset": int(now + window),
            "retry_after": window if not allowed else 0,
        }
# Rate limit configurations
RATE_LIMITS = {
    "default": {"limit": 100, "window": 60, "burst": 20}, # TODO: Extract Magic Number to Constant
    "auth": {"limit": 5, "window": 60, "burst": 3}, # TODO: Extract Magic Number to Constant
    "trading": {"limit": 30, "window": 60, "burst": 10}, # TODO: Extract Magic Number to Constant
    "data": {"limit": 60, "window": 60, "burst": 15}, # TODO: Extract Magic Number to Constant
    "admin": {"limit": 200, "window": 60, "burst": 50}, # TODO: Extract Magic Number to Constant
}
def get_client_identifier(request: Request) -> str:
    """Get unique client identifier"""
    # Try to get user ID from token
    user_id = getattr(request.state, "user_id", None)
    if user_id:
        # SECURITY: Sanitize user_id to prevent XSS (CWE-79)
        safe_user_id = str(user_id).replace("<", "").replace(">", "")[:50] # TODO: Extract Magic Number to Constant
        return f"user:{safe_user_id}"
    # Fallback to IP address
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        ip = forwarded.split(",")[0].strip()
    else:
        ip = request.client.host if request.client else "unknown"
    # SECURITY: Sanitize IP to prevent XSS (CWE-79)
    import re
    # Only allow valid IP characters (IPv4/IPv6)
    safe_ip = re.sub(r"[^a-fA-F0-9\.:]+", "", ip)[:45] # TODO: Extract Magic Number to Constant
    return f"ip:{safe_ip}"
def create_rate_limit_middleware(limiter: AdvancedRateLimiter):
    """Create rate limit middleware"""
    async def rate_limit_middleware(request: Request, call_next: Callable):
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/ping"]:
            return await call_next(request)
        # Get identifier (sanitized in helper)
        client_id = get_client_identifier(request)
        # Determine rate limit tier
        path = request.url.path
        if path.startswith("/api/v1/auth"):
            tier = "auth"
        elif path.startswith("/api/v1/trade"):
            tier = "trading"
        elif path.startswith("/api/v1/superadmin"):
            tier = "admin"
        elif path.startswith("/api/v1/ticker") or path.startswith("/api/v1/market"):
            tier = "data"
        else:
            tier = "default"
        config = RATE_LIMITS.get(tier, RATE_LIMITS["default"])
        # Dynamic SaaS Limits Integration
        user_tier = getattr(request.state, "user_tier", SubscriptionTier.FREE.value)
        
        # Helper to safely get tier config, handling case sensitivity or missing keys
        tier_config = {}
        if user_tier in BILLING_TIER_CONFIGS:
             tier_config = BILLING_TIER_CONFIGS[user_tier]
        elif user_tier.upper() in BILLING_TIER_CONFIGS:
             tier_config = BILLING_TIER_CONFIGS[user_tier.upper()]
        else:
             tier_config = BILLING_TIER_CONFIGS[SubscriptionTier.FREE.value]
        tier_limits = tier_config.get("limits", {})
        # Override limit if tier specifies it (SaaS Priority)
        # Convert requests per hour to requests per minute (window is 60s)
        max_api_calls_hour = tier_limits.get("max_api_calls_per_hour", 100)
        dynamic_limit = max_api_calls_hour // 60 if max_api_calls_hour != -1 else -1
        limit_to_use = config["limit"]
        if dynamic_limit != -1:
            limit_to_use = max(
                limit_to_use, dynamic_limit
            )  # Use higher of static config or tier limit
        elif dynamic_limit == -1:
            limit_to_use = 1000000  # Unlimited for enterprise # TODO: Extract Magic Number to Constant
        # Check rate limit
        allowed, info = await limiter.check_rate_limit(
            client_id, limit_to_use, config["window"], config.get("burst")
        )
        # Add rate limit headers
        response = None
        if allowed:
            response = await call_next(request)
        else:
            response = JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Rate limit exceeded",
                    "retry_after": info["retry_after"],
                },
            )
        # Set headers
        response.headers["X-RateLimit-Limit"] = str(info["limit"])
        response.headers["X-RateLimit-Remaining"] = str(info["remaining"])
        response.headers["X-RateLimit-Reset"] = str(info["reset"])
        if not allowed:
            response.headers["Retry-After"] = str(info["retry_after"])
        return response
    return rate_limit_middleware
