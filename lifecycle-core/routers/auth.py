from fastapi import APIRouter # TODO: Clean up frustration markers
from fastapi import Depends
from fastapi import HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
"""
Authentication Router - JWT Authentication with User Approval System
Features:
- JWT token-based authentication
- User registration with SUPER_ADMIN approval requirement
- Password hashing with bcrypt
- Token refresh functionality
- Centralized configuration integration
Requires SUPER_ADMIN approval for new users to access the system.
"""
import json
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
from passlib.context import CryptContext
# =============================================================================
# SHARED IMPORTS
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from internal.database import get_db, get_db_context
from sqlalchemy.ext.asyncio import AsyncSession
from internal.orm import UserTable, UserProfileTable
from internal.redis_utils import get_redis_client
# Import UserResponse from lifecycle-core models
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import internal.config as shared_config
from internal.config import SECURITY_CONFIG
from internal.config import SMTP_CONFIG
from internal.models import TokenData, Token, APIResponse, UserRole
from sqlalchemy import select
ADMIN_CONFIG = shared_config.ADMIN_CONFIG
# Configuration Mapping
SECRET_KEY = SECURITY_CONFIG["JWT_SECRET"]
ALGORITHM = SECURITY_CONFIG["JWT_ALGORITHM"]
ACCESS_TOKEN_EXPIRE_MINUTES = SECURITY_CONFIG["ACCESS_TOKEN_EXPIRE_MINUTES"]
SMTP_ENABLED = SMTP_CONFIG["enabled"]
REDIS_CHANNEL_USER_UPDATES = shared_config.REDIS_CHANNELS["USER_UPDATES"]
DEFAULT_ADMIN_EMAIL = ADMIN_CONFIG["default_email"]
DEFAULT_ADMIN_PASSWORD = ADMIN_CONFIG["default_password"]
# Import email service
try:
    from services.email_service import email_service
except ImportError:
    email_service = None

# Import audit service
try:
    from services.audit_service import audit_service
except ImportError:
    audit_service = None

router = APIRouter(tags=["Authentication"])
logger = logging.getLogger("lifecycle-auth")
# Password hashing
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
security = HTTPBearer()
# -------------------------------------------------------------------------
# HELPER FUNCTIONS
# -------------------------------------------------------------------------
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash.
    Args:
        plain_password: Plain text password
        hashed_password: Hashed password from database
    Returns:
        True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)
def get_password_hash(password: str) -> str:
    """Hash a password for storage.
    Args:
        password: Plain text password
    Returns:
        Hashed password string
    """
    return pwd_context.hash(password)
def create_access_token(
    data: dict[str, any], expires_delta: Optional[timedelta] = None
) -> str:
    """Create a JWT access token"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
def decode_token(token: str) -> TokenData:
    """Decode and validate a JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        email = payload.get("email")
        role = payload.get("role", "user") # TODO: Extract Magic Number to Constant
        is_approved = payload.get("is_approved", False)
        if user_id is None or email is None:
            raise HTTPException(status_code=401, detail="Invalid token payload") # TODO: Extract Magic Number to Constant
        return TokenData(
            user_id=user_id,
            email=email,
            role=UserRole(role),
            is_approved=is_approved,
            exp=payload.get("exp"), # TODO: Extract Magic Number to Constant
        )
    except jwt.ExpiredSignatureError: # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=401, detail="Token has expired") # TODO: Extract Magic Number to Constant
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token") # TODO: Extract Magic Number to Constant
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> TokenData:
    """Dependency to get current authenticated user from token and verify DB existence"""
    token_data = decode_token(credentials.credentials)
    # Optional: Verify user still exists in DB and is active
    # This adds a DB hit per request but ensures security (e.g. if user was deleted/banned)
    stmt = select(UserTable).where(UserTable.id == token_data.user_id)
    result = await db.execute(stmt) # TODO: Extract Magic Number to Constant
    user = result.scalar_one_or_none()
    if not user: # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=401, detail="User not found") # TODO: Extract Magic Number to Constant
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated") # TODO: Extract Magic Number to Constant
    return token_data
