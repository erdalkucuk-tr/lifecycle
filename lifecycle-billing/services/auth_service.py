from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import jwt
from jwt.exceptions import PyJWTError as JWTError
import logging
import sys
import os
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from internal.config import SECURITY_CONFIG, ADMIN_CONFIG
from internal.database import get_db
from internal.orm import UserTable
from internal.models import TokenData, UserRole

"""
Auth Service - Primary Authentication & Authorization Logic
"""

_logger = logging.getLogger("auth-service")
security = HTTPBearer()

SECRET_KEY = SECURITY_CONFIG["JWT_SECRET"]
ALGORITHM = SECURITY_CONFIG["JWT_ALGORITHM"]
DEFAULT_ADMIN_EMAIL = ADMIN_CONFIG["default_email"]

def decode_token(token: str) -> TokenData:
    """Decode and validate a JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        email = payload.get("email")
        role = payload.get("role", "user")
        is_approved = payload.get("is_approved", False)
        
        if user_id is None or email is None:
            raise HTTPException(status_code=401, detail="Invalid token payload")
            
        return TokenData(
            user_id=user_id,
            email=email,
            role=UserRole(role),
            is_approved=is_approved,
            exp=payload.get("exp")
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> TokenData:
    """Dependency to get current authenticated user from token and verify DB existence"""
    token_data = decode_token(credentials.credentials)
    
    # Verify user still exists in DB and is active
    stmt = select(UserTable).where(UserTable.id == token_data.user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")
        
    return token_data

async def get_approved_user(
    current_user: TokenData = Depends(get_current_user),
) -> TokenData:
    """Dependency to ensure user is approved"""
    if not current_user.is_approved:
        raise HTTPException(
            status_code=403,
            detail="Account pending approval. Please wait for admin approval.",
        )
    return current_user

async def get_admin_user(
    current_user: TokenData = Depends(get_approved_user),
) -> TokenData:
    """Dependency to ensure user is the Admin"""
    if current_user.email != DEFAULT_ADMIN_EMAIL:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

async def get_super_admin(
    current_user: TokenData = Depends(get_approved_user),
) -> TokenData:
    """Alias for Admin"""
    return await get_admin_user(current_user)

# Backward Compatibility
get_current_active_user = get_approved_user
get_current_admin_user = get_admin_user