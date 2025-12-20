"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🤖 LIFECYCLE AUTONOMOUS HEDGE FUND MANAGER                ║
║                    Central Brain & Scheduler                                 ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Roles:                                                                      ║
║  1. DATA FEED: Fetches real-time candles (OHLCV).                            ║
║  2. REGIME DETECTION: Identifies Bull/Bear/Crab markets.                     ║
║  3. STRATEGY SWITCHER: Toggles between Trend Following & Mean Reversion.     ║
║  4. DYNAMIC RISK: Sets ATR-based Stops.                                      ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import logging
import json
import uuid
import time
import httpx
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from decimal import Decimal
from redis import asyncio as aioredis

# Core Services
from services.market_brain import MarketBrain
from services.strategy_ema import run_vectorized_strategy
from services.backtesting import run_full_backtest
from services.news_service import should_trade_based_on_news
from services.calendar_service import should_trade_based_on_calendar
from services.trend_service import should_trade_based_on_trend  # TREND SIGNAL
from models import EngineSignal, OrderSide, OrderType, MarketCondition, StrategyType
from services.notifications import notify_trade, notify_risk_alert, get_notifier
from services.admin_utils import add_analysis_log
from routers.paper_trading import get_paper_engine, is_simulation_mode, get_current_mode
from services.paper_trading import _engines # Access loaded engines directly
from constants import (
    DEFAULT_TRADING_PAIRS, 
    DEFAULT_SL_MULTIPLIER, DEFAULT_TP_MULTIPLIER,
    TREND_SL_MULTIPLIER, TREND_TP_MULTIPLIER,
    VOLATILITY_SL_MULTIPLIER, VOLATILITY_TP_MULTIPLIER,
    RANGING_SL_MULTIPLIER, RANGING_TP_MULTIPLIER,
    LIVE_TRADING_SAFE_MODE, SAFE_MODE_MAX_ORDER_USDT,
    REDIS_CHANNEL_TICKS
)
from services.key_manager import get_user_keys
from services.binance_trading import BinanceTradingService
from services.balance_manager import BalanceManager
from services.futures_trading import FuturesCalculator, FuturesPositionManager, get_futures_position_manager
from services.rate_limiter import get_global_limiter

logger = logging.getLogger("scheduler")
logger.setLevel(logging.INFO)

# GLOBAL CONFIGURATION
BALANCE_QUOTA_PERCENT = Decimal("0.20")  # 20% max
MAX_OPEN_POSITIONS = 3
BLACKLISTED_SYMBOLS = ["USDCUSDT", "BTCUSTUSDT"]  # Low spread stable coins

# ============================================================================
# USER DATABASE - Active users for autonomous trading
# ============================================================================
def _get_active_users():
    """Get list of active users with running bots"""
    from routers.paper_trading import _user_bot_states
    
    # Build user database from bot states
    users_db = {}
    for user_email, is_running in _user_bot_states.items():
        if is_running:
            users_db[user_email] = {
                "is_active": True,
                "is_approved": True,  # All users with bot running are considered approved
                "email": user_email
            }
    return users_db

# Global user database - updated dynamically
_users_db = _get_active_users()
# ============================================================================
# LOW CONFIDENCE SYMBOL BLACKLIST
# ============================================================================
# Track symbols with low confidence scores to avoid repeated analysis
# Format: {symbol: {"last_check": datetime, "score": float, "consecutive_fails": int}}
from constants import (
    BLACKLIST_CONFIDENCE_THRESHOLD,
    BLACKLIST_COOLDOWN_MINUTES,
    BLACKLIST_MAX_CONSECUTIVE_FAILS,
    BLACKLIST_EXTENDED_COOLDOWN_MINUTES
)

LOW_CONFIDENCE_BLACKLIST: Dict[str, Dict[str, Any]] = {}
LOW_CONFIDENCE_BLACKLIST: Dict[str, Dict[str, Any]] = {}
LAST_FG_DATA = {"value": 50, "class": "Neutral", "last_update": 0}

# Dynamic Config Memory Cache
CURRENT_CONFIG = {}

from database import AsyncSessionLocal
from services.config_service import ConfigService

async def update_dynamic_config():
    """Fetch latest settings from DB to memory."""
    global CURRENT_CONFIG
    try:
        async with AsyncSessionLocal() as db:
             settings_map = await ConfigService.get_all_settings(db)
             # Flatten: {key: {value: ..., ...}} -> {key: value}
             CURRENT_CONFIG = {k: v['value'] for k, v in settings_map.items()}
             # logger.debug(f"Updated dynamic config with {len(CURRENT_CONFIG)} keys")
    except Exception as e:
        logger.error(f"Failed to update dynamic config: {e}")

def get_conf(key, default):
    """Get setting from dynamic config or fallback to default."""
    return CURRENT_CONFIG.get(key, default)

async def get_fear_and_greed_index() -> dict:
    """Fetch Fear & Greed Index with 12-hour caching."""
    global LAST_FG_DATA
    import time
    
    # Cache valid for 12 hours (index updates daily)
    if time.time() - LAST_FG_DATA["last_update"] < 43200:
        return LAST_FG_DATA

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get("https://api.alternative.me/fng/?limit=1", timeout=5.0)
            if resp.status_code == 200:
                data = resp.json()['data'][0]
                LAST_FG_DATA = {
                    "value": int(data['value']), 
                    "class": data['value_classification'],
                    "last_update": time.time()
                }
                logger.info(f"🧠 Updated Fear & Greed Index: {LAST_FG_DATA['value']} ({LAST_FG_DATA['class']})")
    except Exception as e:
        logger.warning(f"Failed to fetch Fear & Greed Index: {e}")
    
    return LAST_FG_DATA

def should_skip_symbol(symbol: str) -> tuple[bool, str]:
    """
    Check if symbol should be skipped due to low confidence history.
    Returns: (should_skip: bool, reason: str)
    """
    if symbol not in LOW_CONFIDENCE_BLACKLIST:
        return False, ""
    
    entry = LOW_CONFIDENCE_BLACKLIST[symbol]
    last_check = entry["last_check"]
    consecutive_fails = entry.get("consecutive_fails", 1)
    
    # Extended cooldown for repeated failures
    cooldown_minutes = get_conf("BLACKLIST_COOLDOWN_MINUTES", BLACKLIST_COOLDOWN_MINUTES)
    max_fails = get_conf("BLACKLIST_MAX_CONSECUTIVE_FAILS", BLACKLIST_MAX_CONSECUTIVE_FAILS)
    extended_cooldown = get_conf("BLACKLIST_EXTENDED_COOLDOWN_MINUTES", BLACKLIST_EXTENDED_COOLDOWN_MINUTES)
    
    if consecutive_fails >= max_fails:
        cooldown_minutes = extended_cooldown
    
    time_since_check = datetime.now() - last_check
    cooldown_remaining = timedelta(minutes=cooldown_minutes) - time_since_check
    
    if cooldown_remaining.total_seconds() > 0:
        minutes_left = int(cooldown_remaining.total_seconds() / 60)
        reason = f"Low confidence cooldown ({minutes_left}m left, fails: {consecutive_fails})"
        return True, reason
    
    # Cooldown expired, remove from blacklist
    del LOW_CONFIDENCE_BLACKLIST[symbol]
    return False, ""

def add_to_blacklist(symbol: str, score: float):
    """Add or update symbol in low confidence blacklist."""
    if symbol in LOW_CONFIDENCE_BLACKLIST:
        # Increment consecutive fails
        LOW_CONFIDENCE_BLACKLIST[symbol]["consecutive_fails"] += 1
        LOW_CONFIDENCE_BLACKLIST[symbol]["last_check"] = datetime.now()
        LOW_CONFIDENCE_BLACKLIST[symbol]["score"] = score
        logger.info(f"🚫 [{symbol}] Blacklist updated: {LOW_CONFIDENCE_BLACKLIST[symbol]['consecutive_fails']} consecutive fails")
    else:
        # First time failing
        LOW_CONFIDENCE_BLACKLIST[symbol] = {
            "last_check": datetime.now(),
            "score": score,
            "consecutive_fails": 1
        }
        logger.info(f"🚫 [{symbol}] Added to blacklist (score: {score*100:.0f}%)")

def remove_from_blacklist(symbol: str):
    """Remove symbol from blacklist when it passes confidence check."""
    if symbol in LOW_CONFIDENCE_BLACKLIST:
        del LOW_CONFIDENCE_BLACKLIST[symbol]
        logger.info(f"✅ [{symbol}] Removed from blacklist (confidence improved)")