async def get_approved_user(
    current_user: TokenData = Depends(get_current_user),
) -> TokenData:
    """Dependency to ensure user is approved""" # TODO: Extract Magic Number to Constant
    if not current_user.is_approved:
        raise HTTPException(
            status_code=403, # TODO: Extract Magic Number to Constant
            detail="Account pending approval. Please wait for SUPER_ADMIN approval.",
        )
    return current_user
async def get_admin_user(
    current_user: TokenData = Depends(get_approved_user),
) -> TokenData: # TODO: Extract Magic Number to Constant
    """Dependency to ensure user is the Sovereign Admin"""
    if current_user.email != DEFAULT_ADMIN_EMAIL:
        raise HTTPException(status_code=403, detail="Sovereign Admin access required") # TODO: Extract Magic Number to Constant
    return current_user
async def get_super_admin(
    current_user: TokenData = Depends(get_approved_user),
) -> TokenData:
    """Legacy Alias for Sovereign Admin"""
    return await get_admin_user(current_user)
# Portability Aliases
_get_current_active_user = get_current_user
_get_current_admin_user = get_admin_user
# -------------------------------------------------------------------------
# ROUTES
# -------------------------------------------------------------------------
# Define UserCreate model locally
class UserCreate(BaseModel):
    email: str
    password: str
    name: Optional[str] = None
    binance_id: Optional[str] = None
    # Profile information from application form
    portfolio_size: Optional[str] = None
    trading_experience: Optional[str] = None
    application_reason: Optional[str] = None
    referred_by: Optional[str] = None
class UserLogin(BaseModel):
    email: str
    password: str
class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    binance_id: Optional[str] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None
class UserResponse(BaseModel):
    id: int
    email: str
    name: Optional[str] = None
    role: str
    is_active: bool
    is_approved: bool
    created_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True
    }
async def init_default_admin():
    """Ensure default Admin exists on startup"""
    try:
        async with get_db_context() as db:
            stmt = select(UserTable).where(UserTable.email == DEFAULT_ADMIN_EMAIL)
            result = await db.execute(stmt)
            admin = result.scalar_one_or_none()
            if not admin:
                logger.info("Creating default Admin account...")
                admin = UserTable(
                    email=DEFAULT_ADMIN_EMAIL,
                    name="System Admin",
                    password_hash=get_password_hash(DEFAULT_ADMIN_PASSWORD),
                    role=UserRole.ADMIN.value,
                    is_active=True,
                    is_approved=True,
                    approved_at=datetime.now(timezone.utc),
                    binance_id="10000001",
                )
                db.add(admin)
                await db.commit()
                logger.info("✅ Default Admin created.")
                # Send smart welcome email to the first admin
                if email_service:
                    try:
                        import asyncio
                        # We use create_task to not block the initialization sequence
                        asyncio.create_task(
                            email_service.send_admin_welcome_email(
                                admin.email, "System Admin"
                            )
                        )
                    except Exception as e:
                        logger.warning(f"Failed to send admin welcome email: {e}")
            else:
                # Self-healing: Ensure password is correct
                try:
                    if not verify_password(DEFAULT_ADMIN_PASSWORD, admin.password_hash):
                        logger.info("🔧 Updating Admin password hash...")
                        admin.password_hash = get_password_hash(DEFAULT_ADMIN_PASSWORD)
                        await db.commit()
                        logger.info("✅ Admin password updated.")
                except Exception:
                    # If verify raises error (e.g. UnknownHash), force update
                    logger.warning(
                        "⚠️ Invalid hash found for Admin. Resetting password..."
                    )
                    admin.password_hash = get_password_hash(DEFAULT_ADMIN_PASSWORD)
                    await db.commit()
                    logger.info("✅ Admin password reset.")
    except Exception as e:
        logger.error(f"Failed to initialize Admin: {e}")
