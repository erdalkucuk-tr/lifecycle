"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         LIFECYCLE CONSTANTS                                  ║
║                  Single Source of Truth for All Configuration                ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  All hardcoded values, magic numbers, and configuration constants            ║
║  MUST be defined here. No other file should define constants.                ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import os
from datetime import datetime

# =============================================================================
# STARTUP
# =============================================================================
STARTUP_TIME = datetime.utcnow()

# =============================================================================
# ENVIRONMENT VARIABLES (with defaults)
# =============================================================================
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://admin:admin@timescaledb:5432/lifecycle")

# SQLAlchemy 2.0 Fix: "postgres://" is deprecated, must be "postgresql://"
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Async Fix: Ensure we use the asyncpg driver
if "postgresql://" in DATABASE_URL and "+asyncpg" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
GOOGLE_AI_SECRET = os.getenv("GOOGLE_AI_SECRET", "")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "lifecycle-default-secret-change-in-production")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_FORMAT = os.getenv("LOG_FORMAT", "text")

# =============================================================================
# API URLs
# =============================================================================
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
TELEGRAM_API_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"
BINANCE_API_BASE = "https://api.binance.com/api/v3"
EXECUTOR_URL = os.getenv("EXECUTOR_URL", "http://lifecycle-executor:8080")

# =============================================================================
# REDIS CHANNELS
# =============================================================================
REDIS_CHANNEL_TICKS = "MARKET_TICKS"
REDIS_CHANNEL_EXECUTIONS = "EXECUTIONS"
REDIS_CHANNEL_SIGNALS = "SIGNALS"
REDIS_CHANNEL_TRAILING = "TRAILING_STOP_TRIGGERED"
REDIS_CHANNEL_COMMANDS = "COMMANDS"
REDIS_CHANNEL_LOGS = "SYSTEM_LOGS"
REDIS_CHANNEL_USER_UPDATES = "USER_UPDATES"
REDIS_CHANNEL_KYC_UPDATES = "KYC_UPDATES"
REDIS_CHANNEL_AUDIT_LOGS = "AUDIT_LOGS"
REDIS_CHANNEL_ARBITRAGE = "ARBITRAGE_UPDATES"
REDIS_CHANNEL_DEFI = "DEFI_UPDATES"

# =============================================================================
# AUTH & SECURITY
# =============================================================================
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60  # 1 hour
PASSWORD_MIN_LENGTH = 8

# =============================================================================
# CRYPTO SERVICE
# =============================================================================
CRYPTO_KEY_SIZE = 32      # 256 bits
CRYPTO_NONCE_SIZE = 12    # 96 bits (standard for GCM)
CRYPTO_SALT_SIZE = 16     # 128 bits

# =============================================================================
# EMAIL / SMTP CONFIGURATION
# =============================================================================
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", "noreply@lifecycle.tr")
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "Lifecycle Scalping AI")
SMTP_ENABLED = os.getenv("SMTP_ENABLED", "false").lower() == "true"
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")

# =============================================================================
# TRADING PAIRS
# =============================================================================
DEFAULT_TRADING_PAIRS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]

# =============================================================================
# ANALYSIS ENGINE
# =============================================================================
from models import IndicatorSignal

SIGNAL_SCORES = {
    IndicatorSignal.STRONG_BUY: 2.0,
    IndicatorSignal.BUY: 1.0,
    IndicatorSignal.NEUTRAL: 0.0,
    IndicatorSignal.SELL: -1.0,
    IndicatorSignal.STRONG_SELL: -2.0,
}

# =============================================================================
# RISK MANAGEMENT - LIFECYCLE SCALPING MODE
# =============================================================================
# SL = Stop Loss, TP = Take Profit (AS PERCENTAGE)
# TP: %0.5 | SL: %30.0 (Wide stop mainly for safety, tight TP for scalping)
DEFAULT_SL_MULTIPLIER = 30.0   # 30.0% stop loss
DEFAULT_TP_MULTIPLIER = 0.5    # 0.5% take profit
TREND_SL_MULTIPLIER = 30.0     # 30.0% SL
TREND_TP_MULTIPLIER = 0.5      # 0.5% TP
VOLATILITY_SL_MULTIPLIER = 30.0 # 30.0% SL
VOLATILITY_TP_MULTIPLIER = 0.5 # 0.5% TP
RANGING_SL_MULTIPLIER = 30.0   # 30.0% SL
RANGING_TP_MULTIPLIER = 0.5    # 0.5% TP

# =============================================================================
# POSITION SIZING (PERCENTAGE OF BALANCE)
# =============================================================================
MIN_POSITION_PERCENT = 2.0     # Minimum position: 2% of balance
MAX_POSITION_PERCENT = 20.0    # Maximum position: 20% of balance
BASE_POSITION_PERCENT = 5.0    # Default position: 5% of balance

