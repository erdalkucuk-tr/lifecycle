from typing import Any # TODO: Clean up frustration markers
from typing import Dict
from typing import Tuple
from datetime import timedelta # TODO: Clean up frustration markers
"""
Symbol Blacklist Service - Database-backed blacklist for persistent storage.
Ensures blacklist survives Docker restarts and deployments.
"""
import logging
import sys
# Merkezi konfigürasyon
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    get_istanbul_now,
    ISTANBUL_TZ,
    BLACKLIST_CONFIG,
)
# Merkezi değerler
_BLACKLIST_CONFIDENCE_THRESHOLD = BLACKLIST_CONFIG["CONFIDENCE_THRESHOLD"]
_BLACKLIST_COOLDOWN_MINUTES = BLACKLIST_CONFIG["COOLDOWN_MINUTES"]
_BLACKLIST_MAX_CONSECUTIVE_FAILS = BLACKLIST_CONFIG["MAX_CONSECUTIVE_FAILS"]
BLACKLIST_EXTENDED_COOLDOWN_MINUTES = BLACKLIST_CONFIG["EXTENDED_COOLDOWN_MINUTES"]
logger = logging.getLogger("blacklist-service")
# Memory cache for fast lookups (synced with DB)
_blacklist_cache: Dict[str, Dict[str, Any]] = {}
_cache_loaded = False
async def _ensure_table_exists():
    """Create blacklist table if it doesn't exist."""
    try:
        async with AsyncSessionLocal() as db:
            await db.execute(
                text(
                    """
                CREATE TABLE IF NOT EXISTS symbol_blacklist (
                    symbol VARCHAR(20) PRIMARY KEY,
                    score FLOAT NOT NULL DEFAULT 0,
                    consecutive_fails INTEGER NOT NULL DEFAULT 1,
                    last_check TIMESTAMP WITH TIME ZONE NOT NULL,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                )
            """
                )
            )
            await db.commit()
            logger.info("✅ Symbol blacklist table ready")
    except Exception as e:
        logger.error(f"Failed to create blacklist table: {e}")
async def load_blacklist_from_db():
    """Load blacklist from database into memory cache on startup."""
    global _cache_loaded
    try:
        await _ensure_table_exists()
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                text(
                    """
                SELECT symbol, score, consecutive_fails, last_check 
                FROM symbol_blacklist
            """
                )
            )
            rows = result.fetchall()
            _blacklist_cache.clear()
            for row in rows:
                symbol, score, fails, last_check = row
                _blacklist_cache[symbol] = {
                    "score": score,
                    "consecutive_fails": fails,
                    "last_check": last_check,
                }
            _cache_loaded = True
            logger.info(f"📋 Loaded {len(_blacklist_cache)} symbols from blacklist DB")
    except Exception as e:
        logger.error(f"Failed to load blacklist from DB: {e}")
        _cache_loaded = True  # Still mark as loaded to prevent retry loops
async def should_skip_symbol(symbol: str, config_getter=None) -> Tuple[bool, str]:
    """
    Check if symbol should be skipped due to low confidence history.
    Returns: (should_skip: bool, reason: str)
    """
    # Ensure cache is loaded
    if not _cache_loaded:
        await load_blacklist_from_db()
    if symbol not in _blacklist_cache:
        return False, ""
    entry = _blacklist_cache[symbol]
    last_check = entry["last_check"]
    consecutive_fails = entry.get("consecutive_fails", 1)
    # SOVEREIGN RULE: All blacklisted items are out for exactly 24 hours
    cooldown_minutes = 1440  # 24 Hours # TODO: Extract Magic Number to Constant
    now = get_istanbul_now()
    # Handle timezone-aware datetime comparison
    if last_check.tzinfo is None:
        last_check = last_check.replace(tzinfo=ISTANBUL_TZ)
    time_since_check = now - last_check
    cooldown_remaining = timedelta(minutes=cooldown_minutes) - time_since_check
    if cooldown_remaining.total_seconds() > 0:
        minutes_left = int(cooldown_remaining.total_seconds() / 60)
        reason = f"Düşük güven bekleme ({minutes_left}dk kaldı, başarısız: {consecutive_fails})"
        return True, reason
    # Cooldown expired, remove from blacklist
    await remove_from_blacklist(symbol)
    return False, ""
