"""
Health Check & Metrics Router
Provides system health status and performance metrics
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from redis import asyncio as aioredis
from datetime import datetime
import os
import time
import psutil
import logging

from database import get_db

router = APIRouter(tags=["health"])
logger = logging.getLogger("lifecycle-health")

# Track startup time
STARTUP_TIME = datetime.utcnow()

# -------------------------------------------------------------------------
# HEALTH CHECK
# -------------------------------------------------------------------------

@router.get("/health")
async def health_check():
    """
    Basic health check - returns 200 if API is running.
    Used by Docker health checks and load balancers.
    """
    return {
        "status": "healthy",
        "service": "lifecycle-core",
        "timestamp": datetime.utcnow().isoformat()
    }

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
    checks = {
        "database": False,
        "redis": False
    }
    
    # Check database
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
    
    # Check Redis
    try:
        redis_url = os.getenv("REDIS_URL", "redis://redis:6379")
        redis = aioredis.from_url(redis_url, decode_responses=True)
        await redis.ping()
        await redis.close()
        checks["redis"] = True
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
    
    all_healthy = all(checks.values())
    
    return {
        "status": "ready" if all_healthy else "degraded",
        "checks": checks,
        "timestamp": datetime.utcnow().isoformat()
    }

@router.get("/health/detailed")
async def detailed_health_check(db: AsyncSession = Depends(get_db)):
    """
    Comprehensive health check with system metrics.
    """
    uptime = datetime.utcnow() - STARTUP_TIME
    
    # System metrics
    cpu_percent = psutil.cpu_percent(interval=0.1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    # Database check
    db_status = "unknown"
    db_latency_ms = None
    try:
        start = time.perf_counter()
        await db.execute(text("SELECT 1"))
        db_latency_ms = round((time.perf_counter() - start) * 1000, 2)
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)[:50]}"
    
    # Redis check
    redis_status = "unknown"
    redis_latency_ms = None
    try:
        redis_url = os.getenv("REDIS_URL", "redis://redis:6379")
        redis = aioredis.from_url(redis_url, decode_responses=True)
        start = time.perf_counter()
        await redis.ping()
        redis_latency_ms = round((time.perf_counter() - start) * 1000, 2)
        await redis.close()
        redis_status = "healthy"
    except Exception as e:
        redis_status = f"unhealthy: {str(e)[:50]}"
    
    # TimescaleDB check
    timescale_status = "unknown"
    try:
        result = await db.execute(text("SELECT extversion FROM pg_extension WHERE extname = 'timescaledb'"))
        row = result.fetchone()
        if row:
            timescale_status = f"healthy (v{row[0]})"
        else:
            timescale_status = "not installed"
    except Exception as e:
        timescale_status = f"error: {str(e)[:50]}"
    
    # Rust Executor check
    executor_status = "unknown"
    executor_latency_ms = None
    try:
        from services.executor_client import get_executor_client
        executor = get_executor_client()
        start = time.perf_counter()
        health = await executor.health_check()
        executor_latency_ms = round((time.perf_counter() - start) * 1000, 2)
        if health.get("status") == "healthy":
            executor_status = "healthy"
        else:
            executor_status = f"unavailable: {health.get('error', 'not running')}"
    except Exception as e:
        executor_status = f"not configured: {str(e)[:30]}"
    
    return {
        "status": "healthy" if db_status == "healthy" and redis_status == "healthy" else "degraded",
        "service": {
            "name": "lifecycle-core",
            "version": "1.0.0",
            "environment": os.getenv("ENVIRONMENT", "development")
        },
        "uptime": {
            "seconds": int(uptime.total_seconds()),
            "human": str(uptime).split('.')[0]
        },
        "system": {
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "memory_used_gb": round(memory.used / (1024**3), 2),
            "memory_total_gb": round(memory.total / (1024**3), 2),
            "disk_percent": disk.percent,
            "disk_used_gb": round(disk.used / (1024**3), 2),
            "disk_total_gb": round(disk.total / (1024**3), 2)
        },
        "dependencies": {
            "database": {
                "status": db_status,
                "latency_ms": db_latency_ms,
                "type": "TimescaleDB/PostgreSQL"
            },
            "redis": {
                "status": redis_status,
                "latency_ms": redis_latency_ms
            },
            "timescaledb": {
                "status": timescale_status
            },
            "rust_executor": {
                "status": executor_status,
                "latency_ms": executor_latency_ms,
                "optional": True
            }
        },
        "timestamp": datetime.utcnow().isoformat()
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
    "trailing_stops_triggered_total": 0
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
    Prometheus-compatible metrics endpoint.
    Returns metrics in exposition format.
    """
    uptime = (datetime.utcnow() - STARTUP_TIME).total_seconds()
    
    # Get system metrics
    cpu = psutil.cpu_percent(interval=0.1)
    memory = psutil.virtual_memory()
    
    lines = [
        "# HELP lifecycle_uptime_seconds Time since service start",
        "# TYPE lifecycle_uptime_seconds gauge",
        f"lifecycle_uptime_seconds {uptime:.2f}",
        "",
        "# HELP lifecycle_cpu_percent CPU usage percentage",
        "# TYPE lifecycle_cpu_percent gauge",
        f"lifecycle_cpu_percent {cpu:.2f}",
        "",
        "# HELP lifecycle_memory_percent Memory usage percentage",
        "# TYPE lifecycle_memory_percent gauge",
        f"lifecycle_memory_percent {memory.percent:.2f}",
        "",
        "# HELP lifecycle_http_requests_total Total HTTP requests",
        "# TYPE lifecycle_http_requests_total counter",
        f"lifecycle_http_requests_total {_metrics['http_requests_total']}",
        "",
        "# HELP lifecycle_websocket_connections_active Active WebSocket connections",
        "# TYPE lifecycle_websocket_connections_active gauge",
        f"lifecycle_websocket_connections_active {_metrics['websocket_connections_active']}",
        "",
        "# HELP lifecycle_signals_processed_total Total signals processed",
        "# TYPE lifecycle_signals_processed_total counter",
        f"lifecycle_signals_processed_total {_metrics['signals_processed_total']}",
        "",
        "# HELP lifecycle_executions_total Total trade executions",
        "# TYPE lifecycle_executions_total counter",
        f"lifecycle_executions_total {_metrics['executions_total']}",
        "",
        "# HELP lifecycle_trailing_stops_triggered_total Total trailing stops triggered",
        "# TYPE lifecycle_trailing_stops_triggered_total counter",
        f"lifecycle_trailing_stops_triggered_total {_metrics['trailing_stops_triggered_total']}",
    ]
    
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse("\n".join(lines), media_type="text/plain")

@router.get("/metrics/json")
async def get_metrics_json():
    """
    Metrics in JSON format for dashboards.
    """
    uptime = (datetime.utcnow() - STARTUP_TIME).total_seconds()
    cpu = psutil.cpu_percent(interval=0.1)
    memory = psutil.virtual_memory()
    
    return {
        "uptime_seconds": uptime,
        "cpu_percent": cpu,
        "memory_percent": memory.percent,
        **_metrics,
        "timestamp": datetime.utcnow().isoformat()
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
        from services.migration_service import get_migration_status, check_database_connection
        
        # Check database connection first
        connected, msg = check_database_connection()
        if not connected:
            return {
                "status": "error",
                "error": msg,
                "timestamp": datetime.utcnow().isoformat()
            }
        
        status = get_migration_status()
        
        return {
            "status": "up_to_date" if status["is_up_to_date"] else "pending",
            "current_revision": status["current_revision"],
            "head_revision": status["head_revision"],
            "pending_migrations": status["pending_migrations"],
            "pending_revision_ids": status["pending_revision_ids"],
            "is_up_to_date": status["is_up_to_date"],
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Migration status check failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }
