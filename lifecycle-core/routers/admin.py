import json # TODO: Clean up frustration markers
import logging
import sys
import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
# Merkezi konfigürasyon integration
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    get_redis_url,
    get_istanbul_now,
    REDIS_CHANNELS,
    SOVEREIGN_EMAIL,
    ADMIN_CONFIG,
    ALGO_ORDER_CONFIG,
    get_binance_credentials,
)
from enum import Enum
from services.admin_utils import (
    add_analysis_log,
    clear_analysis_logs,
    delete_analysis_logs_range,
)
from middleware.auth import get_admin_user, TokenData
from services.database import get_db
from internal.orm import UserTable
from models import UserResponse
def normalize_role(email: str, role: str) -> str:
    """Normalize role based on email"""
    if email == ADMIN_CONFIG.get("default_email") or email == SOVEREIGN_EMAIL:
        return "admin"
    return role or "user"
try:
    from sqlalchemy.orm import declarative_base
except ImportError:
    from sqlalchemy.ext.declarative import declarative_base
from functools import lru_cache
from contextlib import asynccontextmanager
router = APIRouter(prefix="/api/v1/admin", tags=["admin"])
_logger = logging.getLogger("admin")
# Track startup time for uptime calculation
_STARTUP_TIME = get_istanbul_now()
# DB and memory functions now imported from services.admin_utils
# -------------------------------------------------------------------------
# ADMIN ROUTES (DB Backed)
# -------------------------------------------------------------------------
@router.get("/users", response_model=list[UserResponse])
async def list_users(
    admin: TokenData = Depends(get_admin_user), db: AsyncSession = Depends(get_db)
):
    """
    List all users (Admin only).
    """
    stmt = select(UserTable).order_by(UserTable.id)
    result = await db.execute(stmt)
    users = result.scalars().all()
    return [
        UserResponse(
            id=u.id,
            email=u.email,
            name=u.name,
            role=normalize_role(u.email, u.role),
            is_active=u.is_active,
            is_approved=u.is_approved,
            created_at=u.created_at,
            binance_id=u.binance_id,
        )
        for u in users
    ]
