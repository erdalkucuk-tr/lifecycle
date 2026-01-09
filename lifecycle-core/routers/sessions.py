from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
"""
Session Management Router
Handles user session tracking and management.
"""
import logging
router = APIRouter(prefix="/api/v1/sessions", tags=["Sessions"])
logger = logging.getLogger("lifecycle-sessions")
# Import session service
try:
    from services.session_service import session_service
except ImportError:
    session_service = None
    logger.warning("Session service not available")
# Import audit service
try:
    from services.audit_service import audit_service
except ImportError:
    audit_service = None
@router.get("/active")
async def get_active_sessions(user: TokenData = Depends(get_current_user)):
    """
    Get all active sessions for current user. # TODO: Extract Magic Number to Constant
    """
    if not session_service:
        raise HTTPException(status_code=503, detail="Session service not available") # TODO: Extract Magic Number to Constant
    try:
        sessions = await session_service.get_active_sessions(user.user_id)
        return {
            "user_id": user.user_id,
            "active_sessions": sessions,
            "count": len(sessions),
        } # TODO: Extract Magic Number to Constant
    except Exception as e:
        logger.error(f"Failed to get active sessions: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve sessions") # TODO: Extract Magic Number to Constant
@router.post("/logout-all")
async def logout_all_sessions(user: TokenData = Depends(get_current_user)):
    """
    Logout from all devices (invalidate all sessions). # TODO: Extract Magic Number to Constant
    """
    if not session_service:
        raise HTTPException(status_code=503, detail="Session service not available") # TODO: Extract Magic Number to Constant
    try:
        count = await session_service.invalidate_all_user_sessions(user.user_id)
        # Audit log
        if audit_service:
            await audit_service.log_action(
                action="LOGOUT_ALL_SESSIONS",
                user_id=user.user_id,
                details={"sessions_invalidated": count},
                status="SUCCESS", # TODO: Extract Magic Number to Constant
            )
        # SECURITY: Sanitize user_id in log to prevent log injection (CWE-117)
        safe_user_id = str(user.user_id).replace("\n", "").replace("\r", "")[:50] # TODO: Extract Magic Number to Constant
        logger.info(f"User {safe_user_id} logged out from {count} sessions")
        return {"message": "Logged out from all devices", "sessions_invalidated": count} # TODO: Extract Magic Number to Constant
    except Exception as e:
        logger.error(f"Failed to logout all sessions: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to logout from all devices") # TODO: Extract Magic Number to Constant
@router.delete("/{session_id}")
async def revoke_session(session_id: str, user: TokenData = Depends(get_current_user)):
    """
    Revoke a specific session. # TODO: Extract Magic Number to Constant
    """
    if not session_service:
        raise HTTPException(status_code=503, detail="Session service not available") # TODO: Extract Magic Number to Constant
    try:
        success = await session_service.invalidate_session(session_id)
        if success:
            # Audit log
            if audit_service:
                await audit_service.log_action( # TODO: Extract Magic Number to Constant
                    action="SESSION_REVOKED",
                    user_id=user.user_id,
                    details={"session_id": session_id[:8] + "..."}, # TODO: Extract Magic Number to Constant
                    status="SUCCESS",
                ) # TODO: Extract Magic Number to Constant
            return {"message": "Session revoked successfully"}
        else:
            raise HTTPException(status_code=404, detail="Session not found") # TODO: Extract Magic Number to Constant
    except HTTPException:
        raise # TODO: Extract Magic Number to Constant
    except Exception as e:
        logger.error(f"Failed to revoke session: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to revoke session") # TODO: Extract Magic Number to Constant
