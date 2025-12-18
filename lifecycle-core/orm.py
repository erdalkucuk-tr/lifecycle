from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric, ForeignKey, CheckConstraint, Index
from sqlalchemy.sql import func
from database import Base
import enum

# -------------------------------------------------------------------------
# ENUMS
# -------------------------------------------------------------------------
class UserRoleEnum(str, enum.Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    ADMIN = "ADMIN"
    USER = "USER"
    VIEWER = "VIEWER"

# -------------------------------------------------------------------------
# USER TABLE
# -------------------------------------------------------------------------
class UserTable(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=True)
    password_hash = Column(String, nullable=True)
    role = Column(String, default="USER")
    is_active = Column(Boolean, default=True)
    
    is_approved = Column(Boolean, default=False)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)
    encrypted_api_key = Column(String, nullable=True)
    encrypted_api_secret = Column(String, nullable=True)
    
    # Required for Super Admin and Payment Receivers
    binance_id = Column(String, nullable=True)

# -------------------------------------------------------------------------
# USER SESSION TABLE
# -------------------------------------------------------------------------
class UserSessionTable(Base):
    __tablename__ = "user_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    is_valid = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)

# -------------------------------------------------------------------------
# USER PROFILE TABLE (Extended User Information)
# -------------------------------------------------------------------------
class UserProfileTable(Base):
    """
    Extended user profile information including application details,
    preferences, and KYC status.
    """
    __tablename__ = "user_profiles"
    
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    
    # Application Details (captured during registration)
    portfolio_size = Column(String, nullable=True)  # "0-10k", "10k-50k", "50k-250k", "250k+"
    trading_experience = Column(String, nullable=True)  # "beginner", "intermediate", "advanced", "institutional"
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
    kyc_verified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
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
    backup_codes = Column(String, nullable=True)  # Encrypted JSON array of backup codes
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

# -------------------------------------------------------------------------
# LEDGER TABLE (Zero Tolerance Financial Core)
# -------------------------------------------------------------------------
class LedgerTable(Base):
    """
    Maintains the state of user balances.
    
    IRON RULES:
    1. Precision: 36, 18 (Supports up to 0.000000000000000001)
    2. Constraint: Balance CANNOT be negative.
    3. Locking: Updates must use SELECT FOR UPDATE.
    """
    __tablename__ = "ledger"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    asset = Column(String, nullable=False, index=True)  # USDT, BTC
    
    # Financial Precision: 36 digits total, 18 decimal places (Ethereum standard)
    amount = Column(Numeric(precision=36, scale=18), nullable=False, default=0)
    
    balance_type = Column(String, default="FREE", nullable=False) # FREE or LOCKED
    
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # CONSTRAINT: Prevent Negative Balances at Database Level
    __table_args__ = (
        CheckConstraint('amount >= 0', name='check_ledger_positive_balance'),
        Index('idx_user_asset_type', 'user_id', 'asset', 'balance_type', unique=True),
    )

# -------------------------------------------------------------------------
# IDEMPOTENCY KEY STORE (Prevents Double Spending)
# -------------------------------------------------------------------------
class TransactionInboxTable(Base):
    """
    Stores processed idempotency keys to strictly prevent duplicate processing.
    """
    __tablename__ = "transaction_inbox"
    
    id = Column(Integer, primary_key=True, index=True)
    idempotency_key = Column(String, unique=True, nullable=False, index=True)
    
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    operation_type = Column(String, nullable=False) # DEPOSIT, WITHDRAW, TRADE
    
    status = Column(String, default="COMPLETED")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# -------------------------------------------------------------------------
