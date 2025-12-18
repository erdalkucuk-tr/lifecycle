"""
Rate Limiting Middleware
Protects API from abuse with Redis-based rate limiting
"""
import time
import logging
from typing import Dict, Optional
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import json

logger = logging.getLogger("rate-limit")

# Try to import Redis
try:
    from redis import asyncio as aioredis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available, using in-memory fallback")


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware with Redis support
    Falls back to in-memory if Redis unavailable
    """
    
    def __init__(self, app, requests_per_minute: int = 60, redis_url: str = None):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.redis_url = redis_url
        self.redis_client: Optional[aioredis.Redis] = None
        self.fallback_storage: Dict[str, list] = {}  # Fallback for no Redis
        self.use_redis = False
        
    async def setup_redis(self):
        """Setup Redis connection"""
        if REDIS_AVAILABLE and self.redis_url and not self.redis_client:
            try:
                self.redis_client = await aioredis.from_url(
                    self.redis_url,
                    encoding="utf-8",
                    decode_responses=True
                )
                # Test connection
                await self.redis_client.ping()
                self.use_redis = True
                logger.info("✅ Rate limiting using Redis")
            except Exception as e:
                logger.warning(f"⚠️ Redis connection failed, using in-memory: {e}")
                self.use_redis = False
    
    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request"""
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"
    
    async def check_rate_limit(self, key: str, limit: int, window: int) -> tuple[bool, int, int]:
        """
        Check if rate limit exceeded
        
        Args:
            key: Unique identifier (IP, user_id, etc.)
            limit: Max requests allowed
            window: Time window in seconds
        
        Returns:
            (is_allowed, remaining, reset_time)
        """
        current_time = int(time.time())
        
        if self.use_redis and self.redis_client:
            # Redis-based rate limiting
            try:
                # Use sorted set for sliding window
                redis_key = f"ratelimit:{key}"
                
                # Remove old entries
                await self.redis_client.zremrangebyscore(
                    redis_key,
                    0,
                    current_time - window
                )
                
                # Count current requests
                count = await self.redis_client.zcard(redis_key)
                
                if count < limit:
                    # Add new request
                    await self.redis_client.zadd(
                        redis_key,
                        {str(current_time): current_time}
                    )
                    await self.redis_client.expire(redis_key, window)
                    remaining = limit - count - 1
                    return True, remaining, current_time + window
                else:
                    # Rate limit exceeded
                    oldest = await self.redis_client.zrange(redis_key, 0, 0, withscores=True)
                    reset_time = int(oldest[0][1]) + window if oldest else current_time + window
                    return False, 0, reset_time
                    
            except Exception as e:
                logger.error(f"Redis rate limit error: {e}, falling back to in-memory")
                self.use_redis = False
        
        # Fallback: In-memory rate limiting
        if key not in self.fallback_storage:
            self.fallback_storage[key] = []
        
        # Remove old timestamps
        self.fallback_storage[key] = [
            ts for ts in self.fallback_storage[key]
            if current_time - ts < window
        ]
        
        if len(self.fallback_storage[key]) < limit:
            self.fallback_storage[key].append(current_time)
            remaining = limit - len(self.fallback_storage[key])
            return True, remaining, current_time + window
        else:
            reset_time = self.fallback_storage[key][0] + window
            return False, 0, reset_time
    
    async def dispatch(self, request: Request, call_next):
        """Process request with rate limiting"""
        
        # Ensure Redis is set up if configured
        if not self.redis_client and REDIS_AVAILABLE and self.redis_url:
            await self.setup_redis()
        
        # Skip rate limiting for certain paths
        if request.url.path.startswith("/docs") or request.url.path.startswith("/openapi") or request.url.path.startswith("/health"):
            return await call_next(request)
        
        client_ip = self._get_client_ip(request)
        
        # Check rate limit
        is_allowed, remaining, reset_time = await self.check_rate_limit(
            key=client_ip,
            limit=self.requests_per_minute,
            window=60
        )
        
        if not is_allowed:
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return Response(
                content=json.dumps({
                    "detail": "Too many requests. Please try again later.",
                    "retry_after": reset_time - int(time.time())
                }),
                status_code=429,
                media_type="application/json",
                headers={
                    "X-RateLimit-Limit": str(self.requests_per_minute),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(reset_time),
                    "Retry-After": str(reset_time - int(time.time()))
                }
            )
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset_time)
        
        return response


class LoginRateLimiter:
    """
    Specific rate limiter for login attempts to prevent brute-force attacks.
    Uses in-memory storage (can be upgraded to Redis if needed)
    """
    
    def __init__(self, max_attempts: int = 5, lockout_duration: int = 300):
        """
        Args:
            max_attempts: Maximum login attempts before lockout
            lockout_duration: Lockout duration in seconds (default: 5 minutes)
        """
        from collections import defaultdict
        from datetime import datetime, timedelta
        
        self.max_attempts = max_attempts
        self.lockout_duration = lockout_duration
        self.attempts: Dict[str, list] = defaultdict(list)
        self.lockouts: Dict[str, datetime] = {}
        self.datetime = datetime
        self.timedelta = timedelta
    
    def is_locked_out(self, identifier: str) -> bool:
        """
        Check if an identifier (IP or email) is currently locked out
        
        Args:
            identifier: IP address or email
        
        Returns:
            bool: True if locked out
        """
        if identifier in self.lockouts:
            if self.datetime.utcnow() < self.lockouts[identifier]:
                return True
            else:
                # Lockout expired, remove it
                del self.lockouts[identifier]
                if identifier in self.attempts:
                    del self.attempts[identifier]
        return False
    
    def record_attempt(self, identifier: str, success: bool = False):
        """
        Record a login attempt
        
        Args:
            identifier: IP address or email
            success: Whether the attempt was successful
        """
        if success:
            # Clear attempts on successful login
            if identifier in self.attempts:
                del self.attempts[identifier]
            if identifier in self.lockouts:
                del self.lockouts[identifier]
            return
        
        # Record failed attempt
        current_time = self.datetime.utcnow()
        cutoff_time = current_time - self.timedelta(seconds=self.lockout_duration)
        
        # Clean old attempts
        self.attempts[identifier] = [
            t for t in self.attempts[identifier]
            if t > cutoff_time
        ]
        
        # Add new attempt
        self.attempts[identifier].append(current_time)
        
        # Check if should lock out
        if len(self.attempts[identifier]) >= self.max_attempts:
            self.lockouts[identifier] = current_time + self.timedelta(seconds=self.lockout_duration)
            logger.warning(f"Login lockout activated for: {identifier}")
    
    def get_remaining_attempts(self, identifier: str) -> int:
        """
        Get remaining login attempts before lockout
        
        Args:
            identifier: IP address or email
        
        Returns:
            int: Remaining attempts
        """
        if self.is_locked_out(identifier):
            return 0
        
        current_attempts = len(self.attempts.get(identifier, []))
        return max(0, self.max_attempts - current_attempts)
    
    def get_lockout_time_remaining(self, identifier: str) -> Optional[int]:
        """
        Get remaining lockout time in seconds
        
        Args:
            identifier: IP address or email
        
        Returns:
            Optional[int]: Seconds remaining, or None if not locked out
        """
        if identifier in self.lockouts:
            remaining = (self.lockouts[identifier] - self.datetime.utcnow()).total_seconds()
            return max(0, int(remaining))
        return None


# Global instances
login_rate_limiter = LoginRateLimiter(max_attempts=5, lockout_duration=300)
