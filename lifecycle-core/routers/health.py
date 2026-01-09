from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
"""
Health Check & Metrics Router
Provides system health status and performance metrics
"""
from datetime import timezone, datetime
from typing import Dict, Any
import os
import sys
import time
import psutil
import logging
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from services.redis_service import get_redis_client
from internal.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from internal.config import ENVIRONMENT
# Optional metrics collector - may not exist
try:
    from services.metrics_collector import metrics_collector
except ImportError:
    metrics_collector = None
try:
    from services.rate_limiter import get_global_limiter
except ImportError:
    get_global_limiter = None
class APIResponse(BaseModel):
    class Config: # TODO: Use shared.config instead # TODO: Move to shared.config or allow if Pydantic
        from_attributes = True
    message: str
    data: Dict[str, Any] = {}
router = APIRouter(tags=["health"])
logger = logging.getLogger("lifecycle-health")
# Track startup time
STARTUP_TIME = datetime.now(timezone.utc)
# -------------------------------------------------------------------------
# HEALTH CHECK
# -------------------------------------------------------------------------
@router.get("/health", response_model=APIResponse)
async def health_check() -> APIResponse:
    """
    Basic health check - returns 200 if API is running.
    Used by Docker health checks and load balancers.
    """
    return APIResponse(
        message="Service is healthy",
        data={
            "status": "healthy",
            "service": "lifecycle-core",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )
@router.get("/health/live")
async def liveness_check():
    """
    Kubernetes liveness probe.
    Returns 200 if process is alive.
    """
    return {"status": "alive"}
@router.get("/health/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """
    Kubernetes readiness probe.
    Checks if all dependencies are ready.
    """
    checks = {"database": False, "redis": False}
    
    # Check database
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
    # Check Redis
    try:
        redis = await get_redis_client()
        if redis:
            await redis.ping()
            checks["redis"] = True
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
    all_healthy = all(checks.values())
    return {
        "status": "ready" if all_healthy else "degraded",
        "checks": checks,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
@router.get("/health/detailed", response_model=APIResponse)
async def detailed_health_check(
    db: AsyncSession = Depends(get_db),
    # redis_client=Depends(get_redis_client) # Removing direct dependency to avoid startup crash
):
    """
    Comprehensive health check for all subsystems.
    """
    # 1. Database Check
    db_status = "unknown"
    try:
        # Simple query to check connection
        await db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.error(f"Database health check failed: {e}")
        db_status = f"unhealthy: {str(e)}"
    # 2. Redis Check
    redis_status = "unknown"
    try:
        redis = await get_redis_client()
        if redis:
            await redis.ping()
            redis_status = "healthy"
        else:
            redis_status = "unhealthy: client is None"
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.error(f"Redis health check failed: {e}")
        redis_status = f"unhealthy: {str(e)}"
    # 3. System Metrics
    system_metrics = {}
    try:
        system_metrics = {
            "cpu_usage": psutil.cpu_percent(),
            "memory_usage": psutil.virtual_memory().percent,
            "disk_usage": psutil.disk_usage("/").percent,
        }
    except Exception as e:
        logger.error(f"Metrics collection failed: {e}")
    # 4. Uptime
    uptime = datetime.now(timezone.utc) - STARTUP_TIME
    return {
        "message": "Detailed system status",
        "data": {
            "status": "healthy" if db_status == "healthy" and redis_status == "healthy" else "degraded",
            "service": "lifecycle-core",
            "version": "5.3.0",
            "environment": ENVIRONMENT,
            "uptime": str(uptime),
            "dependencies": {
                "database": {
                    "status": db_status,
                    "latency_ms": 0  # TODO: Measure actual latency
                },
                "redis": {
                    "status": redis_status,
                    "latency_ms": 0  # TODO: Measure actual latency
                },
            },
            "components": {
                "database": db_status,
                "redis": redis_status,
            },
            "system": system_metrics
        }
    }
# -------------------------------------------------------------------------
# METRICS (Prometheus-Compatible)
# -------------------------------------------------------------------------
# Simple in-memory counters (use proper metrics library in production)
_metrics = {
    "http_requests_total": 0,
    "websocket_connections_total": 0,
    "websocket_connections_active": 0,
    "signals_processed_total": 0,
    "executions_total": 0,
    "trailing_stops_triggered_total": 0,
}
def increment_metric(name: str, value: int = 1):
    """Increment a metric counter"""
    if name in _metrics:
        _metrics[name] += value
def set_metric(name: str, value: int):
    """Set a metric gauge"""
    _metrics[name] = value
@router.get("/metrics")
async def get_metrics():
    """
    Standard World-Class Prometheus-Compatible Metrics.
    Aggregates app-specific and system-level metrics.
    """
    if metrics_collector:
        content = metrics_collector.get_prometheus_format()
        return PlainTextResponse(content, media_type="text/plain")
    return "metrics_collector_not_available"
@router.get("/metrics/json")
async def get_metrics_json():
    """
    Metrics in JSON format for dashboards. # TODO: Extract Magic Number to Constant
    """
    uptime = (datetime.now(timezone.utc) - STARTUP_TIME).total_seconds()
    cpu = psutil.cpu_percent(interval=0.1) # TODO: Extract Magic Number to Constant
    memory = psutil.virtual_memory()
    return {
        "uptime_seconds": uptime,
        "cpu_percent": cpu,
        "memory_percent": memory.percent,
        **_metrics,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
# -------------------------------------------------------------------------
# DATABASE MIGRATIONS STATUS
# -------------------------------------------------------------------------
@router.get("/health/migrations")
async def migration_status():
    """
    Database migration status endpoint.
    Returns current migration revision, pending migrations, and status.
    Requirement 9.5: Report current revision and pending migrations.
    """
    try:
        from services.migration_service import (
            get_migration_status,
            check_database_connection,
        )
        # Check database connection first
        connected, msg = check_database_connection()
        if not connected:
            return {
                "status": "error",
                "error": msg,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        status = get_migration_status()
        return {
            "status": "up_to_date" if status["is_up_to_date"] else "pending",
            "current_revision": status["current_revision"],
            "head_revision": status["head_revision"],
            "pending_migrations": status["pending_migrations"],
            "pending_revision_ids": status["pending_revision_ids"],
            "is_up_to_date": status["is_up_to_date"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as e:
        logger.error(f"Migration status check failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
# -------------------------------------------------------------------------
# IP BAN STATUS (for Dashboard indicator)
# -------------------------------------------------------------------------
@router.get("/health/ban-status")
async def get_ban_status():
    """
    Check if we're currently banned from Binance API.
    Returns ban status, start time, and end time if banned.
    """
    try:
        if get_global_limiter is None:
            return {
                "status": "unknown",
                "is_banned": False,
                "message": "Rate limiter not initialized"
            }
        
        global_limiter = get_global_limiter()
        # Check Redis for ban info
        # Note: calling .limiter._get_redis() waits for connection
        r = await global_limiter.limiter._get_redis()
        
        # Check for cooldown (429 triggered)
        cooldown_key = f"{global_limiter.key_prefix}:cooldown"
        cooldown_ttl = await r.ttl(cooldown_key)
        
        # Check for stored ban info
        ban_until_key = f"{global_limiter.key_prefix}:ban_until"
        ban_until = await r.get(ban_until_key)
        now = int(time.time() * 1000)
        if ban_until:
            ban_until_ms = int(ban_until)
            if ban_until_ms > now:
                # Still banned
                ban_end = datetime.fromtimestamp(ban_until_ms / 1000, tz=timezone.utc)
                return {
                    "status": "banned",
                    "is_banned": True,
                    "ban_end_timestamp": ban_until_ms,
                    "ban_end_time": ban_end.isoformat(),
                    "ban_end_local": ban_end.strftime("%H:%M:%S"),
                    "remaining_seconds": int((ban_until_ms - now) / 1000),
                    "message": f"IP banned until {ban_end.strftime('%H:%M:%S')} UTC",
                }
        if cooldown_ttl > 0:
            # In cooldown after 429
            # Try to get last ban end time
            last_ban_key = f"{global_limiter.key_prefix}:last_ban_end"
            last_ban = await r.get(last_ban_key)
            last_ban_str = None
            if last_ban:
                try:
                    last_ban_dt = datetime.fromtimestamp(
                        int(last_ban) / 1000, tz=timezone.utc
                    )
                    last_ban_str = last_ban_dt.strftime("%H:%M:%S")
                except Exception as e:
                    logger.debug(f"Handled exception: {e}")
            
            return {
                "status": "cooldown",
                "is_banned": False,
                "cooldown_seconds": cooldown_ttl,
                "last_ban_end": last_ban_str,
                "message": f"Rate limit cooldown active ({cooldown_ttl}s remaining)",
            }
        # Get current weight usage
        usage = await global_limiter.get_usage_stats()
        
        # Get last ban end time for display
        last_ban_key = f"{global_limiter.key_prefix}:last_ban_end"
        last_ban = await r.get(last_ban_key)
        last_ban_str = None
        if last_ban:
            try:
                last_ban_dt = datetime.fromtimestamp(
                    int(last_ban) / 1000, tz=timezone.utc
                )
                last_ban_str = last_ban_dt.strftime("%H:%M:%S")
            except Exception as e:
                logger.debug(f"Handled exception: {e}")
        return {
            "status": "healthy", # TODO: Extract Magic Number to Constant
            "is_banned": False,
            "weight_used": usage.get("minute", {}).get("total", 0),
            "weight_limit": 6000, # TODO: Extract Magic Number to Constant
            "weight_percent": usage.get("minute", {}).get("percent_used", 0),
            "last_ban_end": last_ban_str,
            "message": "No ban active",
        }
    except Exception as e:
        logger.error(f"Ban status check failed: {e}")
        return {
            "status": "unknown",
            "is_banned": False,
            "error": str(e),
            "message": "Could not determine ban status",
        }
@router.post("/health/set-ban")
async def set_ban_status(ban_until_ms: int):
    """
    Store ban end time (called when we receive 418 from Binance).
    This allows the frontend to show accurate ban countdown.
    """
    try:
        global_limiter = get_global_limiter()
        if global_limiter:
            r = await global_limiter.limiter._get_redis()
            ban_until_key = f"{global_limiter.key_prefix}:ban_until" # TODO: Extract Magic Number to Constant
            # Calculate TTL (ban duration + 5 min buffer)
            now = int(time.time() * 1000)
            ttl_seconds = int((ban_until_ms - now) / 1000) + 300 # TODO: Extract Magic Number to Constant
            
            if ttl_seconds > 0:
                await r.set(ban_until_key, ban_until_ms, ex=ttl_seconds)
                logger.warning(
                    f"🚨 IP Ban recorded until {datetime.fromtimestamp(ban_until_ms/1000)}"
                )
            return {"status": "recorded", "ban_until": ban_until_ms}
        return {"status": "error", "error": "Rate limiter not initialized"}
    except Exception as e:
        logger.error(f"Failed to set ban status: {e}")
        return {"status": "error", "error": str(e)}