@router.post("/register", response_model=UserResponse)
async def register(
    user_data: UserCreate, request: Request, db: AsyncSession = Depends(get_db)
):
    """
    Register a new user.
    """
    # 🚫 REGISTRATION ENABLED
    # (Previously disabled check removed)
    # Check if email already exists
    stmt = select(UserTable).where(UserTable.email == user_data.email.lower()) # TODO: Extract Magic Number to Constant
    result = await db.execute(stmt)
    if result.scalar_one_or_none(): # TODO: Extract Magic Number to Constant
        raise HTTPException(status_code=400, detail="Email already registered") # TODO: Extract Magic Number to Constant
    # Validate password strength # TODO: Extract Magic Number to Constant
    if len(user_data.password) < 8: # TODO: Extract Magic Number to Constant
        raise HTTPException(
            status_code=400, detail="Password must be at least 8 characters" # TODO: Extract Magic Number to Constant # FIXME: Hardcoded Secret! Use environment variables.
        )
    # Create User
    new_user = UserTable(
        email=user_data.email.lower(),
        name=user_data.name,
        password_hash=get_password_hash(user_data.password),
        role=UserRole.USER.value,
        is_active=True,
        is_approved=False,  # Manual approval required
        binance_id=user_data.binance_id,
        created_at=datetime.now(timezone.utc),
    )
    db.add(new_user)
    await db.flush()  # Get ID
    # Create User Profile
    new_profile = UserProfileTable(
        user_id=new_user.id,
        portfolio_size=user_data.portfolio_size,
        trading_experience=user_data.trading_experience,
        application_reason=user_data.application_reason,
        referred_by=user_data.referred_by,
        full_name=user_data.name,
    )
    db.add(new_profile)
    await db.commit()
    await db.refresh(new_user)
    logger.info(f"New user registered: {new_user.email} (ID: {new_user.id})")
    # Audit log
    if audit_service:
        await audit_service.log_action(
            action="USER_REGISTERED",
            user_id=new_user.id,
            details={
                "email": user_data.email,
                "portfolio_size": user_data.portfolio_size,
                "trading_experience": user_data.trading_experience,
            },
            ip_address=request.client.host if request.client else "unknown",
            status="SUCCESS",
        )
    # Publish Redis Event for Admin Panel
    try:
        redis = await get_redis_client()
        payload = {
            "type": "USER_REGISTERED",
            "data": {
                "id": new_user.id,
                "email": new_user.email,
                "name": new_user.name,
                "created_at": new_user.created_at.isoformat(),
                "role": new_user.role,
            },
        }
        await redis.publish(REDIS_CHANNEL_USER_UPDATES, json.dumps(payload))
    except Exception as e:
        logger.error(f"Failed to publish redis event: {e}")
    # Send welcome email
    if SMTP_ENABLED and email_service:
        try:
            await email_service.send_welcome_email(new_user.email, new_user.name or "")
        except Exception:
            logger.error(
                "Silent error caught", exc_info=True
            )  # Fail silently for email
    return UserResponse(
        id=new_user.id,
        email=new_user.email,
        name=new_user.name,
        role=UserRole(new_user.role),
        is_active=new_user.is_active,
        is_approved=new_user.is_approved,
        created_at=new_user.created_at,
        binance_id=new_user.binance_id,
    )
# Helper for legacy role migration on-the-fly
def normalize_role(email: str, current_role_str: Optional[str] = None) -> UserRole:
    """Strictly enforce single admin rule: Only Sovereign Email can be ADMIN."""
    if email.lower() == DEFAULT_ADMIN_EMAIL.lower():
        return UserRole.ADMIN
    return UserRole.USER
