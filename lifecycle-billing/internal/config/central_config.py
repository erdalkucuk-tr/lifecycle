"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🏛️ LIFECYCLE CENTRAL CONFIGURATION                        ║
║                    Merkezi Sistem Konfigürasyonu v5.3                        ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Tüm mikroservisler bu merkezi konfigürasyonu kullanır.                      ║
║  Değişiklikler tek noktadan yapılır, tüm sisteme yayılır.                    ║
║  DUPLICATE YOK - TEK KAYNAK PRENSİBİ                                         ║
║  Environment Manager ile entegre edilmiş.                                   ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import os
from typing import Dict, Any, Optional
from datetime import datetime
# Import from environment_variables.py (single source of truth)
from enum import Enum
from zoneinfo import ZoneInfo
from urllib.parse import quote_plus

from internal.config.environment_variables import (
    COMMON, 
    STORAGE, 
    DATABASE, 
    REDIS, 
    SECURITY, 
    BINANCE,
    COOLIFY,
    NOTIFICATIONS,
)
# =============================================================================
# ENVIRONMENT HELPER FUNCTIONS
# =============================================================================
def get_env(key: str, default=None, cast_type=None):
    """Get environment variable with optional type casting and default."""
    value = os.environ.get(key, default)
    if value is None:
        return default
    if cast_type is not None:
        if cast_type == bool:
            if isinstance(value, bool):
                return value
            return str(value).lower() in ("true", "1", "yes", "on")
        try:
            return cast_type(value)
        except (ValueError, TypeError):
            return default
    return value
def get_env_required(key: str, cast_type=None):
    """Get required environment variable, use defaults from environment_variables.py."""
    # Map to environment_variables.py values
    defaults = {
        "DB_HOST": DATABASE["host"],
        "DB_PORT": DATABASE["port"],
        "DB_NAME": DATABASE["name"],
        "DB_USER": DATABASE["user"],
        "DB_PASSWORD": DATABASE["password"],
        "REDIS_HOST": REDIS["host"],
        "REDIS_PORT": REDIS["port"],
        "REDIS_PASSWORD": REDIS["password"],
        "ENCRYPTION_KEY": SECURITY["encryption_key"],
        "JWT_SECRET": SECURITY["jwt_secret_key"],
        "JWT_SECRET_KEY": SECURITY["jwt_secret_key"],
        "BINANCE_API_KEY": BINANCE["api_key"],
        "BINANCE_API_SECRET": BINANCE["api_secret"],
    }
    value = os.environ.get(key, defaults.get(key))
    if value is None:
        raise ValueError(f"Required environment variable {key} is not set")
    if cast_type is not None:
        return cast_type(value)
    return value
# =============================================================================
# SOVEREIGN IDENTITY
# =============================================================================
SYSTEM_VERSION = "5.3.0"
SYSTEM_NAME = "Lifecycle Sovereign AI"
SOVEREIGN_EMAIL = "erdalkucuk.tr@gmail.com"
# =============================================================================
# TIMEZONE
# =============================================================================
ISTANBUL_TZ = ZoneInfo("Europe/Istanbul")
def get_istanbul_now() -> datetime:
    return datetime.now(ISTANBUL_TZ)
# =============================================================================
# ENVIRONMENT - Environment Manager ile entegre
# =============================================================================
ENVIRONMENT = COMMON["environment"]
IS_PRODUCTION = ENVIRONMENT == "production"
IS_DEVELOPMENT = ENVIRONMENT == "development"
DEBUG = COMMON["debug"]
HOST = COMMON["host"]  # nosec B104
PORT = 8000  # Default, will be overridden by service
LOG_LEVEL = STORAGE["log_level"]
LOG_FORMAT = STORAGE["log_format"]
# =============================================================================
# SERVICE REGISTRY - 13 Microservices Architecture
# =============================================================================
SERVICE_REGISTRY: Dict[str, Dict[str, Any]] = {
    "core": {
        "name": "lifecycle-core",
        "internal_url": "http://lifecycle-core:8000",
        "external_url": "https://api.lifecycle.tr",
        "port": 8000,
        "health_endpoint": "/health",
    },
    "gateway": {
        "name": "lifecycle-gateway",
        "internal_url": "http://lifecycle-gateway:8080",
        "external_url": "https://gateway.lifecycle.tr",
        "port": 8080,
        "health_endpoint": "/health",
    },
    "auth": {
        "name": "lifecycle-auth",
        "internal_url": "http://lifecycle-auth:8010",
        "external_url": "https://auth.lifecycle.tr",
        "port": 8010,
        "health_endpoint": "/health",
    },
    "trading": {
        "name": "lifecycle-trading",
        "internal_url": "http://lifecycle-trading:8011",
        "external_url": "https://trading.lifecycle.tr",
        "port": 8011,
        "health_endpoint": "/health",
    },
    "billing": {
        "name": "lifecycle-billing",
        "internal_url": "http://lifecycle-billing:8012",
        "external_url": "https://billing.lifecycle.tr",
        "port": 8012,
        "health_endpoint": "/health",
    },
    "market": {
        "name": "lifecycle-market",
        "internal_url": "http://lifecycle-market:8013",
        "external_url": "https://market.lifecycle.tr",
        "port": 8013,
        "health_endpoint": "/health",
    },
    "admin": {
        "name": "lifecycle-admin",
        "internal_url": "http://lifecycle-admin:8014",
        "external_url": "https://admin.lifecycle.tr",
        "port": 8014,
        "health_endpoint": "/health",
    },
    "defi": {
        "name": "lifecycle-defi",
        "internal_url": "http://lifecycle-defi:8015",
        "external_url": "https://defi.lifecycle.tr",
        "port": 8015,
        "health_endpoint": "/health",
    },
    "social": {
        "name": "lifecycle-social",
        "internal_url": "http://lifecycle-social:8016",
        "external_url": "https://social.lifecycle.tr",
        "port": 8016,
        "health_endpoint": "/health",
    },
    "scheduler": {
        "name": "lifecycle-scheduler",
        "internal_url": "http://lifecycle-scheduler:8017",
        "external_url": "https://scheduler.lifecycle.tr",
        "port": 8017,
        "health_endpoint": "/health",
    },
    "analysis": {
        "name": "lifecycle-analysis",
        "internal_url": "http://lifecycle-analysis:8001",
        "external_url": "https://analysis.lifecycle.tr",
        "port": 8001,
        "health_endpoint": "/health",
    },
    "executor": {
        "name": "lifecycle-executor",
        "internal_url": "http://lifecycle-executor:8080",
        "external_url": "https://executor.lifecycle.tr",
        "port": 8080,
        "grpc_port": 50051,
        "health_endpoint": "/health",
    },
    "notifications": {
        "name": "lifecycle-notifications",
        "internal_url": "http://lifecycle-notifications:8002",
        "external_url": "https://notifications.lifecycle.tr",
        "port": 8002,
        "health_endpoint": "/health",
    },
    "web": {
        "name": "lifecycle-web",
        "internal_url": "http://lifecycle-web:3000",
        "external_url": "https://lifecycle.tr",
        "port": 3000,
        "health_endpoint": "/api/health",
    },
    "testsprite": {
        "name": "lifecycle-testsprite",
        "internal_url": "http://lifecycle-testsprite:8003",
        "external_url": "https://testsprite.lifecycle.tr",
        "port": 8003,
        "health_endpoint": "/health",
    },
}
WEB_URL = SERVICE_REGISTRY["web"]["external_url"]
# =============================================================================
# CORE CONFIG - Core service configuration
# =============================================================================
CORE_CONFIG = {
    "host": HOST,
    "port": SERVICE_REGISTRY["core"]["port"],
}
# =============================================================================
# DATABASE
# =============================================================================
DATABASE_CONFIG = {
    "host": get_env_required("DB_HOST"),
    "port": get_env("DB_PORT", 5432, int),
    "name": get_env_required("DB_NAME"),
    "user": get_env_required("DB_USER"),
    "password": get_env_required("DB_PASSWORD"),
}
def get_database_url(async_driver: bool = True) -> str:
    db_type = get_env("DB_TYPE", "postgres")
    c = DATABASE_CONFIG
    if db_type == "sqlite":
        driver = "sqlite+aiosqlite" if async_driver else "sqlite"
        # Use a local file
        return f"{driver}:///./{c['name']}.db"
    # URL encode password to handle special characters like ? . @
    encoded_password = quote_plus(c["password"])
    driver = "postgresql+asyncpg" if async_driver else "postgresql"
    return (
        f"{driver}://{c['user']}:{encoded_password}@{c['host']}:{c['port']}/{c['name']}"
    )
