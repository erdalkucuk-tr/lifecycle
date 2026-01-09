from fastapi import APIRouter
"""
Public API endpoints - No authentication required (LIVE ONLY).
"""
from datetime import timezone, datetime
import sys
import os
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    LIVE_TRADING_SAFE_MODE,
    SAFE_MODE_MAX_ORDER_USDT,
    DEFAULT_TRADING_PAIRS,
    DEFAULT_SL_MULTIPLIER,
    DEFAULT_TP_MULTIPLIER,
    TREND_SL_MULTIPLIER,
    TREND_TP_MULTIPLIER,
    VOLATILITY_SL_MULTIPLIER,
    VOLATILITY_TP_MULTIPLIER,
    RANGING_SL_MULTIPLIER,
    RANGING_TP_MULTIPLIER,
    MIN_POSITION_PERCENT,
    MAX_POSITION_PERCENT,
    BASE_POSITION_PERCENT,
    MAX_OPEN_POSITIONS,
    MIN_TRADE_AMOUNT,
    MAX_POSITIONS_PER_SYMBOL,
    RESERVE_BALANCE_PCT,
    MIN_TRADE_CONFIDENCE,
    VOL_3H_THRESHOLD,
    MIN_TREND_SCORE,
    MIN_SIGNAL_SCORE,
    MIN_AI_SCORE,
    RSI_BUY_MIN,
    RSI_BUY_MAX,
    ENABLE_VOLATILITY_FILTER,
    ENABLE_CONFIDENCE_FILTER,
    ENABLE_MARKET_CONDITION_FILTER,
    ENABLE_RSI_FILTER,
    ENABLE_NEWS_FILTER,
    ENABLE_CALENDAR_FILTER,
    ENABLE_TREND_FILTER,
    ENABLE_PREDICTION_FILTER,
    POSITION_COOLDOWN_MINUTES,
    BLACKLIST_CONFIG,
    ARBITRAGE_MIN_SPREAD_PCT,
    ARBITRAGE_SUPPORTED_PAIRS,
    TRADING_BOT_TYPES,
    BOT_FILTER_TABS,
)
router = APIRouter(prefix="/api/v1/public", tags=["Public"])
@router.get("/stats")
async def get_public_stats():
    """
    Get public platform statistics for landing page.
    No authentication required.
    """
    # Return static stats to avoid circular import issues
    # TODO: Fix circular import in database module
    return {
        "total_volume": "50M+",
        "active_users": "15K+",
        "uptime": "99.9%",
        "total_trades": "100K+",
        "avg_daily_volume": "250K+",
        "supported_exchanges": 1,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
@router.get("/health")
async def public_health():
    """
    Public health check endpoint.
    """
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}
@router.get("/config")
async def get_public_config():
    """
    Get public configuration constants for frontend.
    """
    # All central_config imports moved to top of file
    return {
        "labels": {
            "min_trade_confidence": "Min. Güven Skoru",
            "default_sl": "Stop Loss (%)",
            "default_tp": "Take Profit (%)",
            "reserve_balance": "Rezerv Bakiye (%)",
            "max_positions": "Max. Pozisyon Sayısı",
        },
        "default_trading_pairs": DEFAULT_TRADING_PAIRS,
        "risk": {
            "default_sl_pct": DEFAULT_SL_MULTIPLIER,
            "default_tp_pct": DEFAULT_TP_MULTIPLIER,
            "trend_sl_pct": TREND_SL_MULTIPLIER,
            "trend_tp_pct": TREND_TP_MULTIPLIER,
            "volatility_sl_pct": VOLATILITY_SL_MULTIPLIER,
            "volatility_tp_pct": VOLATILITY_TP_MULTIPLIER,
            "ranging_sl_pct": RANGING_SL_MULTIPLIER,
            "ranging_tp_pct": RANGING_TP_MULTIPLIER,
        },
        "position": {
            "min_percent": MIN_POSITION_PERCENT,
            "max_percent": MAX_POSITION_PERCENT,
            "base_percent": BASE_POSITION_PERCENT,
        },
        "limits": {
            "max_open_positions": MAX_OPEN_POSITIONS,
            "min_trade_amount": MIN_TRADE_AMOUNT,
            "max_positions_per_symbol": MAX_POSITIONS_PER_SYMBOL,
            "reserve_balance_pct": RESERVE_BALANCE_PCT,
        },
        "filters": {
            "min_trade_confidence": MIN_TRADE_CONFIDENCE,
            "min_trend_score": MIN_TREND_SCORE,
            "min_signal_score": MIN_SIGNAL_SCORE,
            "min_ai_score": MIN_AI_SCORE,
            "vol_3h_threshold": VOL_3H_THRESHOLD,
            "rsi_buy_min": RSI_BUY_MIN,
            "rsi_buy_max": RSI_BUY_MAX,
            "enabled": {
                "volatility": ENABLE_VOLATILITY_FILTER,
                "confidence": ENABLE_CONFIDENCE_FILTER,
                "market_condition": ENABLE_MARKET_CONDITION_FILTER,
                "rsi": ENABLE_RSI_FILTER,
                "news": ENABLE_NEWS_FILTER,
                "calendar": ENABLE_CALENDAR_FILTER,
                "trend": ENABLE_TREND_FILTER,
                "prediction": ENABLE_PREDICTION_FILTER,
            },
        },
        "timing": {
            "position_cooldown_minutes": POSITION_COOLDOWN_MINUTES,
        },
        "blacklist": {
            "confidence_threshold": BLACKLIST_CONFIG["CONFIDENCE_THRESHOLD"],
            "cooldown_minutes": BLACKLIST_CONFIG["COOLDOWN_MINUTES"],
        },
        "arbitrage": {
            "min_spread_pct": ARBITRAGE_MIN_SPREAD_PCT,
            "supported_pairs": ARBITRAGE_SUPPORTED_PAIRS,
        },
        "safety": {
            "live_trading_safe_mode": LIVE_TRADING_SAFE_MODE,
            "max_order_usdt": SAFE_MODE_MAX_ORDER_USDT,
        },
        "trading_bots": {
            "types": TRADING_BOT_TYPES,
            "filter_tabs": BOT_FILTER_TABS,
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