# SYSTEM SETTINGS TABLE (Dynamic Constants)
# -------------------------------------------------------------------------
class SystemSettingTable(Base):
    """
    Stores system-wide configuration to avoid hardcoding constants.
    """
    __tablename__ = "system_settings"
    
    key = Column(String, primary_key=True, index=True)
    value = Column(String, nullable=False) # Stored as string/json
    data_type = Column(String, default="string") # string, int, float, json, bool
    description = Column(String, nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Analysis History Table to prevent import errors in engine
class AnalysisHistoryTable(Base):
    __tablename__ = "analysis_history"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True)
    signal = Column(String)
    confidence = Column(Numeric(10, 2))
    score = Column(Numeric(10, 2))
    market_condition = Column(String)
    indicators = Column(String) # JSON
    
    level = Column(String, index=True)
    message = Column(String)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
class SymbolIndicatorConfigTable(Base):
    __tablename__ = "symbol_indicator_configs"
    
    symbol = Column(String, primary_key=True)
    config = Column(String) # JSON
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

# -------------------------------------------------------------------------
# SOCIAL TRADING & COPY TRADING TABLES
# -------------------------------------------------------------------------
class SocialProfileTable(Base):
    """Profile for users who want to be Copy Leaders"""
    __tablename__ = "social_profiles"
    
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    slug = Column(String, unique=True, index=True) # @username
    bio = Column(String, nullable=True)
    is_public = Column(Boolean, default=False)
    
    success_fee_pct = Column(Numeric(5, 2), default=10.00) # 10% default
    
    followers_count = Column(Integer, default=0)
    total_pnl_pct = Column(Numeric(10, 2), default=0.0)
    win_rate = Column(Numeric(5, 2), default=0.0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class CopyTradeRelationTable(Base):
    """Tracks who is copying whom"""
    __tablename__ = "copy_trade_relations"
    
    id = Column(Integer, primary_key=True)
    follower_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    leader_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    allocated_amount = Column(Numeric(36, 18), nullable=False) # USDT allocated
    status = Column(String, default="ACTIVE") # ACTIVE, PAUSED, STOPPED
    
    started_at = Column(DateTime(timezone=True), server_default=func.now())

# -------------------------------------------------------------------------
# STRATEGY MARKETPLACE TABLES
# -------------------------------------------------------------------------
class StrategyMarketplaceItemTable(Base):
    """Python strategies uploaded by developers"""
    __tablename__ = "strategy_marketplace_items"
    
    id = Column(Integer, primary_key=True)
    developer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    price_monthly = Column(Numeric(10, 2), default=0.0)
    
    encrypted_code_url = Column(String, nullable=True) # S3 or local path
    is_verified = Column(Boolean, default=False)
    
    active_subscribers = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class StrategySubscriptionTable(Base):
    """User subscriptions to marketplace strategies"""
    __tablename__ = "strategy_subscriptions"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    strategy_id = Column(Integer, ForeignKey("strategy_marketplace_items.id"), nullable=False)
    
    status = Column(String, default="ACTIVE")
    
    # Payment Details (Binance Pay / Crypto)
    payment_method = Column(String, default="BINANCE_PAY") 
    payment_tx_hash = Column(String, nullable=True)
    payment_amount = Column(Numeric(18, 8), default=0) # Record actual paid amount
    payment_asset = Column(String, default="USDT")
    
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# -------------------------------------------------------------------------
# AI BRAIN LOGS
# -------------------------------------------------------------------------
class BotDecisionLogTable(Base):
    """
    Logs every decision made by the AI Brain before entering a trade.
    Keeps track of approvals, rejections, and reasons.
    """
    __tablename__ = "bot_decision_logs"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    symbol = Column(String, nullable=False, index=True)
    bot_type = Column(String, nullable=False) # GRID, DCA, etc.
    
    # AI Analysis Components
    news_sentiment_score = Column(Numeric(5, 2)) # -1.0 to 1.0
    trend_analysis = Column(String) # BULL, BEAR, RANGE
    backtest_score = Column(Numeric(5, 2)) # 0-100
    prediction_confidence = Column(Numeric(5, 2)) # 0-100
    
    # Final Decision
    decision = Column(String, nullable=False) # APPROVED, REJECTED
    rejection_reason = Column(String, nullable=True) # e.g., "News Sentiment too low"
    
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

# -------------------------------------------------------------------------
# PAPER TRADING TABLES (PERSISTENCE)
# -------------------------------------------------------------------------
class PaperBalanceTable(Base):
    """Stores the paper trading balance for each user."""
    __tablename__ = "paper_balances"
    
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    
    # Typically only USDT is needed for base balance in paper trading simulation
    balance = Column(Numeric(36, 18), default=10000.0) 
    
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class PaperPositionTable(Base):
    """Active positions in paper trading."""
    __tablename__ = "paper_positions"
    
    id = Column(Integer, primary_key=True, index=True)
    position_uid = Column(String, unique=True, index=True) # uuid
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    symbol = Column(String, nullable=False)
    side = Column(String, nullable=False) # BUY/SELL
    
    quantity = Column(Numeric(36, 18), nullable=False)
    entry_price = Column(Numeric(36, 18), nullable=False)
    
    stop_loss = Column(Numeric(36, 18), nullable=True)
    take_profit = Column(Numeric(36, 18), nullable=True)
    trailing_stop_pct = Column(Numeric(10, 2), nullable=True)
    
    opened_at = Column(DateTime(timezone=True), server_default=func.now())
    strategy_name = Column(String, nullable=True)

class PaperOrderTable(Base):
    """Pending or Historical Orders for paper trading."""
    __tablename__ = "paper_orders"
    
    id = Column(Integer, primary_key=True, index=True)
    order_uid = Column(String, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    symbol = Column(String, nullable=False)
    side = Column(String, nullable=False)
    order_type = Column(String, nullable=False) # MARKET, LIMIT, STOP_LOSS, TAKE_PROFIT
    status = Column(String, nullable=False) # PENDING, FILLED, FAIL, CANCELLED
    
    quantity = Column(Numeric(36, 18), nullable=False)
    price = Column(Numeric(36, 18), nullable=True) # Limit Price
    
    stop_loss = Column(Numeric(36, 18), nullable=True)
    take_profit = Column(Numeric(36, 18), nullable=True)
    
    filled_price = Column(Numeric(36, 18), nullable=True)
    filled_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class PaperTradeHistoryTable(Base):
    """Completed trade history logging."""
    __tablename__ = "paper_trade_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    symbol = Column(String, nullable=False)
    side = Column(String, nullable=False) # BUY (Entry) or SELL (Exit)
    
    quantity = Column(Numeric(36, 18), nullable=False)
    price = Column(Numeric(36, 18), nullable=False)
    
    pnl = Column(Numeric(36, 18), nullable=True) # Realized PnL
    pnl_pct = Column(Numeric(10, 2), nullable=True)
    
    reason = Column(String, nullable=True) # STARTUP, SIGNAL_YES, SIGNAL_SELL, TP_HIT, SL_HIT
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

# -------------------------------------------------------------------------
# AUDIT LOG TABLE (Security & Compliance)
# -------------------------------------------------------------------------
class AuditLogTable(Base):
    """
    Comprehensive audit trail for security, compliance, and debugging.
    Tracks all critical user and admin actions.
    """
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Who performed the action
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    admin_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)  # If action was by admin
    
    # What happened
    action = Column(String, nullable=False, index=True)  # USER_LOGIN, USER_APPROVED, API_KEY_ADDED, etc.
    resource_type = Column(String, nullable=True)  # "user", "api_key", "system_config", etc.
    resource_id = Column(String, nullable=True)  # ID of the affected resource
    
    # Details (JSON format for flexibility)
    details = Column(String, nullable=True)  # JSON string with action-specific data
    
    # Context
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    
    # Status
    status = Column(String, default="SUCCESS")  # SUCCESS, FAILED, PENDING
    error_message = Column(String, nullable=True)
    
    # Timestamp
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    __table_args__ = (
        Index('idx_audit_user_action', 'user_id', 'action'),
        Index('idx_audit_timestamp', 'timestamp'),
    )