# ============================================================================
# DATA FETCHING (INTERNAL)
# ============================================================================
async def fetch_top_volume_pairs(limit: int = 10) -> List[str]:
    """
    Fetches the top USDT trading pairs by 24h quote volume.
    Respects system settings for Manual Override.
    """
    try:
        from database import get_db_context
        from services.config_service import ConfigService
        
        # Check System Settings
        async with get_db_context() as db:
            mode = await ConfigService.get_setting(db, "TRADING_PAIRS_MODE", "AUTO")
            manual_pairs = await ConfigService.get_setting(db, "MANUAL_PAIRS", [])
            
            if mode == "MANUAL" and manual_pairs:
                 logger.info(f"Using Manual Pairs: {manual_pairs}")
                 return manual_pairs

    except Exception as e:
        logger.warning(f"Could not fetch settings: {e}")

    # AUTO MODE: Fetch from Binance
    url = "https://api.binance.com/api/v3/ticker/24hr"
    try:
        global LAST_ANALYSIS_STATS
        async with httpx.AsyncClient() as client:
            resp = await client.get(url)
            data = resp.json()
            
            
        usdt_pairs = [dict(s) for s in data if s['symbol'].endswith('USDT')]
        exclude = ['USDCUSDT', 'FDUSDUSDT', 'TUSDUSDT', 'USDPUSDT', 'DAIUSDT', 'BUSDUSDT', 'EURUSDT']
        filtered = [
            s for s in usdt_pairs 
            if s['symbol'] not in exclude 
            and "UP" not in s['symbol'] 
            and "DOWN" not in s['symbol']
        ]
        
        # Update Total Count Stat
        if "total_symbols" in LAST_ANALYSIS_STATS:
             LAST_ANALYSIS_STATS["total_symbols"] = len(filtered)
        
        # =====================================================================
        # PRIORITY COINS: Meme Coins & AI Projects (High Volatility Potential)
        # =====================================================================
        MEME_COINS = ['DOGE', 'SHIB', 'PEPE', 'FLOKI', 'BONK', 'WIF', 'MEME', 'BABYDOGE', 
                      'ELON', 'SHIBADOGE', 'AKITA', 'KISHU', 'SAMO', 'MYRO', 'POPCAT', 'NEIRO']
        AI_COINS = ['FET', 'AGIX', 'OCEAN', 'RNDR', 'TAO', 'ARKM', 'WLD', 'JASMY', 
                    'GRT', 'ORAI', 'NMR', 'CTXC', 'PHB', 'MDT', 'RSS3', 'GLM']
        
        def get_priority(symbol: str) -> int:
            """Lower = higher priority. Meme/AI coins get priority."""
            sym = symbol.replace('USDT', '')
            price_change = abs(float(filtered[0].get('priceChangePercent', 0))) if filtered else 0
            
            # Priority 1: Meme coins with high movement
            if sym in MEME_COINS:
                return 1
            # Priority 2: AI project coins
            if sym in AI_COINS:
                return 2
            # Priority 3: Everything else sorted by volume
            return 3
        
        # Sort: Priority first, then by volume
        sorted_pairs = sorted(filtered, key=lambda x: (get_priority(x['symbol']), -float(x['quoteVolume'])))
        top_pairs = [s['symbol'] for s in sorted_pairs[:limit]]
        
        # Log priority coins found
        meme_found = [p for p in top_pairs if p.replace('USDT', '') in MEME_COINS]
        ai_found = [p for p in top_pairs if p.replace('USDT', '') in AI_COINS]
        if meme_found:
            logger.info(f"🐕 MEME COINS: {meme_found}")
        if ai_found:
            logger.info(f"🤖 AI COINS: {ai_found}")
        
        logger.info(f"🔥 Top {limit} Active Symbols (Meme/AI Priority)")
        return top_pairs
        
    except Exception as e:
        logger.error(f"Failed to fetch active pairs: {e}")
        return DEFAULT_TRADING_PAIRS

async def fetch_candles(symbol: str, limit: int = 100) -> pd.DataFrame:
    """
    Fetches valid OHLCV data for Market Brain analysis.
    
    Priority:
    1. Try Redis history (populated by Rust executor on startup) - NO API CALL
    2. Fallback to REST API if Redis unavailable
    """
    from redis import asyncio as aioredis
    from constants import REDIS_URL
    import json
    
    # Try Redis first - historical data from Rust executor
    try:
        redis = aioredis.from_url(REDIS_URL, decode_responses=True)
        
        # Get historical klines from Redis list
        redis_key = f"klines:{symbol.upper()}:1h:history"
        klines_json = await redis.lrange(redis_key, -limit, -1)  # Get last N items
        await redis.close()
        
        if klines_json and len(klines_json) >= 50:  # Need at least 50 candles for analysis
            # Parse JSON klines
            klines = [json.loads(k) for k in klines_json]
            
            # Convert to DataFrame
            df = pd.DataFrame([{
                'time': k['open_time'],
                'open': k['open'],
                'high': k['high'],
                'low': k['low'],
                'close': k['close'],
                'volume': k['volume'],
                'close_time': k['close_time'],
                'q_vol': k.get('quote_volume', 0),
                'trades': k.get('trades', 0),
                'tb_base': 0,
                'tb_quote': 0,
                'ignore': 0
            } for k in klines])
            
            logger.debug(f"📊 Redis klines used for {symbol}: {len(df)} candles (NO API CALL)")
            return df
            
    except Exception as e:
        logger.debug(f"Redis kline lookup failed for {symbol}: {e}")
    
    # Fallback to REST API (with rate limiting)
    limiter = get_global_limiter()
    await limiter.check_analysis_request(weight=2)
    
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval=1h&limit={limit}"
    async with httpx.AsyncClient() as client:
        resp = await client.get(url)
        data = resp.json()
        
    df = pd.DataFrame(data, columns=[
        'time', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'q_vol', 'trades', 'tb_base', 'tb_quote', 'ignore'
    ])
    
    # Numeric conversion
    cols = ['open', 'high', 'low', 'close', 'volume']
    for c in cols:
        df[c] = pd.to_numeric(df[c])
        
    return df

async def fetch_candles_15m(symbol: str, limit: int = 10) -> pd.DataFrame:
    """Fetches 15-minute candles for short-term volatility check."""
    # Rate limit check (weight=2)
    limiter = get_global_limiter()
    await limiter.check_analysis_request(weight=2)
    
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval=15m&limit={limit}"
    async with httpx.AsyncClient() as client:
        resp = await client.get(url)
        data = resp.json()
        
    df = pd.DataFrame(data, columns=[
        'time', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'q_vol', 'trades', 'tb_base', 'tb_quote', 'ignore'
    ])
    
    cols = ['open', 'high', 'low', 'close', 'volume']
    for c in cols:
        df[c] = pd.to_numeric(df[c])
        
    return df

async def fetch_candles_1d(symbol: str, limit: int = 30) -> pd.DataFrame:
    """Fetches Daily candles for 1-month volatility check."""
    # Rate limit check (weight=2)
    limiter = get_global_limiter()
    await limiter.check_analysis_request(weight=2)
    
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval=1d&limit={limit}"
    async with httpx.AsyncClient() as client:
        resp = await client.get(url)
        data = resp.json()
        
    df = pd.DataFrame(data, columns=[
        'time', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'q_vol', 'trades', 'tb_base', 'tb_quote', 'ignore'
    ])
    
    cols = ['open', 'high', 'low', 'close', 'volume']
    for c in cols:
        df[c] = pd.to_numeric(df[c])
        
    return df

# ============================================================================
# AUTONOMOUS TRADING JOB
# ============================================================================
from services.analysis_engine import analysis_engine, IndicatorSignal

def _log_analysis_summary(symbol: str, score: float, filters: dict, decision: str, trade_side: str = None):
    """
    Log a single summary line for each symbol with all filter results.
    
    filters dict format:
    {
        "volatility_3h": {"passed": True, "value": "%0.82"},
        "confidence": {"passed": True, "value": "%75"},
        "market_condition": {"passed": True, "value": "TRENDING_UP"},
        "rsi": {"passed": True, "value": "55"},
        "backtest": {"passed": True, "value": "+12%"},
        "ai_sentiment": {"passed": True, "value": "BULLISH"},
        "calendar": {"passed": True, "value": "OK"},
        "trend": {"passed": True, "value": "UPTREND"}
    }
    """
    from services.admin_utils import add_analysis_log
    
    # Build summary message with all filter results
    filter_summary = []
    
    # Define filter display order and names
    filter_order = [
         ("high_vol_1m", "Vol1M"),
         ("volatility_3h", "Vol3h"),
         ("confidence", "Güven"),
        ("market_condition", "Piyasa"),
        ("rsi", "RSI"),
        ("fear_greed", "F&G"),
        ("backtest", "Backtest"),
        ("ai_sentiment", "AI"),
        ("calendar", "Takvim"),
        ("trend", "Trend")
    ]
    
    for key, name in filter_order:
        if key in filters:
            f = filters[key]
            status = "✅" if f.get("passed") else "❌"
            value = f.get("value", "?")
            filter_summary.append(f"{status}{name}:{value}")
    
    # Build message
    if decision == "YES":
        if trade_side == "SELL":
            # In Spot mode, SELL only closes existing positions, doesn't open new ones
            message = " | ".join(filter_summary) + f" → 📉 SELL (pozisyon varsa kapatır)"
            signal = f"SELL_SIGNAL"
        else:
            message = " | ".join(filter_summary) + f" → 🎯 {trade_side}"
            signal = f"YES ({trade_side})"
    else:
        # Find which filter failed
        failed_filter = None
        for key, name in filter_order:
            if key in filters and not filters[key].get("passed"):
                failed_filter = name
                break
        
        message = " | ".join(filter_summary)
        if failed_filter:
            message += f" → ⛔ {failed_filter} filtresi"
        signal = "NO"
    
    add_analysis_log(
        level="INFO",
        source="AI",
        message=message,
        symbol=symbol,
        score=score if score else 0,
        signal=signal
    )


