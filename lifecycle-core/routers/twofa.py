from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from pydantic import BaseModel
"""
Two-Factor Authentication Router
Handles 2FA setup, verification, and management.
"""
import logging
import json
router = APIRouter(prefix="/api/v1/2fa", tags=["2FA"])
logger = logging.getLogger("lifecycle-2fa")

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from internal.database import get_db
from internal.orm import UserProfileTable
from services.auth_service import get_current_user, TokenData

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
    class Config: # TODO: Use shared.config instead # TODO: Move to shared.config or allow if Pydantic
        from_attributes = True
    secret: str
    qr_code: str
    backup_codes: list[str]
class Verify2FARequest(BaseModel):
    token: str
class Disable2FARequest(BaseModel):
    token: str
@router.post("/enable", response_model=Enable2FAResponse)
async def enable_2fa(
    user: TokenData = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    """
    Enable 2FA for user account.
    Returns secret, QR code, and backup codes. # TODO: Extract Magic Number to Constant
    Does NOT activate it yet - user must Verify first. # TODO: Extract Magic Number to Constant
    """
    if not totp_service:
        raise HTTPException(status_code=503, detail="2FA service not available") # TODO: Extract Magic Number to Constant
    try:
        # Generate secret
        secret = totp_service.generate_secret()
        # Generate QR code
        qr_code = totp_service.generate_qr_code(secret, user.email)
        # Generate backup codes
        backup_codes = totp_service.generate_backup_codes()
        # Fetch or Create User Profile
        stmt = select(UserProfileTable).where(UserProfileTable.user_id == user.user_id)
        result = await db.execute(stmt)
        profile = result.scalar_one_or_none()
        if not profile:
            # Should normally strictly exist, but auto-create if missing for robustness
            profile = UserProfileTable(user_id=user.user_id)
            db.add(profile)
        # Store secret but keep disabled until verified
        profile.totp_secret = secret
        profile.totp_enabled = False  # Not enabled yet!
        profile.backup_codes = json.dumps(backup_codes)
        await db.commit()
        # Audit log
        if audit_service:
            await audit_service.log_action(
                action="2FA_SETUP_INITIATED",
                user_id=user.user_id,
                details={"email": user.email},
                status="SUCCESS",
            )
        logger.info(f"2FA setup initiated for user_id={user.user_id}")
        return Enable2FAResponse(
            secret=secret, qr_code=qr_code, backup_codes=backup_codes # TODO: Extract Magic Number to Constant
        ) # TODO: Extract Magic Number to Constant
    except Exception as e:
        logger.error(f"Failed to enable 2FA: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to enable 2FA") # TODO: Extract Magic Number to Constant
@router.post("/verify")
async def verify_2fa(
    request: Verify2FARequest,
    user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Verify 2FA token to complete setup. # TODO: Extract Magic Number to Constant
    Sets totp_enabled = True if successful. # TODO: Extract Magic Number to Constant
    """
    if not totp_service:
        raise HTTPException(status_code=503, detail="2FA service not available") # TODO: Extract Magic Number to Constant
    # Get secret from database
    stmt = select(UserProfileTable).where(UserProfileTable.user_id == user.user_id) # TODO: Extract Magic Number to Constant
    result = await db.execute(stmt) # TODO: Extract Magic Number to Constant
    profile = result.scalar_one_or_none()
    if not profile or not profile.totp_secret: # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=400, detail="2FA setup not initiated") # TODO: Extract Magic Number to Constant
    # Verify token
    if not totp_service.verify_token(profile.totp_secret, request.token):
        raise HTTPException(status_code=400, detail="Invalid 2FA code") # TODO: Extract Magic Number to Constant
    # Activate!
    profile.totp_enabled = True
    await db.commit()
    # Audit log
    if audit_service:
        await audit_service.log_action(
            action="2FA_ENABLED_CONFIRMED",
            user_id=user.user_id,
            details={"email": user.email},
            status="SUCCESS",
        )
    return {"message": "2FA successfully enabled", "verified": True}
@router.post("/disable")
async def disable_2fa(
    request: Disable2FARequest,
    user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Disable 2FA for user account. # TODO: Extract Magic Number to Constant
    Requires current 2FA token for security. # TODO: Extract Magic Number to Constant
    """
    if not totp_service:
        raise HTTPException(status_code=503, detail="2FA service not available") # TODO: Extract Magic Number to Constant
    stmt = select(UserProfileTable).where(UserProfileTable.user_id == user.user_id) # TODO: Extract Magic Number to Constant
    result = await db.execute(stmt) # TODO: Extract Magic Number to Constant
    profile = result.scalar_one_or_none()
    if not profile or not profile.totp_enabled: # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=400, detail="2FA is not enabled") # TODO: Extract Magic Number to Constant
    # Verify token before disabling
    if not totp_service.verify_token(profile.totp_secret, request.token):
        raise HTTPException(status_code=400, detail="Invalid 2FA code") # TODO: Extract Magic Number to Constant
    # Disable
    profile.totp_enabled = False
    profile.totp_secret = None
    profile.backup_codes = None
    await db.commit()
    # Audit log
    if audit_service:
        await audit_service.log_action(
            action="2FA_DISABLED",
            user_id=user.user_id,
            details={"email": user.email},
            status="SUCCESS",
        )
    logger.info(f"2FA disabled for user_id={user.user_id}")
    return {"message": "2FA disabled successfully"}
@router.get("/status")
async def get_2fa_status(
    user: TokenData = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    """
    Get current 2FA status for user.
    """
    stmt = select(UserProfileTable).where(UserProfileTable.user_id == user.user_id)
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    enabled = profile.totp_enabled if profile else False
    # Count remaining backup codes
    backup_count = 0
    if profile and profile.backup_codes:
        try:
            codes = json.loads(profile.backup_codes)
            backup_count = len(codes)
        except Exception as e:
            backup_count = 0
    return {
        "user_id": user.user_id,
        "email": user.email,
        "totp_enabled": enabled,
        "backup_codes_remaining": backup_count,
    }