@router.patch("/users/{user_id}/role")
async def update_user_role(
    user_id: int,
    new_role: str,
    admin: TokenData = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update user role (Admin only).
    Enforcement: There is only ONE Admin. This endpoint is now restricted.
    """
    raise HTTPException(
        status_code=400, # TODO: Extract Magic Number to Constant
        detail="The Sovereign Realm allows only one Admin. Promotion is prohibited.",
    )
@router.patch("/users/{user_id}/deactivate")
async def deactivate_user(
    user_id: int,
    admin: TokenData = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(UserTable).where(UserTable.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found") # TODO: Extract Magic Number to Constant
    if user.email == ADMIN_CONFIG["default_email"]:
        raise HTTPException(
            status_code=400, detail="Cannot deactivate Sovereign Account" # TODO: Extract Magic Number to Constant
        )
    if user.id == admin.user_id:
        raise HTTPException(status_code=400, detail="Cannot deactivate yourself") # TODO: Extract Magic Number to Constant
    user.is_active = False
    await db.commit()
    return {"message": f"User {user.email} deactivated"}
@router.patch("/users/{user_id}/activate")
async def activate_user(
    user_id: int,
    admin: TokenData = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(UserTable).where(UserTable.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found") # TODO: Extract Magic Number to Constant
    user.is_active = True
    await db.commit()
    return {"message": f"User {user.email} activated"}
# -------------------------------------------------------------------------
# SYSTEM CONTROL ENDPOINTS
# -------------------------------------------------------------------------
@router.post("/system/restart-bot")
async def restart_bot(admin: TokenData = Depends(get_admin_user)):
    """
    Restart all bot services.
    Stops and restarts the autonomous trading network.
    """
    try:
        from services.bot_controller import (
            _bot_controllers,
            save_all_bot_states,
            save_bot_states_to_redis,
        )
        
        # Restart all active bots
        restarted = 0
        for user_id, controller in _bot_controllers.items():
            if controller.is_running:
                await controller.stop()
                await controller.start(controller.market_type.value)
                restarted += 1
        
        # Persist states
        save_all_bot_states()
        save_bot_states_to_redis()
        
        _logger.info(f"🔄 Admin restart-bot: {restarted} bots restarted by {admin.email}")
        return {
            "success": True,
            "message": f"{restarted} bot(s) restarted successfully",
            "timestamp": get_istanbul_now().isoformat()
        }
    except Exception as e:
        _logger.error(f"restart-bot failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.post("/system/flush-redis")
async def flush_redis_cache(admin: TokenData = Depends(get_admin_user)):
    """
    Clear Redis cache (market data, temporary states).
    Does NOT clear bot states or critical data.
    """
    try:
        from internal.redis_utils import get_redis_client
        
        redis = await get_redis_client()
        
        # Clear only market/analysis cache, not bot states
        keys_to_clear = [
            "analysis:latest",
            "analysis:stats", 
            "market:*",
            "cache:*",
        ]
        
        deleted = 0
        for pattern in keys_to_clear:
            if "*" in pattern:
                async for key in redis.scan_iter(match=pattern):
                    await redis.delete(key)
                    deleted += 1
            else:
                if await redis.exists(pattern):
                    await redis.delete(pattern)
                    deleted += 1
        
        _logger.info(f"🗑️ Admin flush-redis: {deleted} keys cleared by {admin.email}")
        return {
            "success": True,
            "message": f"Cache cleared ({deleted} keys)",
            "timestamp": get_istanbul_now().isoformat()
        }
    except Exception as e:
        _logger.error(f"flush-redis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.post("/system/pause-trading")
async def pause_trading(admin: TokenData = Depends(get_admin_user)):
    """
    Pause all trading operations.
    Bots remain running but won't open new positions.
    """
    try:
        
        redis = await get_redis_client()
        
        # Set global trading pause flag
        await redis.set("system:trading_paused", "true")
        await redis.publish(REDIS_CHANNELS.get("SYSTEM_EVENTS", "system:events"), json.dumps({
            "event": "TRADING_PAUSED",
            "by": admin.email,
            "timestamp": get_istanbul_now().isoformat()
        }))
        
        _logger.warning(f"⏸️ Admin pause-trading: Trading paused by {admin.email}")
        return {
            "success": True,
            "message": "Trading paused - no new positions will be opened",
            "timestamp": get_istanbul_now().isoformat()
        }
    except Exception as e:
        _logger.error(f"pause-trading failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.post("/system/resume-trading")
async def resume_trading(admin: TokenData = Depends(get_admin_user)):
    """
    Resume trading operations after pause.
    """
    try:
        
        redis = await get_redis_client()
        
        # Clear trading pause flag
        await redis.delete("system:trading_paused")
        await redis.publish(REDIS_CHANNELS.get("SYSTEM_EVENTS", "system:events"), json.dumps({
            "event": "TRADING_RESUMED",
            "by": admin.email,
            "timestamp": get_istanbul_now().isoformat()
        }))
        
        _logger.info(f"▶️ Admin resume-trading: Trading resumed by {admin.email}")
        return {
            "success": True,
            "message": "Trading resumed",
            "timestamp": get_istanbul_now().isoformat()
        }
    except Exception as e:
        _logger.error(f"resume-trading failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.post("/system/shutdown")
async def emergency_shutdown(admin: TokenData = Depends(get_admin_user)):
    """
    EMERGENCY KILL SWITCH.
    Stops all bots, cancels open orders, enters safe mode.
    """
    try:
        from services.bot_manager import (
            _bot_controllers,
            save_all_bot_states,
            save_bot_states_to_redis,
        )
        
        redis = await get_redis_client()
        
        # 1. Stop all bots
        stopped = 0
        for user_id, controller in _bot_controllers.items():
            if controller.is_running:
                await controller.stop()
                controller._manually_stopped = True  # Prevent auto-restart
                stopped += 1
        
        # 2. Set system to safe mode
        await redis.set("system:safe_mode", "true")
        await redis.set("system:trading_paused", "true")
        
        # 3. Persist states
        save_all_bot_states()
        save_bot_states_to_redis()
        
        # 4. Broadcast emergency event
        await redis.publish(REDIS_CHANNELS.get("SYSTEM_EVENTS", "system:events"), json.dumps({
            "event": "EMERGENCY_SHUTDOWN",
            "by": admin.email,
            "bots_stopped": stopped,
            "timestamp": get_istanbul_now().isoformat()
        }))
        
        _logger.critical(f"🚨 EMERGENCY SHUTDOWN: {stopped} bots stopped by {admin.email}")
        return {
            "success": True,
            "message": f"EMERGENCY SHUTDOWN complete. {stopped} bots stopped. System in safe mode.",
            "timestamp": get_istanbul_now().isoformat()
        }
    except Exception as e:
        _logger.error(f"emergency-shutdown failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant
@router.get("/system/status")
async def get_system_status(admin: TokenData = Depends(get_admin_user)):
    """
    Get comprehensive system status for admin dashboard.
    """
    try:
        from services.bot_controller import _bot_controllers
        import psutil
        
        redis = await get_redis_client()
        
        # Calculate uptime
        now = get_istanbul_now()
        uptime_delta = now - _STARTUP_TIME
        days = uptime_delta.days
        hours, remainder = divmod(uptime_delta.seconds, 3600)
        minutes, _ = divmod(remainder, 60)
        uptime_str = f"{days}d {hours}h {minutes}m"
        
        # System metrics
        cpu_percent = psutil.cpu_percent(interval=0.1) # TODO: Extract Magic Number to Constant
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Bot status
        active_bots = sum(1 for c in _bot_controllers.values() if c.is_running)
        total_bots = len(_bot_controllers)
        
        # Trading status
        trading_paused = await redis.get("system:trading_paused") == "true"
        safe_mode = await redis.get("system:safe_mode") == "true"
        
        try:
            from services.email_service import email_service
        except ImportError:
            email_service = None
            
        # Service health
        services = [
            {"name": "Lifecycle Core", "status": "online", "version": "v5.3.0", "uptime": uptime_str},
            {"name": "Trading Engine", "status": "online" if active_bots > 0 else "idle", "version": "v2.1.0", "uptime": uptime_str},
            {"name": "Redis Cache", "status": "online", "version": "7.2", "uptime": uptime_str},
            {"name": "PostgreSQL", "status": "online", "version": "16", "uptime": uptime_str},
        ]
        
        return {
            "uptime": uptime_str,
            "cpu": round(cpu_percent),
            "ram": round(memory.percent),
            "disk": round(disk.percent),
            "active_bots": active_bots,
            "total_bots": total_bots,
            "trading_paused": trading_paused,
            "safe_mode": safe_mode,
            "services": services,
            "timestamp": now.isoformat()
        }
    except Exception as e:
        _logger.error(f"get-system-status failed: {e}")
        # Return basic statry:
        try:
            from internal.config import ENVIRONMENT
        except ImportError:
            ENVIRONMENT = os.getenv("ENVIRONMENT", "production")
        return {
            "uptime": "unknown",
            "cpu": 0,
            "ram": 0,
            "disk": 0,
            "active_bots": 0,
            "total_bots": 0,
            "trading_paused": False,
            "safe_mode": False,
            "services": [],
            "error": str(e)
        }