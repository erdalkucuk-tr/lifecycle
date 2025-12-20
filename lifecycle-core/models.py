from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_serializer, validator
from enum import Enum

# -------------------------------------------------------------------------
# ENUMS
# -------------------------------------------------------------------------
class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"

class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"

class OrderStatus(str, Enum):
    PENDING = "PENDING"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"

class MarketType(str, Enum):
    SPOT = "SPOT"
    FUTURES = "FUTURES"

class BalanceType(str, Enum):
    FREE = "FREE"
    LOCKED = "LOCKED"

class UserRole(str, Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    ADMIN = "ADMIN"
    USER = "USER"
    VIEWER = "VIEWER"

# -------------------------------------------------------------------------
# AUTH MODELS
# -------------------------------------------------------------------------
class UserCreate(BaseModel):
    email: str
    password: str
    name: Optional[str] = None
    binance_id: Optional[str] = None

class UserLogin(BaseModel):
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 3600

class TokenData(BaseModel):
    user_id: int
    email: str
    role: UserRole = UserRole.USER
    is_approved: bool = False
    exp: Optional[int] = None

class UserResponse(BaseModel):
    id: int
    email: str
    name: Optional[str] = None
    binance_id: Optional[str] = None
    role: UserRole = UserRole.USER
    is_active: bool = True
    is_approved: bool = False
    created_at: datetime

class UserSession(BaseModel):
    session_id: str
    user_id: int
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime
    is_valid: bool = True

# -------------------------------------------------------------------------
# DATABASE MODELS
# -------------------------------------------------------------------------
class Ledger(BaseModel):
    id: int
    user_id: int
    asset: str
    amount: Decimal 
    balance_type: str = BalanceType.FREE
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @validator('amount')
    def amount_must_be_positive_or_zero(cls, v):
        if v < 0:
            raise ValueError('Ledger amount cannot be negative')
        return v

# -------------------------------------------------------------------------
# SIGNALING & MESSAGING
# -------------------------------------------------------------------------
class GoogleAISignal(BaseModel):
    source: str = "google-vertex-ai"
    timestamp: int
    symbol: str
    action: str
    confidence: Decimal
    reasoning: Optional[str] = None

class EngineSignal(BaseModel):
    signal_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: Optional[Decimal] = None
    price: Optional[Decimal] = None
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None
    trailing_stop_pct: Optional[Decimal] = None
    confidence_score: Decimal
    created_at: int
    strategy_name: Optional[str] = None

    class Config:
        json_encoders = {Decimal: str}

class ExecutionReport(BaseModel):
    event_type: Optional[str] = "EXECUTION"
    execution_id: str
    order_id: str
    symbol: str
    side: OrderSide
    filled_quantity: Decimal
    filled_price: Decimal
    commission: Decimal
    commission_asset: str
    status: str
    timestamp: int

    class Config:
        json_encoders = {Decimal: str}

class TradeDecision(BaseModel):
    symbol: str
    approved: bool
    reason: str
    confidence: float
    analysis: dict

class AnalysisResult(BaseModel):
    news_score: float
    trend: str
    backtest_pnl: float
    prediction: float

class SystemSetting(BaseModel):
    key: str
    value: str
    data_type: str = "string"
    description: Optional[str] = None
    updated_at: datetime = Field(default_factory=datetime.now)

# -------------------------------------------------------------------------
# PAPER TRADING MODELS (Moving from local definition)
# -------------------------------------------------------------------------
class PaperPosition(BaseModel):
    symbol: str
    side: OrderSide
    quantity: Decimal
    entry_price: Decimal
    current_price: Decimal = Decimal("0")
    leverage: int = 1
    liquidation_price: Decimal = Decimal("0")
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None
    trailing_stop_pct: Optional[Decimal] = None
    market_condition: Optional[str] = None  # Trend info for display
    opened_at: datetime = Field(default_factory=datetime.now)

    def to_dict(self, position_key: str = None):
        result = {
            "symbol": self.symbol,
            "side": self.side.value,
            "quantity": float(self.quantity),
            "entry_price": float(self.entry_price),
            "current_price": float(self.current_price),
            "leverage": self.leverage,
            "liquidation_price": float(self.liquidation_price),
            "stop_loss": float(self.stop_loss) if self.stop_loss else None,
            "take_profit": float(self.take_profit) if self.take_profit else None,
            "unrealized_pnl": float(self.unrealized_pnl),
            "unrealized_pnl_pct": self.unrealized_pnl_pct,
            "market_condition": self.market_condition,
            "opened_at": self.opened_at.isoformat()
        }
        if position_key:
            result["position_key"] = position_key
        return result

    @property
    def unrealized_pnl(self) -> Decimal:
        if self.side == OrderSide.BUY:
            return (self.current_price - self.entry_price) * self.quantity
        else:
            return (self.entry_price - self.current_price) * self.quantity
    
    @property
    def unrealized_pnl_pct(self) -> float:
        if self.entry_price == 0: return 0.0
        pnl = self.unrealized_pnl
        initial_margin = (self.entry_price * self.quantity) / Decimal(self.leverage)
        if initial_margin == 0: return 0.0
        return float((pnl / initial_margin) * 100)
    
    class Config:
        arbitrary_types_allowed = True

class PaperOrder(BaseModel):
    order_id: str
    symbol: str
    side: OrderSide
    quantity: Decimal
    price: Decimal
    status: OrderStatus = OrderStatus.PENDING
    filled_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.now)
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None
    trailing_stop_pct: Optional[Decimal] = None
    market_condition: Optional[str] = None

    def to_dict(self):
        return {
            "order_id": self.order_id,
            "symbol": self.symbol,
            "side": self.side.value,
            "quantity": float(self.quantity),
            "price": float(self.price),
            "status": self.status.value,
            "created_at": int(self.created_at.timestamp() * 1000),
            "stop_loss": float(self.stop_loss) if self.stop_loss else None,
            "take_profit": float(self.take_profit) if self.take_profit else None,
            "order_type": "LIMIT" if self.status == OrderStatus.PENDING and self.filled_at is None else "MARKET"
        }
    
    class Config:
        arbitrary_types_allowed = True

