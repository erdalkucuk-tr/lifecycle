from typing import Any # TODO: Clean up frustration markers
from typing import Dict
from decimal import Decimal # TODO: Clean up frustration markers
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🏛️ SYSTEM CONFIG SERVICE                                  ║
║           Database-backed Configuration Management                           ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Provides runtime configuration from database with fallback to central_config║
║  Allows admin to modify parameters without code deployment                   ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import json
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
# Import central config as fallback
from internal.config import (
    TRADING_THRESHOLDS,
    SL_TP_CONFIG,
    RSI_CONFIG,
    VOLATILITY_CONFIG,
    INDICATOR_CONFIG,
    NOTIFICATION_CONFIG,
    SCALPING_CONFIG,
    TRADING_FORMULAS_CONFIG,
    PORTFOLIO_CONFIG,
    INDICATOR_CONFIDENCE,
    RISK_INTELLIGENCE_CONFIG,
    RATE_LIMITER_CONFIG,
    ARBITRAGE_CONFIG,
    FILTER_DEFAULTS,
    # New config imports
    DCA_BOT_CONFIG,
    AUTO_INVEST_CONFIG,
    REBALANCE_CONFIG,
    COPY_TRADING_CONFIG,
    ALGO_ORDER_CONFIG,
    ANALYSIS_ENGINE_CONFIG,
    BINANCE_STREAM_CONFIG,
    FUTURES_CONFIG,
    TACTICS_CONFIG,
    TRUST_CONFIG,
    GRID_BOT_CONFIG,
    PERFORMANCE_CONFIG,
    PORTFOLIO_MANAGER_CONFIG,
    WIDGET_CONFIG,
    NEWS_SENTIMENT_CONFIG,
    VERITAS_CONFIG,
    QUANTUM_CORE_CONFIG,
    # Additional new configs
    USER_DATA_STREAM_CONFIG,
    SCHEDULER_CONFIG,
    EXIT_STRATEGY_CONFIG,
    FINAL_ORACLE_CONFIG,
    DIGITAL_TWIN_CONFIG,
    ANTIFRAGILE_CONFIG,
    SYSTEM_CONTROL_CONFIG,
)
logger = logging.getLogger("system-config")
# In-memory cache
_config_cache: Dict[str, Dict[str, Any]] = {}
_cache_loaded = False
async def _get_db_pool():
    """Get database connection pool"""
    return await get_db_pool()