# ============================================================================
# FUTURES AUTO BOT EXECUTION
# Requirements: 3.1, 3.3, 3.4, 3.5, 3.6
# ============================================================================
async def _execute_futures_auto_bot(
    user_email: str,
    user_data: dict,
    user_engine,
    symbol: str,
    trade_signal: OrderSide,
    current_price: Decimal,
    risk_settings: dict,
    market_cond,
    analysis_result,
    score: float,
    filters: dict = None
):
    """
    Execute Futures Auto Bot trading logic.
    
    Requirements:
    - 3.1: Start analyzing futures signals and executing leveraged trades within 2 seconds
    - 3.3: Apply configured leverage (default 125x) and set liquidation price
    - 3.4: Monitor liquidation prices and close positions before liquidation
    - 3.5: Use only 2/3 of available margin and never exceed 10 simultaneous positions
    - 3.6: Broadcast LIQUIDATION_WARNING WebSocket event when approaching liquidation
    """
    from services.paper_trading import broadcast_update
    from constants import FUTURES_DEFAULT_LEVERAGE, MIN_POSITION_PERCENT, MAX_POSITION_PERCENT, BASE_POSITION_PERCENT
    
    paper_balance = user_engine.balance
    
    # =====================================================================
    # BALANCE MANAGER INTEGRATION (Requirements: 3.5, 7.1, 7.2, 7.3, 7.4)
    # =====================================================================
    balance_manager = BalanceManager(paper_balance)
    current_position_count = len(user_engine.positions)
    
    # Check max 10 positions limit (Requirement 3.5, 7.2, 7.3)
    if current_position_count >= balance_manager.MAX_POSITIONS:
        logger.info(f"⏭️ [{symbol}] FUTURES SKIP: Max positions ({balance_manager.MAX_POSITIONS}) reached for {user_email}")
        return
    
    # Get futures position manager with default leverage
    futures_leverage = int(get_conf("FUTURES_DEFAULT_LEVERAGE", FUTURES_DEFAULT_LEVERAGE))
    futures_manager = get_futures_position_manager(futures_leverage)
    
    # Calculate position size using BalanceManager (Requirement 3.5)
    max_position_size = balance_manager.calculate_position_size(current_position_count)
    usable_balance = balance_manager.usable_balance
    
    # Position size: Dynamic based on balance (configurable from settings)
    min_pct = float(get_conf("MIN_POSITION_PERCENT", MIN_POSITION_PERCENT))
    max_pct = float(get_conf("MAX_POSITION_PERCENT", MAX_POSITION_PERCENT))
    base_pct = float(get_conf("BASE_POSITION_PERCENT", BASE_POSITION_PERCENT))
    
    min_position_pct = Decimal(str(min_pct / 100))
    max_position_pct = Decimal(str(max_pct / 100))
    base_position_pct = Decimal(str(base_pct / 100))
    
    # Calculate margin based on usable balance (2/3 of total)
    base_margin = usable_balance * base_position_pct
    min_margin = usable_balance * min_position_pct
    max_margin = usable_balance * max_position_pct
    
    # Clamp margin value
    margin_to_use = max(min_margin, min(base_margin, max_margin, max_position_size))
    
    # =====================================================================
    # DYNAMIC SIZING (Requirements: User Request Phase 8)
    # Adjust size based on Volatility and Fear & Greed
    # =====================================================================
    size_multiplier = Decimal("1.0")
    
    # 1. Volatility Impact
    if filters and "volatility_3h" in filters:
        vol_str = filters["volatility_3h"].get("value", "0").replace("%", "")
        try:
            vol_val = float(vol_str)
            if vol_val > 1.0: # High volatility (>1% in 3h)
                size_multiplier *= Decimal("0.7") # Reduce size by 30%
                logger.info(f"📉 [{symbol}] Dynamic Sizing: High Volatility ({vol_val}%) -> Size x0.7")
        except: pass
        
    # 2. Fear & Greed Impact
    fg_val = 50
    if analysis_result and hasattr(analysis_result, "metadata"):
        fg_val = analysis_result.metadata.get("fg_value", 50)
        
    if fg_val < 20: # Extreme Fear
        size_multiplier *= Decimal("0.6") # Reduce size significantly
        logger.info(f"📉 [{symbol}] Dynamic Sizing: Extreme Fear ({fg_val}) -> Size x0.6")
    elif fg_val > 80: # Extreme Greed
        size_multiplier *= Decimal("0.8") # Reduce slightly due to correction risk
        logger.info(f"📉 [{symbol}] Dynamic Sizing: Extreme Greed ({fg_val}) -> Size x0.8")
        
    margin_to_use *= size_multiplier
    
    # Validate position can be opened using BalanceManager
    can_open, error_msg = balance_manager.can_open_position(margin_to_use, current_position_count)
    if not can_open:
        logger.info(f"⏭️ [{symbol}] FUTURES SKIP: {error_msg}")
        return
    
    # Minimum Trade Amount Guard
    if margin_to_use < min_margin or margin_to_use < Decimal("1"):
        logger.info(f"⏭️ [{symbol}] FUTURES SKIP: Margin ${margin_to_use:.2f} below minimum. Balance: ${paper_balance:.2f}")
        return
    
    # Calculate quantity with leverage (Requirement 3.3)
    # Position Value = Margin * Leverage
    position_value = margin_to_use * Decimal(str(futures_leverage))
    quantity = position_value / current_price
    
    # Rounding Logic
    if quantity >= 10:
        quantity = int(quantity)
    elif quantity >= 1:
        import math
        quantity = math.floor(float(quantity) * 100) / 100.0
    else:
        q_float = float(quantity)
        import math
        quantity = math.floor(q_float * 10000) / 10000.0
        if quantity < 0.0001: quantity = 0.0001
    
    quantity = Decimal(str(quantity))
    
    # Check Existing Positions for this symbol
    symbol_positions = [(k, v) for k, v in user_engine.positions.items() if k.startswith(f"{symbol}_")]
    
    # Max 5 positions per symbol
    if len(symbol_positions) >= 5:
        logger.info(f"⏭️ [{symbol}] FUTURES: Max 5 positions per symbol reached, skipping")
        return
    
    # 1-minute cooldown between positions for same symbol
    if symbol_positions:
        from datetime import datetime, timedelta
        latest_pos = max(symbol_positions, key=lambda x: x[1].opened_at)
        time_since_last = datetime.now() - latest_pos[1].opened_at
        if time_since_last < timedelta(minutes=1):
            remaining = 60 - time_since_last.seconds
            logger.info(f"⏭️ [{symbol}] FUTURES Cooldown: {remaining}s until next position")
            return
    
    # =====================================================================
    # LIQUIDATION MONITORING (Requirement 3.4, 3.6)
    # Check existing positions for liquidation risk before opening new ones
    # =====================================================================
    for pos_key, pos in list(user_engine.positions.items()):
        if pos.leverage > 1 and pos.liquidation_price > Decimal("0"):
            # This is a futures position - check liquidation risk
            pos_current_price = user_engine.prices.get(pos.symbol, pos.current_price)
            
            risk_info = futures_manager.check_liquidation_risk(pos, pos_current_price)
            
            # Broadcast LIQUIDATION_WARNING if approaching (Requirement 3.6)
            if risk_info["is_approaching_liquidation"]:
                broadcast_update("LIQUIDATION_WARNING", {
                    "user_id": user_email,
                    "position_key": pos_key,
                    "symbol": pos.symbol,
                    "current_price": float(pos_current_price),
                    "liquidation_price": float(pos.liquidation_price),
                    "distance_pct": risk_info["distance_to_liquidation_pct"],
                    "leverage": pos.leverage,
                    "side": pos.side.value
                })
                logger.warning(f"⚠️ [{pos.symbol}] LIQUIDATION WARNING: {risk_info['distance_to_liquidation_pct']:.2f}% from liquidation!")
            
            # Close position before liquidation (Requirement 3.4)
            if risk_info["should_close"]:
                logger.warning(f"🚨 [{pos.symbol}] CLOSING POSITION TO AVOID LIQUIDATION!")
                result = user_engine._close_position(pos_key, "LIQUIDATION_PREVENTION")
                if result.get("success"):
                    broadcast_update("TRADE_EXECUTED", {
                        "user_id": user_email,
                        "trade_id": result.get("trade_id"),
                        "symbol": pos.symbol,
                        "side": "CLOSE",
                        "quantity": float(pos.quantity),
                        "entry_price": float(pos.entry_price),
                        "exit_price": float(pos_current_price),
                        "pnl": float(result.get("pnl", 0)),
                        "pnl_pct": float(result.get("pnl_pct", 0)) if result.get("pnl_pct") else 0,
                        "market_type": "FUTURES",
                        "bot_type": "AUTO",
                        "reason": "LIQUIDATION_PREVENTION"
                    })
                    await user_engine.persist()
    
    # =====================================================================
    # FUTURES POSITION EXECUTION
    # =====================================================================
    has_symbol_position = len(symbol_positions) > 0
    
    # For Futures, both BUY (LONG) and SELL (SHORT) can open new positions
    # Unlike Spot where SELL requires existing position
    
    # Calculate liquidation price (Requirement 3.3)
    liquidation_price = FuturesCalculator.calculate_liquidation_price(
        current_price, futures_leverage, trade_signal
    )
    
    sl_price = float(risk_settings['stop_loss'])
    tp_price = float(risk_settings['take_profit'])
    
    # Determine position side for logging
    position_side = "LONG" if trade_signal == OrderSide.BUY else "SHORT"
    
    logger.info(f"🚀 [{symbol}] FUTURES AUTO BOT - {position_side}: qty={quantity}, leverage={futures_leverage}x, liq={liquidation_price:.6f}")
    
    # Place the futures order
    # SLIPPAGE PROTECTION (Limit Order)
    # Buy: Price * 1.001 (0.1% max slippage)
    # Sell: Price * 0.999 (0.1% max slippage)
    limit_price = float(current_price)
    if trade_signal == OrderSide.BUY:
        limit_price = float(current_price * Decimal("1.001"))
    else:
        limit_price = float(current_price * Decimal("0.999"))

    result = user_engine.place_order(
        symbol=symbol,
        side=trade_signal.value,
        quantity=float(quantity),
        price=limit_price, # Use limit price
        order_type="LIMIT", # Changed from MARKET
        leverage=futures_leverage,
        stop_loss=sl_price,
        take_profit=tp_price,
        market_condition=market_cond.value if market_cond else None
    )
    
    if result.get("success"):
        # Update the position with correct liquidation price
        # Find the newly created position and update its liquidation price
        for pos_key, pos in user_engine.positions.items():
            if pos_key.startswith(f"{symbol}_") and pos.liquidation_price == Decimal("0"):
                pos.liquidation_price = liquidation_price
                pos.leverage = futures_leverage
                break
        
        msg = f"FUTURES AUTO BOT: {position_side} @ {current_price:.6f} | Lev: {futures_leverage}x | Liq: {liquidation_price:.6f}"
        logger.info(f"✅ [PAPER-{user_data['name']}] {msg}")
        add_analysis_log("INFO", f"Exec-{user_data['name']}", msg, symbol, analysis_result.score, f"FUTURES_{position_side}")
        
        # Broadcast TRADE_EXECUTED event (Requirement 3.6)
        broadcast_update("TRADE_EXECUTED", {
            "user_id": user_email,
            "trade_id": result.get("order_id"),
            "symbol": symbol,
            "side": trade_signal.value,
            "quantity": float(quantity),
            "entry_price": float(current_price),
            "exit_price": None,
            "pnl": None,
            "pnl_pct": None,
            "market_type": "FUTURES",
            "bot_type": "AUTO",
            "leverage": futures_leverage,
            "liquidation_price": float(liquidation_price),
            "dynamic_sizing": float(size_multiplier) if size_multiplier != 1.0 else None
        })
        
        # PERSIST STATE TO DB
        await user_engine.persist()
    else:
        logger.error(f"❌ [{symbol}] FUTURES Order failed: {result}")