class PaperTrade(BaseModel):
    trade_id: str
    symbol: str
    side: OrderSide
    quantity: Decimal
    entry_price: Decimal
    exit_price: Decimal
    pnl: Decimal
    pnl_pct: float
    opened_at: datetime
    closed_at: datetime

    def to_dict(self):
        return {
            "trade_id": self.trade_id,
            "symbol": self.symbol,
            "side": self.side.value,
            "quantity": float(self.quantity),
            "entry_price": float(self.entry_price),
            "exit_price": float(self.exit_price),
            "pnl": float(self.pnl),
            "pnl_pct": self.pnl_pct,
            "opened_at": self.opened_at.isoformat(),
            "closed_at": self.closed_at.isoformat()
        }
    
    class Config:
        arbitrary_types_allowed = True

# -------------------------------------------------------------------------
# INDICATOR MODELS & ENUMS
# -------------------------------------------------------------------------

class IndicatorCategory(str, Enum):
    TREND = "TREND"           # Trend following (MA, EMA, MACD)
    MOMENTUM = "MOMENTUM"     # Momentum oscillators (RSI, Stochastic)
    VOLATILITY = "VOLATILITY" # Volatility (BB, ATR)
    VOLUME = "VOLUME"         # Volume based (OBV, VWAP)
    SUPPORT_RESISTANCE = "SR" # Support/Resistance levels

class IndicatorSignal(str, Enum):
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    NEUTRAL = "NEUTRAL"
    SELL = "SELL"
    STRONG_SELL = "STRONG_SELL"

class MarketRegime(str, Enum):
    BULL_TREND = "BULL_TREND"
    BEAR_TREND = "BEAR_TREND"
    SIDEWAYS_VOLATILE = "SIDEWAYS"
    UNCERTAIN = "UNCERTAIN"

class StrategyType(str, Enum):
    TREND_FOLLOWING = "TREND_FOLLOWING"
    MEAN_REVERSION = "MEAN_REVERSION"
    CASH_IS_KING = "CASH_IS_KING"

class MarketCondition(str, Enum):
    TRENDING_UP = "TRENDING_UP"
    TRENDING_DOWN = "TRENDING_DOWN"
    RANGING = "RANGING"
    HIGH_VOLATILITY = "HIGH_VOLATILITY"
    LOW_VOLATILITY = "LOW_VOLATILITY"

class IndicatorParam(BaseModel):
    name: str
    value: Any
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    step: Optional[float] = None
    description: str = ""

class IndicatorConfig(BaseModel):
    id: str
    name: str
    category: IndicatorCategory
    enabled: bool = True
    weight: float = 1.0 
    params: List[IndicatorParam] = []

class IndicatorResult(BaseModel):
    indicator_id: str
    signal: IndicatorSignal
    value: float
    confidence: float
    details: Dict[str, Any] = {}

class SymbolIndicatorConfig(BaseModel):
    symbol: str
    enabled_indicators: List[str] = []
    indicator_params: Dict[str, Dict[str, Any]] = {}
    auto_select: bool = True
    sl_multiplier: float = 2.0
    tp_multiplier: float = 3.0
    risk_level: str = "MEDIUM"
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    performance_score: Optional[float] = None

# -------------------------------------------------------------------------
# BACKTESTING MODELS
# -------------------------------------------------------------------------

class Trade(BaseModel):
    """A single trade in the backtest."""
    entry_time: datetime
    exit_time: Optional[datetime] = None
    side: str  # "BUY" or "SELL"
    entry_price: float
    exit_price: Optional[float] = None
    quantity: float
    pnl: float = 0.0
    pnl_pct: float = 0.0
    exit_reason: Optional[str] = None

class BacktestResult(BaseModel):
    symbol: str
    start_date: str
    end_date: str
    initial_capital: float
    final_capital: float
    total_return: float
    total_return_pct: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    max_drawdown: float
    sharpe_ratio: float
    equity_curve: List[Dict[str, Any]]
    trades: List[Any]

# -------------------------------------------------------------------------
# UNICORN FEATURES (Future)
# -------------------------------------------------------------------------

class SocialProfile(BaseModel):
    user_id: int
    slug: str
    bio: Optional[str] = None
    is_public: bool = False
    success_fee_pct: Decimal = Decimal("10.00")
    followers_count: int = 0
    total_pnl_pct: Decimal = Decimal("0.00")

    class Config:
        json_encoders = {Decimal: str}

class CopyTradeRelation(BaseModel):
    id: int
    follower_id: int
    leader_id: int
    allocated_amount: Decimal
    status: str = "ACTIVE"
    
    class Config:
        json_encoders = {Decimal: str}

class StrategyItem(BaseModel):
    id: str
    author_id: str
    name: str
    description: Optional[str] = None
    price: float
    is_verified: bool = False
    backtest_metrics: Optional[Dict[str, float]] = None
    downloads: int = 0
    code_content: Optional[str] = None # Optional for listing, populated in detail
    created_at: Optional[datetime] = None

    class Config:
        json_encoders = {Decimal: float}

class StrategySubscription(BaseModel):
    id: int
    user_id: int
    strategy_id: int
    payment_method: str = "BINANCE_PAY"
    payment_tx_hash: Optional[str] = None
    payment_amount: Optional[Decimal] = None
    payment_asset: str = "USDT"

class ArbitrageOpportunity(BaseModel):
    id: str
    symbol: str
    buy_exchange: str
    sell_exchange: str
    buy_price: float
    sell_price: float
    spread_pct: float
    estimated_profit: float
    timestamp: float

class ArbitrageExecution(BaseModel):
    id: str
    opportunity_id: str
    symbol: str
    buy_exchange: str
    sell_exchange: str
    amount: float
    entry_price: float
    exit_price: float
    realized_profit: float
    status: str = "COMPLETED"
    timestamp: float

# -------------------------------------------------------------------------
# EXCHANGE API KEYS (For Multi-Exchange Support)
# -------------------------------------------------------------------------