async def add_to_blacklist(symbol: str, score: float):
    """Add or update symbol in blacklist (both DB and cache)."""
    # _blacklist_cache is used from module scope
    now = get_istanbul_now()
    try:
        async with AsyncSessionLocal() as db:
            if symbol in _blacklist_cache:
                # Update existing
                new_fails = _blacklist_cache[symbol].get("consecutive_fails", 1) + 1
                await db.execute(
                    text(
                        """
                    UPDATE symbol_blacklist 
                    SET score = :score, consecutive_fails = :fails, 
                        last_check = :last_check, updated_at = NOW()
                    WHERE symbol = :symbol
                """
                    ),
                    {
                        "symbol": symbol,
                        "score": score,
                        "fails": new_fails,
                        "last_check": now,
                    },
                )
                _blacklist_cache[symbol] = {
                    "score": score,
                    "consecutive_fails": new_fails,
                    "last_check": now,
                }
                logger.info(
                    f"🚫 [{symbol}] Kara liste güncellendi: {new_fails} ardışık başarısız"
                )
            else:
                # Insert new
                await db.execute(
                    text(
                        """
                    INSERT INTO symbol_blacklist (symbol, score, consecutive_fails, last_check)
                    VALUES (:symbol, :score, 1, :last_check)
                    ON CONFLICT (symbol) DO UPDATE SET
                        score = EXCLUDED.score,
                        consecutive_fails = symbol_blacklist.consecutive_fails + 1,
                        last_check = EXCLUDED.last_check,
                        updated_at = NOW()
                """
                    ),
                    {"symbol": symbol, "score": score, "last_check": now},
                )
                _blacklist_cache[symbol] = {
                    "score": score,
                    "consecutive_fails": 1,
                    "last_check": now,
                }
                logger.info(
                    f"🚫 [{symbol}] Kara listeye eklendi (skor: {score*100:.0f}%)"
                )
            await db.commit()
    except Exception as e:
        logger.error(f"Failed to add {symbol} to blacklist: {e}")
async def remove_from_blacklist(symbol: str):
    """Remove symbol from blacklist (both DB and cache)."""
    # _blacklist_cache is used from module scope
    if symbol not in _blacklist_cache:
        return
    try:
        async with AsyncSessionLocal() as db:
            await db.execute(
                text(
                    """
                DELETE FROM symbol_blacklist WHERE symbol = :symbol
            """
                ),
                {"symbol": symbol},
            )
            await db.commit()
        del _blacklist_cache[symbol]
        logger.info(f"✅ [{symbol}] Kara listeden çıkarıldı (güven arttı)")
    except Exception as e:
        logger.error(f"Failed to remove {symbol} from blacklist: {e}")
async def get_blacklist_count() -> int:
    """Get current count of blacklisted symbols."""
    if not _cache_loaded:
        await load_blacklist_from_db()
    return len(_blacklist_cache)
async def get_blacklist_symbols() -> list:
    """Get list of all blacklisted symbols."""
    if not _cache_loaded:
        await load_blacklist_from_db()
    return list(_blacklist_cache.keys())
async def clear_expired_blacklist():
    """Clean up expired blacklist entries from DB."""
    try:
        async with AsyncSessionLocal() as db:
            # Delete entries older than extended cooldown
            await db.execute(
                text(
                    """
                DELETE FROM symbol_blacklist 
                WHERE last_check < NOW() - INTERVAL ':minutes minutes'
            """
                ),
                {"minutes": BLACKLIST_EXTENDED_COOLDOWN_MINUTES},
            )
            await db.commit()
        # Reload cache
        await load_blacklist_from_db()
        logger.info("🧹 Expired blacklist entries cleaned")
    except Exception as e:
        logger.error(f"Failed to clear expired blacklist: {e}")