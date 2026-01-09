# =============================================================================
# SHARED ORM MODULE - Merkezi SQLAlchemy Modelleri
# =============================================================================
"""
Merkezi SQLAlchemy modelleri.
Tüm mikroservisler bu temel modelleri kullanır.
"""
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    Numeric,
    ForeignKey,
    CheckConstraint,
    Index,
    func,
    Text,
)
from internal.database import Base
import enum
# ------------------------------------------------------------------------------
# ENUMS - Temel enum tanımları
# ------------------------------------------------------------------------------
class UserRoleEnum(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"
class TradingBotStatus(str, enum.Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"
class OrderStatus(str, enum.Enum):
    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
class OrderSide(str, enum.Enum):
    BUY = "BUY"
    SELL = "SELL"
class MarketType(str, enum.Enum):
    SPOT = "SPOT"
    FUTURES = "FUTURES"
# ------------------------------------------------------------------------------
# USER TABLES - Kullanıcı ile ilgili temel modeller
# ------------------------------------------------------------------------------
class UserTable(Base):
    """Kullanıcı ana tablosu"""
    __tablename__ = "users"
    __table_args__ = {"extend_existing": True}
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=True)
    password_hash = Column(String, nullable=True)
    role = Column(String, default="user")
    is_active = Column(Boolean, default=True)
    is_approved = Column(Boolean, default=False)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)
    encrypted_api_key = Column(String, nullable=True)
    encrypted_api_secret = Column(String, nullable=True)
    # Required for Super Admin and Payment Receivers
    binance_id = Column(String, nullable=True)
class UserSessionTable(Base):
    """Kullanıcı oturumları tablosu"""
    __tablename__ = "user_sessions"
    __table_args__ = {"extend_existing": True}
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    is_valid = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
class UserProfileTable(Base):
    """
    Extended user profile information including application details,
    preferences, and KYC status.
    """
    __tablename__ = "user_profiles"
    __table_args__ = {"extend_existing": True}
    
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True, index=True)
    # Application Details (captured during registration)
    portfolio_size = Column(
        String, nullable=True
    )  # "0-10k", "10k-50k", "50k-250k", "250k+"
    trading_experience = Column(
        String, nullable=True
    )  # "beginner", "intermediate", "advanced", "institutional"
    application_reason = Column(String, nullable=True)  # User's reason for joining
    
    # Personal Information
    full_name = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    country = Column(String, nullable=True)
    city = Column(String, nullable=True)
    timezone = Column(String, default="Europe/Istanbul")
    language = Column(String, default="tr")
    avatar_url = Column(String, nullable=True)
    
    # KYC (Know Your Customer)
    kyc_status = Column(String, default="PENDING")  # PENDING, VERIFIED, REJECTED
    kyc_level = Column(Integer, default=0)  # 0=None, 1=Basic, 2=Advanced
    kyc_submitted_at = Column(DateTime(timezone=True), nullable=True)
    kyc_verified_at = Column(DateTime(timezone=True), nullable=True)
    kyc_verified_by = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    kyc_rejection_reason = Column(String, nullable=True)
    
    # Referral System
    referral_code = Column(String, unique=True, nullable=True, index=True)
    referred_by = Column(String, nullable=True)  # Referral code of the referrer
    
    # Preferences
    theme = Column(String, default="dark")
    email_notifications = Column(Boolean, default=True)
    telegram_notifications = Column(Boolean, default=False)
    telegram_chat_id = Column(String, nullable=True)
    discord_notifications = Column(Boolean, default=False)
    discord_user_id = Column(String, nullable=True)
    
    # Two-Factor Authentication
    totp_secret = Column(String, nullable=True)  # Encrypted TOTP secret
    totp_enabled = Column(Boolean, default=False)
    totp_backup_codes = Column(String, nullable=True)  # JSON array of backup codes
    
    # Risk Management
    risk_level = Column(String, default="medium")  # "low", "medium", "high"
    max_daily_loss = Column(Numeric(20, 8), nullable=True) # TODO: Extract Magic Number to Constant
    max_single_trade = Column(Numeric(20, 8), nullable=True) # TODO: Extract Magic Number to Constant
    
    # API Keys (for external integrations)
    telegram_bot_token = Column(String, nullable=True)  # For personal bot
    discord_webhook_url = Column(String, nullable=True)
    
    # Metadata
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
# ------------------------------------------------------------------------------
# TRADING TABLES - Trading ile ilgili temel modeller
# ------------------------------------------------------------------------------
class TradingBotTable(Base):
    """Trading bot yapılandırması"""
    __tablename__ = "trading_bots"
    __table_args__ = {"extend_existing": True}
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    strategy = Column(String, nullable=False)  # "grid", "dca", "ai", etc.
    status = Column(String, default="stopped")  # "active", "paused", "stopped"
    
    # Configuration
    symbol = Column(String, nullable=False)
    base_amount = Column(Numeric(20, 8), nullable=False) # TODO: Extract Magic Number to Constant
    quote_amount = Column(Numeric(20, 8), nullable=False) # TODO: Extract Magic Number to Constant
    
    # Grid Bot Settings
    grid_levels = Column(Integer, default=10)
    grid_spacing = Column(Numeric(10, 8), nullable=True) # TODO: Extract Magic Number to Constant
    
    # DCA Settings
    dca_interval_hours = Column(Integer, nullable=True)
    dca_increase_pct = Column(Numeric(5, 2), nullable=True) # TODO: Extract Magic Number to Constant
    
    # AI Bot Settings - Uses SPOT_MIN_CONFIDENCE from central_config
    ai_confidence_threshold = Column(
        Numeric(3, 2), default=0.75 # TODO: Extract Magic Number to Constant
    )  # Synced with TRADING_THRESHOLDS.SPOT_MIN_CONFIDENCE
    
    # Risk Management
    stop_loss_pct = Column(Numeric(5, 2), nullable=True) # TODO: Extract Magic Number to Constant
    take_profit_pct = Column(Numeric(5, 2), nullable=True) # TODO: Extract Magic Number to Constant
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
class OrderTable(Base):
    """Trading emirleri"""
    __tablename__ = "orders"
    __table_args__ = {"extend_existing": True}
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    bot_id = Column(Integer, ForeignKey("trading_bots.id"), nullable=True, index=True)
    
    # Order Details
    symbol = Column(String, nullable=False)
    side = Column(String, nullable=False)  # "BUY", "SELL"
    order_type = Column(String, nullable=False)  # "MARKET", "LIMIT"
    quantity = Column(Numeric(20, 8), nullable=False) # TODO: Extract Magic Number to Constant
    price = Column(Numeric(20, 8), nullable=True)  # NULL for MARKET orders # TODO: Extract Magic Number to Constant
    
    # Status
    status = Column(
        String, default="pending"
    )  # "pending", "filled", "cancelled", "rejected"
    filled_quantity = Column(Numeric(20, 8), default=0) # TODO: Extract Magic Number to Constant
    filled_price = Column(Numeric(20, 8), nullable=True) # TODO: Extract Magic Number to Constant
    
    # External IDs
    exchange_order_id = Column(String, nullable=True)
    client_order_id = Column(String, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    filled_at = Column(DateTime(timezone=True), nullable=True)
    
    # Additional Info
    fee = Column(Numeric(20, 8), default=0) # TODO: Extract Magic Number to Constant
    fee_asset = Column(String, nullable=True)
# ------------------------------------------------------------------------------
# PORTFOLIO TABLES - Portföy yönetimi
# ------------------------------------------------------------------------------
class PortfolioTable(Base):
    """Kullanıcı portföyü"""
    __tablename__ = "portfolios"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    asset = Column(String, nullable=False)
    free = Column(Numeric(20, 8), default=0) # TODO: Extract Magic Number to Constant
    locked = Column(Numeric(20, 8), default=0) # TODO: Extract Magic Number to Constant
    total = Column(Numeric(20, 8), default=0) # TODO: Extract Magic Number to Constant
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    __table_args__ = (
        Index("ix_portfolios_user_asset", "user_id", "asset"),
        {"extend_existing": True},
    )
class LedgerTable(Base):
    """Portföy hareketleri"""
    __tablename__ = "ledger"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    asset = Column(String, nullable=False)
    amount = Column(Numeric(20, 8), nullable=False) # TODO: Extract Magic Number to Constant
    balance_type = Column(String, default="free")  # "free", "locked"
    transaction_type = Column(
        String, nullable=False
    )  # "deposit", "withdraw", "trade", "fee", etc.
    reference_id = Column(String, nullable=True)  # Order ID, transaction hash, etc.
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (
        Index("ix_ledger_user_asset", "user_id", "asset"),
        Index("ix_ledger_created_at", "created_at"),
        {"extend_existing": True},
    )
# ------------------------------------------------------------------------------
# AUDIT AND SECURITY TABLES
# ------------------------------------------------------------------------------
class AuditLogTable(Base):
    """Sistem genelinde audit logları"""
    __tablename__ = "auth_service_audit_logs"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    admin_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String, nullable=False, index=True)
    resource_type = Column(String, nullable=True, index=True)
    resource_id = Column(String, nullable=True)
    details = Column(Text, nullable=True)  # JSON
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    status = Column(String, default="SUCCESS")
    error_message = Column(Text, nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)


