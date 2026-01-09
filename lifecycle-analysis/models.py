from enum import Enum
from pydantic import BaseModel, Field
"""
Analysis Service Models
Pydantic models for API requests/responses
"""
from typing import List, Dict, Any, Optional
# ============================================================================
# ENUMS
# ============================================================================
class IndicatorCategory(str, Enum):
    TREND = "TREND"
    MOMENTUM = "MOMENTUM"
    VOLATILITY = "VOLATILITY"
    VOLUME = "VOLUME"
class IndicatorSignal(str, Enum):
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    NEUTRAL = "NEUTRAL"
    SELL = "SELL"
    STRONG_SELL = "STRONG_SELL"
class MarketCondition(str, Enum):
    TRENDING_UP = "TRENDING_UP"
    TRENDING_DOWN = "TRENDING_DOWN"
    RANGING = "RANGING"
    HIGH_VOLATILITY = "HIGH_VOLATILITY"
    LOW_VOLATILITY = "LOW_VOLATILITY"
# ============================================================================
# INDICATOR MODELS
# ============================================================================
class IndicatorParam(BaseModel):
    name: str
    value: float
    min_value: float = 0
    max_value: float = 100
    step: float = 1
    description: str = ""
class IndicatorConfig(BaseModel):
    id: str
    name: str
    category: IndicatorCategory
    params: List[IndicatorParam] = []
    weight: float = 1.0
    enabled: bool = True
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
# ============================================================================
# ANALYSIS MODELS
# ============================================================================
class AnalysisResult(BaseModel):
    symbol: str
    signal: IndicatorSignal
    confidence: float
    score: float
    indicator_results: List[IndicatorResult]
    market_condition: MarketCondition
    recommended_action: str
class CandleData(BaseModel):
    """Single OHLCV candle"""
    time: int = Field(..., description="Open time in milliseconds")
    open: float
    high: float
    low: float
    close: float
    volume: float
    close_time: Optional[int] = None
    q_vol: Optional[float] = 0
    trades: Optional[int] = 0
class AnalysisRequest(BaseModel):
    """Request model for /analyze endpoint"""
    symbol: str = Field(..., description="Trading pair symbol (e.g., BTCUSDT)")
    candles: List[Dict[str, Any]] = Field(..., description="OHLCV candle data")
    indicators: Optional[List[str]] = Field(
        None, description="Specific indicators to use"
    )
    quick_mode: bool = Field(
        False, description="Use quick mode (RSI, MACD, Volume only)"
    )
class AnalysisResponse(BaseModel):
    class Config: # TODO: Use shared.config instead # TODO: Move to shared.config or allow if Pydantic
        _from_attributes = True
    """Response model for /analyze endpoint"""
    symbol: str
    signal: str
    confidence: float
    score: float
    market_condition: str
    recommended_action: str
    indicators: List[Dict[str, Any]]
class HealthResponse(BaseModel):
    class Config: # TODO: Use shared.config instead # TODO: Move to shared.config or allow if Pydantic
        _from_attributes = True
    """Health check response"""
    status: str
    service: str
    timestamp: str
# ============================================================================
# SIGNAL SCORES MAP
# ============================================================================
_SIGNAL_SCORES_MAP = { # TODO: Extract Magic Number to Constant
    "STRONG_BUY": 2.0, # TODO: Extract Magic Number to Constant
    "BUY": 1.0,
    "NEUTRAL": 0.0,
    "SELL": -1.0, # TODO: Extract Magic Number to Constant
    "STRONG_SELL": -2.0, # TODO: Extract Magic Number to Constant
}