# =============================================================================
# REDIS
# =============================================================================
REDIS_CONFIG = {
    "host": get_env("REDIS_HOST", "redis"),
    "port": get_env("REDIS_PORT", 6379, int),
    "password": get_env("REDIS_PASSWORD", ""),
    "db": get_env("REDIS_DB", 0, int),
}
def get_redis_url() -> str:
    c = REDIS_CONFIG
    auth = f"default:{c['password']}@" if c["password"] else ""
    return f"redis://{auth}{c['host']}:{c['port']}/{c['db']}"
# =============================================================================
# REDIS CHANNELS - Tek tanım noktası
# =============================================================================
REDIS_CHANNELS = {
    "MARKET_TICKS": "MARKET_TICKS",
    "MARKET_TICKER": "market:ticker",
    "KLINES": "market:klines",
    "EXECUTIONS": "EXECUTIONS",
    "SIGNALS": "SIGNALS",
    "GLOBAL_EVENTS": "GLOBAL_EVENTS",
    "AI_SIGNALS": "ai:signals",
    "ANALYSIS_SIGNALS": "analysis:signals",
    "ANALYSIS_LOGS": "analysis:logs",
    "ANALYSIS_REQUEST": "analysis:request",
    "ANALYSIS_RESPONSE": "analysis:response",
    "NOTIFICATION_EVENTS": "notification_events",
    "SYSTEM_LOGS": "SYSTEM_LOGS",
    "AUDIT_LOGS": "AUDIT_LOGS",
    "USER_UPDATES": "USER_UPDATES",
    "KYC_UPDATES": "KYC_UPDATES",
    "COPY_TRADE_SIGNALS": "copy_trade:signals",
    "EXECUTOR_HEALTH": "executor:health",
    "TESTSPRITE_RESULTS": "testsprite:results",
    "TESTSPRITE_LOGS": "testsprite:logs",
    "TRAILING_UPDATES": "trailing:updates",
    "ARBITRAGE_UPDATES": "arbitrage:updates",
    "DEFI_UPDATES": "defi:updates",
    "COMMANDS": "COMMANDS",
    "TRAILING_STOP_TRIGGERED": "TRAILING_STOP_TRIGGERED",
}
# =============================================================================
# TRADING THRESHOLDS
# =============================================================================
TRADING_THRESHOLDS = {
    "FUTURES_MIN_CONFIDENCE": 0.98,
    "SPOT_MIN_CONFIDENCE": 0.75,
    "NO_TRADE_THRESHOLD": 0.75,
    "MAX_OPEN_POSITIONS": 25,
    "MAX_POSITIONS_PER_SYMBOL": 5,
    "MIN_TRADE_AMOUNT_USDT": 10.0,
    "RESERVE_RATIO": 0.3333333333333333,
    "MIN_TAKEPROFIT_PERCENT": 5.0,
    "DEFAULT_TAKEPROFIT_PERCENT": 5.0,
    "FUTURES_DEFAULT_LEVERAGE": 3,
    "FUTURES_MAX_LEVERAGE": 125,
    "MIN_TREND_SCORE": 0.2,
    "MIN_SIGNAL_SCORE": 0.2,
    "TRADING_FEE_RATE": 0.001,
    "TRADING_FEE_PCT": 0.1,  # Binance fee: 0.1%
    # Pending Order Opportunity Replacement
    "OPPORTUNITY_REPLACEMENT_ENABLED": True,  # Enable/disable pending order replacement
    "OPPORTUNITY_CONFIDENCE_IMPROVEMENT": 0.05,  # Min 5% confidence improvement to replace
    "OPPORTUNITY_SAME_SYMBOL_ONLY": True,  # Only replace orders for same symbol
}
# =============================================================================
# SL/TP CONFIG - Stop Loss / Take Profit Multipliers
# =============================================================================
SL_TP_CONFIG = {
    "DEFAULT_SL_PCT": 30.0,  # Default stop loss: %30
    "DEFAULT_TP_PCT": 0.5,  # Default take profit: %0.5
    "ELITE_TP_PCT": 3.0,  # Elite mode (95%+ confidence): %3.0
    "TREND_SL_PCT": 2.0,  # Trending market SL
    "TREND_TP_PCT": 2.0,  # Trending market TP
    "VOLATILITY_SL_PCT": 2.0,  # High volatility SL
    "VOLATILITY_TP_PCT": 0.5,  # High volatility TP
    "RANGING_SL_PCT": 1.0,  # Ranging market SL
    "RANGING_TP_PCT": 0.5,  # Ranging market TP
    "MINPROFIT_FOR_CLOSE_PCT": 5.0,  # Manuel kapatma için min kâr (koruma)
    "MINPROFIT_FOR_EMAIL_PCT": 2.0,  # Email bildirimi için min kâr
}
# =============================================================================
# RSI CONFIG - RSI Indicator Thresholds
# =============================================================================
RSI_CONFIG = {
    "PERIOD": 14,
    "OVERBOUGHT": 70,
    "OVERSOLD": 30,
    "BUY_MIN": 15,  # Alım için min RSI
    "BUY_MAX": 85,  # Alım için max RSI
    "SELL_MIN": 15,  # Satım için min RSI
    "SELL_MAX": 85,  # Satım için max RSI
    "EXTREME_OVERBOUGHT": 90,  # Aşırı alım
    "EXTREME_OVERSOLD": 10,  # Aşırı satım
}
# =============================================================================
# VOLATILITY CONFIG - Volatility Thresholds
# =============================================================================
VOLATILITY_CONFIG = {
    "MIN_3H_CHANGE_PCT": 0.05,  # 3 saatlik min değişim: %5
    "HIGH_VOLATILITY_PCT": 5.0,  # Yüksek volatilite eşiği
    "LOW_VOLATILITY_PCT": 1.0,  # Düşük volatilite eşiği
    "THRESHOLD_3H": 2.0,  # 3h volatilite filtre eşiği
}
# =============================================================================
# INDICATOR CONFIG - Technical Indicator Settings
# =============================================================================
INDICATOR_CONFIG = {
    "SMA_FAST_PERIOD": 10,
    "SMA_SLOW_PERIOD": 30,
    "EMA_FAST_PERIOD": 12,
    "EMA_SLOW_PERIOD": 26,
    "MACD_SIGNAL_PERIOD": 9,
    "BOLLINGER_PERIOD": 20,
    "BOLLINGER_STD": 2,
    "ATR_PERIOD": 14,
    "DEFAULT_CONFIDENCE": 0.6,  # Varsayılan güven skoru
    "HIGH_CONFIDENCE": 0.85,  # Yüksek güven skoru
}
# =============================================================================
# NOTIFICATION CONFIG - Notification Thresholds
# =============================================================================
NOTIFICATION_CONFIG = {
    "MINPROFIT_FOR_EMAIL_PCT": 2.0,  # Email için min kâr %
    "MIN_LOSS_FOR_ALERT_PCT": 5.0,  # Uyarı için min kayıp %
    "PRICE_ALERT_CHANGE_PCT": 3.0,  # Fiyat uyarısı için değişim %
    "VOLUME_SPIKE_MULTIPLIER": 3.0,  # Hacim spike çarpanı
}
# =============================================================================
# SCALPING CONFIG - Scalping Engine Parameters
# =============================================================================
SCALPING_CONFIG = {
    "TP_PCT": 0.005,  # 0.5% base take profit
    "SL_PCT": 0.003,  # 0.3% stop loss (tight risk)
    "TRIGGER_THRESHOLD": 0.1,  # Minimum indicator move to trigger
}
# =============================================================================
# TRADING FORMULAS CONFIG - Trading Mathematics
# =============================================================================
TRADING_FORMULAS_CONFIG = {
    "MMR": 0.004,  # Maintenance Margin Rate (0.4%)
    "FEE_RATE": 0.0004,  # Futures Taker Fee (0.04%)
    "PRECISION": "0.00000001",  # Decimal precision for calculations
}
# =============================================================================
# PORTFOLIO CONFIG - Autonomous Allocation Parameters
# =============================================================================
PORTFOLIO_CONFIG = {
    # Tier Thresholds
    "TIER_1_MAX": 1000,  # Acceleration phase max balance
    "TIER_2_MAX": 100000,  # Compounding phase max balance
    # Base Position Percentages per Tier
    "TIER_1_BASE_PCT": 0.30,  # 30% for acceleration
    "TIER_2_BASE_PCT": 0.15,  # 15% for compounding
    "TIER_3_BASE_PCT": 0.05,  # 5% for sovereign
    # Risk Parameters
    "AMBITION_FACTOR": 2.8,  # High ambition for exponential targets
    "FUTURES_MULTIPLIER": 0.6,  # Risk reduction for futures
    "SPOT_MULTIPLIER": 1.0,  # Full allocation for spot
    # Reserve Parameters
    "BASE_RESERVE_PCT": 0.33,  # Sacred Reserve: 33.33%
    "DEFENSIVE_RESERVE_ADD": 0.10,  # Additional reserve on losing streaks
    # Exchange Minimums
    "BINANCE_MIN_ORDER": 10.1,  # Slightly above 10 for safety
    "MIN_BALANCE_THRESHOLD": 5.0,  # Critical balance level
}
# =============================================================================
# INDICATOR CONFIDENCE CONFIG - Confidence Scores for Indicators
# =============================================================================
INDICATOR_CONFIDENCE = {
    # Strong signals
    "STRONG_BUY_SELL": 0.85,  # EMA crossover, RSI extreme reversal
    "MACD_CROSSOVER": 0.80,  # MACD histogram crossover
    "SUPERTREND_FLIP": 0.85,  # SuperTrend direction change
    "BOLLINGER_EXTREME": 0.75,  # Price at Bollinger bands
    "STOCHASTIC_CROSS": 0.80,  # Stochastic K/D crossover
    "KELTNER_BREAK": 0.80,  # Keltner channel breakout
    "CCI_REVERSAL": 0.80,  # CCI overbought/oversold reversal
    "WILLIAMS_REVERSAL": 0.80,  # Williams %R reversal
    "TRIX_CROSSOVER": 0.80,  # TRIX zero line crossover
    "MFI_EXTREME": 0.85,  # MFI overbought/oversold
    "OBV_DIVERGENCE": 0.70,  # OBV divergence
    # Medium signals
    "MACD_MOMENTUM": 0.65,  # MACD histogram momentum
    "RSI_TREND": 0.60,  # RSI above/below 50
    "RSI_ZONE": 0.55,  # RSI in neutral zone
    "BOLLINGER_POSITION": 0.60,  # Price position in bands
    "STOCHASTIC_TREND": 0.60,  # Stochastic trend
    "KELTNER_TREND": 0.60,  # Keltner trend
    "CCI_TREND": 0.60,  # CCI trend
    "TRIX_MOMENTUM": 0.60,  # TRIX momentum
    "VWAP_POSITION": 0.60,  # Price vs VWAP
    "ADL_TREND": 0.60,  # ADL trend
    # Weak/Neutral signals
    "NEUTRAL": 0.50,  # No clear direction
    "ATR_HIGH_VOL": 0.70,  # High volatility warning
    "ATR_LOW_VOL": 0.60,  # Low volatility
    "ATR_NEUTRAL": 0.50,  # Normal volatility
    # Default
    "DEFAULT": 0.60,  # Default confidence
}
# =============================================================================
# SUPERTREND CONFIG - SuperTrend Indicator Parameters
# =============================================================================
SUPERTREND_CONFIG = {
    "DEFAULT_PERIOD": 10,
    "DEFAULT_MULTIPLIER": 3.0,
    "MIN_PERIOD": 5,
    "MAX_PERIOD": 30,
    "MIN_MULTIPLIER": 1.0,
    "MAX_MULTIPLIER": 5.0,
}
# =============================================================================
# BOLLINGER CONFIG - Bollinger Bands Parameters
# =============================================================================
BOLLINGER_CONFIG = {
    "DEFAULT_PERIOD": 20,
    "DEFAULT_STD_DEV": 2.0,
    "MIN_PERIOD": 10,
    "MAX_PERIOD": 50,
    "MIN_STD_DEV": 1.0,
    "MAX_STD_DEV": 3.0,
    "LOWER_ZONE": 0.3,  # Below 30% = buy zone
    "UPPER_ZONE": 0.7,  # Above 70% = sell zone
}
# =============================================================================
# STOCHASTIC CONFIG - Stochastic Oscillator Parameters
# =============================================================================
STOCHASTIC_CONFIG = {
    "K_PERIOD": 14,
    "D_PERIOD": 3,
    "OVERBOUGHT": 80,
    "OVERSOLD": 20,
}
# =============================================================================
# CCI CONFIG - Commodity Channel Index Parameters
# =============================================================================
CCI_CONFIG = {
    "DEFAULT_PERIOD": 20,
    "OVERBOUGHT": 100,
    "OVERSOLD": -100,
    "CONSTANT": 0.015,  # CCI constant
}
# =============================================================================
# WILLIAMS R CONFIG - Williams %R Parameters
# =============================================================================
WILLIAMS_R_CONFIG = {
    "DEFAULT_PERIOD": 14,
    "OVERBOUGHT": -20,
    "OVERSOLD": -80,
}
# =============================================================================
# MFI CONFIG - Money Flow Index Parameters
# =============================================================================
MFI_CONFIG = {
    "DEFAULT_PERIOD": 14,
    "OVERBOUGHT": 80,
    "OVERSOLD": 20,
}
# =============================================================================
# KELTNER CONFIG - Keltner Channels Parameters
# =============================================================================
KELTNER_CONFIG = {
    "EMA_PERIOD": 20,
    "ATR_PERIOD": 10,
    "MULTIPLIER": 2.0,
}
# =============================================================================
# ATR CONFIG - Average True Range Parameters
# =============================================================================
ATR_CONFIG = {
    "DEFAULT_PERIOD": 14,
    "HIGH_VOL_RATIO": 2.0,  # ATR ratio > 2.0 = high volatility
    "LOW_VOL_RATIO": 0.5,  # ATR ratio < 0.5 = low volatility
}
# =============================================================================
# ARBITRAGE CONFIG - Arbitrage Engine Parameters
# =============================================================================
ARBITRAGE_CONFIG = {
    "MIN_SPREAD_PCT": 0.5,  # Minimum spread percentage for arbitrage
    "SUPPORTED_PAIRS": [
        "BTC/USDT",
        "ETH/USDT",
        "BNB/USDT",
        "SOL/USDT",
        "XRP/USDT",
        "ADA/USDT",
        "DOGE/USDT",
        "AVAX/USDT",
        "DOT/USDT",
        "MATIC/USDT",
    ],
}
# =============================================================================
# RISK INTELLIGENCE CONFIG - Dynamic Position Sizing & Covariance Shield
# =============================================================================
RISK_INTELLIGENCE_CONFIG = {
    # Dynamic Position Sizing
    "TARGET_RISK_PERCENT": 0.01,  # 1% of balance per trade
    "ATR_SL_MULTIPLIER": 2.0,  # ATR multiplier for stop-loss
    "REFERENCE_ATR_PERCENT": 0.02,  # 2% daily ATR as baseline
    "MAX_POSITION_FRACTION": 1.0,  # Never exceed available balance
    "MIN_POSITION_FRACTION": 0.1,  # At least 10% of available
    # Covariance Shield
    "CORRELATION_THRESHOLD": 0.80,  # 80% correlation threshold
    "MAX_GROUP_EXPOSURE": 0.50,  # 50% max exposure to correlated group
    "DEFAULT_CORRELATION": 0.60,  # Default for unknown pairs
    # Execution Intelligence
    "LARGE_ORDER_THRESHOLD": 10000,  # USDT threshold for smart execution
    "MAX_VOLUME_IMPACT": 0.001,  # 0.1% of 24h volume per slice
    "DEFAULT_TWAP_DURATION": 1800,  # 30 minutes
    "MIN_SLICES": 5,
    "MAX_SLICES": 50,
}
# =============================================================================
# RATE LIMITER CONFIG - API Rate Limiting Parameters
# =============================================================================
RATE_LIMITER_CONFIG = {
    # Binance Limits
    "BINANCE_REQUEST_WEIGHT_LIMIT": 6000,  # Per IP/minute
    "BINANCE_ORDER_LIMIT_10S": 100,  # Orders per 10 seconds
    "BINANCE_ORDER_LIMIT_24H": 200000,  # Orders per 24 hours
    # Safety Buffer
    "SAFETY_BUFFER_PCT": 0.85,  # Stop at 85% utilization
    # Global System Limits (Conservative)
    "SYSTEM_LIMIT_PER_MINUTE": 1800,  # 30% of Binance limit
    "SYSTEM_LIMIT_PER_HOUR": 108000,  # 1800 * 60
    "SYSTEM_LIMIT_PER_DAY": 2592000,  # 108000 * 24
}
# =============================================================================
# FILTER DEFAULTS - Merkezi boolean ayarlar
# Frontend ve Backend bu değerleri kullanır
# =============================================================================
FILTER_DEFAULTS = {
    "RSI_ENABLED": False,
    "VOLATILITY_ENABLED": False,
    "MARKET_CONDITION_ENABLED": False,
    "ALLOW_LOW_VOLATILITY": True,
    "SHOW_BUY_SIGNALS": True,
    "SHOW_SELL_SIGNALS": True,
    "SHOW_NEUTRAL_SIGNALS": True,
}
# =============================================================================
# DEFAULT SETTINGS - Tüm ayarlar için varsayılan değerler
# Frontend ve Backend bu değerleri "Varsayılana Dön" için kullanır
# =============================================================================
DEFAULT_SETTINGS = {
    # Analysis Filter Defaults - Frontend ile %100 senkronize
    "ANALYSIS_FILTERS": {
        "min_confidence": TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"],  # 0.75 (%75)
        "max_confidence": 1.0,
        "rsi_enabled": FILTER_DEFAULTS["RSI_ENABLED"],
        "rsi_buy_min": 15,
        "rsi_buy_max": 85,
        "volatility_enabled": FILTER_DEFAULTS["VOLATILITY_ENABLED"],
        "min_volatility_3h": 0.15,
        "market_condition_enabled": FILTER_DEFAULTS["MARKET_CONDITION_ENABLED"],
        "allow_low_volatility": FILTER_DEFAULTS["ALLOW_LOW_VOLATILITY"],
        "show_buy_signals": FILTER_DEFAULTS["SHOW_BUY_SIGNALS"],
        "show_sell_signals": FILTER_DEFAULTS["SHOW_SELL_SIGNALS"],
        "show_neutral_signals": FILTER_DEFAULTS["SHOW_NEUTRAL_SIGNALS"],
    },
    # Bot Settings Defaults
    "BOT_SETTINGS": {
        "default_leverage": TRADING_THRESHOLDS["FUTURES_DEFAULT_LEVERAGE"],  # 3
        "max_leverage": TRADING_THRESHOLDS["FUTURES_MAX_LEVERAGE"],  # 125
        "min_trade_confidence": TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"],  # 0.75
        "default_sl_multiplier": 2.0,
        "default_tp_multiplier": 1.5,
        "position_size_pct": 5.0,
        "max_open_positions": TRADING_THRESHOLDS["MAX_OPEN_POSITIONS"],  # 25
    },
    # Risk Settings Defaults
    "RISK_SETTINGS": {
        "reserve_ratio": TRADING_THRESHOLDS["RESERVE_RATIO"],  # 0.3333
        "max_daily_loss_pct": 5.0,
        "max_drawdown_pct": 20.0,
        "stop_loss_pct": 30.0,
        "take_profit_pct": 0.5,
    },
    # UI Settings Defaults
    "UI_SETTINGS": {
        "theme": "dark",
        "language": "tr",
        "timezone": "Europe/Istanbul",
        "refresh_rate_ms": 5000,
        "show_notifications": True,
        "sound_enabled": False,
    },
    # Notification Settings Defaults
    "NOTIFICATION_SETTINGS": {
        "email_enabled": True,
        "telegram_enabled": False,
        "discord_enabled": False,
        "trade_alerts": True,
        "signal_alerts": True,
        "system_alerts": True,
    },
}
# Direct exports from TRADING_THRESHOLDS for backward compatibility
MAX_OPEN_POSITIONS = TRADING_THRESHOLDS["MAX_OPEN_POSITIONS"]
# =============================================================================
# SAFE MODE
# =============================================================================
SAFE_MODE_CONFIG = {"enabled": True, "max_order_usdt": 12.0}
LIVE_TRADING_SAFE_MODE = SAFE_MODE_CONFIG["enabled"]
SAFE_MODE_MAX_ORDER_USDT = SAFE_MODE_CONFIG["max_order_usdt"]
GLOBAL_PANIC_SWITCH = False
# =============================================================================
# MAINTENANCE INTERVALS (Seconds)
# =============================================================================
LOG_ROTATION_INTERVAL = 86400
DATA_RETENTION_INTERVAL = 604800
TEMP_CLEANUP_INTERVAL = 86400
# =============================================================================
# BINANCE
# =============================================================================
BINANCE_CONFIG = {
    "API_BASE": "https://api.binance.com",
    "FUTURES_API_BASE": "https://fapi.binance.com",
    "DATA_API_BASE": "https://data-api.binance.vision",
    "WS_BASE": "wss://stream.binance.com:9443/ws",
    "WS_COMBINED": "wss://stream.binance.com:9443/stream",
    "FUTURES_WS_BASE": "wss://fstream.binance.com/ws",
    "API_TIMEOUT": 10.0,
    "MAX_REQUESTS_PER_MINUTE": 1200,
    "BATCH_SIZE": 20,
    "BATCH_DELAY_SECONDS": 3,
}
def get_binance_credentials() -> Dict[str, str]:
    return {
        "api_key": get_env("BINANCE_API_KEY", ""),
        "api_secret": get_env("BINANCE_API_SECRET", ""),
    }
