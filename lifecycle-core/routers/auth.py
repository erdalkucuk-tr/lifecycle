"""
Auth Router - JWT Authentication with User Approval System
Requires SUPER_ADMIN approval for new users to access the system
"""
from datetime import datetime, timedelta
from typing import Optional
import logging

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from models import (
    Token, TokenData, 
    UserResponse, UserRole
)
from orm import UserTable, UserProfileTable
from database import get_db
from constants import JWT_SECRET_KEY as SECRET_KEY, JWT_ALGORITHM as ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, SMTP_ENABLED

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

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
logger = logging.getLogger("lifecycle-auth")

# Password hashing
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
security = HTTPBearer()

# -------------------------------------------------------------------------
# HELPER FUNCTIONS
# -------------------------------------------------------------------------

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Hash a password for storage"""
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_token(token: str) -> TokenData:
    """Decode and validate a JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        email = payload.get("email")
        role = payload.get("role", "USER")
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
    db: AsyncSession = Depends(get_db)
) -> TokenData:
    """Dependency to get current authenticated user from token and verify DB existence"""
    token_data = decode_token(credentials.credentials)
    
    # Optional: Verify user still exists in DB and is active
    # This adds a DB hit per request but ensures security (e.g. if user was deleted/banned)
    stmt = select(UserTable).where(UserTable.id == token_data.user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
        
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")
        
    return token_data

async def get_approved_user(current_user: TokenData = Depends(get_current_user)) -> TokenData:
    """Dependency to ensure user is approved"""
    if not current_user.is_approved:
        raise HTTPException(
            status_code=403, 
            detail="Account pending approval. Please wait for SUPER_ADMIN approval."
        )
    return current_user

async def get_admin_user(current_user: TokenData = Depends(get_approved_user)) -> TokenData:
    """Dependency to ensure user is approved admin"""
    if current_user.role not in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

async def get_super_admin(current_user: TokenData = Depends(get_approved_user)) -> TokenData:
    """Dependency to ensure user is SUPER_ADMIN"""
    if current_user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="SUPER_ADMIN access required")
    return current_user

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

async def init_default_superadmin():
    """Ensure default Super Admin exists on startup"""
    try:
        async for db in get_db():
            stmt = select(UserTable).where(UserTable.email == "superadmin@lifecycle.tr")
            result = await db.execute(stmt)
            superadmin = result.scalar_one_or_none()
            
            if not superadmin:
                logger.info("Creating default Super Admin account...")
                superadmin = UserTable(
                    email="superadmin@lifecycle.tr",
                    name="Super Admin",
                    password_hash=get_password_hash("lifecycle2024!"),
                    role=UserRole.SUPER_ADMIN.value,
                    is_active=True,
                    is_approved=True,
                    approved_at=datetime.utcnow(),
                    binance_id="10000001"
                )
                db.add(superadmin)
                await db.commit()
                logger.info("✅ Default Super Admin created.")
            else:
                # Self-healing: Ensure password is correct and valid (fixes UnknownHashError if DB has bad hash)
                try:
                    if not verify_password("lifecycle2024!", superadmin.password_hash):
                        logger.info("🔧 Updating Super Admin password hash...")
                        superadmin.password_hash = get_password_hash("lifecycle2024!")
                        await db.commit()
                        logger.info("✅ Super Admin password updated.")
                except Exception:
                     # If verify raises error (e.g. UnknownHash), force update
                     logger.warning("⚠️ Invalid hash found for Super Admin. Resetting password...")
                     superadmin.password_hash = get_password_hash("lifecycle2024!")
                     await db.commit()
                     logger.info("✅ Super Admin password reset.")
            break # Execute only once
    except Exception as e:
        logger.error(f"Failed to initialize Super Admin: {e}")

