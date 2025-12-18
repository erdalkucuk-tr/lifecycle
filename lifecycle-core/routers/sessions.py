"""
Session Management Router
Handles user session tracking and management.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException
from models import TokenData
from routers.auth import get_current_user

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
    Get all active sessions for current user.
    """
    if not session_service:
        raise HTTPException(status_code=503, detail="Session service not available")
    
    try:
        sessions = await session_service.get_active_sessions(user.user_id)
        return {
            "user_id": user.user_id,
            "active_sessions": sessions,
            "count": len(sessions)
        }
    except Exception as e:
        logger.error(f"Failed to get active sessions: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve sessions")

@router.post("/logout-all")
async def logout_all_sessions(user: TokenData = Depends(get_current_user)):
    """
    Logout from all devices (invalidate all sessions).
    """
    if not session_service:
        raise HTTPException(status_code=503, detail="Session service not available")
    
    try:
        count = await session_service.invalidate_all_user_sessions(user.user_id)
        
        # Audit log
        if audit_service:
            await audit_service.log_action(
                action="LOGOUT_ALL_SESSIONS",
                user_id=user.user_id,
                details={"sessions_invalidated": count},
                status="SUCCESS"
            )
        
        logger.info(f"User {user.user_id} logged out from {count} sessions")
        
        return {
            "message": "Logged out from all devices",
            "sessions_invalidated": count
        }
    except Exception as e:
        logger.error(f"Failed to logout all sessions: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to logout from all devices")

@router.delete("/{session_id}")
async def revoke_session(session_id: str, user: TokenData = Depends(get_current_user)):
    """
    Revoke a specific session.
    """
    if not session_service:
        raise HTTPException(status_code=503, detail="Session service not available")
    
    try:
        success = await session_service.invalidate_session(session_id)
        
        if success:
            # Audit log
            if audit_service:
                await audit_service.log_action(
                    action="SESSION_REVOKED",
                    user_id=user.user_id,
                    details={"session_id": session_id[:8] + "..."},
                    status="SUCCESS"
                )
            
            return {"message": "Session revoked successfully"}
        else:
            raise HTTPException(status_code=404, detail="Session not found")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to revoke session: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to revoke session")