class ExchangeName(str, Enum):
    BINANCE = "BINANCE"
    BYBIT = "BYBIT"
    OKX = "OKX"
    KUCOIN = "KUCOIN"
    GATE = "GATE"
    MEXC = "MEXC"

class ExchangeApiKey(BaseModel):
    """Exchange API credentials - stored encrypted"""
    id: Optional[int] = None
    exchange: ExchangeName
    api_key: str
    api_secret: str
    passphrase: Optional[str] = None  # Some exchanges require this (OKX, Kucoin)
    is_testnet: bool = False
    is_active: bool = True
    permissions: List[str] = ["SPOT_READ", "SPOT_TRADE"]  # What this key can do
    ip_whitelist: List[str] = []
    label: str = "Default"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_used: Optional[datetime] = None
    connection_status: str = "UNKNOWN"  # CONNECTED, FAILED, UNKNOWN
    
    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}

class ExchangeApiKeyCreate(BaseModel):
    """For creating new exchange API key"""
    exchange: ExchangeName
    api_key: str
    api_secret: str
    passphrase: Optional[str] = None
    is_testnet: bool = False
    label: str = "Default"

class ExchangeApiKeyResponse(BaseModel):
    """Safe response without exposing secrets"""
    id: int
    exchange: ExchangeName
    api_key_masked: str  # e.g., "vmPU****Kx3Y"
    is_testnet: bool
    is_active: bool
    permissions: List[str]
    label: str
    connection_status: str
    last_used: Optional[datetime] = None

# -------------------------------------------------------------------------
# USER PROFILE (Extended user info)
# -------------------------------------------------------------------------

class UserProfile(BaseModel):
    """Extended user profile information"""
    user_id: int
    avatar_url: Optional[str] = None
    full_name: Optional[str] = None
    phone: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    timezone: str = "Europe/Istanbul"
    language: str = "tr"
    
    # KYC
    kyc_status: str = "PENDING"  # PENDING, VERIFIED, REJECTED
    kyc_level: int = 0  # 0=None, 1=Basic, 2=Advanced
    
    # Referral
    referral_code: Optional[str] = None
    referred_by: Optional[str] = None
    
    # Preferences
    theme: str = "dark"
    email_notifications: bool = True
    telegram_notifications: bool = False
    telegram_chat_id: Optional[str] = None
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class UserProfileUpdate(BaseModel):
    """For updating user profile"""
    full_name: Optional[str] = None
    phone: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    timezone: Optional[str] = None
    language: Optional[str] = None
    theme: Optional[str] = None
    email_notifications: Optional[bool] = None
    telegram_notifications: Optional[bool] = None
    telegram_chat_id: Optional[str] = None

class UserProfileCreate(BaseModel):
    """For creating user profile during registration"""
    portfolio_size: Optional[str] = None
    trading_experience: Optional[str] = None
    application_reason: Optional[str] = None
    referral_code: Optional[str] = None

class UserProfileResponse(BaseModel):
    user_id: int
    portfolio_size: Optional[str] = None
    trading_experience: Optional[str] = None
    application_reason: Optional[str] = None
    full_name: Optional[str] = None
    phone: Optional[str] = None
    country: Optional[str] = None
    kyc_status: str = "PENDING"
    kyc_level: int = 0
    referral_code: Optional[str] = None
    referred_by: Optional[str] = None
    theme: str = "dark"
    email_notifications: bool = True
    telegram_notifications: bool = False
    totp_enabled: bool = False
    created_at: datetime
    updated_at: datetime

# -------------------------------------------------------------------------
# AUDIT LOG MODELS
# -------------------------------------------------------------------------
class AuditLogCreate(BaseModel):
    """For creating audit log entries"""
    user_id: Optional[int] = None
    admin_id: Optional[int] = None
    action: str
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    status: str = "SUCCESS"
    error_message: Optional[str] = None

class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    admin_id: Optional[int] = None
    action: str
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    details: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    status: str
    error_message: Optional[str] = None
    timestamp: datetime