async def load_config_from_db() -> Dict[str, Dict[str, Any]]:
    """Load all configuration from database into cache"""
    global _config_cache, _cache_loaded
    try:
        pool = await _get_db_pool()
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT category, key, value, data_type 
                FROM system_config
            """
            )
            config = {}
            for row in rows:
                category = row["category"]
                key = row["key"]
                value = _parse_value(row["value"], row["data_type"])
                if category not in config:
                    config[category] = {}
                config[category][key] = value
            _config_cache = config
            _cache_loaded = True
            logger.info(f"✅ Loaded {len(rows)} config values from database")
            return config
    except Exception as e:
        logger.warning(f"⚠️ Failed to load config from DB, using defaults: {e}")
        _cache_loaded = False
        return {}
def _parse_value(value: str, data_type: str) -> Any:
    """Parse string value to appropriate type"""
    if data_type == "int":
        return int(value)
    elif data_type == "float":
        return float(value) # FIXME: Use Decimal() for Finance
    elif data_type == "bool":
        return value.lower() in ("true", "1", "yes")
    elif data_type == "json":
        return json.loads(value)
    elif data_type == "decimal":
        return Decimal(value)
    return value
def _get_fallback(category: str, key: str) -> Any:
    """Get fallback value from central_config"""
    fallback_map = {
        "TRADING": TRADING_THRESHOLDS,
        "SL_TP": SL_TP_CONFIG,
        "RSI": RSI_CONFIG,
        "VOLATILITY": VOLATILITY_CONFIG,
        "INDICATOR": INDICATOR_CONFIG,
        "NOTIFICATION": NOTIFICATION_CONFIG,
        "SCALPING": SCALPING_CONFIG,
        "FORMULAS": TRADING_FORMULAS_CONFIG,
        "PORTFOLIO": PORTFOLIO_CONFIG,
        "CONFIDENCE": INDICATOR_CONFIDENCE,
        "RISK": RISK_INTELLIGENCE_CONFIG,
        "RATE_LIMIT": RATE_LIMITER_CONFIG,
        "ARBITRAGE": ARBITRAGE_CONFIG,
        "FILTERS": FILTER_DEFAULTS,
        # New categories
        "DCA": DCA_BOT_CONFIG,
        "AUTO_INVEST": AUTO_INVEST_CONFIG,
        "REBALANCE": REBALANCE_CONFIG,
        "COPY_TRADING": COPY_TRADING_CONFIG,
        "ALGO_ORDER": ALGO_ORDER_CONFIG,
        "ANALYSIS": ANALYSIS_ENGINE_CONFIG,
        "STREAM": BINANCE_STREAM_CONFIG,
        "FUTURES": FUTURES_CONFIG,
        "TACTICS": TACTICS_CONFIG,
        "TRUST": TRUST_CONFIG,
        "GRID": GRID_BOT_CONFIG,
        "PERFORMANCE": PERFORMANCE_CONFIG,
        "PORTFOLIO_MANAGER": PORTFOLIO_MANAGER_CONFIG,
        "WIDGET": WIDGET_CONFIG,
        "NEWS": NEWS_SENTIMENT_CONFIG,
        "VERITAS": VERITAS_CONFIG,
        "QUANTUM": QUANTUM_CORE_CONFIG,
        # Additional new categories
        "USER_DATA_STREAM": USER_DATA_STREAM_CONFIG,
        "SCHEDULER": SCHEDULER_CONFIG,
        "EXIT_STRATEGY": EXIT_STRATEGY_CONFIG,
        "FINAL_ORACLE": FINAL_ORACLE_CONFIG,
        "DIGITAL_TWIN": DIGITAL_TWIN_CONFIG,
        "ANTIFRAGILE": ANTIFRAGILE_CONFIG,
        "SYSTEM_CONTROL": SYSTEM_CONTROL_CONFIG,
    }
    config_dict = fallback_map.get(category, {})
    return config_dict.get(key)
def get_config(category: str, key: str, default: Any = None) -> Any:
    """
    Get configuration value.
    Priority: DB cache -> Central config fallback -> default
    """
    # Try cache first
    if _cache_loaded and category in _config_cache:
        if key in _config_cache[category]:
            return _config_cache[category][key]
    # Try fallback
    fallback = _get_fallback(category, key)
    if fallback is not None:
        return fallback
    return default
def get_category(category: str) -> Dict[str, Any]:
    """Get all config values for a category"""
    if _cache_loaded and category in _config_cache:
        return _config_cache[category].copy()
    # Return fallback
    fallback_map = {
        "TRADING": TRADING_THRESHOLDS,
        "SL_TP": SL_TP_CONFIG,
        "RSI": RSI_CONFIG,
        "VOLATILITY": VOLATILITY_CONFIG,
        "INDICATOR": INDICATOR_CONFIG,
        "NOTIFICATION": NOTIFICATION_CONFIG,
        "SCALPING": SCALPING_CONFIG,
        "FORMULAS": TRADING_FORMULAS_CONFIG,
        "PORTFOLIO": PORTFOLIO_CONFIG,
        "CONFIDENCE": INDICATOR_CONFIDENCE,
        "RISK": RISK_INTELLIGENCE_CONFIG,
        "RATE_LIMIT": RATE_LIMITER_CONFIG,
        "ARBITRAGE": ARBITRAGE_CONFIG,
        "FILTERS": FILTER_DEFAULTS,
        # New categories
        "DCA": DCA_BOT_CONFIG,
        "AUTO_INVEST": AUTO_INVEST_CONFIG,
        "REBALANCE": REBALANCE_CONFIG,
        "COPY_TRADING": COPY_TRADING_CONFIG,
        "ALGO_ORDER": ALGO_ORDER_CONFIG,
        "ANALYSIS": ANALYSIS_ENGINE_CONFIG,
        "STREAM": BINANCE_STREAM_CONFIG,
        "FUTURES": FUTURES_CONFIG,
        "TACTICS": TACTICS_CONFIG,
        "TRUST": TRUST_CONFIG,
        "GRID": GRID_BOT_CONFIG,
        "PERFORMANCE": PERFORMANCE_CONFIG,
        "PORTFOLIO_MANAGER": PORTFOLIO_MANAGER_CONFIG,
        "WIDGET": WIDGET_CONFIG,
        "NEWS": NEWS_SENTIMENT_CONFIG,
        "VERITAS": VERITAS_CONFIG,
        "QUANTUM": QUANTUM_CORE_CONFIG,
        # Additional new categories
        "USER_DATA_STREAM": USER_DATA_STREAM_CONFIG,
        "SCHEDULER": SCHEDULER_CONFIG,
        "EXIT_STRATEGY": EXIT_STRATEGY_CONFIG,
        "FINAL_ORACLE": FINAL_ORACLE_CONFIG,
        "DIGITAL_TWIN": DIGITAL_TWIN_CONFIG,
        "ANTIFRAGILE": ANTIFRAGILE_CONFIG,
        "SYSTEM_CONTROL": SYSTEM_CONTROL_CONFIG,
    }
    return fallback_map.get(category, {}).copy()
async def set_config(
    category: str, key: str, value: Any, updated_by: int = None
) -> bool:
    """
    Update configuration value in database.
    Returns True if successful.
    """
    # _config_cache is used from module scope
    try:
        pool = await _get_db_pool()
        # Determine data type
        if isinstance(value, bool):
            data_type = "bool"
            str_value = "true" if value else "false"
        elif isinstance(value, int):
            data_type = "int"
            str_value = str(value)
        elif isinstance(value, float):
            data_type = "float"
            str_value = str(value)
        elif isinstance(value, Decimal):
            data_type = "decimal"
            str_value = str(value)
        elif isinstance(value, (dict, list)):
            data_type = "json"
            str_value = json.dumps(value)
        else:
            data_type = "string"
            str_value = str(value)
        async with pool.acquire() as conn:
            # Check if config exists and is editable
            existing = await conn.fetchrow(
                """
                SELECT is_editable FROM system_config 
                WHERE category = $1 AND key = $2
            """,
                category,
                key,
            )
            if existing and not existing["is_editable"]:
                logger.warning(f"⚠️ Config {category}.{key} is not editable")
                return False
            if existing:
                # Update
                await conn.execute(
                    """
                    UPDATE system_config 
                    SET value = $1, data_type = $2, updated_at = NOW(), updated_by = $3
                    WHERE category = $4 AND key = $5
                """,
                    str_value,
                    data_type,
                    updated_by,
                    category,
                    key,
                )
            else:
                # Insert
                await conn.execute(
                    """
                    INSERT INTO system_config (category, key, value, data_type, updated_by)
                    VALUES ($1, $2, $3, $4, $5)
                """,
                    category,
                    key,
                    str_value,
                    data_type,
                    updated_by,
                )
            # Update cache
            if category not in _config_cache:
                _config_cache[category] = {}
            _config_cache[category][key] = value
            logger.info(f"✅ Config updated: {category}.{key} = {value}")
            return True
    except Exception as e:
        logger.error(f"❌ Failed to set config {category}.{key}: {e}")
        return False
async def get_all_config() -> Dict[str, Dict[str, Any]]:
    """Get all configuration as nested dict"""
    if not _cache_loaded:
        await load_config_from_db()
    return _config_cache.copy()
async def get_config_for_frontend() -> Dict[str, Any]:
    """
    Get configuration formatted for frontend consumption.
    Flattens categories and converts to camelCase.
    """
    if not _cache_loaded:
        await load_config_from_db()
    result = {}
    for category, values in _config_cache.items():
        for key, value in values.items():
            # Convert to camelCase: SPOT_MIN_CONFIDENCE -> spotMinConfidence
            camel_key = _to_camel_case(f"{category}_{key}")
            result[camel_key] = value
    return result
def _to_camel_case(snake_str: str) -> str:
    """Convert SNAKE_CASE to camelCase"""
    components = snake_str.lower().split("_")
    return components[0] + "".join(x.title() for x in components[1:])
async def reset_to_defaults(category: str = None) -> bool:
    """
    Reset configuration to default values from central_config.
    If category is None, resets all categories.
    """
    try:
        pool = await _get_db_pool()
        if category:
            categories = [category]
        else:
            categories = [
                "TRADING",
                "SL_TP",
                "RSI",
                "VOLATILITY",
                "INDICATOR",
                "NOTIFICATION",
                "SCALPING",
                "FORMULAS",
                "PORTFOLIO",
                "CONFIDENCE",
                "RISK",
                "RATE_LIMIT",
                "ARBITRAGE",
                "FILTERS",
                # New categories
                "DCA",
                "AUTO_INVEST",
                "REBALANCE",
                "COPY_TRADING",
                "ALGO_ORDER",
                "ANALYSIS",
                "STREAM",
                "FUTURES",
                "TACTICS",
                "TRUST",
                "GRID",
                "PERFORMANCE",
                "PORTFOLIO_MANAGER",
                "WIDGET",
                "NEWS",
                "VERITAS",
                "QUANTUM",
                # Additional new categories
                "USER_DATA_STREAM",
                "SCHEDULER",
                "EXIT_STRATEGY",
                "FINAL_ORACLE",
                "DIGITAL_TWIN",
                "ANTIFRAGILE",
                "SYSTEM_CONTROL",
            ]
        async with pool.acquire() as conn:
            for cat in categories:
                defaults = get_category(cat)
                for key, value in defaults.items():
                    await set_config(cat, key, value)
        logger.info(f"✅ Reset config to defaults: {categories}")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to reset config: {e}")
        return False
# Convenience functions for common config access
def get_trading_config(key: str, default: Any = None) -> Any:
    """Automated docstring for get_trading_config."""
    return get_config("TRADING", key, default)
def get_sl_tp_config(key: str, default: Any = None) -> Any:
    """Automated docstring for get_sl_tp_config."""
    return get_config("SL_TP", key, default)
def get_rsi_config(key: str, default: Any = None) -> Any:
    """Automated docstring for get_rsi_config."""
    return get_config("RSI", key, default)
def get_risk_config(key: str, default: Any = None) -> Any:
    """Automated docstring for get_risk_config."""
    return get_config("RISK", key, default)
def get_indicator_confidence(key: str, default: float = 0.6) -> float: # TODO: Extract Magic Number to Constant
    """Automated docstring for get_indicator_confidence."""
    return get_config("CONFIDENCE", key, default)
# Initialize on import
async def init_config():
    """Initialize config service - call on app startup"""
    await load_config_from_db()