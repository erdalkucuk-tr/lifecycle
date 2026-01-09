from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import jwt
from jwt.exceptions import PyJWTError as JWTError
import logging
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import SECURITY_CONFIG
from internal.database import get_db
from internal.orm import UserTable
"""
Auth Service - Authentication Helpers
Provides user authentication dependencies for FastAPI routes.
"""
from typing import Optional
_logger = logging.getLogger("auth-service")
security = HTTPBearer()
JWT_SECRET_KEY = SECURITY_CONFIG["JWT_SECRET_KEY"]
JWT_ALGORITHM = SECURITY_CONFIG["JWT_ALGORITHM"]
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> UserTable:
    """Get current user from JWT token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id: int = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    # Fetch user from database
    result = await db.execute(select(UserTable).where(UserTable.id == int(user_id)))
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    return user
async def get_current_active_user(
    current_user: UserTable = Depends(get_current_user)
) -> UserTable:
    """Get current active user (not disabled)."""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )
    return current_user
async def get_current_admin_user(
    current_user: UserTable = Depends(get_current_active_user)
) -> UserTable:
    """Get current admin user."""
    if current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user
async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: AsyncSession = Depends(get_db)
) -> Optional[UserTable]:
    """Get current user if authenticated, None otherwise."""
    if credentials is None:
        return None
    
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id: int = payload.get("sub")
        if user_id is None:
            return None
        
        result = await db.execute(select(UserTable).where(UserTable.id == int(user_id)))
        return result.scalar_one_or_none()
    except JWTError:
        return None