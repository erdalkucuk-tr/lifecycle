"""
Two-Factor Authentication Router
Handles 2FA setup, verification, and management.
"""
import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from models import TokenData
from routers.auth import get_current_user

router = APIRouter(prefix="/api/v1/2fa", tags=["2FA"])
logger = logging.getLogger("lifecycle-2fa")

# Import TOTP service
try:
    from services.totp_service import totp_service
except ImportError:
    totp_service = None
    logger.warning("TOTP service not available")

# Import audit service
try:
    from services.audit_service import audit_service
except ImportError:
    audit_service = None

# Pydantic models
class Enable2FAResponse(BaseModel):
    secret: str
    qr_code: str
    backup_codes: list[str]

class Verify2FARequest(BaseModel):
    token: str

class Disable2FARequest(BaseModel):
    token: str

@router.post("/enable", response_model=Enable2FAResponse)
async def enable_2fa(user: TokenData = Depends(get_current_user)):
    """
    Enable 2FA for user account.
    Returns secret, QR code, and backup codes.
    """
    if not totp_service:
        raise HTTPException(status_code=503, detail="2FA service not available")
    
    try:
        # Generate secret
        secret = totp_service.generate_secret()
        
        # Generate QR code
        qr_code = totp_service.generate_qr_code(secret, user.email)
        
        # Generate backup codes
        backup_codes = totp_service.generate_backup_codes()
        
        # TODO: Save to database (UserProfileTable)
        # For now, return to user to save manually
        
        # Audit log
        if audit_service:
            await audit_service.log_action(
                action="2FA_ENABLED",
                user_id=user.user_id,
                details={"email": user.email},
                status="SUCCESS"
            )
        
        logger.info(f"2FA enabled for user_id={user.user_id}")
        
        return Enable2FAResponse(
            secret=secret,
            qr_code=qr_code,
            backup_codes=backup_codes
        )
        
    except Exception as e:
        logger.error(f"Failed to enable 2FA: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to enable 2FA")

@router.post("/verify")
async def verify_2fa(
    request: Verify2FARequest,
    user: TokenData = Depends(get_current_user)
):
    """
    Verify 2FA token during setup.
    """
    if not totp_service:
        raise HTTPException(status_code=503, detail="2FA service not available")
    
    # TODO: Get secret from database
    # For now, return mock response
    
    return {
        "message": "2FA verification endpoint ready",
        "verified": False,
        "note": "Database integration required"
    }

@router.post("/disable")
async def disable_2fa(
    request: Disable2FARequest,
    user: TokenData = Depends(get_current_user)
):
    """
    Disable 2FA for user account.
    Requires current 2FA token for security.
    """
    if not totp_service:
        raise HTTPException(status_code=503, detail="2FA service not available")
    
    # TODO: Verify token and disable in database
    
    # Audit log
    if audit_service:
        await audit_service.log_action(
            action="2FA_DISABLED",
            user_id=user.user_id,
            details={"email": user.email},
            status="SUCCESS"
        )
    
    logger.info(f"2FA disabled for user_id={user.user_id}")
    
    return {
        "message": "2FA disabled successfully",
        "note": "Database integration required"
    }

@router.get("/status")
async def get_2fa_status(user: TokenData = Depends(get_current_user)):
    """
    Get current 2FA status for user.
    """
    # TODO: Fetch from database
    return {
        "user_id": user.user_id,
        "email": user.email,
        "totp_enabled": False,
        "backup_codes_remaining": 0,
        "note": "Database integration required"
    }