# =============================================================================
# TRADING LIMITS
# =============================================================================
MAX_OPEN_POSITIONS = 25           # Maximum simultaneous open positions
POSITION_SIZE_PCT = 5.0           # Default position size as % of balance
MIN_TRADE_AMOUNT = 1.0            # Minimum trade amount in USDT
TOP_PAIRS_LIMIT = 590             # Maximum coins to analyze per cycle
MAX_POSITIONS_PER_SYMBOL = 5      # Max positions per symbol
RESERVE_BALANCE_PCT = 33.33       # Reserve balance percentage (1/3 never use)
USABLE_BALANCE_PCT = 66.67        # Usable balance percentage (2/3 can use)
ONLY_CLOSE_PROFITABLE = False     # Only close profitable positions on SELL

# =============================================================================
# SIMULATION DEFAULTS
# =============================================================================
DEFAULT_SIMULATION_BALANCE = 300  # Default simulation balance in USDT

# =============================================================================
# FUTURES TRADING
# =============================================================================
FUTURES_DEFAULT_LEVERAGE = 125    # Default leverage for Futures (125%)

# =============================================================================
# FILTERS - All toggleable (default: enabled)
# =============================================================================
# Filter thresholds
MIN_TRADE_CONFIDENCE = 0.60       # Minimum AI confidence score (60%)
VOL_3H_THRESHOLD = 0.15           # 3-hour volatility threshold (0.15%)
VOL_1M_THRESHOLD = 1.0            # 1-month movement threshold (1%)
RSI_BUY_MIN = 15                  # RSI lower bound for buying
RSI_BUY_MAX = 85                  # RSI upper bound for buying
BACKTEST_DAYS = 90                # Backtest period in days

# Filter toggles - All enabled by default
ENABLE_MOVEMENT_FILTER = True     # Filter 0: 30-day movement check
ENABLE_VOLATILITY_FILTER = True   # Filter 1: 3-hour volatility check
ENABLE_CONFIDENCE_FILTER = True   # Filter 2: Minimum confidence score
ENABLE_MARKET_CONDITION_FILTER = True  # Filter 3: Market condition check
ENABLE_RSI_FILTER = True          # Filter 4: RSI boundaries check
ENABLE_BACKTEST_FILTER = True     # Filter 5: 3-month backtest check
ENABLE_NEWS_FILTER = True         # Filter 6: AI news sentiment check
ENABLE_CALENDAR_FILTER = True     # Filter 7: Calendar events check
ENABLE_TREND_FILTER = True        # Filter 8: Multi-timeframe trend check
ENABLE_PREDICTION_FILTER = True   # Filter 9: 60-min prediction accuracy

# =============================================================================
# TIMING
# =============================================================================
POSITION_COOLDOWN_MINUTES = 1     # Cooldown between positions for same symbol
ANALYSIS_CONCURRENCY = 50         # Concurrent analysis limit

# =============================================================================
# SYMBOL BLACKLIST SYSTEM (Low Confidence Filter)
# =============================================================================
BLACKLIST_CONFIDENCE_THRESHOLD = 0.50  # Below 50% confidence = blacklist
BLACKLIST_COOLDOWN_MINUTES = 1440      # Cooldown: 24 hours (effectively permanent until reset)
BLACKLIST_MAX_CONSECUTIVE_FAILS = 1    # Immediate strict blacklist
BLACKLIST_EXTENDED_COOLDOWN_MINUTES = 1440 # Extended: 24 hours

# =============================================================================
# ARBITRAGE
# =============================================================================
ARBITRAGE_MIN_SPREAD_PCT = 0.5  # Minimum profit threshold
ARBITRAGE_SUPPORTED_PAIRS = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "XRP/USDT", "BNB/USDT"]

# =============================================================================
# BILLING TIERS
# =============================================================================
BILLING_TIER_CONFIGS = {
    "FREE": {
        "max_signals_per_day": 5,
        "max_portfolio_value": 1000,
        "features": ["basic_signals"],
        "price_monthly": 0
    },
    "PRO": {
        "max_signals_per_day": 100,
        "max_portfolio_value": 50000,
        "features": ["basic_signals", "ai_analysis", "telegram_alerts"],
        "price_monthly": 29.99
    },
    "ENTERPRISE": {
        "max_signals_per_day": -1,  # unlimited
        "max_portfolio_value": -1,
        "features": ["basic_signals", "ai_analysis", "telegram_alerts", "copy_trading", "api_access"],
        "price_monthly": 99.99
    }
}

# =============================================================================
# SCHEDULER INTERVALS (seconds)
# =============================================================================
SCHEDULER_HEDGE_FUND_INTERVAL = 180      # 3 minutes
SCHEDULER_HEALTH_CHECK_INTERVAL = 300   # 5 minutes
SCHEDULER_BILLING_CHECK_INTERVAL = 86400  # 24 hours
SCHEDULER_DAILY_REPORT_INTERVAL = 86400   # 24 hours

# =============================================================================
# LIVE TRADING SAFETY (HARD LIMITS)
# =============================================================================
LIVE_TRADING_SAFE_MODE = True    # Enforce safe limits for experimental live trading
SAFE_MODE_MAX_ORDER_USDT = 50.0  # Maximum order size in USDT per trade

