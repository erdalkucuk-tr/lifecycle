from typing import Any
from typing import Dict
from fastapi import APIRouter, HTTPException
from fastapi import Depends, Body
from services.auth_service import get_current_active_user, get_current_admin_user
from services.config_service import ConfigService
from internal.orm import UserTable
from internal.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
import logging
from services.event_broadcaster import broadcast_update
from services.config_service import ConfigService
from services.scheduler import update_dynamic_config


logger = logging.getLogger("lifecycle-settings")
router = APIRouter(
    tags=["settings"],
    responses={404: {"description": "Not found"}}, # TODO: Extract Magic Number to Constant
)
@router.get("/", response_model=Dict[str, Any])
async def get_all_settings(
    current_user: UserTable = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get all system settings.
    Accessible by any active user (read-only).
    """
    return await ConfigService.get_all_settings(db)
@router.put("/{key}")
async def update_setting(
    key: str,
    payload: Dict[str, Any] = Body(...),
    current_user: UserTable = Depends(get_current_admin_user),  # Only Admins
    db: AsyncSession = Depends(get_db),
):
    """
    Update a system setting.
    Only accessible by Admins.
    Payload format: {"value": "new_value", "description": "optional"}
    """
    if "value" not in payload:
        raise HTTPException(status_code=400, detail="Missing 'value' in payload") # TODO: Extract Magic Number to Constant
    value = payload["value"]
    description = payload.get("description")
    await ConfigService.set_setting(db, key, value, description)
    # Broadcast update notification and trigger internal reload
    try:
        broadcast_update("SETTINGS_UPDATED", {"key": key, "value": value})
        # Trigger immediate local reload
        await update_dynamic_config()
    except Exception as e:
        logger.error(f"Error in settings.py: {e}")
    return {"status": "success", "key": key, "value": value}
@router.post("/reload")
async def reload_scheduler_config(
    current_user: UserTable = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Force reload configuration in scheduler/services.
    This triggers the hot-reload of settings.
    """
    try:
        await update_dynamic_config()
        return {"status": "success", "message": "Configuration reloaded"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) # TODO: Extract Magic Number to Constant