async def job_autonomous_trading(redis_client: aioredis.Redis, symbol: str):
    """
    The 'Hedge Fund' logic: 
    1. Smart Analysis (Auto Indicator Selection) -> 2. AI Verification -> 3. Execution
    
    NOTE: Analysis ALWAYS runs for logging purposes.
    Trade execution is controlled per-user based on bot status.
    """
    # BLACKLIST CHECK: Skip symbols with low confidence history
    should_skip, skip_reason = should_skip_symbol(symbol)
    if should_skip:
        logger.debug(f"⏭️ [{symbol}] Skipped: {skip_reason}")
        return
    
    score = 0.0
    filters = {}  # Collect all filter results
    
    try:
        # A. DATA ACQUISITION
        df = await fetch_candles(symbol)
        if len(df) < 50:
            return
            
        current_price = Decimal(str(df['close'].iloc[-1]))
        
        # Update Paper Trading Engine for SL/TP/Liquidation (FOR ALL USERS)
        # Update Paper Trading Engine for SL/TP/Liquidation (FOR ALL USERS)
        # Using _engines instead of _users_db to avoid DB hits in loop
        for user_email, u_engine in _engines.items():
            u_engine.update_price(symbol, float(current_price))
            
        # 1.B PUBLISH MARKET TICK (Real-time update for Frontend)
        # This fixes "Stagnant Price" on Dashboard
        try:
             tick_data = {
                 "type": "MARKET_TICK",
                 "data": {
                     "symbol": symbol,
                     "price": float(current_price),
                     "price_change_pct": 0.0 # Calculated in ws_endpoint or safely ignored
                 }
             }
             await redis_client.publish(REDIS_CHANNEL_TICKS, json.dumps(tick_data))
        except Exception as e:
             logger.warning(f"Failed to publish tick for {symbol}: {e}")

        
        # B. SMART ANALYSIS ENGINE - Run FIRST to get score for logging
        analysis_result = await analysis_engine.analyze(symbol, df)
        score = analysis_result.score
        market_cond = analysis_result.market_condition
        confidence_pct = abs(score)
        
        logger.debug(f"🧠 [{symbol}] Score: {score:.2f} | Signal: {analysis_result.signal.value}")
        
        # =====================================================================
        # FILTER 0: 1-MONTH MOVEMENT CHECK (Is there activity?)
        # Purpose: Skip dead/stagnant symbols with no significant price movement
        # Toggle: ENABLE_MOVEMENT_FILTER
        # =====================================================================
        has_movement = True  # Default to pass if disabled
        enable_movement = get_conf("ENABLE_MOVEMENT_FILTER", True)
        
        if enable_movement:
            has_movement = False
            try:
                df_daily = await fetch_candles_1d(symbol, limit=30)
                if len(df_daily) >= 20:
                    df_daily['range_pct'] = (df_daily['high'] - df_daily['low']) / df_daily['open']
                    avg_daily_vol = df_daily['range_pct'].mean()
                    
                    vol_1m_thresh = get_conf("VOL_1M_THRESHOLD", 0.01)
                    if avg_daily_vol >= vol_1m_thresh:
                        has_movement = True
                        filters["movement_1m"] = {"passed": True, "value": f"%{avg_daily_vol*100:.1f}"}
                    else:
                        filters["movement_1m"] = {"passed": False, "value": f"%{avg_daily_vol*100:.1f}"}
            except Exception as e:
                filters["movement_1m"] = {"passed": False, "value": "Err"}
                logger.warning(f"Failed to check 1M movement for {symbol}: {e}")
            
            if not has_movement:
                _log_analysis_summary(symbol, score, filters, "NO", None)
                return
        else:
            filters["movement_1m"] = {"passed": True, "value": "OFF"}

        # =====================================================================
        # FILTER 1: 3-HOUR VOLATILITY
        # Toggle: ENABLE_VOLATILITY_FILTER
        # =====================================================================
        enable_volatility = get_conf("ENABLE_VOLATILITY_FILTER", True)
        
        if enable_volatility:
            try:
                price_3h_ago = float(df['close'].iloc[-4])
                current_price_float = float(current_price)
                price_change_3h = abs((current_price_float - price_3h_ago) / price_3h_ago * 100)
                
                vol_3h_thresh = get_conf("VOL_3H_THRESHOLD", 0.15)
                filter1_passed = price_change_3h >= vol_3h_thresh
                filters["volatility_3h"] = {"passed": filter1_passed, "value": f"%{price_change_3h:.2f}"}
            except Exception as e:
                filter1_passed = False
                filters["volatility_3h"] = {"passed": False, "value": "Err"}
            
            if not filter1_passed:
                _log_analysis_summary(symbol, score, filters, "NO", None)
                return
        else:
            filters["volatility_3h"] = {"passed": True, "value": "OFF"}
        
        # =====================================================================
        # FILTER 2: MINIMUM CONFIDENCE SCORE (70%)
        # Toggle: ENABLE_CONFIDENCE_FILTER
        # =====================================================================
        enable_confidence = get_conf("ENABLE_CONFIDENCE_FILTER", True)
        min_conf_thresh = get_conf("MIN_TRADE_CONFIDENCE", 0.70)
        filter2_passed = confidence_pct >= min_conf_thresh
        filters["confidence"] = {"passed": filter2_passed, "value": f"%{confidence_pct*100:.0f}"}
        
        # BLACKLIST MANAGEMENT: Track low confidence symbols
        if confidence_pct < BLACKLIST_CONFIDENCE_THRESHOLD:
            add_to_blacklist(symbol, confidence_pct)
        elif filter2_passed:
            remove_from_blacklist(symbol)
        
        if enable_confidence and not filter2_passed:
            _log_analysis_summary(symbol, score, filters, "NO", None)
            return market_cond
        
        # =====================================================================
        # FILTER 3: MARKET CONDITION (Only skip LOW_VOLATILITY)
        # Toggle: ENABLE_MARKET_CONDITION_FILTER
        # =====================================================================
        enable_market = get_conf("ENABLE_MARKET_CONDITION_FILTER", True)
        filter3_passed = market_cond != MarketCondition.LOW_VOLATILITY
        filters["market_condition"] = {"passed": filter3_passed, "value": market_cond.value[:8]}
        
        if enable_market and not filter3_passed:
            _log_analysis_summary(symbol, score, filters, "NO", None)
            return market_cond
        
        # Determine Trade Signal
        trade_signal = None
        if analysis_result.signal in [IndicatorSignal.STRONG_BUY, IndicatorSignal.BUY]:
            trade_signal = OrderSide.BUY
        elif analysis_result.signal in [IndicatorSignal.STRONG_SELL, IndicatorSignal.SELL]:
            trade_signal = OrderSide.SELL
        
        if not trade_signal:
            filters["signal"] = {"passed": False, "value": "NEUTRAL"}
            _log_analysis_summary(symbol, score, filters, "NO", None)
            return market_cond
        
        # =====================================================================
        # FILTER 4: RSI CHECK
        # Toggle: ENABLE_RSI_FILTER
        # =====================================================================
        enable_rsi = get_conf("ENABLE_RSI_FILTER", True)
        rsi_val = 50
        for i in analysis_result.indicator_results:
            if i.indicator_id == 'rsi':
                rsi_val = i.value
                break
        
        rsi_buy_min = get_conf("RSI_BUY_MIN", 15)
        rsi_buy_max = get_conf("RSI_BUY_MAX", 85)
        rsi_ok = True  # Default to pass
        
        if trade_signal == OrderSide.BUY and rsi_val < rsi_buy_min:
            rsi_ok = False
        elif trade_signal == OrderSide.BUY and rsi_val > rsi_buy_max:
            rsi_ok = False
        elif trade_signal == OrderSide.SELL and rsi_val < 30:
            rsi_ok = False
        
        filters["rsi"] = {"passed": rsi_ok, "value": f"{rsi_val:.0f}"}
        
        if enable_rsi and not rsi_ok:
            _log_analysis_summary(symbol, score, filters, "NO", trade_signal.value)
            return market_cond

        # =====================================================================
        # FILTER 4.5: FEAR & GREED INDEX CHECK & LOGIC INTEGRATION
        # Requirements: Adjust risk based on market sentiment
        # =====================================================================
        fg_data = await get_fear_and_greed_index()
        fg_val = fg_data.get("value", 50)
        
        # Logic: 
        # Extreme Fear (<20): High Risk but High Reward -> Reduce Size, Wider Stops
        # Extreme Greed (>80): High Risk of Correction -> Reduce Size, Tight Stops
        
        # Save F&G impact to analysis result for execution
        analysis_result.metadata["fg_value"] = fg_val
        
        fg_status = "NEUTRAL"
        if fg_val < 20: 
            fg_status = "EXTREME_FEAR"
            filters["fear_greed"] = {"passed": True, "value": f"{fg_val} (⬇️Size)"}
        elif fg_val > 80:
            fg_status = "EXTREME_GREED"
            filters["fear_greed"] = {"passed": True, "value": f"{fg_val} (⚠️TightTP)"}
        else:
            filters["fear_greed"] = {"passed": True, "value": f"{fg_val}"}

        # =====================================================================
        # FILTER 5: 3-MONTH BACKTEST
        # =====================================================================
        backtest_ok = True
        backtest_value = "?"
        try:
            backtest_days = get_conf("BACKTEST_DAYS", 90)
            backtest_result = await run_full_backtest(
                symbol=symbol,
                timeframe="1h",
                days=backtest_days,
                initial_capital=10000.0,
                buy_threshold=0.6,
                sell_threshold=0.4
            )
            
            if backtest_result:
                if backtest_result.total_return_pct <= 0:
                    backtest_ok = False
                    backtest_value = f"{backtest_result.total_return_pct:.0f}%"
                else:
                    # Win Rate check removed - If it is profitable, it is good enough.
                    # Trend following often has < 50% win rate but high R:R
                    backtest_value = f"+{backtest_result.total_return_pct:.0f}%"
        except Exception as e:
            backtest_value = "Err"
        
        filters["backtest"] = {"passed": backtest_ok, "value": backtest_value}
        
        # Check if filter is enabled
        enable_backtest = get_conf("ENABLE_BACKTEST_FILTER", True)
        if enable_backtest and not backtest_ok and not is_high_vol_1m:
            _log_analysis_summary(symbol, score, filters, "NO", trade_signal.value)
            return market_cond

        # =====================================================================
        # FILTER 6: AI SENTIMENT ANALYSIS (NEWS)
        # =====================================================================
        news_ok = True
        news_value = "?"
        try:
            news_ok, news_reason = await should_trade_based_on_news(symbol, trade_signal.value)
            # Extract short value from reason
            if "BULLISH" in news_reason.upper():
                news_value = "BULL"
            elif "BEARISH" in news_reason.upper():
                news_value = "BEAR"
            elif "NEUTRAL" in news_reason.upper():
                news_value = "NEU"
            else:
                news_value = "OK" if news_ok else "NO"
        except Exception as e:
            news_value = "Err"
        
        filters["ai_sentiment"] = {"passed": news_ok, "value": news_value}
        
        # Check if filter is enabled
        enable_news = get_conf("ENABLE_NEWS_FILTER", True)
        if enable_news and not news_ok and not is_high_vol_1m:
            _log_analysis_summary(symbol, score, filters, "NO", trade_signal.value)
            return market_cond

        # =====================================================================
        # FILTER 7: CALENDAR EVENTS
        # =====================================================================
        calendar_ok = True
        calendar_value = "OK"
        try:
            calendar_ok, calendar_reason = await should_trade_based_on_calendar(symbol, trade_signal.value)
            if not calendar_ok:
                calendar_value = "EVENT"
        except Exception as e:
            calendar_value = "Err"
        
        filters["calendar"] = {"passed": calendar_ok, "value": calendar_value}
        
        # Check if filter is enabled
        enable_calendar = get_conf("ENABLE_CALENDAR_FILTER", True)
        if enable_calendar and not calendar_ok:
            _log_analysis_summary(symbol, score, filters, "NO", trade_signal.value)
            return market_cond

        # =====================================================================
        # FILTER 8: MULTI-TIMEFRAME TREND (Skip for RANGING - no trend by definition)
        # =====================================================================
        trend_ok = True
        trend_value = "?"
        
        if market_cond == MarketCondition.RANGING:
            # RANGING piyasada trend analizi yapılmaz - zaten trend yok
            trend_value = "N/A"
            filters["trend"] = {"passed": True, "value": trend_value}
            logger.info(f"📊 [{symbol}] RANGING piyasa - Trend filtresi atlandı")
        else:
            try:
                trend_ok, trend_reason = await should_trade_based_on_trend(symbol, trade_signal.value)
                if "UP" in trend_reason.upper():
                    trend_value = "UP"
                elif "DOWN" in trend_reason.upper():
                    trend_value = "DOWN"
                else:
                    trend_value = "OK" if trend_ok else "MIX"
            except Exception as e:
                trend_value = "Err"
            
            filters["trend"] = {"passed": trend_ok, "value": trend_value}
            
            # Check if filter is enabled
            enable_trend = get_conf("ENABLE_TREND_FILTER", True)
            if enable_trend and not trend_ok:
                _log_analysis_summary(symbol, score, filters, "NO", trade_signal.value)
                return market_cond

        # =====================================================================
        # FILTER 9: PREDICTION ACCURACY (60-min price forecasting)
        # =====================================================================
        prediction_ok = True
        prediction_value = "?"
        try:
            from services.prediction_service import should_trade_based_on_prediction
            prediction_ok, prediction_reason = await should_trade_based_on_prediction(
                symbol, 
                trade_signal.value,
                df=df,
                current_price=float(current_price)
            )
            # Extract short value
            if "%" in prediction_reason:
                import re
                match = re.search(r'%(\d+)', prediction_reason)
                prediction_value = f"%{match.group(1)}" if match else "OK"
            else:
                prediction_value = "OK" if prediction_ok else "LOW"
        except Exception as e:
            prediction_value = "Err"
            logger.warning(f"Prediction filter error: {e}")
        
        filters["prediction"] = {"passed": prediction_ok, "value": prediction_value}
        
        # Check if filter is enabled
        enable_prediction = get_conf("ENABLE_PREDICTION_FILTER", True)
        if enable_prediction and not prediction_ok:
            _log_analysis_summary(symbol, score, filters, "NO", trade_signal.value)
            return market_cond

        # =====================================================================
        # ✅ ALL FILTERS PASSED - LOG FINAL DECISION: YES
        # =====================================================================
        _log_analysis_summary(symbol, score, filters, "YES", trade_signal.value)
        
        logger.info(f"✅ [{symbol}] PASSED ALL FILTERS | Signal: {trade_signal.value} | Conf: {confidence_pct:.2f} | RSI: {rsi_val:.1f} | Market: {market_cond.value}")

        # Refresh user database to get current bot states
        global _users_db
        _users_db = _get_active_users()
        
        if not _users_db:
            logger.debug(f"⏭️ [{symbol}] No active users with running bots")
            return analysis_result.market_condition
        
        # Execution for each user
        for user_email, user_data in _users_db.items():
            if not user_data.get("is_active") or not user_data.get("is_approved"):
                logger.debug(f"⏭️ [{symbol}] User {user_email} not active/approved")
                continue
                
            # Get User Context
            user_engine = get_paper_engine(user_email)
            is_paper = is_simulation_mode(user_email)
            
            logger.info(f"🎯 [{symbol}] Processing for user: {user_email} | Paper: {is_paper}")
            
            # --- USER SPECIFIC LOGIC START ---
            
            # D. RISK MANAGEMENT (ATR Based) - Could be per user config later
            atr_value = Decimal("0")
            for ind in analysis_result.indicator_results:
                if ind.indicator_id == "atr":
                    atr_value = Decimal(str(ind.value))
                    break
            
            if atr_value == 0:
                # Fallback ATR calc (expensive if repeated 100 times?) 
                # Doing it once outside loop would be better, but keeping logic local for now.
                # Actually let's trust analysis result or use default
                # Simplify: if logic matches global logic, we can reuse.
                # But kept here for safety.
                high = df['high']
                low = df['low']
                close = df['close']
                tr = pd.concat([high - low, abs(high - close.shift()), abs(low - close.shift())], axis=1).max(axis=1)
                atr_value = Decimal(str(tr.rolling(14).mean().iloc[-1]))

            # Dynamic Risk
            sl_mult = get_conf("DEFAULT_SL_MULTIPLIER", DEFAULT_SL_MULTIPLIER)
            tp_mult = get_conf("DEFAULT_TP_MULTIPLIER", DEFAULT_TP_MULTIPLIER)
            condition = analysis_result.market_condition
            
            if condition in [MarketCondition.TRENDING_UP, MarketCondition.TRENDING_DOWN]:
                sl_mult = get_conf("TREND_SL_MULTIPLIER", TREND_SL_MULTIPLIER)
                tp_mult = get_conf("TREND_TP_MULTIPLIER", TREND_TP_MULTIPLIER)
            elif condition == MarketCondition.HIGH_VOLATILITY:
                sl_mult = get_conf("VOLATILITY_SL_MULTIPLIER", VOLATILITY_SL_MULTIPLIER)
                tp_mult = get_conf("VOLATILITY_TP_MULTIPLIER", VOLATILITY_TP_MULTIPLIER)
            elif condition in [MarketCondition.RANGING, MarketCondition.LOW_VOLATILITY]:
                sl_mult = get_conf("RANGING_SL_MULTIPLIER", RANGING_SL_MULTIPLIER)
                tp_mult = get_conf("RANGING_TP_MULTIPLIER", RANGING_TP_MULTIPLIER)

            try:
                risk_settings = MarketBrain.calculate_dynamic_stops(
                    entry_price=current_price,
                    side=trade_signal,
                    atr=atr_value,
                    multiplier_sl=sl_mult, 
                    multiplier_tp=tp_mult  
                )
            except Exception as e:
                logger.error(f"❌ [{symbol}] Risk calculation failed: {e}")
                continue

            # E. PUBLISH ORDER / EXECUTE
            if is_paper:
                # Check market type for this user
                from routers.paper_trading import get_current_market_type
                user_market_type = get_current_market_type(user_email)
                
                # =====================================================================
                # FUTURES AUTO BOT (Requirements: 3.1, 3.3, 3.4, 3.5, 3.6)
                # =====================================================================
                if user_market_type == "FUTURES":
                    await _execute_futures_auto_bot(
                        user_email=user_email,
                        user_data=user_data,
                        user_engine=user_engine,
                        symbol=symbol,
                        trade_signal=trade_signal,
                        current_price=current_price,
                        risk_settings=risk_settings,
                        market_cond=market_cond,
                        analysis_result=analysis_result,
                        score=score,
                        filters=filters
                    )
                    continue
                
                # F. PAPER TRADING (User Specific) - SPOT AUTO BOT
                # Requirements: 1.1, 1.3, 1.6 - Spot Auto Bot with BalanceManager integration
                paper_balance = user_engine.balance
                
                # =====================================================================
                # BALANCE MANAGER INTEGRATION (Requirements: 7.1, 7.2, 7.3, 7.4)
                # - 1/3 reserve, 2/3 usable balance
                # - Max 10 positions limit
                # =====================================================================
                balance_manager = BalanceManager(paper_balance)
                current_position_count = len(user_engine.positions)
                
                # Check max 10 positions limit (Requirement 7.2, 7.3)
                if current_position_count >= balance_manager.MAX_POSITIONS:
                    logger.info(f"⏭️ [{symbol}] SKIP: Max positions ({balance_manager.MAX_POSITIONS}) reached for {user_email}")
                    continue
                
                # Calculate position size using BalanceManager (Requirement 1.6, 7.4)
                max_position_size = balance_manager.calculate_position_size(current_position_count)
                usable_balance = balance_manager.usable_balance
                
                # Position size: Dynamic based on balance (configurable from settings)
                from constants import MIN_POSITION_PERCENT, MAX_POSITION_PERCENT, BASE_POSITION_PERCENT
                
                # Read from settings, fallback to constants
                min_pct = float(get_conf("MIN_POSITION_PERCENT", MIN_POSITION_PERCENT))
                max_pct = float(get_conf("MAX_POSITION_PERCENT", MAX_POSITION_PERCENT))
                base_pct = float(get_conf("BASE_POSITION_PERCENT", BASE_POSITION_PERCENT))
                
                min_position_pct = Decimal(str(min_pct / 100))
                max_position_pct = Decimal(str(max_pct / 100))
                base_position_pct = Decimal(str(base_pct / 100))
                
                # Calculate positions based on usable balance (2/3 of total)
                base_position = usable_balance * base_position_pct
                min_position = usable_balance * min_position_pct
                max_position = usable_balance * max_position_pct
                
                # Clamp position value: respect min/max percentages AND max_position_size from BalanceManager
                position_value = max(min_position, min(base_position, max_position, max_position_size))
                
                # Validate position can be opened using BalanceManager (Requirement 2.4, 4.4)
                can_open, error_msg = balance_manager.can_open_position(position_value, current_position_count)
                if not can_open:
                    logger.info(f"⏭️ [{symbol}] SKIP: {error_msg}")
                    continue
                
                # Minimum Trade Amount Guard (Prevent negligible trades)
                if position_value < min_position or position_value < Decimal("1"):  # At least $1
                    logger.info(f"⏭️ [{symbol}] SKIP: Position value ${position_value:.2f} below minimum ({min_pct}% = ${min_position:.2f}). Balance: ${paper_balance:.2f}")
                    continue

                quantity = position_value / current_price
                
                # ... Rounding Logic ...
                if quantity >= 10:
                    quantity = int(quantity)
                elif quantity >= 1:
                    import math
                    quantity = math.floor(float(quantity) * 100) / 100.0
                else:
                    q_float = float(quantity)
                    import math
                    quantity = math.floor(q_float * 10000) / 10000.0
                    if quantity < 0.0001: quantity = 0.0001
                
                # Check Existing Positions for this symbol (max 5 per symbol, 1 min cooldown)
                symbol_positions = [(k, v) for k, v in user_engine.positions.items() if k.startswith(f"{symbol}_")]
                
                # Max 5 positions per symbol
                if len(symbol_positions) >= 5:
                    logger.info(f"⏭️ [{symbol}] Max 5 positions per symbol reached, skipping")
                    continue
                
                # 1-minute cooldown between positions for same symbol
                if symbol_positions:
                    from datetime import datetime, timedelta
                    latest_pos = max(symbol_positions, key=lambda x: x[1].opened_at)
                    time_since_last = datetime.now() - latest_pos[1].opened_at
                    if time_since_last < timedelta(minutes=1):
                        remaining = 60 - time_since_last.seconds
                        logger.info(f"⏭️ [{symbol}] Cooldown: {remaining}s until next position")
                        continue

                # Check if user has any position in this symbol (key format: SYMBOL_uuid)
                symbol_positions = [k for k in user_engine.positions.keys() if k.startswith(f"{symbol}_")]
                has_symbol_position = len(symbol_positions) > 0
                
                # Spot Guard: Only allow SELL if we have a position in this symbol
                if trade_signal.value == "SELL" and not has_symbol_position:
                    logger.info(f"⏭️ [{symbol}] SELL signal but no position (Spot Guard)")
                    # Log this as a separate entry so user knows why no trade
                    add_analysis_log(
                        "INFO", 
                        "SpotGuard", 
                        f"SELL sinyali verildi ama pozisyon yok. Spot modunda önce BUY yapmalısınız.", 
                        symbol, 
                        score, 
                        "SPOT_BLOCK"
                    )
                    continue

                # SELL Signal = Close existing position (Spot logic)
                # Requirements: 1.4 - Broadcast TRADE_EXECUTED on trade
                if trade_signal.value == "SELL" and has_symbol_position:
                    # Close ONLY PROFITABLE positions (Avoid realizing loss on signal flip)
                    total_pnl = 0.0
                    closed_count = 0
                    skipped_loss_count = 0
                    
                    # Iterate copy of list
                    for pos_key in list(symbol_positions):
                        # Calculate unrealized PnL first
                        pos = user_engine.positions.get(pos_key)
                        if not pos: continue
                        
                        current_pnl = (float(current_price) - float(pos.entry_price)) * float(pos.quantity)
                        
                        # ONLY CLOSE IF PROFITABLE (or very small loss < 0.1% due to spread)
                        if current_pnl >= 0:
                            result = user_engine._close_position(pos_key, "SPOT_AUTO_SELL_SIGNAL")
                            if result.get("success"):
                                total_pnl += float(result.get("pnl", 0))
                                closed_count += 1
                                
                                # ✅ Broadcast TRADE_EXECUTED event (Requirement 1.4)
                                # Note: _close_position already broadcasts, but we add bot_type info
                                from services.paper_trading import broadcast_update
                                broadcast_update("TRADE_EXECUTED", {
                                    "user_id": user_email,
                                    "trade_id": result.get("trade_id"),
                                    "symbol": symbol,
                                    "side": "SELL",
                                    "quantity": float(pos.quantity),
                                    "entry_price": float(pos.entry_price),
                                    "exit_price": float(current_price),
                                    "pnl": float(result.get("pnl", 0)),
                                    "pnl_pct": float(result.get("pnl_pct", 0)) if result.get("pnl_pct") else 0,
                                    "market_type": "SPOT",
                                    "bot_type": "AUTO"
                                })
                                
                                # PERSIST STATE TO DB
                                await user_engine.persist()
                        else:
                            skipped_loss_count += 1
                    
                    if closed_count > 0:
                        pnl_str = f"+{total_pnl:.2f}"
                        msg = f"📉 SPOT AUTO BOT SELL: Closed {closed_count} profitable positions | Total PnL: {pnl_str} USDT"
                        logger.info(f"💰 [PAPER-{user_data['name']}] {msg}")
                        add_analysis_log("INFO", f"Exec-{user_data['name']}", msg, symbol, analysis_result.score, "SOLD_PROFITS")
                    
                    if skipped_loss_count > 0:
                         logger.info(f"🛡️ [{symbol}] SELL signal ignored for {skipped_loss_count} positions in loss (Holding for TP/SL)")
                    
                    continue

                # BUY Signal = Place MARKET order (immediate execution)
                # Requirements: 1.1, 1.3 - Spot Auto Bot executes trades based on AI signals
                sl_price = float(risk_settings['stop_loss'])
                tp_price = float(risk_settings['take_profit'])
                
                logger.info(f"🚀 [{symbol}] SPOT AUTO BOT - MARKET BUY: qty={quantity}, SL={sl_price:.6f}, TP={tp_price:.6f}")
                
                result = user_engine.place_order(
                    symbol=symbol,
                    side=trade_signal.value,
                    quantity=float(quantity),
                    price=float(current_price),  # Use current price for MARKET
                    order_type="MARKET",  
                    leverage=1,
                    stop_loss=sl_price,
                    take_profit=tp_price,
                    market_condition=market_cond.value if market_cond else None
                )
                if result.get("success"):
                     msg = f"SPOT AUTO BOT: MARKET Order Placed @ {current_price:.6f} for {user_data['name']}"
                     logger.info(f"✅ [PAPER-{user_data['name']}] {msg}")
                     add_analysis_log("INFO", f"Exec-{user_data['name']}", msg, symbol, analysis_result.score, "BOUGHT")
                     
                     # ✅ Broadcast TRADE_EXECUTED event (Requirement 1.4)
                     from services.paper_trading import broadcast_update
                     broadcast_update("TRADE_EXECUTED", {
                         "user_id": user_email,
                         "trade_id": result.get("order_id"),
                         "symbol": symbol,
                         "side": trade_signal.value,
                         "quantity": float(quantity),
                         "entry_price": float(current_price),
                         "exit_price": None,  # Not closed yet
                         "pnl": None,
                         "pnl_pct": None,
                         "market_type": "SPOT",
                         "bot_type": "AUTO"
                     })
                     
                     # PERSIST STATE TO DB
                     await user_engine.persist()
                else:
                     logger.error(f"❌ [{symbol}] Order failed: {result}")
            
            else:
                # G. LIVE TRADING EXECUTION
                try:
                    # 1. Get User Keys
                    keys = get_user_keys(user_email)
                    if not keys:
                        logger.warning(f"🚫 [LIVE-{user_data['name']}] SKIPPING: No API keys configured")
                        continue

                    # 2. Initialize Service & Market Check
                    from routers.paper_trading import get_current_market_type
                    market_type = get_current_market_type(user_email)
                    
                    if market_type == "FUTURES":
                         from services.binance_trading import BinanceFuturesService
                         live_service = BinanceFuturesService(keys['api_key'], keys['api_secret'])
                    else:
                         live_service = BinanceTradingService(keys['api_key'], keys['api_secret'])

                    real_balance_d = await live_service.get_balance("USDT")
                    real_balance = Decimal(str(real_balance_d))

                    logger.info(f"💰 [LIVE-{user_data['name']}] Balance: ${real_balance:.2f} | Signal: {trade_signal.value}")

                    # 3. Handle SELL (Close Position)
                    # For Spot, SELL means selling the asset. We need to check if we have it.
                    if market_type == "SPOT" and trade_signal.value == "SELL":
                        # Check asset balance
                        asset_balance = await live_service.get_balance(symbol.replace("USDT", ""))
                        asset_value = asset_balance * Decimal(str(current_price))
                        
                        # Only sell if value > 10 USDT (Dust filter)
                        if asset_value > 10:
                            logger.info(f"📉 [LIVE-{user_data['name']}] SPOT SELLING {asset_balance:.4f} {symbol}")
                            await live_service.place_market_order(symbol, "SELL", quantity=asset_balance)
                            
                            add_analysis_log("INFO", f"LIVE-Exec-{user_data['name']}", f"SOLD {asset_balance:.4f} {symbol}", symbol, score, "SOLD")
                        else:
                            logger.info(f"⏭️ [LIVE-{user_data['name']}] Skip SELL: Insufficient balance (${asset_value:.2f})")
                        continue

                    # 4. Handle BUY (Position Sizing)
                    # --- CONFIGURATION ---
                    from constants import MIN_POSITION_PERCENT, MAX_POSITION_PERCENT, BASE_POSITION_PERCENT
                    
                    min_pct = float(bot_settings.get("MIN_POSITION_PERCENT", {}).get("value", MIN_POSITION_PERCENT))
                    max_pct = float(bot_settings.get("MAX_POSITION_PERCENT", {}).get("value", MAX_POSITION_PERCENT))
                    base_pct = float(bot_settings.get("BASE_POSITION_PERCENT", {}).get("value", BASE_POSITION_PERCENT))
                    
                    min_position_pct = Decimal(str(min_pct / 100))
                    max_position_pct = Decimal(str(max_pct / 100))
                    base_position_pct = Decimal(str(base_pct / 100))
                    
                    # Calculate Sizing
                    base_position = real_balance * base_position_pct
                    min_position = real_balance * min_position_pct
                    max_position = real_balance * max_position_pct
                    
                    # Clamp: Ensure we don't exceed max, but meet min
                    position_value = max(min_position, min(base_position, max_position))
                    
                    # 5. SAFETY GUARD (Hard Limit)
                    if LIVE_TRADING_SAFE_MODE and position_value > Decimal(str(SAFE_MODE_MAX_ORDER_USDT)):
                        logger.warning(f"🛡️ [LIVE-{user_data['name']}] Capping order at safety limit ${SAFE_MODE_MAX_ORDER_USDT}")
                        position_value = Decimal(str(SAFE_MODE_MAX_ORDER_USDT))
                    
                    # Check Balance Availability (Keep 5% buffer for fees/slippage just in case, though QuoteOrderQty handles it)
                    if position_value > real_balance * Decimal("0.95"):
                         position_value = real_balance * Decimal("0.95")

                    # Min Filter ($10 Binance Min)
                    if position_value < 10:
                        logger.info(f"⏭️ [LIVE-{user_data['name']}] Skip BUY: Position value ${position_value:.2f} < $10")
                        continue

                    # 6. EXECUTE ORDER (SPOT or FUTURES)
                    if market_type == "FUTURES":
                        # FUTURES EXECUTION
                        f_side = trade_signal.value # BUY or SELL
                        f_pos_side = "LONG" if f_side == "BUY" else "SHORT"
                        
                        # Calculate qty based on USDT amount
                        qty_dec = position_value / Decimal(str(current_price))
                        
                        logger.info(f"⚡ [LIVE-{user_data['name']}] FUTURES: {f_side} {qty_dec:.4f} {symbol}")
                        
                        order = await live_service.place_futures_order(
                            symbol=symbol,
                            side=f_side,
                            position_side=f_pos_side, 
                            quantity=qty_dec
                        )
                    else:
                        # SPOT BUY EXECUTION
                        logger.info(f"🚀 [LIVE-{user_data['name']}] SPOT BUYING ${position_value:.2f} of {symbol}")
                        
                        # Use Quote Order Qty (Buy X USDT worth) - Much easier for Spot
                        order = await live_service.place_market_order(
                            symbol=symbol, 
                            side="BUY", 
                            quantity=Decimal("0"), 
                            quote_order_qty=position_value
                        )
                    
                    if order and order.status == "FILLED":
                         msg = f"LIVE BUY EXECUTED: {order.executed_qty} @ {order.avg_price}"
                         add_analysis_log("INFO", f"LIVE-Exec-{user_data['name']}", msg, symbol, score, "BOUGHT")
                         
                         # 7. PLACE OCO ORDER (SL + TP)
                         try:
                             # Use pre-calculated SL/TP prices from analysis
                             # Ensure they are valid decimals
                             sl_price_oco = Decimal(str(sl_price))
                             tp_price_oco = Decimal(str(tp_price))
                             qty_oco = order.executed_qty
                             
                             logger.info(f"🛡️ [LIVE-{user_data['name']}] Placing OCO: TP={tp_price_oco}, SL={sl_price_oco}")
                             
                             oco_res = await live_service.place_oco_order(
                                 symbol=symbol,
                                 side="SELL",
                                 quantity=qty_oco,
                                 price=tp_price_oco,
                                 stop_price=sl_price_oco
                             )
                             logger.info(f"✅ [LIVE-{user_data['name']}] OCO Placed. OrderListId: {oco_res.get('orderListId')}")
                             
                         except Exception as oco_e:
                             logger.error(f"⚠️ [LIVE-{user_data['name']}] OCO Failed (Position is OPEN without protection!): {oco_e}")
                             add_analysis_log("WARN", f"LIVE-Risk-{user_data['name']}", f"OCO Failed: {oco_e}", symbol, score, "RISK_WARNING")
                    
                except Exception as e:
                    logger.error(f"❌ [LIVE-{user_data['name']}] Execution Failed: {e}")
                    import traceback
                    logger.error(traceback.format_exc())

        return analysis_result.market_condition


    except Exception as e:
        logger.error(f"[{symbol}] Autonomy Failed: {e}")
        import traceback
        logger.error(traceback.format_exc())

# Global Stats Store
LAST_ANALYSIS_STATS = {
    "total_symbols": 0,  # Total available for scan
    "scanned_symbols": 0, # Actually scanned in this cycle
    "active_symbols": 0,  # High volatility / Trending
    "last_update": None
}

async def job_strategy_cycle(redis_client: aioredis.Redis):
    """Batched execution for dynamic top pairs."""
    global LAST_ANALYSIS_STATS
    try:
        # Refresh Config
        await update_dynamic_config()
        
        # NOTE: Analysis always runs for logging purposes, even without active bots
        # Trade execution is controlled at the user level inside job_autonomous_trading
        from routers.paper_trading import is_any_bot_running, _user_bot_states
        active_users = [u for u, s in _user_bot_states.items() if s]
        
        if active_users:
            logger.info(f"🔄 Starting Analysis Cycle (Active Bots: {active_users})")
        else:
            logger.info("🔄 Starting Analysis Cycle (Observation Mode - No Active Bots)")
        
        # 1. Dynamic Symbol Selection 
        # User Request: Scan ALL, Analyze ALL
        # Setting limit to 590 to cover practically all active liquid pairs
        top_candidates = await fetch_top_volume_pairs(limit=590)
        
        # Portfolio Guard: Ensure we analyze held positions even if low volume
        # Portfolio Guard: Ensure we analyze held positions even if low volume
        from services.paper_trading import _engines
        held_positions = []
        
        # Aggregate positions from ALL active engines
        for eng in _engines.values():
            for key in eng.positions.keys():
                # Keys might be "SYMBOL" or "SYMBOL_uuid"
                sym = key.split('_')[0]
                held_positions.append(sym)
        
        # Analyze ALL selected (Merge top volume + held positions)
        detailed_analysis_targets = list(set(top_candidates + held_positions))
        
        # 2. Run Analysis on selected (With Semaphore Constraint)
        # Limit concurrency to avoid blocking the event loop or hitting rate limits
        sem = asyncio.Semaphore(50) 
        
        async def safe_analyze(sym):
            async with sem:
                return await job_autonomous_trading(redis_client, sym)

        tasks = [safe_analyze(sym) for sym in detailed_analysis_targets]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 3. Aggregate Stats
        active_count = 0
        for res in results:
            if isinstance(res, MarketCondition):
                if res in [MarketCondition.TRENDING_UP, MarketCondition.TRENDING_DOWN, MarketCondition.HIGH_VOLATILITY]:
                    active_count += 1
        
        LAST_ANALYSIS_STATS["scanned_symbols"] = len(detailed_analysis_targets)
        LAST_ANALYSIS_STATS["active_symbols"] = active_count
        LAST_ANALYSIS_STATS["last_update"] = datetime.now().isoformat()
        
    except Exception as e:
        LAST_ANALYSIS_STATS["scanned_symbols"] = len(detailed_analysis_targets)
        LAST_ANALYSIS_STATS["active_symbols"] = active_count
        LAST_ANALYSIS_STATS["last_update"] = datetime.now().isoformat()
        
        # ---------------------------------------------------------------------
        # HEDGE FUND MODE: Arbitrage Scan
        # ---------------------------------------------------------------------
        try:
             # Run Arbitrage Scan (Triangular mainly)
             from services.advanced_arbitrage import get_advanced_arbitrage, ArbitrageType
             from services.binance_trading import BinanceTradingService
             from constants import REDIS_URL, REDIS_CHANNEL_ARBITRAGE
             import json
             
             arb_engine = get_advanced_arbitrage()
             
             # Fetch all tickers for accurate triangular path
             public_service = BinanceTradingService("", "") # Public
             all_tickers = await public_service.get_all_tickers()
             
             # Convert to map: {"BTCUSDT": Decimal("..."), ...}
             price_map = {}
             for t in all_tickers:
                 try:
                     price_map[t['symbol']] = Decimal(t['price'])
                 except: pass
                 
             # Scan
             opps = await arb_engine.scan_triangular(price_map)
             
             if opps:
                 logger.info(f"💎 HEDGE FUND: Found {len(opps)} Arbitrage Opportunities!")
                 # Publish to Redis
                 await redis_client.publish(REDIS_CHANNEL_ARBITRAGE, json.dumps([o.dict() for o in opps]))
             
        except Exception as e_arb:
             logger.error(f"Arbitrage Scan Failed: {e_arb}")
             
    except Exception as e:
        logger.error(f"Cycle failed: {e}")

# ============================================================================
# SUPPORTING JOBS
# ============================================================================

async def job_update_position_prices():
    """
    Update prices for all open positions every 5 seconds.
    This ensures TP/SL triggers work for all symbols, not just analyzed ones.
    Also broadcasts price updates to frontend via Redis.
    """
    from services.paper_trading import _engines
    import httpx
    import redis.asyncio as redis_async
    
    # Collect all unique symbols from all user positions
    all_symbols = set()
    for user_email, engine in _engines.items():
        for pos_key, pos in engine.positions.items():
            all_symbols.add(pos.symbol.upper())
    
    if not all_symbols:
        return  # No open positions
    
    # Fetch current prices from Binance
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Binance requires JSON array without spaces: ["BTCUSDT","ETHUSDT"]
            symbols_list = list(all_symbols)
            symbols_param = '["' + '","'.join(symbols_list) + '"]'
            
            resp = await client.get(
                f"https://api.binance.com/api/v3/ticker/price",
                params={"symbols": symbols_param}
            )
            resp.raise_for_status()
            prices_data = resp.json()
            
            # Create price map
            price_map = {item["symbol"]: float(item["price"]) for item in prices_data}
            
            # Get Redis client for broadcasting
            redis_client = redis_async.from_url("redis://redis:6379")
            
            # Update all engines with new prices and broadcast to frontend
            for symbol, price in price_map.items():
                # Update paper trading engines (for TP/SL checks)
                for user_email, engine in _engines.items():
                    engine.update_price(symbol, price)
                
                # Broadcast to frontend via Redis
                tick_data = {
                    "type": "MARKET_TICK",
                    "data": {
                        "symbol": symbol,
                        "price": price
                    }
                }
                await redis_client.publish(REDIS_CHANNEL_TICKS, json.dumps(tick_data))
            
            await redis_client.close()
            logger.debug(f"📊 Updated & broadcast prices for {len(price_map)} position symbols")
            
    except Exception as e:
        logger.warning(f"Failed to update position prices: {e}")


async def job_health_check():
    """Logs system health stats."""
    import psutil
    cpu = psutil.cpu_percent()
    mem = psutil.virtual_memory().percent
    logger.info(f"🏥 System Health: CPU={cpu}% MEM={mem}%")
    if cpu > 90:
        await notify_risk_alert("SYSTEM_LOAD", f"Critical CPU: {cpu}%", "CRITICAL")

async def job_billing_watchdog():
    logger.info("💳 Billing Watchdog: Checking for expired subscriptions...")

async def job_daily_report():
    logger.info("📊 Generating Daily Report...")
    # Trigger report generation service here

# ============================================================================
# TASK SCHEDULER ENGINE
# ============================================================================
class Task:
    def __init__(self, name: str, interval: int, func: Callable, enabled: bool = True):
        self.name = name
        self.interval = interval
        self.func = func
        self.enabled = enabled
        self.last_run: Optional[datetime] = None
        self.next_run: Optional[datetime] = None
        self.status = "IDLE"
        self.error_count = 0
        self.last_message = ""

    def to_dict(self):
        return {
            "name": self.name,
            "interval": self.interval,
            "status": self.status,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "next_run": self.next_run.isoformat() if self.next_run else None,
            "msg": self.last_message
        }

class TaskScheduler:
    def __init__(self, redis_client: aioredis.Redis):
        self.redis = redis_client
        self.running = False
        self.tasks: Dict[str, Task] = {}
        
        # Register Core Tasks
        from constants import SCHEDULER_HEDGE_FUND_INTERVAL
        self.add_task("HEDGE_FUND_MANAGER", SCHEDULER_HEDGE_FUND_INTERVAL, lambda: job_strategy_cycle(self.redis)) # Dynamic cycle
        self.add_task("POSITION_PRICE_UPDATE", 5, job_update_position_prices)  # Update position prices every 5 seconds
        self.add_task("HEALTH_MONITOR", 300, job_health_check)
        self.add_task("BILLING_CHECK", 86400, job_billing_watchdog)
        self.add_task("DAILY_REPORT", 86400, job_daily_report)

    def add_task(self, name: str, interval: int, func: Callable):
        self.tasks[name] = Task(name, interval, func)

    async def initial_market_sync(self):
        """Subscribe to all symbols currently in active positions on startup"""
        try:
            logger.info("📡 Starting Initial Market Sync...")
            from services.paper_trading import get_paper_engine
            from database import get_db_context
            from orm import UserTable
            from sqlalchemy import select
            
            symbols_to_subscribe = set()
            
            # 1. Get all users to check their positions
            async with get_db_context() as db:
                stmt = select(UserTable)
                result = await db.execute(stmt)
                users = result.scalars().all()
            
            logger.info(f"🔍 Checking positions for {len(users)} users...")
            
            for user in users:
                # Load engine (this will load from disk/DB)
                engine = get_paper_engine(user.email)
                if engine.positions:
                    symbols_to_subscribe.update(engine.positions.keys())
            
            if not symbols_to_subscribe:
                logger.info("ℹ️ No active positions found for initial sync.")
                return

            logger.info(f"🔭 Subscribing to {len(symbols_to_subscribe)} symbols from active positions: {symbols_to_subscribe}")
            
            for symbol in symbols_to_subscribe:
                # Send SUBSCRIBE commands to Redis
                for stream_type in ["trade", "ticker"]:
                    cmd = {
                        "type": "SUBSCRIBE",
                        "symbol": symbol,
                        "stream_type": stream_type,
                        "timestamp": int(datetime.now().timestamp())
                    }
                    await self.redis.publish("COMMANDS", json.dumps(cmd))
            
            logger.info("✅ Initial Market Sync Completed")
        except Exception as e:
            logger.error(f"❌ Initial Market Sync failed: {e}")

    async def start(self):
        self.running = True
        logger.info("🚀 Autonomous Hedge Fund Scheduler Started")
        
        # Performance Initial Market Sync
        await self.initial_market_sync()
        
        while self.running:
            now = datetime.now()
            for name, task in self.tasks.items():
                if not task.enabled: continue
                
                if task.next_run is None or now >= task.next_run:
                    asyncio.create_task(self._execute(task))
                    task.next_run = now + timedelta(seconds=task.interval)
            await asyncio.sleep(0.1)  # Check every 100ms for faster response

    async def _execute(self, task: Task):
        if task.status == "RUNNING": return
        task.status = "RUNNING"
        try:
            if asyncio.iscoroutinefunction(task.func):
                await task.func()
            else:
                result = task.func()
                if asyncio.iscoroutine(result):
                    await result
            task.status = "IDLE"
            task.last_run = datetime.now()
            task.last_message = "Success"
        except Exception as e:
            logger.error(f"Task {task.name} Error: {e}")
            task.status = "ERROR"
            task.error_count += 1
            task.last_message = str(e)

    def stop(self):
        self.running = False
        logger.info("🛑 Scheduler Stopped")

    def get_status(self):
        return {"running": self.running, "tasks": {k: v.to_dict() for k, v in self.tasks.items()}}

    async def run_analysis_cycle(self):
        """Manually trigger the strategy cycle"""
        task = self.tasks.get("HEDGE_FUND_MANAGER")
        if task:
             logger.info("⚡ Logic: Manual Trigger Activated")
             await self._execute(task)
             return True
        return False

def reset_analysis_stats():
    """Reset the global analysis statistics"""
    global LAST_ANALYSIS_STATS, LOW_CONFIDENCE_BLACKLIST
    if 'LAST_ANALYSIS_STATS' in globals():
        LAST_ANALYSIS_STATS.clear()
        LAST_ANALYSIS_STATS.update({
            "total_symbols": 0,
            "scanned_symbols": 0,
            "active_symbols": 0,
            "last_update": None
        })
    
    # Also clear blacklist on reset
    LOW_CONFIDENCE_BLACKLIST.clear()
    logger.info("🔄 Analysis stats and blacklist cleared")

def get_blacklist_stats():
    """Get statistics about blacklisted symbols"""
    total_blacklisted = len(LOW_CONFIDENCE_BLACKLIST)
    
    # Count by consecutive fails
    fail_counts = {}
    for symbol, data in LOW_CONFIDENCE_BLACKLIST.items():
        fails = data.get("consecutive_fails", 1)
        fail_counts[fails] = fail_counts.get(fails, 0) + 1
    
    # Get symbols with extended cooldown (3+ fails)
    extended_cooldown = [
        {
            "symbol": symbol,
            "score": f"{data['score']*100:.0f}%",
            "fails": data["consecutive_fails"],
            "last_check": data["last_check"].isoformat()
        }
        for symbol, data in LOW_CONFIDENCE_BLACKLIST.items()
        if data.get("consecutive_fails", 1) >= BLACKLIST_MAX_CONSECUTIVE_FAILS
    ]
    
    return {
        "total_blacklisted": total_blacklisted,
        "fail_distribution": fail_counts,
        "extended_cooldown_count": len(extended_cooldown),
        "extended_cooldown_symbols": extended_cooldown[:10],  # Top 10
        "cooldown_minutes": BLACKLIST_COOLDOWN_MINUTES,
        "extended_cooldown_minutes": BLACKLIST_EXTENDED_COOLDOWN_MINUTES
    }

def clear_blacklist():
    """Manually clear the entire blacklist"""
    global LOW_CONFIDENCE_BLACKLIST
    count = len(LOW_CONFIDENCE_BLACKLIST)
    LOW_CONFIDENCE_BLACKLIST.clear()
    logger.info(f"🧹 Manually cleared blacklist ({count} items)")
    return count

async def get_analysis_logs(user_email: str = None, limit: int = 50):
    """Retrieve recent analysis logs (Newest first, from Memory + DB)"""
    from services.admin_utils import _analysis_logs
    
    # 1. Get from memory
    memory_logs = list(_analysis_logs)
    logger.info(f"📋 get_analysis_logs: Memory has {len(memory_logs)} logs")
    memory_logs.reverse()
    
    # 2. If memory log is small or empty, fetch from DB
    db_logs = []
    try:
        from database import get_db_context
        from orm import AnalysisHistoryTable
        from sqlalchemy import select, desc
        
        async with get_db_context() as db:
            stmt = select(AnalysisHistoryTable).order_by(desc(AnalysisHistoryTable.created_at)).limit(limit)
            result = await db.execute(stmt)
            for row in result.scalars():
                db_logs.append({
                    "timestamp": row.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "level": row.level,
                    "source": "AI_ENGINE", # Default source
                    "message": row.message,
                    "symbol": row.symbol,
                    "score": row.score,
                    "signal": row.signal
                })
    except Exception as e:
        logger.error(f"Failed to fetch analysis logs from DB: {e}")

    # 3. Merge and deduplicate (by timestamp/message/symbol)
    seen = set()
    merged = []
    
    for log in memory_logs + db_logs:
        key = f"{log['timestamp']}_{log['symbol']}_{log['message'][:20]}"
        if key not in seen:
            merged.append(log)
            seen.add(key)
            if len(merged) >= limit: break

    return merged


def get_ai_stats(user_email: str = None) -> dict:
    """Get AI analysis statistics for dashboard display"""
    global LAST_ANALYSIS_STATS
    
    # Get blacklist stats
    blacklist_stats = get_blacklist_stats()
    
    return {
        "total_symbols": LAST_ANALYSIS_STATS.get("total_symbols", 0),
        "scanned_symbols": LAST_ANALYSIS_STATS.get("scanned_symbols", 0),
        "active_symbols": LAST_ANALYSIS_STATS.get("active_symbols", 0),
        "yes_count": LAST_ANALYSIS_STATS.get("yes_count", 0),
        "no_count": LAST_ANALYSIS_STATS.get("no_count", 0),
        "last_scan_time": LAST_ANALYSIS_STATS.get("last_scan_time"),
        "blacklisted_count": blacklist_stats.get("total_blacklisted", 0),
        "avg_confidence": LAST_ANALYSIS_STATS.get("avg_confidence", 0),
    }


# Singleton
_scheduler: Optional[TaskScheduler] = None

def get_scheduler(redis_client=None):
    global _scheduler
    if _scheduler is None and redis_client:
        _scheduler = TaskScheduler(redis_client)
    return _scheduler

async def start_scheduler_service(redis: aioredis.Redis):
    s = get_scheduler(redis)
    await s.start()