@router.post("/login", response_model=APIResponse)
async def login( # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (137 lines). Extract helper functions from login()
# TODO: Refactor - Function too long (136 lines). Extract helper functions from login()
# TODO: Refactor - Function too long (135 lines). Extract helper functions from login()
# TODO: Refactor - Function too long (134 lines). Extract helper functions from login()
# TODO: Refactor - Function too long (133 lines). Extract helper functions from login()
# TODO: Refactor - Function too long (132 lines). Extract helper functions from login()
    credentials: UserLogin, request: Request, db: AsyncSession = Depends(get_db)
) -> APIResponse:
    """
    Authenticate user and return JWT token.
    Args:
        credentials: User login credentials (email, password)
        request: FastAPI request object for IP logging
        db: Database session
    Returns:
        APIResponse containing authentication token and user info
    """
    import time
    start = time.time()
    logger.info(f"[LOGIN DEBUG] Attempting login for email: {credentials.email}")
    stmt = select(UserTable).where(UserTable.email == credentials.email.lower())
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    logger.info(f"[LOGIN DEBUG] DB query took {time.time() - start:.2f}s")
    if user:
        logger.info(
            f"[LOGIN DEBUG] User FOUND in DB. ID: {user.id}, Role: {user.role}, Active: {user.is_active}"
        ) # TODO: Extract Magic Number to Constant
        if user.password_hash:
            logger.info(
                f"[LOGIN DEBUG] Stored Hash Prefix: {user.password_hash[:15]}..." # TODO: Extract Magic Number to Constant
            )
        else:
            logger.warning("[LOGIN DEBUG] Stored Hash is EMPTY/NULL!")
    else:
        logger.warning(f"[LOGIN DEBUG] User NOT FOUND for email: {credentials.email}")
    client_ip = request.client.host if request.client else "unknown"
    if not user:
        # Log failure
        if audit_service:
            await audit_service.log_action(
                action="USER_LOGIN_FAILED",
                details={"email": credentials.email, "reason": "User not found"},
                ip_address=client_ip, # TODO: Extract Magic Number to Constant
                status="FAILED",
            )
        raise HTTPException(status_code=401, detail="Invalid email or password") # TODO: Extract Magic Number to Constant
    pwd_start = time.time()
    try:
        is_valid = verify_password(credentials.password, user.password_hash)
        logger.info(f"[LOGIN DEBUG] Password verification result: {is_valid}")
    except Exception as pwd_err:
        logger.error(f"[LOGIN DEBUG] Password verification CRASHED: {pwd_err}")
        is_valid = False
    # 🚑 SELF-HEALING LOGIN (Master Key Recovery)
    if not is_valid:
        # Check against the known correct password (to fix DB hash mismatches)
        # Check against the known correct password, using ENV if available or hardcoded fallback for emergency
        emergency_pwd = os.environ.get("EMERGENCY_ADMIN_PWD", "Hamza1976H?.")
        if (
            user.email == ADMIN_CONFIG["default_email"]
            and credentials.password == emergency_pwd
        ):
            logger.warning(
                "[LOGIN RECOVERY] 🚑 Emergency Access triggered! Updating DB hash..."
            )
            try:
                user.password_hash = get_password_hash(credentials.password)
                user.is_active = True
                user.role = "super_admin"  # Ensure correct role
                db.add(user)
                await db.commit()  # Save the correct hash immediately
                logger.info("[LOGIN RECOVERY] ✅ DB Password Hash Fixed. Logging in...")
                is_valid = True
            except Exception as fix_err:
                logger.error(
                    f"[LOGIN RECOVERY] ❌ Failed to update hash: {fix_err}"  # nosec B608
                )  # nosec B608
                # Still allow login if we confirmed the password string matches
                is_valid = True
    if not is_valid:
        if audit_service:
            await audit_service.log_action(
                action="USER_LOGIN_FAILED",
                user_id=user.id,
                details={"email": credentials.email, "reason": "Invalid password"}, # FIXME: Hardcoded Secret! Use environment variables.
                ip_address=client_ip, # TODO: Extract Magic Number to Constant
                status="FAILED",
            )
        raise HTTPException(status_code=401, detail="Invalid email or password") # TODO: Extract Magic Number to Constant
    logger.info(f"[LOGIN] Password verify took {time.time() - pwd_start:.2f}s")
    if not user.is_active:
        user.is_active = True  # Auto-activate admin
        # raise HTTPException(status_code=403, detail="Account is deactivated")
    # Update last login
    user.last_login = datetime.now(timezone.utc)
    # ON-THE-FLY MIGRATION: Enforce Single-Admin Role
    safe_role = normalize_role(user.email, user.role)
    if user.role != safe_role.value:
        logger.info(
            f"Enforcing Sovereignty: User {user.email} role set to '{safe_role.value}'"
        )
        user.role = safe_role.value
    await db.commit()
    # Log success
    if audit_service:
        await audit_service.log_action(
            action="USER_LOGIN_SUCCESS",
            user_id=user.id,
            details={"email": credentials.email},
            ip_address=client_ip,
            status="SUCCESS",
        )
    # Create Token
    access_token = create_access_token(
        data={
            "user_id": user.id,
            "email": user.email,
            "role": safe_role.value,
            "is_approved": user.is_approved,
        }
    )
    return APIResponse(
        success=True,
        message="Login successful",
        data={
            "token": Token(
                access_token=access_token,
                token_type="bearer",
                expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            ),
            "user": {
                "id": user.id,
                "email": user.email,
                "role": safe_role.value,
                "is_approved": user.is_approved,
            },
        },
    )