class KYCTable(Base):
    """KYC (Know Your Customer) Requests"""
    __tablename__ = "kyc_requests"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False, index=True)
    level = Column(Integer, default=1)
    status = Column(String, default="PENDING")  # PENDING, APPROVED, REJECTED
    documents = Column(Text, nullable=True)  # JSON array of filenames
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    rejection_reason = Column(Text, nullable=True)

# ------------------------------------------------------------------------------
# CONFIG TABLES - Merkezi Parametre Yönetimi
# ------------------------------------------------------------------------------
from internal.orm.config_tables import (
    ParameterCategoryEnum,
    ParameterTypeEnum,
    ConfigParameterTable,
    ConfigAuditLogTable,
    ConfigSnapshotTable,
    UserConfigOverrideTable,
    ConfigValidationRuleTable,
    DNALockTable,
)
# ------------------------------------------------------------------------------
# EXPORTS
# ------------------------------------------------------------------------------
__all__ = [
    # Enums
    "UserRoleEnum",
    "TradingBotStatus",
    "OrderStatus",
    "OrderSide",
    "MarketType",
    "ParameterCategoryEnum",
    "ParameterTypeEnum",
    # Tables
    "UserTable",
    "UserSessionTable",
    "UserProfileTable",
    "TradingBotTable",
    "OrderTable",
    "PortfolioTable",
    "LedgerTable",
    "AuditLogTable",
    "KYCTable",
    # Config Tables
    "ConfigParameterTable",
    "ConfigAuditLogTable",
    "ConfigSnapshotTable",
    "UserConfigOverrideTable",
    "ConfigValidationRuleTable",
    "DNALockTable",
]
