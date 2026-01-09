from decimal import Decimal
from pydantic import BaseModel, Field, field_serializer
# =============================================================================
# SHARED MODELS MODULE - Merkezi Model Tanımları
# =============================================================================
"""
Merkezi Pydantic modeller ve enum'lar.
Tüm mikroservisler bu temel modelleri kullanır.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from .persistence.critical_models import (
    AuditLogEntry,
    SecurityIncidentRecord,
    ComplianceReportRecord,
    ChaosExperimentRecord,
    RemediationEvent,
    AIEPrediction,
)
# ------------------------------------------------------------------------------
# ENUMS - Tüm servisler tarafından kullanılan temel enum'lar
# ------------------------------------------------------------------------------
class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
class OrderStatus(str, Enum):
    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
class MarketType(str, Enum):
    SPOT = "SPOT"
    FUTURES = "FUTURES"
class BalanceType(str, Enum):
    FREE = "FREE"
    LOCKED = "LOCKED"
class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"
# ------------------------------------------------------------------------------
# BASE RESPONSE MODELS - Tüm API yanıtları için
# ------------------------------------------------------------------------------
class APIResponse(BaseModel):
    model_config = {"from_attributes": True}
    """Standart API response format"""
    success: bool
    message: str
    data: Optional[Any] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
class ErrorResponse(BaseModel):
    model_config = {"from_attributes": True}
    """Standart error response format"""
    success: bool = False
    error: str
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
class PaginatedResponse(BaseModel):
    model_config = {"from_attributes": True}
    """Standart paginated response format"""
    success: bool = True
    data: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)
# ------------------------------------------------------------------------------
# AUTH MODELS - Authentication için temel modeller
# ------------------------------------------------------------------------------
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
class TokenData(BaseModel):
    user_id: Optional[int] = None
    email: Optional[str] = None
    role: Optional[UserRole] = UserRole.USER
    is_approved: bool = False
    exp: Optional[int] = None
# ------------------------------------------------------------------------------
# COMMON FIELD VALIDATORS
# ------------------------------------------------------------------------------
class DecimalField:
    """Decimal field with proper serialization"""
    @field_serializer("price", "amount", "quantity", "total", when_used="json")
    def serialize_decimal(self, value: Decimal) -> float:
        """Automated docstring for serialize_decimal."""
        return float(value) if value is not None else 0.0

class GoogleAISignal(BaseModel):
    """Signal received from Google AI via Webhook."""
    signal_id: str
    symbol: str  # e.g. BTCUSDT
    action: str  # BUY or SELL
    price: Optional[float] = None  # Entry price
    sl: Optional[float] = None  # Stop Loss
    tp: Optional[float] = None  # Take Profit
    reason: Optional[str] = None  # AI Reasoning
    timestamp: Optional[int] = None
    confidence: Optional[float] = 0.0

class EngineSignal(BaseModel):
    """Standardized signal used internally by the Trading Engine."""
    signal_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType = OrderType.MARKET
    quantity: Decimal
    price: Optional[Decimal] = None
    confidence_score: float
    created_at: int
    
class ExecutionReport(BaseModel):
    """Standard execution report for ledger."""
    execution_id: str
    symbol: str
    side: OrderSide
    status: OrderStatus
    filled_quantity: Decimal
    filled_price: Decimal
    commission: Decimal = Decimal("0")
    commission_asset: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
# ------------------------------------------------------------------------------
# EXPORTS
# ------------------------------------------------------------------------------
__all__ = [
    # Enums
    "OrderSide",
    "OrderType",
    "OrderStatus",
    "MarketType",
    "BalanceType",
    "UserRole",
    # Base Models
    "APIResponse",
    "ErrorResponse",
    "PaginatedResponse",
    # Auth Models
    "UserCreate",
    "UserLogin",
    "Token",
    "TokenData",
    # Utilities
    "DecimalField",
    # Critical Persistence Models
    "AuditLogEntry",
    "SecurityIncidentRecord",
    "ComplianceReportRecord",
    "ChaosExperimentRecord",
    "RemediationEvent",
    "AIEPrediction",
    # New Models
    "GoogleAISignal",
    "EngineSignal",
    "ExecutionReport",
]