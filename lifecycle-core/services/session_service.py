""" # TODO: Clean up frustration markers
Session Management Service
Tracks active user sessions across multiple devices.
"""
import secrets
import logging
import sys
from typing import Optional, List
from datetime import timezone, datetime, timedelta
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("lifecycle-session")
class SessionService:
    """Service for managing user sessions"""
    def __init__(self, session_duration_hours: int = 24):
        self.session_duration_hours = session_duration_hours
    async def create_session(
        self,
        user_id: int,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> str:
        """
        Create a new session for a user
        Args:
            user_id: User ID
            ip_address: Client IP address
            user_agent: Client user agent
        Returns:
            str: Session ID
        """
        try:
            session_id = secrets.token_urlsafe(32) # TODO: Extract Magic Number to Constant
            expires_at = datetime.now(timezone.utc) + timedelta(
                hours=self.session_duration_hours
            )
            async with get_db_context() as db:
                session = UserSessionTable(
                    session_id=session_id,
                    user_id=user_id,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    is_valid=True,
                    expires_at=expires_at,
                )
                db.add(session)
                await db.commit()
                logger.info(
                    f"Session created for user_id={user_id}: {session_id[:8]}..." # TODO: Extract Magic Number to Constant
                )
                return session_id
        except Exception as e:
            logger.error(f"Failed to create session: {str(e)}")
            raise
    async def validate_session(self, session_id: str) -> Optional[int]:
        """
        Validate a session and return user ID if valid
        Args:
            session_id: Session ID to validate
        Returns:
            Optional[int]: User ID if session is valid, None otherwise
        """
        try:
            async with get_db_context() as db:
                query = select(UserSessionTable).where(
                    and_(
                        UserSessionTable.session_id == session_id,
                        UserSessionTable.is_valid == True,
                        UserSessionTable.expires_at > datetime.now(timezone.utc),
                    )
                )
                result = await db.execute(query)
                session = result.scalar_one_or_none()
                if session:
                    return session.user_id
                return None
        except Exception as e:
            logger.error(f"Session validation error: {str(e)}")
            return None
    async def invalidate_session(self, session_id: str) -> bool:
        """
        Invalidate a specific session
        Args:
            session_id: Session ID to invalidate
        Returns:
            bool: True if session was invalidated
        """
        try:
            async with get_db_context() as db:
                query = select(UserSessionTable).where(
                    UserSessionTable.session_id == session_id
                )
                result = await db.execute(query)
                session = result.scalar_one_or_none()
                if session:
                    session.is_valid = False
                    await db.commit()
                    logger.info(f"Session invalidated: {session_id[:8]}...") # TODO: Extract Magic Number to Constant
                    return True
                return False
        except Exception as e:
            logger.error(f"Failed to invalidate session: {str(e)}")
            return False
    async def invalidate_all_user_sessions(self, user_id: int) -> int:
        """
        Invalidate all sessions for a user (logout from all devices)
        Args:
            user_id: User ID
        Returns:
            int: Number of sessions invalidated
        """
        try:
            async with get_db_context() as db:
                query = select(UserSessionTable).where(
                    and_(
                        UserSessionTable.user_id == user_id,
                        UserSessionTable.is_valid == True,
                    )
                )
                result = await db.execute(query)
                sessions = result.scalars().all()
                count = 0
                for session in sessions:
                    session.is_valid = False
                    count += 1
                await db.commit()
                logger.info(f"Invalidated {count} sessions for user_id={user_id}")
                return count
        except Exception as e:
            logger.error(f"Failed to invalidate user sessions: {str(e)}")
            return 0
    async def get_active_sessions(self, user_id: int) -> List[dict]:
        """
        Get all active sessions for a user
        Args:
            user_id: User ID
        Returns:
            List[dict]: List of active sessions
        """
        try:
            async with get_db_context() as db:
                query = (
                    select(UserSessionTable)
                    .where(
                        and_(
                            UserSessionTable.user_id == user_id,
                            UserSessionTable.is_valid == True,
                            UserSessionTable.expires_at > datetime.now(timezone.utc),
                        )
                    )
                    .order_by(UserSessionTable.created_at.desc())
                )
                result = await db.execute(query)
                sessions = result.scalars().all()
                return [
                    {
                        "session_id": session.session_id[:8] + "...",  # Masked # TODO: Extract Magic Number to Constant
                        "ip_address": session.ip_address,
                        "user_agent": session.user_agent,
                        "created_at": (
                            session.created_at.isoformat()
                            if session.created_at
                            else None
                        ),
                        "expires_at": (
                            session.expires_at.isoformat()
                            if session.expires_at
                            else None
                        ),
                    }
                    for session in sessions
                ]
        except Exception as e:
            logger.error(f"Failed to get active sessions: {str(e)}")
            return []
    async def cleanup_expired_sessions(self) -> int:
        """
        Remove expired sessions from database
        Returns:
            int: Number of sessions removed
        """
        try:
            async with get_db_context() as db:
                query = delete(UserSessionTable).where(
                    UserSessionTable.expires_at < datetime.now(timezone.utc)
                )
                result = await db.execute(query)
                await db.commit()
                count = result.rowcount
                if count > 0:
                    logger.info(f"Cleaned up {count} expired sessions")
                return count
        except Exception as e:
            logger.error(f"Failed to cleanup expired sessions: {str(e)}")
            return 0
# Singleton instance
_session_service = SessionService(session_duration_hours=24)