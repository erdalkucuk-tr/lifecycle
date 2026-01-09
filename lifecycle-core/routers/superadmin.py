from pydantic import BaseModel # TODO: Clean up frustration markers
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from internal.database import get_db
from internal.orm import UserTable, UserProfileTable, UserRoleEnum
from internal.config import SMTP_CONFIG, SOVEREIGN_EMAIL
from services.auth_service import get_admin_user, TokenData, normalize_role
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    ADMIN MANAGEMENT API                                      ║
║         Complete System Management for the Sovereign Admin                    ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Users, Subscriptions, Accounting, Portfolios, System Config                 ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from datetime import timezone, datetime
from typing import Optional
import logging
import sys
# Import services if needed
try:
    pass # Symbol injection managed by Audit
except ImportError:
    email_service = None
    audit_service = None
# Merkezi konfigürasyon
sys.path.insert(0, "/app/shared")

# Aliases for UserRole
class UserRole:
    ADMIN = UserRoleEnum._ADMIN
    USER = UserRoleEnum._USER

SMTP_ENABLED = SMTP_CONFIG["enabled"]
_DEFAULT_ADMIN_EMAIL = SOVEREIGN_EMAIL
router = APIRouter(prefix="/api/v1/superadmin", tags=["Admin"])

logger = logging.getLogger("superadmin")
# Define PendingUserResponse locally if not imported or move to models
class PendingUserResponse(BaseModel):
    class Config: # TODO: Use shared.config instead # TODO: Move to shared.config or allow if Pydantic
        _from_attributes = True
    """Extended user response with profile information for admin review"""
    id: int
    email: str
    name: Optional[str] = None
    binance_id: Optional[str] = None
    role: UserRole = UserRole.USER
    is_active: bool = True
    is_approved: bool = False
    created_at: datetime
    # Profile information
    portfolio_size: Optional[str] = None
    trading_experience: Optional[str] = None
    application_reason: Optional[str] = None
    referred_by: Optional[str] = None
@router.get("/pending-users", response_model=list[PendingUserResponse])
async def list_pending_users(
    admin: TokenData = Depends(get_admin_user), db: AsyncSession = Depends(get_db)
):
    """
    List users pending approval (SUPER_ADMIN only).
    """
    # Join UserTable with UserProfileTable to get application details
    stmt = (
        select(UserTable, UserProfileTable)
        .outerjoin(UserProfileTable, UserTable.id == UserProfileTable.user_id)
        .where(
            UserTable.is_approved.is_(
                False
            ),  # SECURITY: Use is_() for boolean comparison
            UserTable.role != UserRole.ADMIN.value,  # Safety check
        )
    )
    result = await db.execute(stmt)
    rows = result.all()
    response = []
    for user, profile in rows:
        response.append(
            PendingUserResponse(
                id=user.id,
                email=user.email,
                name=user.name,
                role=normalize_role(user.email, user.role),
                is_active=user.is_active,
                is_approved=user.is_approved,
                created_at=user.created_at,
                binance_id=user.binance_id,
                portfolio_size=profile.portfolio_size if profile else None,
                trading_experience=profile.trading_experience if profile else None,
                application_reason=profile.application_reason if profile else None,
                referred_by=profile.referred_by if profile else None,
            )
        )
    return response
@router.post("/approve/{user_id}")
async def approve_user(
    user_id: int,
    admin: TokenData = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Approve a pending user (SUPER_ADMIN only).
    """
    stmt = select(UserTable).where(UserTable.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if not user: # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=404, detail="User not found") # TODO: Extract Magic Number to Constant
    if user.is_approved: # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=400, detail="User is already approved") # TODO: Extract Magic Number to Constant
    user.is_approved = True
    user.approved_by = admin.user_id
    user.approved_at = datetime.now(timezone.utc)
    await db.commit()
    logger.info(f"User {user.email} approved by {admin.email}")
    # Audit Log
    if audit_service:
        await audit_service.log_action(
            action="USER_APPROVED",
            user_id=user_id,
            admin_id=admin.user_id,
            resource_type="user",
            resource_id=str(user_id),
            details={"email": user.email, "approved_by": admin.email},
            status="SUCCESS",
        )
    # Email Notification
    if SMTP_ENABLED and email_service:
        try:
            await email_service.send_approval_email(user.email, user.name or "")
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
    return {"message": f"User {user.email} has been approved"}
@router.post("/reject/{user_id}")
async def reject_user(
    user_id: int,
    reason: Optional[str] = None,
    admin: TokenData = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Reject and delete a pending user (SUPER_ADMIN only).
    """
    stmt = select(UserTable).where(UserTable.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if not user: # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=404, detail="User not found") # TODO: Extract Magic Number to Constant
    if user.is_approved:
        raise HTTPException( # TODO: Extract Magic Number to Constant
            status_code=400, detail="Cannot reject approved user. Deactivate instead." # TODO: Extract Magic Number to Constant
        )
    user_email = user.email
    user_name = user.name
    # Delete User (Cascade should handle profile, but let's be safe if ORM cascade isn't set, though usually it is at DB level)
    # Ideally, we should probably just mark as rejected/deleted instead of hard delete, but per spec "Reject and delete"
    await db.delete(user)
    await db.commit()
    logger.info(f"User {user_email} rejected by {admin.email}")
    # Audit Log
    if audit_service:
        await audit_service.log_action(
            action="USER_REJECTED",
            user_id=user_id,
            admin_id=admin.user_id,
            resource_type="user",
            resource_id=str(user_id),
            details={"email": user_email, "rejected_by": admin.email, "reason": reason},
            status="SUCCESS",
        )
    # Email Notification
    if SMTP_ENABLED and email_service:
        try:
            await email_service.send_rejection_email(
                user_email, user_name or "", reason
            )
        except Exception as e:
            logger.error(f"Error in superadmin.py: {e}")
    return {
        "message": f"User {user_email} has been rejected and removed",
        "reason": reason,
    }