from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
import logging

from models import TokenData
from routers.auth import get_current_user
from services.key_manager import save_user_keys, get_user_keys, delete_user_keys, has_user_keys

router = APIRouter(prefix="/api/v1/keys", tags=["User Keys"])
logger = logging.getLogger("lifecycle-keys-router")

class ApiKeyUpdate(BaseModel):
    api_key: str
    api_secret: str

class KeyStatusResponse(BaseModel):
    has_keys: bool
    email: str

@router.put("", response_model=dict)
async def update_keys(keys: ApiKeyUpdate, current_user: TokenData = Depends(get_current_user)):
    """
    Update Binance API keys for the current user.
    Keys are encrypted before storage.
    """
    try:
        save_user_keys(current_user.email, keys.api_key, keys.api_secret)
        return {"message": "API keys updated successfully"}
    except Exception as e:
        logger.error(f"Failed to update keys for {current_user.email}: {e}")
        raise HTTPException(status_code=500, detail="Failed to save API keys")

@router.get("/status", response_model=KeyStatusResponse)
async def get_key_status(current_user: TokenData = Depends(get_current_user)):
    """
    Check if the current user has API keys configured.
    Does NOT return the actual keys for security.
    """
    has_keys = has_user_keys(current_user.email)
    return KeyStatusResponse(has_keys=has_keys, email=current_user.email)

@router.delete("", response_model=dict)
async def remove_keys(current_user: TokenData = Depends(get_current_user)):
    """
    Remove API keys for the current user.
    """
    try:
        delete_user_keys(current_user.email)
        return {"message": "API keys removed successfully"}
    except Exception as e:
        logger.error(f"Failed to remove keys for {current_user.email}: {e}")
        raise HTTPException(status_code=500, detail="Failed to remove API keys")