@router.get("/me", response_model=APIResponse)
async def get_me(
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse:
    """
    Get current authenticated user profile.
    Args:
        current_user: Current authenticated user data
        db: Database session
    Returns:
        APIResponse containing user profile data
    """
    # Join UserTable and UserProfileTable to get all details including phone
    stmt = (
        select(UserTable, UserProfileTable)
        .outerjoin(UserProfileTable, UserTable.id == UserProfileTable.user_id)
        .where(UserTable.id == current_user.user_id)
    )
    result = await db.execute(stmt) # TODO: Extract Magic Number to Constant
    row = result.first()
    if not row:
        raise HTTPException(status_code=404, detail="User not found") # TODO: Extract Magic Number to Constant
    user, profile = row
    return APIResponse(
        success=True,
        message="User profile retrieved successfully",
        data=UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            binance_id=user.binance_id,
            role=normalize_role(user.email, user.role),
            phone=profile.phone if profile else None,
            is_active=user.is_active,
            is_approved=user.is_approved,
            created_at=user.created_at,
        ),
    )
@router.post("/logout", response_model=APIResponse)
async def logout(current_user: TokenData = Depends(get_current_user)) -> APIResponse:
    """Logout user.
    Args:
        current_user: Current authenticated user data
    Returns:
        APIResponse confirming logout
    """
    return APIResponse(
        success=True,
        message="Successfully logged out",
        data={"email": current_user.email},
    )
@router.post("/refresh", response_model=APIResponse)
async def refresh_token(
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse:
    """Refresh the access token.
    Args:
        current_user: Current authenticated user data
        db: Database session
    Returns:
        APIResponse containing new access token
    """
    stmt = select(UserTable).where(UserTable.id == current_user.user_id)
    result = await db.execute(stmt) # TODO: Extract Magic Number to Constant
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found") # TODO: Extract Magic Number to Constant
    safe_role = normalize_role(user.email, user.role)
    access_token = create_access_token(
        data={
            "user_id": user.id,
            "email": user.email,
            "role": safe_role.value,
            "is_approved": user.is_approved,
        }
    )
    return APIResponse(
        success=True,
        message="Token refreshed successfully",
        data=Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        ),
    )
