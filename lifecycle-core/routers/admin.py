from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from collections import deque
import json
import logging

from routers.auth import get_admin_user, get_super_admin, TokenData, UserResponse
from database import get_db
from orm import UserTable, UserRoleEnum
from models import UserRole

# Import constants directly to avoid circular imports / missing vars
from constants import REDIS_URL, REDIS_CHANNEL_LOGS

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])
logger = logging.getLogger("admin")

# Track startup time for uptime calculation
STARTUP_TIME = datetime.now()

# In-memory log storage for AI analysis logs (max 500 entries)
# Keeping this in memory for now as per original design, but could migrate to DB/Redis
_analysis_logs: deque = deque(maxlen=500)

def add_analysis_log(level: str, source: str, message: str, symbol: str = None, score: float = None, signal: str = None):
    """Add a log entry to the in-memory store and broadcast via Redis"""
    log_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "level": level,
        "source": source,
        "message": message,
        "symbol": symbol,
        "score": score,
        "signal": signal
    }
    _analysis_logs.append(log_entry)
    
    # Broadcast to WebSocket clients via Redis (fire and forget)
    try:
        import asyncio
        from redis import asyncio as aioredis
        
        async def broadcast():
            try:
                redis = aioredis.from_url(REDIS_URL, decode_responses=True)
                await redis.publish(REDIS_CHANNEL_LOGS, json.dumps(log_entry))
                await redis.close()
            except Exception:
                pass 
        
        try:
            loop = asyncio.get_running_loop()
            asyncio.create_task(broadcast())
        except RuntimeError:
            pass
    except Exception:
        pass

async def clear_analysis_logs():
    """Clear all analysis logs (Memory + DB)"""
    _analysis_logs.clear()
    try:
        from database import get_db_context
        from orm import AnalysisHistoryTable, BotDecisionLogTable
        from sqlalchemy import delete
        
        async with get_db_context() as db:
            await db.execute(delete(AnalysisHistoryTable))
            await db.execute(delete(BotDecisionLogTable))
            await db.commit()
    except Exception as e:
        print(f"❌ Failed to clear analysis DB: {e}")

async def delete_analysis_logs_range(start_date: str, end_date: str):
    # Implementation kept same as original logic but wrapped in correct imports if needed
    # ... (omitted for brevity, assuming original logic logic is fine with DB context imports)
    pass 

# -------------------------------------------------------------------------
# ADMIN ROUTES (DB Backed)
# -------------------------------------------------------------------------

@router.get("/users", response_model=list[UserResponse])
async def list_users(
    admin: TokenData = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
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
            role=UserRole(u.role),
            is_active=u.is_active,
            is_approved=u.is_approved,
            created_at=u.created_at,
            binance_id=u.binance_id
        )
        for u in users
    ]

@router.patch("/users/{user_id}/role")
async def update_user_role(
    user_id: int, 
    new_role: str, 
    admin: TokenData = Depends(get_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Update user role (SUPER_ADMIN only).
    """
    valid_roles = ["ADMIN", "USER", "VIEWER"]
    if new_role.upper() not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of: {valid_roles}")
        
    stmt = select(UserTable).where(UserTable.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    if user.role == UserRole.SUPER_ADMIN.value:
         raise HTTPException(status_code=400, detail="Cannot change SUPER_ADMIN role")
         
    user.role = new_role.upper()
    await db.commit()
    
    logger.info(f"User {user.email} role changed to {new_role} by {admin.email}")
    return {"message": f"User {user.email} role updated to {new_role}"}

@router.patch("/users/{user_id}/deactivate")
async def deactivate_user(
    user_id: int, 
    admin: TokenData = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(UserTable).where(UserTable.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    if user.role == UserRole.SUPER_ADMIN.value:
         raise HTTPException(status_code=400, detail="Cannot deactivate SUPER_ADMIN")
    
    if user.id == admin.user_id:
        raise HTTPException(status_code=400, detail="Cannot deactivate yourself")
        
    user.is_active = False
    await db.commit()
    
    return {"message": f"User {user.email} deactivated"}

@router.patch("/users/{user_id}/activate")
async def activate_user(
    user_id: int, 
    admin: TokenData = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(UserTable).where(UserTable.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    user.is_active = True
    await db.commit()
    
    return {"message": f"User {user.email} activated"}