# Direct access for backward compatibility
BINANCE_API_KEY = get_env("BINANCE_API_KEY", "")
BINANCE_API_SECRET = get_env("BINANCE_API_SECRET", "")
# =============================================================================
# SECURITY
# =============================================================================
SECURITY_CONFIG = {
    "JWT_SECRET": get_env_required("JWT_SECRET_KEY"),
    "JWT_SECRET_KEY": get_env_required("JWT_SECRET_KEY"),
    "JWT_ALGORITHM": "HS256",
    "ACCESS_TOKEN_EXPIRE_MINUTES": 60,
    "PASSWORD_MIN_LENGTH": 8,
    "ENCRYPTION_KEY": get_env_required("ENCRYPTION_KEY"),
    "API_ENCRYPTION_KEY": get_env("API_ENCRYPTION_KEY", ""),
    "TOTP_ENCRYPTION_KEY": get_env("TOTP_ENCRYPTION_KEY", ""),
    "MASTER_KEY": get_env("LIFECYCLE_MASTER_KEY", ""),
}
# Direct exports for backward compatibility
API_ENCRYPTION_KEY = SECURITY_CONFIG["API_ENCRYPTION_KEY"]
TOTP_ENCRYPTION_KEY = SECURITY_CONFIG["TOTP_ENCRYPTION_KEY"]
JWT_SECRET_KEY = SECURITY_CONFIG["JWT_SECRET_KEY"]
JWT_ALGORITHM = SECURITY_CONFIG["JWT_ALGORITHM"]
# =============================================================================
# VAPID (Push Notifications)
# =============================================================================
VAPID_CONFIG = {
    "public_key": get_env("VAPID_PUBLIC_KEY", ""),
    "private_key": get_env("VAPID_PRIVATE_KEY", ""),
    "email": get_env("VAPID_EMAIL", "mailto:admin@lifecycle.tr"),
    "enabled": get_env("VAPID_ENABLED", True, bool),
}
# =============================================================================
# ADMIN
# =============================================================================
ADMIN_CONFIG = {
    "default_email": get_env("DEFAULT_ADMIN_EMAIL", "erdalkucuk.tr@gmail.com"),
    "default_password": get_env("DEFAULT_ADMIN_PASSWORD", "Erdal1234!"),
    "superadmin_email": get_env("SUPERADMIN_EMAIL", "erdalkucuk.tr@gmail.com"),
    "superadmin_password": get_env("SUPERADMIN_PASSWORD", "Erdal1234!"),
}
# Direct exports for backward compatibility
DEFAULT_ADMIN_EMAIL = ADMIN_CONFIG["default_email"]
DEFAULT_ADMIN_PASSWORD = ADMIN_CONFIG["default_password"]
# =============================================================================
# EXTERNAL APIs
# =============================================================================
EXTERNAL_API_CONFIG = {
    "economic_calendar": get_env("ECONOMIC_CALENDAR_API_KEY", ""),
    "cryptopanic": get_env("CRYPTOPANIC_API_KEY", ""),
    "news_api": get_env("NEWS_API_KEY", ""),
}
# =============================================================================
# STORAGE
# =============================================================================
STORAGE_CONFIG = {
    "data_dir": get_env("DATA_DIR", "./data"),
    "archive_dir": get_env("ARCHIVE_DIR", "/app/archive"),
    "kyc_upload_dir": get_env("KYC_UPLOAD_DIR", "./kyc_documents"),
    "logs_dir": get_env("LOGS_DIR", "./logs"),
    "temp_dir": get_env("TEMP_DIR", "/tmp"),  # nosec B108
}
# =============================================================================
# CORS
# =============================================================================
ALLOWED_ORIGINS = ["*"]
# =============================================================================
# SMTP
# =============================================================================
SMTP_CONFIG = {
    "enabled": get_env("SMTP_ENABLED", True, bool),
    "host": get_env("SMTP_HOST", "mail.lifecycle.tr"),
    "port": get_env("SMTP_PORT", 587, int),
    "username": get_env("SMTP_USER", "destek@lifecycle.tr"),
    "password": get_env("SMTP_PASSWORD", ""),
    "from_email": get_env("SMTP_FROM_EMAIL", "destek@lifecycle.tr"),
    "from_name": get_env("SMTP_FROM_NAME", "Lifecycle Support"),
}
# =============================================================================
# TELEGRAM
# =============================================================================
TELEGRAM_CONFIG = {
    "bot_token": get_env("TELEGRAM_BOT_TOKEN", ""),
    "chat_id": get_env("TELEGRAM_CHAT_ID", ""),
}
# =============================================================================
# ANALYSIS
# =============================================================================
ANALYSIS_CONFIG = {
    "TOP_PAIRS_LIMIT": 200,
    "BATCH_SIZE": 20,
    "BATCH_DELAY": 1.0,
    "ANALYSIS_INTERVAL": 300,
    "MIN_24H_VOLUME_USDT": 50000,
    "BATCH_DELAY_SECONDS": 3,
    "CONCURRENCY": 3,
    "TIMEOUT": 60.0,
    "PHASE1_INDICATORS": ["RSI", "MACD", "VOLUME"],
    "PHASE2_INDICATORS": ["ALL"],
    "SCAN_ALL_USDT_PAIRS": True,
}
# =============================================================================
# BLACKLIST
# =============================================================================
BLACKLIST_CONFIG = {
    "CONFIDENCE_THRESHOLD": 0.60,
    "COOLDOWN_MINUTES": 1440,
    "MAX_CONSECUTIVE_FAILS": 3,
    "EXTENDED_COOLDOWN_MINUTES": 2880,
}
# =============================================================================
# POSITION
# =============================================================================
POSITION_CONFIG = {
    "COOLDOWN_MINUTES": 15,
    "MIN_TRADE_AMOUNT": 1.0,
    "MIN_TRADE_AMOUNT_USDT": 10.0,
    "MAX_POSITIONS_PER_SYMBOL": 5,
    "MIN_POSITION_PERCENT": 2.0,
    "MAX_POSITION_PERCENT": 20.0,
    "BASE_POSITION_PERCENT": 5.0,  # Added missing
}
POSITION_COOLDOWN_MINUTES = POSITION_CONFIG["COOLDOWN_MINUTES"]
MIN_POSITION_PERCENT = POSITION_CONFIG["MIN_POSITION_PERCENT"]
MAX_POSITION_PERCENT = POSITION_CONFIG["MAX_POSITION_PERCENT"]
BASE_POSITION_PERCENT = POSITION_CONFIG["BASE_POSITION_PERCENT"]
MIN_TRADE_AMOUNT = POSITION_CONFIG["MIN_TRADE_AMOUNT"]
MAX_POSITIONS_PER_SYMBOL = POSITION_CONFIG["MAX_POSITIONS_PER_SYMBOL"]
RESERVE_BALANCE_PCT = float(TRADING_THRESHOLDS["RESERVE_RATIO"] * 100)
# =============================================================================
# TRADING PAIRS
# =============================================================================
DEFAULT_TRADING_PAIRS = [
    "BTCUSDT",
    "ETHUSDT",
    "SOLUSDT",
    "BNBUSDT",
    "XRPUSDT",
    "DOGEUSDT",
]
# =============================================================================
# SIGNAL FILTERS - Merkezi filtre tanımları
# =============================================================================
SIGNAL_FILTERS = {
    "VOLATILITY": {"enabled": True, "threshold_3h": 2.0},
    "CONFIDENCE": {
        "enabled": True,
        "min_confidence": TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"],
    },
    "MARKET_CONDITION": {"enabled": True},
    "RSI": {"enabled": True, "buy_min": 30, "buy_max": 70},
    "NEWS": {"enabled": False},
    "CALENDAR": {"enabled": False},
    "TREND": {"enabled": True},
    "PREDICTION": {"enabled": True},
    "SL_TP": {
        "default_sl": 30.0,
        "default_tp": 0.5,
        "elite_tp": 3.0,
        "trend_sl": 2.0,
        "trend_tp": 2.0,
        "volatility_sl": 2.0,
        "volatility_tp": 0.5,
        "ranging_sl": 1.0,
        "ranging_tp": 0.5,
    },
}
# =============================================================================
# FILTER CONFIG - Eski format uyumluluğu
# =============================================================================
FILTER_CONFIG = {
    "MIN_TRADE_CONFIDENCE": TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"],
    "VOL_3H_THRESHOLD": SIGNAL_FILTERS["VOLATILITY"]["threshold_3h"],
    "MIN_TREND_SCORE": 0.2,
    "MIN_SIGNAL_SCORE": 0.2,
    "MIN_AI_SCORE": TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"],
    "RSI_BUY_MIN": SIGNAL_FILTERS["RSI"]["buy_min"],
    "RSI_BUY_MAX": SIGNAL_FILTERS["RSI"]["buy_max"],
    "ENABLE_VOLATILITY_FILTER": SIGNAL_FILTERS["VOLATILITY"]["enabled"],
    "ENABLE_CONFIDENCE_FILTER": SIGNAL_FILTERS["CONFIDENCE"]["enabled"],
    "ENABLE_MARKET_CONDITION_FILTER": SIGNAL_FILTERS["MARKET_CONDITION"]["enabled"],
    "ENABLE_RSI_FILTER": SIGNAL_FILTERS["RSI"]["enabled"],
    "ENABLE_NEWS_FILTER": SIGNAL_FILTERS["NEWS"]["enabled"],
    "ENABLE_CALENDAR_FILTER": SIGNAL_FILTERS["CALENDAR"]["enabled"],
    "ENABLE_TREND_FILTER": SIGNAL_FILTERS["TREND"]["enabled"],
    "ENABLE_PREDICTION_FILTER": SIGNAL_FILTERS["PREDICTION"]["enabled"],
}
# =============================================================================
# SL/TP MULTIPLIERS - Direct exports for backward compatibility
# =============================================================================
DEFAULT_SL_MULTIPLIER = SIGNAL_FILTERS["SL_TP"]["default_sl"]
DEFAULT_TP_MULTIPLIER = SIGNAL_FILTERS["SL_TP"]["default_tp"]
ELITE_TP_MULTIPLIER = SIGNAL_FILTERS["SL_TP"]["elite_tp"]
TREND_SL_MULTIPLIER = SIGNAL_FILTERS["SL_TP"]["trend_sl"]
TREND_TP_MULTIPLIER = SIGNAL_FILTERS["SL_TP"]["trend_tp"]
VOLATILITY_SL_MULTIPLIER = SIGNAL_FILTERS["SL_TP"]["volatility_sl"]
VOLATILITY_TP_MULTIPLIER = SIGNAL_FILTERS["SL_TP"]["volatility_tp"]
RANGING_SL_MULTIPLIER = SIGNAL_FILTERS["SL_TP"]["ranging_sl"]
RANGING_TP_MULTIPLIER = SIGNAL_FILTERS["SL_TP"]["ranging_tp"]
# Filter Config Flat Exports
VOL_3H_THRESHOLD = SIGNAL_FILTERS["VOLATILITY"]["threshold_3h"]
RSI_BUY_MIN = SIGNAL_FILTERS["RSI"]["buy_min"]
RSI_BUY_MAX = SIGNAL_FILTERS["RSI"]["buy_max"]
ENABLE_VOLATILITY_FILTER = SIGNAL_FILTERS["VOLATILITY"]["enabled"]
ENABLE_CONFIDENCE_FILTER = SIGNAL_FILTERS["CONFIDENCE"]["enabled"]
ENABLE_MARKET_CONDITION_FILTER = SIGNAL_FILTERS["MARKET_CONDITION"]["enabled"]
ENABLE_RSI_FILTER = SIGNAL_FILTERS["RSI"]["enabled"]
ENABLE_NEWS_FILTER = SIGNAL_FILTERS["NEWS"]["enabled"]
ENABLE_CALENDAR_FILTER = SIGNAL_FILTERS["CALENDAR"]["enabled"]
ENABLE_TREND_FILTER = SIGNAL_FILTERS["TREND"]["enabled"]
ENABLE_PREDICTION_FILTER = SIGNAL_FILTERS["PREDICTION"]["enabled"]
MIN_TRADE_CONFIDENCE = FILTER_CONFIG["MIN_TRADE_CONFIDENCE"]
MIN_TREND_SCORE = FILTER_CONFIG["MIN_TREND_SCORE"]
MIN_SIGNAL_SCORE = FILTER_CONFIG["MIN_SIGNAL_SCORE"]
MIN_AI_SCORE = FILTER_CONFIG["MIN_AI_SCORE"]
# =============================================================================
# ARBITRAGE
# =============================================================================
ARBITRAGE_CONFIG = {
    "MIN_SPREAD_PCT": 0.3,
    "SUPPORTED_PAIRS": ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT"],
}
ARBITRAGE_MIN_SPREAD_PCT = ARBITRAGE_CONFIG["MIN_SPREAD_PCT"]
ARBITRAGE_SUPPORTED_PAIRS = ARBITRAGE_CONFIG["SUPPORTED_PAIRS"]
# =============================================================================
# BOT TYPES
# =============================================================================
TRADING_BOT_TYPES = [
    {
        "id": "spot-grid",
        "name": "Spot Grid",
        "icon": "grid",
        "color": "yellow",
        "enabled": True,
    },
    {
        "id": "spot-dca",
        "name": "Spot DCA",
        "icon": "arrow-down-up",
        "color": "emerald",
        "enabled": True,
    },
    {
        "id": "lifecycle-ai",
        "name": "Lifecycle AI Bot",
        "icon": "bot",
        "color": "purple-gradient",
        "enabled": True,
        "is_primary": True,
    },
]
BOT_FILTER_TABS = [
    {"id": "all", "label": "All"},
    {"id": "algos", "label": "Algos"},
    {"id": "sideways", "label": "Sideways"},
    {"id": "bullish", "label": "Bullish"},
    {"id": "bearish", "label": "Bearish"},
]
# =============================================================================
# TESTSPRITE
# =============================================================================
TESTSPRITE_CONFIG = {
    "enabled": get_env("TESTSPRITE_ENABLED", True, bool),
    "base_url": get_env("TESTSPRITE_BASE_URL", "http://testsprite:8003"),
    "port": get_env("TESTSPRITE_PORT", 8003, int),
    "timeout": get_env("TESTSPRITE_TIMEOUT", 30.0, float),
    "parallel_workers": get_env("TESTSPRITE_WORKERS", 4, int),
    "retry_attempts": get_env("TESTSPRITE_RETRY", 3, int),
    "test_suites": {},
}
# =============================================================================
# WATCHDOG & KEEPALIVE
# =============================================================================
WATCHDOG_CONFIG = {
    "enabled": True,
    "check_interval_seconds": 30,
    "max_order_age_seconds": 300,
    "stale_position_hours": 24,
    "auto_close_stale": False,
    "max_latency_ms": 250,
}
BINANCE_KEEPALIVE_CONFIG = {
    "enabled": BINANCE["keepalive_enabled"],
    "check_interval_seconds": BINANCE["keepalive_interval"],
    "max_reconnect_attempts": BINANCE["max_reconnect"],
    "reconnect_delay_seconds": BINANCE["reconnect_delay"],
    "auto_reconnect": BINANCE["auto_reconnect"],
    "futures_enabled": BINANCE["futures_enabled"],
}
# =============================================================================
# AI
# =============================================================================
GOOGLE_AI_KEY = get_env("GOOGLE_AI_SECRET", "")
AI_CONFIG = {"model": "gemini-1.5-flash", "temperature": 0.7, "max_output_tokens": 1024}
# =============================================================================
# UI THEME
# =============================================================================
UI_THEME = {
    "colors": {
        "primary": "#F3BA2F",
        "background": "#0B0E11",
        "surface": "#181A20",
        "success": "#02C076",
        "error": "#F6465D",
        "warning": "#F0B90B",
    },
    "typography": {"primary": "Inter, sans-serif", "mono": "JetBrains Mono, monospace"},
    "PRIMARY_COLOR": "#F3BA2F",
    "BACKGROUND_COLOR": "#0B0E11",
}
# =============================================================================
# COOLIFY - Import from environment_variables.py
# =============================================================================
COOLIFY_CONFIG = {
    "enabled": True,
    "url": COOLIFY["url"],
    "token": COOLIFY["token"],
    "uuids": {
        "frontend": COOLIFY["uuids"]["web"],
        "backend": COOLIFY["uuids"]["core"],
        "core": COOLIFY["uuids"]["core"],
        "executor": COOLIFY["uuids"]["executor"],
        "analysis": COOLIFY["uuids"]["analysis"],
        "notifications": COOLIFY["uuids"]["notifications"],
        "scheduler": COOLIFY["uuids"]["scheduler"],
        "testsprite": COOLIFY["uuids"]["testsprite"],
        "web": COOLIFY["uuids"]["web"],
        "auth": COOLIFY["uuids"]["auth"],
        "trading": COOLIFY["uuids"]["trading"],
        "billing": COOLIFY["uuids"]["billing"],
        "market": COOLIFY["uuids"]["market"],
        "admin": COOLIFY["uuids"]["admin"],
        "gateway": COOLIFY["uuids"]["gateway"],
        "defi": COOLIFY["uuids"]["defi"],
        "social": COOLIFY["uuids"]["social"],
    },
}
# =============================================================================
# STRIPE
# =============================================================================
STRIPE_CONFIG = {
    "secret_key": get_env("STRIPE_SECRET_KEY", ""),
    "webhook_secret": get_env("STRIPE_WEBHOOK_SECRET", ""),
    "enabled": get_env("STRIPE_ENABLED", True, bool),
}
# =============================================================================
# SUBSCRIPTION TIERS
# =============================================================================
class SubscriptionTier(str, Enum):
    FREE = "FREE"
    BASIC = "BASIC"
    PRO = "PRO"
    ENTERPRISE = "ENTERPRISE"