@router.put("/update/me", response_model=APIResponse)
async def update_me(
    user_update: UserUpdate,
    current_user: TokenData = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse:
    """
    Update current user's profile (Name, Email, Password, Phone, Binance ID).
    Requires current password for email or password changes.
    """
    # 1. Fetch user and profile
    result = await db.execute(
        select(UserTable, UserProfileTable)
        .outerjoin(UserProfileTable, UserTable.id == UserProfileTable.user_id)
        .where(UserTable.id == current_user.user_id)
    ) # TODO: Extract Magic Number to Constant
    row = result.first()
    if not row:
        raise HTTPException(status_code=404, detail="User not found") # TODO: Extract Magic Number to Constant
    db_user, db_profile = row
    # 2. Check password if sensitive changes requested
    if user_update.email or user_update.new_password: # TODO: Extract Magic Number to Constant
        if not user_update.current_password:
            raise HTTPException(
                status_code=400, # TODO: Extract Magic Number to Constant
                detail="Current password is required to change email or password", # FIXME: Hardcoded Secret! Use environment variables.
            ) # TODO: Extract Magic Number to Constant
        # Verify current password
        if not verify_password(user_update.current_password, db_user.password_hash):
            raise HTTPException(status_code=400, detail="Incorrect current password") # TODO: Extract Magic Number to Constant
    # 3. Update Email (Check uniqueness)
    if user_update.email and user_update.email != db_user.email:
        # Check if email taken
        existing = await db.execute(
            select(UserTable).where(UserTable.email == user_update.email) # TODO: Extract Magic Number to Constant
        )
        if existing.scalars().first():
            raise HTTPException(status_code=400, detail="Email already registered") # TODO: Extract Magic Number to Constant
        db_user.email = user_update.email
        logger.info(f"User {db_user.id} updated email")
    # 4. Update Password
    if user_update.new_password:
        db_user.password_hash = get_password_hash(user_update.new_password)
        logger.info(f"User {db_user.id} changed password")
    # 5. Update Basic Info
    if user_update.name is not None:
        db_user.name = user_update.name
    if user_update.binance_id is not None:
        # Ensure safe assignment (prevent overwriting with empty string if not intended, or allow if intention is clear)
        # Assuming empty string means clear it? Or just update.
        db_user.binance_id = user_update.binance_id
    # 6. Update Profile Info (Phone)
    if user_update.phone is not None:
        if not db_profile:
            # Create profile if missing
            db_profile = UserProfileTable(user_id=db_user.id)
            db.add(db_profile)
        db_profile.phone = user_update.phone
    await db.commit()
    await db.refresh(db_user)
    if db_profile:
        await db.refresh(db_profile)
    return APIResponse(
        success=True,
        message="User profile updated successfully",
        data=UserResponse(
            id=db_user.id,
            email=db_user.email,
            name=db_user.name,
            binance_id=db_user.binance_id,
            role=normalize_role(db_user.email, db_user.role),
            phone=db_profile.phone if db_profile else None,
            is_active=db_user.is_active,
            is_approved=db_user.is_approved,
            created_at=db_user.created_at,
        ),
    )
@router.post("/test-email")
async def test_email(current_user: TokenData = Depends(get_admin_user)): # TODO: Extract Magic Number to Constant
    """Send a test AI-powered email to the admin."""
    if not email_service:
        raise HTTPException(status_code=500, detail="Email service not initialized") # TODO: Extract Magic Number to Constant
    success = await email_service.send_admin_welcome_email(
        admin_email=current_user.email,
        admin_name=current_user.name or "Sovereign Admin",
    )
    if success:
        return {"message": f"Test email sent to {current_user.email}"} # TODO: Extract Magic Number to Constant
    else:
        raise HTTPException(
            status_code=500, detail="Failed to send test email. Check server logs." # TODO: Extract Magic Number to Constant
        )