@router.post("/register", response_model=UserResponse)
async def register(user_data: UserCreate, request: Request, db: AsyncSession = Depends(get_db)):
    """
    Register a new user.
    New users are NOT approved - they need SUPER_ADMIN approval to access the system.
    """
    # Check if email already exists
    stmt = select(UserTable).where(UserTable.email == user_data.email.lower())
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
         raise HTTPException(status_code=400, detail="Email already registered")
    
    # Validate password strength
    if len(user_data.password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    
    # Create User
    new_user = UserTable(
        email=user_data.email.lower(),
        name=user_data.name,
        password_hash=get_password_hash(user_data.password),
        role=UserRole.USER.value,
        is_active=True,
        is_approved=False, # Manual approval required
        binance_id=user_data.binance_id,
        created_at=datetime.utcnow()
    )
    db.add(new_user)
    await db.flush() # Get ID
    
    # Create User Profile
    new_profile = UserProfileTable(
        user_id=new_user.id,
        portfolio_size=user_data.portfolio_size,
        trading_experience=user_data.trading_experience,
        application_reason=user_data.application_reason,
        referred_by=user_data.referred_by,
        full_name=user_data.name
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
                "trading_experience": user_data.trading_experience
            },
            ip_address=request.client.host if request.client else "unknown",
            status="SUCCESS"
        )
    
    # Send welcome email
    if SMTP_ENABLED and email_service:
        try:
            email_service.send_welcome_email(new_user.email, new_user.name or "")
        except Exception:
            pass  # Fail silently for email
    
    return UserResponse(
        id=new_user.id,
        email=new_user.email,
        name=new_user.name,
        role=UserRole(new_user.role),
        is_active=new_user.is_active,
        is_approved=new_user.is_approved,
        created_at=new_user.created_at,
        binance_id=new_user.binance_id
    )

@router.post("/login", response_model=Token)
async def login(credentials: UserLogin, request: Request, db: AsyncSession = Depends(get_db)):
    """
    Authenticate user and return JWT token.
    """
    stmt = select(UserTable).where(UserTable.email == credentials.email.lower())
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    client_ip = request.client.host if request.client else "unknown"

    # Rate Limit Check (Placeholder for middleware integration)
    # ...

    if not user:
        # Log failure
        if audit_service:
            await audit_service.log_action(
                action="USER_LOGIN_FAILED",
                details={"email": credentials.email, "reason": "User not found"},
                ip_address=client_ip,
                status="FAILED"
            )
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    if not verify_password(credentials.password, user.password_hash):
        if audit_service:
             await audit_service.log_action(
                action="USER_LOGIN_FAILED",
                user_id=user.id,
                details={"email": credentials.email, "reason": "Invalid password"},
                ip_address=client_ip,
                status="FAILED"
            )
        raise HTTPException(status_code=401, detail="Invalid email or password")
        
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")

    # Update last login
    user.last_login = datetime.utcnow()
    await db.commit()

    # Log success
    if audit_service:
        await audit_service.log_action(
            action="USER_LOGIN_SUCCESS",
            user_id=user.id,
            details={"email": credentials.email},
            ip_address=client_ip,
            status="SUCCESS"
        )

    # Create Token
    access_token = create_access_token(
        data={
            "user_id": user.id,
            "email": user.email,
            "role": user.role,
            "is_approved": user.is_approved
        }
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: TokenData = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """
    Get current authenticated user profile.
    """
    stmt = select(UserTable).where(UserTable.id == current_user.user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        role=UserRole(user.role),
        is_active=user.is_active,
        is_approved=user.is_approved,
        created_at=user.created_at,
        binance_id=user.binance_id
    )

@router.post("/logout")
async def logout(current_user: TokenData = Depends(get_current_user)):
    """Logout user."""
    return {"message": "Successfully logged out", "email": current_user.email}

@router.post("/refresh", response_model=Token)
async def refresh_token(current_user: TokenData = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Refresh the access token."""
    stmt = select(UserTable).where(UserTable.id == current_user.user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    access_token = create_access_token(
        data={
            "user_id": user.id,
            "email": user.email,
            "role": user.role,
            "is_approved": user.is_approved
        }
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )
