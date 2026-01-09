from typing import Any # TODO: Clean up frustration markers
from typing import Dict
from typing import Optional
from decimal import Decimal # TODO: Clean up frustration markers
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🧠 LIFECYCLE ANALYSIS SCHEDULER                           ║
║                    Autonomous Market Scanner & Signal Generator              ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Responsibilities:                                                           ║
║  1. Fetch market data (OHLCV) from Redis/Binance                             ║
║  2. Run technical analysis on all pairs                                      ║
║  3. Apply filters (volatility, confidence, RSI, etc.)                        ║
║  4. Publish signals to Redis for web consumption                             ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import logging
import json
import time
import os
import sys
import pandas as pd
from redis import asyncio as aioredis

# Shared configuration integration
# Add local directory FIRST to ensure local models.py is found before shared.models
_local_dir = os.path.join(os.path.dirname(__file__), "..")
if _local_dir not in sys.path:
    sys.path.insert(0, _local_dir)
# Import local models BEFORE adding shared to path
from models import IndicatorSignal
from services import market_data, analysis_engine

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from shared.config import (
    get_istanbul_now,
    REDIS_CHANNELS,
    TRADING_THRESHOLDS,
    ANALYSIS_CONFIG,
    BLACKLIST_CONFIG,
    SL_TP_CONFIG,
    RSI_CONFIG,
    VOLATILITY_CONFIG,
    DATABASE_CONFIG,
    get_redis_url,
)

async def get_redis_client():
    url = get_redis_url()
    return await aioredis.from_url(url, decode_responses=True)

_REDIS_CHANNEL_ANALYSIS_REQUEST = REDIS_CHANNELS["ANALYSIS_REQUEST"]
_REDIS_CHANNEL_ANALYSIS_RESPONSE = REDIS_CHANNELS["ANALYSIS_RESPONSE"]
REDIS_CHANNEL_SIGNALS = REDIS_CHANNELS["ANALYSIS_SIGNALS"]
REDIS_CHANNEL_LOGS = REDIS_CHANNELS["ANALYSIS_LOGS"]
MIN_SPOT_CONFIDENCE = TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"]
MIN_FUTURES_CONFIDENCE = TRADING_THRESHOLDS["FUTURES_MIN_CONFIDENCE"]
_MIN_SIGNAL_SCORE = TRADING_THRESHOLDS["MIN_SIGNAL_SCORE"]
BATCH_SIZE = ANALYSIS_CONFIG["BATCH_SIZE"]
BATCH_DELAY = ANALYSIS_CONFIG["BATCH_DELAY"]
ANALYSIS_INTERVAL = ANALYSIS_CONFIG["ANALYSIS_INTERVAL"]
TOP_PAIRS_LIMIT = ANALYSIS_CONFIG["TOP_PAIRS_LIMIT"]
LOW_CONFIDENCE_THRESHOLD = BLACKLIST_CONFIG["CONFIDENCE_THRESHOLD"]
BLACKLIST_DURATION_HOURS = BLACKLIST_CONFIG["COOLDOWN_MINUTES"] // 60
# SL/TP Config
DEFAULT_SL_PCT = Decimal(str(SL_TP_CONFIG["DEFAULT_SL_PCT"]))
DEFAULT_TP_PCT = Decimal(str(SL_TP_CONFIG["DEFAULT_TP_PCT"]))
ELITE_TP_PCT = Decimal(str(SL_TP_CONFIG["ELITE_TP_PCT"]))
# RSI Config
_RSI_BUY_MIN = RSI_CONFIG["BUY_MIN"]
_RSI_BUY_MAX = RSI_CONFIG["BUY_MAX"]
RSI_EXTREME_OVERBOUGHT = RSI_CONFIG["EXTREME_OVERBOUGHT"]
RSI_EXTREME_OVERSOLD = RSI_CONFIG["EXTREME_OVERSOLD"]
# Volatility Config
MIN_3H_CHANGE_PCT = VOLATILITY_CONFIG["MIN_3H_CHANGE_PCT"]
_CENTRAL_CONFIG_LOADED = True
logger = logging.getLogger("analysis-scheduler")
# Database connection for persistence
_db_pool = None
async def get_db_pool():
    """Get or create database connection pool"""
    global _db_pool
    if _db_pool is None:
        import asyncpg
        # Direct connection params (avoid URL parsing issues with special chars)
        _db_pool = await asyncpg.create_pool(
            host=DATABASE_CONFIG["host"],
            port=DATABASE_CONFIG["port"],
            user=DATABASE_CONFIG["user"],
            password=DATABASE_CONFIG["password"],
            database=DATABASE_CONFIG["name"],
            min_size=1,
            max_size=5, # TODO: Extract Magic Number to Constant
        )
        logger.info("✅ Analysis DB pool created")
    return _db_pool
async def save_analysis_to_db(
    signal_data: Dict, filter_str: str, decision: str, trade_side: str
):
    """Persist analysis signal to database for permanent storage"""
    try:
        pool = await get_db_pool()
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO analysis_history 
                (symbol, signal, confidence, score, market_condition, indicators, level, message, created_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, NOW())
            """,
                signal_data.get("symbol"),
                f"{decision} ({trade_side})",
                float(signal_data.get("confidence", 0)), # FIXME: Use Decimal() for Finance
                float(signal_data.get("score", 0)), # FIXME: Use Decimal() for Finance
                signal_data.get("market_condition"),
                json.dumps(signal_data.get("indicators", []), default=str),
                "INFO",
                filter_str,
            )
            logger.debug(f"💾 [{signal_data.get('symbol')}] Saved to DB")
    except Exception as e:
        logger.error(f"DB save error: {e}")
async def is_blacklisted(redis: aioredis.Redis, symbol: str) -> bool:
    """Check if symbol is blacklisted due to low confidence"""
    blacklist_key = f"blacklist:low_confidence:{symbol}"
    exists = await redis.exists(blacklist_key)
    return exists > 0
async def add_to_blacklist(redis: aioredis.Redis, symbol: str, confidence: float):
    """Add symbol to 24h blacklist for low confidence"""
    blacklist_key = f"blacklist:low_confidence:{symbol}"
    ttl_seconds = BLACKLIST_DURATION_HOURS * 3600  # 24 hours
    await redis.setex(blacklist_key, ttl_seconds, f"{confidence:.2f}")
    logger.info(
        f"🚫 [{symbol}] Blacklisted for 24h - confidence {confidence:.0%} < 70%"
    )
# ... (rest of filtering logic)
def build_filters(
    df: pd.DataFrame, analysis_result, current_price: float, fg_value: int
) -> Dict[str, Dict[str, Any]]:
    """Build filter results for logging and decision
    Uses centralized config values from shared/config/central_config.py:
    - MIN_3H_CHANGE_PCT: Minimum 3-hour price change percentage
    - RSI_EXTREME_OVERBOUGHT: RSI extreme overbought threshold
    - RSI_EXTREME_OVERSOLD: RSI extreme oversold threshold
    """
    filters = {}
    # Filter 1: 3-hour volatility (uses MIN_3H_CHANGE_PCT from central config)
    try:
        price_3h_ago = Decimal(str(df["close"].iloc[-4])) # TODO: Extract Magic Number to Constant
        price_change_3h = abs((current_price - price_3h_ago) / price_3h_ago * 100)
        vol_passed = (
            price_change_3h >= MIN_3H_CHANGE_PCT
        )  # From VOLATILITY_CONFIG["MIN_3H_CHANGE_PCT"] = 0.05
        filters["volatility_3h"] = {
            "passed": vol_passed,
            "value": f"%{price_change_3h:.2f}",
        }
    except Exception:
        filters["volatility_3h"] = {
            "passed": True,
            "value": "N/A",
        }  # Pass on error instead of fail
    # Filter 2: Confidence (uses MIN_SPOT_CONFIDENCE from central config)
    confidence = analysis_result.confidence
    conf_passed = confidence >= MIN_SPOT_CONFIDENCE
    filters["confidence"] = {"passed": conf_passed, "value": f"%{confidence*100:.0f}"}
    # Filter 3: AI Score (info only)
    ai_score_pct = (abs(analysis_result.score) / 2.0) * 100.0 # TODO: Extract Magic Number to Constant
    filters["ai_score"] = {"passed": True, "value": f"%{min(ai_score_pct, 100):.0f}"}
    # Filter 4: Market condition (RELAXED - only block extreme low volatility)
    market_cond = analysis_result.market_condition
    # Allow all conditions except extreme low volatility
    cond_passed = True  # Always pass - let confidence decide
    filters["market_condition"] = {
        "passed": cond_passed,
        "value": market_cond.value[:8], # TODO: Extract Magic Number to Constant
    }
    # Filter 5: Signal
    signal = analysis_result.signal
    if signal in [IndicatorSignal.STRONG_BUY, IndicatorSignal.BUY]:
        trade_side = "BUY"
        signal_passed = True
    elif signal in [IndicatorSignal.STRONG_SELL, IndicatorSignal.SELL]:
        trade_side = "SELL"
        signal_passed = True
    else:
        trade_side = "NEUTRAL"
        signal_passed = False
    filters["signal"] = {"passed": signal_passed, "value": trade_side}
    # Filter 6: RSI (uses RSI_EXTREME_OVERBOUGHT/OVERSOLD from central config)
    rsi_val = 50 # TODO: Extract Magic Number to Constant
    for ind in analysis_result.indicator_results:
        if ind.indicator_id == "rsi":
            rsi_val = ind.value
            break
    rsi_ok = True
    # Only block extreme RSI values (from RSI_CONFIG)
    if (
        trade_side == "BUY" and rsi_val > RSI_EXTREME_OVERBOUGHT
    ):  # From RSI_CONFIG["EXTREME_OVERBOUGHT"] = 90
        rsi_ok = False
    elif (
        trade_side == "SELL" and rsi_val < RSI_EXTREME_OVERSOLD
    ):  # From RSI_CONFIG["EXTREME_OVERSOLD"] = 10
        rsi_ok = False
    filters["rsi"] = {"passed": rsi_ok, "value": f"{rsi_val:.0f}"}
    # Filter 7: Fear & Greed
    filters["fear_greed"] = {"passed": True, "value": str(fg_value)}
    return filters
def calculate_sl_tp(
    current_price: Decimal, trade_side: str, df: pd.DataFrame, confidence: float
) -> tuple:
    """Calculate Stop Loss and Take Profit using Decimal arithmetic
    Uses centralized config values from shared/config/central_config.py:
    - DEFAULT_SL_PCT: Default stop loss percentage
    - DEFAULT_TP_PCT: Default take profit percentage
    - ELITE_TP_PCT: Elite mode (95%+ confidence) take profit percentage
    """
    # Ensure current_price is Decimal
    if not isinstance(current_price, Decimal):
        current_price = Decimal(str(current_price))
    # ATR calculation removed as it was unused and mixing types
    # Use centralized config values (imported at top of file)
    sl_mult = DEFAULT_SL_PCT  # From SL_TP_CONFIG["DEFAULT_SL_PCT"] = 30.0
    tp_mult = DEFAULT_TP_PCT  # From SL_TP_CONFIG["DEFAULT_TP_PCT"] = 0.5
    # Elite mode: FUTURES_MIN_CONFIDENCE+ -> 3% TP (from ELITE_TP_PCT)
    if confidence >= MIN_FUTURES_CONFIDENCE:
        tp_mult = ELITE_TP_PCT  # From SL_TP_CONFIG["ELITE_TP_PCT"] = 3.0
    one = Decimal("1")
    hundred = Decimal("100")
    if trade_side == "BUY":
        sl_price = current_price * (one - sl_mult / hundred)
        tp_price = current_price * (one + tp_mult / hundred)
    else:
        # SELL / SHORT
        sl_price = current_price * (one + sl_mult / hundred)
        tp_price = current_price * (one - tp_mult / hundred)
    return sl_price, tp_price
async def analyze_symbol( # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (109 lines). Extract helper functions from analyze_symbol()
# TODO: Refactor - Function too long (108 lines). Extract helper functions from analyze_symbol()
# TODO: Refactor - Function too long (107 lines). Extract helper functions from analyze_symbol()
# TODO: Refactor - Function too long (106 lines). Extract helper functions from analyze_symbol()
# TODO: Refactor - Function too long (105 lines). Extract helper functions from analyze_symbol()
# TODO: Refactor - Function too long (104 lines). Extract helper functions from analyze_symbol()
    redis: aioredis.Redis, symbol: str, fg_value: int
) -> Optional[Dict]:
    """Analyze a single symbol and publish signal"""
    try:
        # 🛡️ Check blacklist first (24h ban for <70% confidence)
        if await is_blacklisted(redis, symbol):
            logger.debug(f"⏭️ [{symbol}] Skipped - blacklisted (low confidence)")
            return None
        # Fetch candles
        df = await market_data.fetch_candles(symbol, "1h", 100)
        if len(df) < 50: # TODO: Extract Magic Number to Constant
            logger.debug(f"[{symbol}] Insufficient data: {len(df)} candles")
            return None
        current_price = Decimal(str(df["close"].iloc[-1]))
        # Run analysis
        result = await analysis_engine.analyze(symbol, df)
        # 🛡️ LOW CONFIDENCE BLACKLIST: <70% → 24h ban
        if result.confidence < LOW_CONFIDENCE_THRESHOLD:
            await add_to_blacklist(redis, symbol, result.confidence)
            return None
        # Build filters
        filters = build_filters(df, result, current_price, fg_value)
        # Check CRITICAL filters only (signal + confidence)
        # Relaxed: Only require signal direction and minimum confidence
        critical_passed = (
            filters["signal"]["passed"] and filters["confidence"]["passed"]
        )
        # all_passed is for logging only now
        all_passed = all(f.get("passed", False) for f in filters.values())
        # Determine trade side
        trade_side = filters["signal"]["value"]
        # Calculate SL/TP
        sl_price, tp_price = calculate_sl_tp(
            current_price, trade_side, df, result.confidence
        )
        # Build signal payload
        signal_data = {
            "symbol": symbol,
            "timestamp": get_istanbul_now().isoformat(),
            "price": current_price,
            "signal": result.signal.value,
            "trade_side": trade_side,
            "confidence": result.confidence,
            "score": result.score,
            "market_condition": result.market_condition.value,
            "filters": filters,
            "all_passed": all_passed,
            "is_futures_eligible": result.confidence >= MIN_FUTURES_CONFIDENCE,
            "stop_loss": sl_price,
            "take_profit": tp_price,
            "indicators": [
                {
                    "id": ind.indicator_id,
                    "signal": ind.signal.value,
                    "value": ind.value,
                    "confidence": ind.confidence,
                }
                for ind in result.indicator_results
            ],
        }
        # Only process if confidence >= 75%
        if result.confidence < MIN_SPOT_CONFIDENCE:
            logger.debug(
                f"⏭️ [{symbol}] Skipped - confidence {result.confidence:.0%} < 75%"
            )
            return None
        # Publish to Redis
        await redis.publish(REDIS_CHANNEL_SIGNALS, json.dumps(signal_data, default=str))
        # Store latest signal for symbol
        await redis.hset(
            "analysis:latest", symbol, json.dumps(signal_data, default=str)
        )
        # Log
        decision = "YES" if all_passed else "NO"
        filter_str = " | ".join(
            [
                f"{'✅' if f['passed'] else '❌'}{k}:{f['value']}"
                for k, f in filters.items()
            ]
        )
        logger.info(f"📊 [{symbol}] {decision} | {filter_str}")
        # Publish log (only for >= 75% confidence)
        log_data = {
            "level": "INFO",
            "source": "AI",
            "symbol": symbol,
            "message": filter_str,
            "score": result.confidence,
            "signal": f"{decision} ({trade_side})",
            "timestamp": get_istanbul_now().isoformat(),
        }
        await redis.publish(REDIS_CHANNEL_LOGS, json.dumps(log_data, default=str))
        # Store log in history (for GET_AI_LOGS command)
        await redis.lpush("analysis:logs:history", json.dumps(log_data, default=str))
        await redis.ltrim("analysis:logs:history", 0, 499)  # Keep last 500 logs # TODO: Extract Magic Number to Constant
        # 💾 PERSIST TO DATABASE - Sayfa yenilendiğinde loglar kaybolmasın
        try:
            await save_analysis_to_db(signal_data, filter_str, decision, trade_side)
        except Exception as db_err:
            logger.warning(f"[{symbol}] DB persist failed (non-critical): {db_err}")
        return signal_data if critical_passed else None
    except Exception as e:
        logger.error(f"[{symbol}] Analysis failed: {e}")
        return None
async def run_analysis_cycle(redis: aioredis.Redis):
    """Run one complete analysis cycle"""
    start_time = time.time()
    # Get Fear & Greed
    fg_data = await market_data.get_fear_and_greed()
    fg_value = fg_data.get("value", 50) # TODO: Extract Magic Number to Constant
    # Get top pairs
    pairs = await market_data.fetch_top_pairs(limit=TOP_PAIRS_LIMIT)
    logger.info(f"🔍 Starting analysis cycle: {len(pairs)} pairs")
    # Process in batches
    signals_found = 0
    for i in range(0, len(pairs), BATCH_SIZE):
        batch = pairs[i : i + BATCH_SIZE]
        # Analyze batch concurrently
        tasks = [analyze_symbol(redis, symbol, fg_value) for symbol in batch]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        # Count successful signals
        for result in results:
            if result and not isinstance(result, Exception):
                signals_found += 1
        # Delay between batches
        if i + BATCH_SIZE < len(pairs):
            await asyncio.sleep(BATCH_DELAY)
    elapsed = time.time() - start_time
    logger.info(
        f"✅ Cycle complete: {len(pairs)} pairs, {signals_found} signals, {elapsed:.1f}s"
    )
    # Publish cycle stats
    stats = {
        "total_pairs": len(pairs),
        "signals_found": signals_found,
        "elapsed_seconds": elapsed,
        "timestamp": get_istanbul_now().isoformat(),
    }
    await redis.set("analysis:stats", json.dumps(stats))
async def scheduler_loop():
    """Main scheduler loop"""
    redis = await get_redis_client()
    logger.info(f"🚀 Analysis Scheduler started (interval: {ANALYSIS_INTERVAL}s)")
    while True:
        try:
            await run_analysis_cycle(redis)
        except Exception as e:
            logger.error(f"Cycle error: {e}")
        await asyncio.sleep(ANALYSIS_INTERVAL)
def start_scheduler():
    """Start the scheduler in background"""
    asyncio.create_task(scheduler_loop())