class BillingCycle(str, Enum):
    MONTHLY = "monthly"
    YEARLY = "yearly"

BILLING_TIER_CONFIGS = {
    "FREE": {
        "name": "Ücretsiz",
        "price_monthly_usd": 0.0,
        "limits": {"max_symbols": 3, "max_trades_per_day": 10},
    },
    "BASIC": {
        "name": "Başlangıç",
        "price_monthly_usd": 29.0,
        "limits": {"max_symbols": 10, "max_trades_per_day": 50},
    },
    "PRO": {
        "name": "Profesyonel",
        "price_monthly_usd": 99.0,
        "limits": {"max_symbols": 50, "max_trades_per_day": 500},
    },
    "ENTERPRISE": {
        "name": "Kurumsal",
        "price_monthly_usd": 499.0,
        "limits": {"max_symbols": -1, "max_trades_per_day": -1},
    },
}
# =============================================================================
# EXECUTOR
# =============================================================================
EXECUTOR_CONFIG = {
    "base_url": get_env("EXECUTOR_URL", "http://executor:9000"),
    "grpc_port": get_env("EXECUTOR_GRPC_PORT", 50051, int),
    "timeout": get_env("EXECUTOR_TIMEOUT", 5.0, float),
    "enabled": get_env("EXECUTOR_ENABLED", True, bool),
}
# =============================================================================
# VERITAS CONFIG - Stream Integrity Verification
# =============================================================================
VERITAS_CONFIG = {
    "THRESHOLD": 0.001,  # 0.1% Max Deviation allowed
    "PRIMARY_SOURCE": "Binance WSS",
    "AUDIT_SOURCE": "Coinbase WSS",
}
# =============================================================================
# QUANTUM CORE CONFIG - Edge AI & Hybrid Inference
# =============================================================================
QUANTUM_CORE_CONFIG = {
    "LOCAL_CONFIDENCE_THRESHOLD": 0.85,  # Confidence threshold for local-only decision
    "MAX_ACCEPTABLE_LATENCY_MS": 50,  # Latency threshold to prefer local (ms)
    "DATA_FRESHNESS_MS": 500,  # Max data staleness
}
# =============================================================================
# NEWS SENTIMENT CONFIG - Sentiment Analysis Thresholds
# =============================================================================
NEWS_SENTIMENT_CONFIG = {
    "VERY_BULLISH_THRESHOLD": 0.6,
    "BULLISH_THRESHOLD": 0.2,
    "BEARISH_THRESHOLD": -0.2,
    "VERY_BEARISH_THRESHOLD": -0.6,
    "TRADE_FILTER_THRESHOLD": 0.3,  # Min score to filter trades
    "CACHE_EXPIRY_MINUTES": 15,  # Global news cache expiry
}
# =============================================================================
# GRID BOT CONFIG - Grid Trading Parameters
# =============================================================================
GRID_BOT_CONFIG = {
    "DEFAULT_GRIDS": 10,
    "MIN_GRIDS": 2,
    "MAX_GRIDS": 200,
    "DEFAULT_INVESTMENT": 100.0,
    "TRAILING_TRIGGER_PCT": 2.0,  # Move grid when price moves 2%
}
# =============================================================================
# PERFORMANCE CONFIG - Performance Tracking
# =============================================================================
PERFORMANCE_CONFIG = {
    "DEFAULT_INITIAL_BALANCE": 10000.0,
    "MIN_BALANCE_THRESHOLD": 0.5,  # Insufficient balance threshold
}
# =============================================================================
# PORTFOLIO MANAGER CONFIG - Portfolio Decision Thresholds
# =============================================================================
PORTFOLIO_MANAGER_CONFIG = {
    "DEFAULT_SUCCESS_RATE": 0.55,
    "MIN_CONFIDENCE_FOR_ACTION": 0.55,
}
# =============================================================================
# WIDGET CONFIG - Dashboard Widget Settings
# =============================================================================
WIDGET_CONFIG = {
    "ALERT_THRESHOLD_PCT": 80.0,  # Risk alert threshold
}
# =============================================================================
# ORDER TYPES - Supported order types
# =============================================================================
ORDER_TYPES = [
    "MARKET",
    "LIMIT",
    "STOP_LOSS",
    "STOP_LOSS_LIMIT",
    "TAKE_PROFIT",
    "TAKE_PROFIT_LIMIT",
    "LIMIT_MAKER"
]
# =============================================================================
# DCA BOT CONFIG - DCA Trading Parameters
# =============================================================================
DCA_BOT_CONFIG = {
    "DEFAULT_SAFETY_ORDER_COUNT": 5,
    "DEFAULT_SAFETY_ORDER_STEP_PCT": 2.0,
    "DEFAULT_SAFETY_ORDER_VOLUME_SCALE": 1.5,
    "DEFAULT_SAFETY_ORDER_STEP_SCALE": 1.2,
    "DEFAULT_TAKEPROFIT_PCT": 3.0,
    "DEFAULT_TRAILING_TP_DEVIATION": 0.5,
}
# =============================================================================
# AUTO INVEST CONFIG - Auto Investment Parameters
# =============================================================================
AUTO_INVEST_CONFIG = {
    "DEFAULT_DIP_THRESHOLD_PCT": 5.0,
    "DEFAULT_DIP_MULTIPLIER": 2.0,
}
# =============================================================================
# REBALANCE CONFIG - Portfolio Rebalancing Parameters
# =============================================================================
REBALANCE_CONFIG = {
    "DEFAULT_THRESHOLD_PCT": 5.0,
    "MIN_TRADE_VALUE": 10.0,
    "SMART_MODE_DEVIATION_THRESHOLD": 3.0,
}
# =============================================================================
# COPY TRADING CONFIG - Copy Trading Parameters
# =============================================================================
COPY_TRADING_CONFIG = {
    "DEFAULT_MAX_POSITION_PCT": 20.0,
    "DEFAULT_SIZE_MULTIPLIER": 1.0,
    "DEFAULT_MAX_DAILY_TRADES": 20,
    "DEFAULT_MAX_DRAWDOWN_PCT": 10.0,
    "DEFAULT_DELAY_SECONDS": 0,
}
# =============================================================================
# ALGO ORDER CONFIG - Algorithmic Order Parameters
# =============================================================================
ALGO_ORDER_CONFIG = {
    "DEFAULT_TWAP_DURATION_MINUTES": 60,
    "DEFAULT_SLICE_COUNT": 10,
    "DEFAULT_RANDOMIZE_PCT": 5.0,
    "DEFAULT_VOLUME_PARTICIPATION_PCT": 10.0,
    "DEFAULT_POV_PARTICIPATION_PCT": 5.0,
    "DEFAULT_POV_DURATION_MINUTES": 120,
    "DEFAULT_MAX_SLIPPAGE_PCT": 0.5,
}
# =============================================================================
# TACTICS CONFIG - Market Regime Detection Parameters
# =============================================================================
TACTICS_CONFIG = {
    # Market Regime Detection Thresholds
    "EXPANSION_ADX_THRESHOLD": 25,
    "EXPANSION_VOLUME_RATIO": 1.2,
    "DISTRIBUTION_ATR_PCT": 0.05,
    "DISTRIBUTION_ADX_THRESHOLD": 20,
    "CONSOLIDATION_ADX_THRESHOLD": 15,
    # Tactical Multipliers
    "EXPANSION_TP_MULTIPLIER": 3.0,
    "EXPANSION_SL_MULTIPLIER": 1.0,
    "CONSOLIDATION_TP_MULTIPLIER": 0.5,
    "CONSOLIDATION_SL_MULTIPLIER": 0.5,
    "DEFENSIVE_TP_MULTIPLIER": 1.5,
    "DEFENSIVE_SL_MULTIPLIER": 2.0,
}
# =============================================================================
# TRUST CONFIG - Trust Model Parameters
# =============================================================================
TRUST_CONFIG = {
    "DEFAULT_CONFLICT_WEIGHT": 0.5,
    "DEFAULT_AGREEMENT_BONUS": 0.1,
    "SIGNIFICANT_SIGNAL_THRESHOLD": 0.1,
    "LOW_CONFLICT_THRESHOLD": 0.2,
    "MIN_TRUST": 0.05,
    "MAX_TRUST": 0.98,
}
# =============================================================================
# ANALYSIS ENGINE CONFIG - Analysis Parameters
# =============================================================================
ANALYSIS_ENGINE_CONFIG = {
    "DEFAULT_TREND_PERIOD": 20,
    "DEFAULT_VOLATILITY_PERIOD": 20,
    "PERFORMANCE_ADJUSTMENT": 0.1,
    "DEFAULT_PERFORMANCE_WEIGHT": 0.5,
}
# =============================================================================
# BINANCE STREAM CONFIG - WebSocket Stream Parameters
# =============================================================================
BINANCE_STREAM_CONFIG = {
    "MAX_RECONNECT_DELAY": 60,
    "LARGE_TRADE_THRESHOLD": 50000,  # $50k for whale tracking
    "LARGE_LIQUIDATION_THRESHOLD": 100000,  # $100k for liquidation alerts
    "MIN_KLINES_FOR_ANALYSIS": 50,
}
# =============================================================================
# FUTURES CONFIG - Futures Trading Parameters
# =============================================================================
FUTURES_CONFIG = {
    "MAINTENANCE_MARGIN_RATE": 0.004,  # 0.4% MMR
    "LIQUIDATION_WARNING_PCT": 5.0,  # 5% warning threshold
    "LIQUIDATION_SAFETY_PCT": 2.0,  # 2% safety margin
    "DEFAULT_RISK_PCT": 5.0,  # 5% of usable balance per position
}
# =============================================================================
# USER DATA STREAM CONFIG - Binance User Data Stream Parameters
# =============================================================================
USER_DATA_STREAM_CONFIG = {
    "KEEPALIVE_INTERVAL_SECONDS": 1800,  # 30 minutes
    "API_TIMEOUT_SECONDS": 10.0,
    "WS_PING_INTERVAL": 20,
    "WS_RECV_TIMEOUT": 60,
    "RETRY_DELAY_SECONDS": 5,
    "MAX_RETRY_DELAY_SECONDS": 45,
}
# =============================================================================
# SCHEDULER CONFIG - Trade Executor & Wallet Scanner Parameters
# =============================================================================
SCHEDULER_CONFIG = {
    "WALLET_SCAN_INTERVAL_SECONDS": 120,
    "STATE_BROADCAST_INTERVAL_SECONDS": 10,
    "HEALTH_CHECK_INTERVAL_SECONDS": 30,
    "HEARTBEAT_INTERVAL_SECONDS": 300,
    "FLEET_SYNC_INTERVAL_SECONDS": 60,
}
# =============================================================================
# EXIT STRATEGY CONFIG - Wallet Scanner Exit Parameters
# =============================================================================
EXIT_STRATEGY_CONFIG = {
    "TRADING_FEE_PCT": 0.1,  # Binance fee: 0.1%
    "MINPROFIT_PCT": 2.0,  # Minimum profit target: 2%
    "TRAILING_DROP_PCT": 3.0,  # Trailing stop: sell if drops 3% from peak
    "RSI_OVERBOUGHT": 70,  # RSI overbought threshold
    "VOLUME_SPIKE_MULTIPLIER": 2.5,  # Volume spike multiplier (2.5x normal)
    "MOMENTUM_REVERSAL_PCT": -5.0,  # Strong negative momentum threshold
    "SUPPORT_BREAK_PCT": 2.0,  # Near 24h low threshold (within 2%)
    "TIME_EXIT_HOURS": 48,  # Time-based exit after 48 hours
    "BOLLINGER_UPPER_TOUCH": 0.98,  # Price at 98% of upper band = overbought
    "MACD_BEARISH_THRESHOLD": -0.5,  # MACD histogram negative threshold
    "WHALE_DUMP_RATIO": 3.0,  # Sell orders 3x more than buy orders
    "BTC_CORRELATION_LAG": -3.0,  # BTC dropped 3%+ but altcoin didn't follow
    "PROFIT_LOCK_LEVELS": [5, 10, 15],  # Take profit at 5%, 10%, 15%
    "FUNDING_RATE_EXTREME": 0.1,  # Funding rate > 0.1% = extreme long bias
    "LIQUIDATION_CASCADE_THRESHOLD": 5000000,  # $5M liquidations = cascade risk
    "RSI_DIVERGENCE_THRESHOLD": 10,  # RSI dropped 10+ while price rose
}
# =============================================================================
# FINAL ORACLE CONFIG - Probabilistic Prediction Parameters
# =============================================================================
FINAL_ORACLE_CONFIG = {
    "NUM_TIMELINES": 5000,  # Number of Monte Carlo simulations
    "MINPROFITPROBABILITY": 0.65,  # Minimum probability to recommend BUY
    "VOLUME_ANOMALY_THRESHOLD": 3.0,  # 3x average = suspicious
    "LARGE_TRADE_THRESHOLD_USD": 50000,  # $50K+ = large trade
    "CLUSTER_TIME_WINDOW_SEC": 300,  # 5 minute clustering
    "EXTREME_SENTIMENT_THRESHOLD": 0.80,  # Extreme sentiment = contrarian signal
    "DEFAULT_VOLATILITY": 0.80,  # Default 80% annual volatility
}
# =============================================================================
# DIGITAL TWIN CONFIG - Parallel Universe Prediction Parameters
# =============================================================================
DIGITAL_TWIN_CONFIG = {
    "NUM_SCENARIOS": 1000,  # Number of parallel scenarios
    "MIN_SUCCESS_RATE": 0.95,  # Minimum success rate to proceed
    "SCENARIO_WEIGHTS": {
        "normal": 0.60,
        "price_spike_up": 0.10,
        "price_spike_down": 0.10,
        "liquidity_drain": 0.08,
        "latency_spike": 0.07,
        "partial_fill": 0.05,
    },
}
# =============================================================================
# ANTIFRAGILE CONFIG - Adaptive System Parameters
# =============================================================================
ANTIFRAGILE_CONFIG = {
    "DEFAULT_RATE_LIMIT": 10,  # requests per second
    "DEFAULT_TIMEOUT_MS": 5000,
    "MAX_TIMEOUT_MS": 30000,
    "MIN_RATE_LIMIT": 1,
    "CONFIDENCE_INCREASE_STEP": 0.05,
    "RELAXATION_INTERVAL_SECONDS": 60,
    "ANALYSIS_INTERVAL_SECONDS": 300,
    "STRESS_THRESHOLD_LOW": 0.2,
}
# =============================================================================
# SYSTEM CONTROL CONFIG - System Health Parameters
# =============================================================================
SYSTEM_CONTROL_CONFIG = {
    "HEALTH_CHECK_INTERVAL_SECONDS": 30,
    "MAX_RESTART_ATTEMPTS": 3,
    "AUTO_RESTART_ENABLED": True,
}
# =============================================================================
# HELPER FUNCTIONS
# =============================================================================
def get_service_url(service_name: str, internal: bool = True) -> Optional[str]:
    service = SERVICE_REGISTRY.get(service_name)
    return (
        service.get("internal_url" if internal else "external_url") if service else None
    )
def get_coolify_uuid(service_name: str) -> str:
    return COOLIFY_CONFIG["uuids"].get(service_name, "")
def export_config() -> Dict[str, Any]:
    return {
        "system": {
            "version": SYSTEM_VERSION,
            "name": SYSTEM_NAME,
            "environment": ENVIRONMENT,
        },
        "services": SERVICE_REGISTRY,
        "trading": TRADING_THRESHOLDS,
        "ui": UI_THEME,
    }
# =============================================================================
# PUBLIC EXPORTS - Underscore-prefixed variables exported without underscore
# =============================================================================
# Config exports (remove underscore prefix for public API)
# Direct value exports
VOL_3H_THRESHOLD = VOL_3H_THRESHOLD
