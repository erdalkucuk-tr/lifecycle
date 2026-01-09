"""
User Service - PostgreSQL based user management
"""

import sys
from datetime import timezone, datetime
from typing import Optional
import logging
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func
from internal.orm import UserTable, UserSessionTable


# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


logger = logging.getLogger("lifecycle-core.user-service")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class UserService:
    """Service for user CRUD operations with PostgreSQL"""

    @staticmethod
    async def get_by_email(db: AsyncSession, email: str) -> Optional[UserTable]:
        """Get user by email"""
        result = await db.execute(select(UserTable).where(UserTable.email == email))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_id(db: AsyncSession, user_id: int) -> Optional[UserTable]:
        """Get user by ID"""
        result = await db.execute(select(UserTable).where(UserTable.id == user_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def create(
        db: AsyncSession,
        email: str,
        password: str,
        name: Optional[str] = None,
        role: str = "USER",
    ) -> UserTable:
        """Create a new user with hashed password"""
        password_hash = pwd_context.hash(password)

        user = UserTable(
            email=email,
            name=name,
            password_hash=password_hash,
            role=role,
            is_active=True,
            created_at=datetime.now(timezone.utc),
        )

        db.add(user)
        await db.commit()
        await db.refresh(user)

        logger.info(f"Created user: {email} (role: {role})")
        return user

    @staticmethod
    async def verify_password(user: UserTable, password: str) -> bool:
        """Verify password against stored hash"""
        if not user.password_hash:
            return False
        return pwd_context.verify(password, user.password_hash)

    @staticmethod
    async def update_last_login(db: AsyncSession, user_id: int) -> None:
        """Update user's last login timestamp"""
        await db.execute(
            update(UserTable)
            .where(UserTable.id == user_id)
            .values(last_login=datetime.now(timezone.utc))
        )
        await db.commit()

    @staticmethod
    async def deactivate(db: AsyncSession, user_id: int) -> bool:
        """Deactivate a user account"""
        result = await db.execute(
            update(UserTable).where(UserTable.id == user_id).values(is_active=False)
        )
        await db.commit()
        return result.rowcount > 0

    @staticmethod
    async def activate(db: AsyncSession, user_id: int) -> bool:
        """Activate a user account"""
        result = await db.execute(
            update(UserTable).where(UserTable.id == user_id).values(is_active=True)
        )
        await db.commit()
        return result.rowcount > 0

    @staticmethod
    async def update_role(db: AsyncSession, user_id: int, role: str) -> bool:
        """Update user role"""
        if role not in ["ADMIN", "USER", "VIEWER"]:
            logger.warning(f"Invalid role: {role}")
            return False

        result = await db.execute(
            update(UserTable).where(UserTable.id == user_id).values(role=role)
        )
        await db.commit()
        logger.info(f"Updated user {user_id} role to {role}")  # nosec B608
        return result.rowcount > 0

    @staticmethod
    async def list_all(
        db: AsyncSession, include_inactive: bool = False
    ) -> list[UserTable]:
        """List all users"""
        query = select(UserTable)
        if not include_inactive:
            query = query.where(UserTable.is_active == True)

        result = await db.execute(query.order_by(UserTable.created_at.desc()))
        return result.scalars().all()

    @staticmethod
    async def count(db: AsyncSession, include_inactive: bool = False) -> int:
        """Count users"""

        query = select(func.count(UserTable.id))
        if not include_inactive:
            query = query.where(UserTable.is_active == True)

        result = await db.execute(query)
        return result.scalar() or 0


class SessionService:
    """Service for user session management"""

    @staticmethod
    async def create_session(
        db: AsyncSession,
        user_id: int,
        session_id: str,
        expires_at: datetime,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> UserSessionTable:
        """Create a new user session"""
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
        await db.refresh(session)

        return session

    @staticmethod
    async def invalidate_session(db: AsyncSession, session_id: str) -> bool:
        """Invalidate a session"""
        result = await db.execute(
            update(UserSessionTable)
            .where(UserSessionTable.session_id == session_id)
            .values(is_valid=False)
        )
        await db.commit()
        return result.rowcount > 0

    @staticmethod
    async def invalidate_all_user_sessions(db: AsyncSession, user_id: int) -> int:
        """Invalidate all sessions for a user"""
        result = await db.execute(
            update(UserSessionTable)
            .where(UserSessionTable.user_id == user_id)
            .values(is_valid=False)
        )
        await db.commit()
        return result.rowcount

    @staticmethod
    async def is_session_valid(db: AsyncSession, session_id: str) -> bool:
        """Check if a session is valid and not expired"""
        result = await db.execute(
            select(UserSessionTable).where(
                UserSessionTable.session_id == session_id,
                UserSessionTable.is_valid == True,
                UserSessionTable.expires_at > datetime.now(timezone.utc),
            )
        )
        return result.scalar_one_or_none() is not None

    @staticmethod
    async def cleanup_expired_sessions(db: AsyncSession) -> int:
        """Clean up expired sessions"""
        result = await db.execute(
            update(UserSessionTable)
            .where(
                UserSessionTable.expires_at < datetime.now(timezone.utc),
                UserSessionTable.is_valid == True,
            )
            .values(is_valid=False)
        )
        await db.commit()
        return result.rowcount
