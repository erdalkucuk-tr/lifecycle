"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    SUPER ADMIN MANAGEMENT API                                ║
║         Complete System Management for Super Administrators                  ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Users, Subscriptions, Accounting, Portfolios, System Config                 ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
from typing import Optional
import logging

from routers.auth import get_super_admin, TokenData, UserResponse
from database import get_db
from orm import UserTable, UserProfileTable, UserRoleEnum
from models import UserRole

# Import services if needed
try:
    from services.email_service import email_service
    from services.audit_service import audit_service
except ImportError:
    email_service = None
    audit_service = None

from constants import SMTP_ENABLED

router = APIRouter(prefix="/api/v1/superadmin", tags=["Super Admin"])
logger = logging.getLogger("superadmin")

# Define PendingUserResponse locally if not imported or move to models
from pydantic import BaseModel

class PendingUserResponse(BaseModel):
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
    admin: TokenData = Depends(get_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    List users pending approval (SUPER_ADMIN only).
    """
    # Join UserTable with UserProfileTable to get application details
    stmt = select(UserTable, UserProfileTable).outerjoin(
        UserProfileTable, UserTable.id == UserProfileTable.user_id
    ).where(
        UserTable.is_approved == False,
        UserTable.role != UserRole.SUPER_ADMIN.value # Safety check
    )
    
    result = await db.execute(stmt)
    rows = result.all()
    
    response = []
    for user, profile in rows:
        response.append(PendingUserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            role=UserRole(user.role),
            is_active=user.is_active,
            is_approved=user.is_approved,
            created_at=user.created_at,
            binance_id=user.binance_id,
            portfolio_size=profile.portfolio_size if profile else None,
            trading_experience=profile.trading_experience if profile else None,
            application_reason=profile.application_reason if profile else None,
            referred_by=profile.referred_by if profile else None
        ))
    return response

@router.post("/approve/{user_id}")
async def approve_user(
    user_id: int, 
    admin: TokenData = Depends(get_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Approve a pending user (SUPER_ADMIN only).
    """
    stmt = select(UserTable).where(UserTable.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    if user.is_approved:
        raise HTTPException(status_code=400, detail="User is already approved")
        
    user.is_approved = True
    user.approved_by = admin.user_id
    user.approved_at = datetime.utcnow()
    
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
            status="SUCCESS"
        )

    # Email Notification
    if SMTP_ENABLED and email_service:
        try:
            email_service.send_approval_email(user.email, user.name or "")
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            
    return {"message": f"User {user.email} has been approved"}

@router.post("/reject/{user_id}")
async def reject_user(
    user_id: int, 
    reason: Optional[str] = None,
    admin: TokenData = Depends(get_super_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Reject and delete a pending user (SUPER_ADMIN only).
    """
    stmt = select(UserTable).where(UserTable.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    if user.is_approved:
        raise HTTPException(status_code=400, detail="Cannot reject approved user. Deactivate instead.")
        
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
            status="SUCCESS"
        )
        
    # Email Notification
    if SMTP_ENABLED and email_service:
        try:
            email_service.send_rejection_email(user_email, user_name or "", reason)
        except Exception:
            pass

    return {
        "message": f"User {user_email} has been rejected and removed",
        "reason": reason
    }
