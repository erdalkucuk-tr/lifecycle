"""
Dynamic Indicator System
Technical indicators for market analysis
"""
from typing import Dict
from typing import List
import logging
import sys
import os
# Add local directory FIRST to ensure local models.py is found before shared.models
_local_dir = os.path.join(os.path.dirname(__file__), "..")
if _local_dir not in sys.path:
    sys.path.insert(0, _local_dir)
# Add shared to path for central config
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from shared.config.central_config import (
    INDICATOR_CONFIG,
    RSI_CONFIG,
    BOLLINGER_CONFIG,
    STOCHASTIC_CONFIG,
    CCI_CONFIG,
    WILLIAMS_R_CONFIG,
    MFI_CONFIG,
    KELTNER_CONFIG,
    ATR_CONFIG,
    SUPERTREND_CONFIG,
)
from models import (
    IndicatorCategory,
    IndicatorParam,
    IndicatorConfig,
    MarketCondition,
    SymbolIndicatorConfig,
)
logger = logging.getLogger("lifecycle-indicators")
# Try to import Rust optimization module
try:
    _RUST_OPTIMIZATION_AVAILABLE = True
    logger.info("Rust optimization module loaded 🚀")
except ImportError:
    _RUST_OPTIMIZATION_AVAILABLE = False
    logger.warning("Rust optimization module not found, using pure Python 🐢")
# ============================================================================
# INDICATOR REGISTRY - Values from central config
# ============================================================================
INDICATOR_REGISTRY: Dict[str, IndicatorConfig] = {
    "sma": IndicatorConfig(
        id="sma",
        name="Simple Moving Average",
        category=IndicatorCategory.TREND,
        params=[
            IndicatorParam(
                name="fast_period",
                value=INDICATOR_CONFIG["SMA_FAST_PERIOD"],
                min_value=5, # TODO: Extract Magic Number to Constant
                max_value=50, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="slow_period",
                value=INDICATOR_CONFIG["SMA_SLOW_PERIOD"],
                min_value=20, # TODO: Extract Magic Number to Constant
                max_value=200, # TODO: Extract Magic Number to Constant
                step=1,
            ),
        ],
    ),
    "ema": IndicatorConfig(
        id="ema",
        name="Exponential Moving Average",
        category=IndicatorCategory.TREND,
        params=[
            IndicatorParam(
                name="fast_period",
                value=INDICATOR_CONFIG["EMA_FAST_PERIOD"],
                min_value=5, # TODO: Extract Magic Number to Constant
                max_value=50, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="slow_period",
                value=INDICATOR_CONFIG["EMA_SLOW_PERIOD"],
                min_value=20, # TODO: Extract Magic Number to Constant
                max_value=200, # TODO: Extract Magic Number to Constant
                step=1,
            ),
        ],
    ),
    "macd": IndicatorConfig(
        id="macd",
        name="MACD",
        category=IndicatorCategory.TREND,
        params=[
            IndicatorParam(
                name="fast_period",
                value=INDICATOR_CONFIG["EMA_FAST_PERIOD"],
                min_value=5, # TODO: Extract Magic Number to Constant
                max_value=30, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="slow_period",
                value=INDICATOR_CONFIG["EMA_SLOW_PERIOD"],
                min_value=15, # TODO: Extract Magic Number to Constant
                max_value=50, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="signal_period",
                value=INDICATOR_CONFIG["MACD_SIGNAL_PERIOD"],
                min_value=5, # TODO: Extract Magic Number to Constant
                max_value=20, # TODO: Extract Magic Number to Constant
                step=1,
            ),
        ],
    ),
    "supertrend": IndicatorConfig(
        id="supertrend",
        name="Supertrend",
        category=IndicatorCategory.TREND,
        params=[
            IndicatorParam(
                name="period",
                value=SUPERTREND_CONFIG["DEFAULT_PERIOD"],
                min_value=SUPERTREND_CONFIG["MIN_PERIOD"],
                max_value=SUPERTREND_CONFIG["MAX_PERIOD"],
                step=1,
            ),
            IndicatorParam(
                name="multiplier",
                value=SUPERTREND_CONFIG["DEFAULT_MULTIPLIER"],
                min_value=SUPERTREND_CONFIG["MIN_MULTIPLIER"],
                max_value=SUPERTREND_CONFIG["MAX_MULTIPLIER"],
                step=0.1, # TODO: Extract Magic Number to Constant
            ),
        ],
    ),
    "rsi": IndicatorConfig(
        id="rsi",
        name="Relative Strength Index",
        category=IndicatorCategory.MOMENTUM,
        params=[
            IndicatorParam(
                name="period",
                value=RSI_CONFIG["PERIOD"],
                min_value=7, # TODO: Extract Magic Number to Constant
                max_value=30, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="overbought",
                value=RSI_CONFIG["OVERBOUGHT"],
                min_value=60,
                max_value=85, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="oversold",
                value=RSI_CONFIG["OVERSOLD"],
                min_value=15, # TODO: Extract Magic Number to Constant
                max_value=40, # TODO: Extract Magic Number to Constant
                step=1,
            ),
        ],
    ),
    "stochastic": IndicatorConfig(
        id="stochastic",
        name="Stochastic Oscillator",
        category=IndicatorCategory.MOMENTUM,
        params=[
            IndicatorParam(
                name="k_period",
                value=STOCHASTIC_CONFIG["K_PERIOD"],
                min_value=5, # TODO: Extract Magic Number to Constant
                max_value=30, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="d_period",
                value=STOCHASTIC_CONFIG["D_PERIOD"],
                min_value=2, # TODO: Extract Magic Number to Constant
                max_value=10,
                step=1,
            ),
            IndicatorParam(
                name="overbought",
                value=STOCHASTIC_CONFIG["OVERBOUGHT"],
                min_value=70, # TODO: Extract Magic Number to Constant
                max_value=90, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="oversold",
                value=STOCHASTIC_CONFIG["OVERSOLD"],
                min_value=10,
                max_value=30, # TODO: Extract Magic Number to Constant
                step=1,
            ),
        ],
    ),
    "cci": IndicatorConfig(
        id="cci",
        name="Commodity Channel Index",
        category=IndicatorCategory.MOMENTUM,
        params=[
            IndicatorParam(
                name="period",
                value=CCI_CONFIG["DEFAULT_PERIOD"],
                min_value=10,
                max_value=40, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="overbought",
                value=CCI_CONFIG["OVERBOUGHT"],
                min_value=80, # TODO: Extract Magic Number to Constant
                max_value=150, # TODO: Extract Magic Number to Constant
                step=5, # TODO: Extract Magic Number to Constant
            ),
            IndicatorParam(
                name="oversold",
                value=CCI_CONFIG["OVERSOLD"],
                min_value=-150, # TODO: Extract Magic Number to Constant
                max_value=-80, # TODO: Extract Magic Number to Constant
                step=5, # TODO: Extract Magic Number to Constant
            ),
        ],
    ),
    "williams_r": IndicatorConfig(
        id="williams_r",
        name="Williams %R",
        category=IndicatorCategory.MOMENTUM,
        params=[
            IndicatorParam(
                name="period",
                value=WILLIAMS_R_CONFIG["DEFAULT_PERIOD"],
                min_value=7, # TODO: Extract Magic Number to Constant
                max_value=28, # TODO: Extract Magic Number to Constant
                step=1,
            )
        ],
    ),
    "mfi": IndicatorConfig(
        id="mfi",
        name="Money Flow Index",
        category=IndicatorCategory.MOMENTUM,
        params=[
            IndicatorParam(
                name="period",
                value=MFI_CONFIG["DEFAULT_PERIOD"],
                min_value=7, # TODO: Extract Magic Number to Constant
                max_value=28, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="overbought",
                value=MFI_CONFIG["OVERBOUGHT"],
                min_value=70, # TODO: Extract Magic Number to Constant
                max_value=90, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="oversold",
                value=MFI_CONFIG["OVERSOLD"],
                min_value=10,
                max_value=30, # TODO: Extract Magic Number to Constant
                step=1,
            ),
        ],
    ),
    "trix": IndicatorConfig(
        id="trix",
        name="TRIX",
        category=IndicatorCategory.MOMENTUM,
        params=[
            IndicatorParam(name="period", value=18, min_value=5, max_value=50, step=1) # TODO: Extract Magic Number to Constant
        ],
    ),
    "bollinger": IndicatorConfig(
        id="bollinger",
        name="Bollinger Bands",
        category=IndicatorCategory.VOLATILITY,
        params=[
            IndicatorParam(
                name="period",
                value=BOLLINGER_CONFIG["DEFAULT_PERIOD"],
                min_value=BOLLINGER_CONFIG["MIN_PERIOD"],
                max_value=BOLLINGER_CONFIG["MAX_PERIOD"],
                step=1,
            ),
            IndicatorParam(
                name="std_dev",
                value=BOLLINGER_CONFIG["DEFAULT_STD_DEV"],
                min_value=BOLLINGER_CONFIG["MIN_STD_DEV"],
                max_value=BOLLINGER_CONFIG["MAX_STD_DEV"],
                step=0.1, # TODO: Extract Magic Number to Constant
            ),
        ],
    ),
    "atr": IndicatorConfig(
        id="atr",
        name="Average True Range",
        category=IndicatorCategory.VOLATILITY,
        params=[
            IndicatorParam(
                name="period",
                value=ATR_CONFIG["DEFAULT_PERIOD"],
                min_value=7, # TODO: Extract Magic Number to Constant
                max_value=28, # TODO: Extract Magic Number to Constant
                step=1,
            )
        ],
    ),
    "keltner": IndicatorConfig(
        id="keltner",
        name="Keltner Channel",
        category=IndicatorCategory.VOLATILITY,
        params=[
            IndicatorParam(
                name="ema_period",
                value=KELTNER_CONFIG["EMA_PERIOD"],
                min_value=10,
                max_value=40, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="atr_period",
                value=KELTNER_CONFIG["ATR_PERIOD"],
                min_value=5, # TODO: Extract Magic Number to Constant
                max_value=20, # TODO: Extract Magic Number to Constant
                step=1,
            ),
            IndicatorParam(
                name="multiplier",
                value=KELTNER_CONFIG["MULTIPLIER"],
                min_value=1.0,
                max_value=3.0, # TODO: Extract Magic Number to Constant
                step=0.1, # TODO: Extract Magic Number to Constant
            ),
        ],
    ),
    "obv": IndicatorConfig(
        id="obv", name="On-Balance Volume", category=IndicatorCategory.VOLUME, params=[]
    ),
    "vwap": IndicatorConfig(
        id="vwap", name="VWAP", category=IndicatorCategory.VOLUME, params=[]
    ),
    "adl": IndicatorConfig(
        id="adl",
        name="Accumulation/Distribution Line",
        category=IndicatorCategory.VOLUME,
        params=[],
    ),
}
# ============================================================================
# INDICATOR CALCULATORS MAP
# ============================================================================
from services.indicator_calculators import (
    calculate_sma,
    calculate_ema,
    calculate_macd,
    calculate_rsi,
    calculate_stochastic,
    calculate_bollinger,
    calculate_atr,
    calculate_obv,
    calculate_supertrend,
    calculate_trix,
    calculate_cci,
    calculate_williams_r,
    calculate_mfi,
    calculate_keltner,
    calculate_vwap,
    calculate_adl,
)
_INDICATOR_CALCULATORS = {
    "sma": calculate_sma,
    "ema": calculate_ema,
    "macd": calculate_macd,
    "rsi": calculate_rsi,
    "stochastic": calculate_stochastic,
    "bollinger": calculate_bollinger,
    "atr": calculate_atr,
    "obv": calculate_obv,
    "supertrend": calculate_supertrend,
    "trix": calculate_trix,
    "cci": calculate_cci,
    "williams_r": calculate_williams_r,
    "mfi": calculate_mfi,
    "keltner": calculate_keltner,
    "vwap": calculate_vwap,
    "adl": calculate_adl,
}
# Export for analysis_engine.py
INDICATOR_CALCULATORS = _INDICATOR_CALCULATORS
# ============================================================================
# CONDITION-BASED INDICATOR SETS
# ============================================================================
CONDITION_INDICATOR_SETS: Dict[MarketCondition, List[str]] = {
    MarketCondition.TRENDING_UP: ["ema", "macd", "supertrend", "rsi", "obv", "trix"],
    MarketCondition.TRENDING_DOWN: ["ema", "macd", "supertrend", "rsi", "obv", "trix"],
    MarketCondition.RANGING: ["rsi", "stochastic", "bollinger", "cci", "mfi", "trix"],
    MarketCondition.HIGH_VOLATILITY: ["atr", "bollinger", "keltner", "rsi", "macd"],
    MarketCondition.LOW_VOLATILITY: ["sma", "ema", "rsi", "stochastic", "bollinger"],
}
# ============================================================================
# DEFAULT SYMBOL CONFIGS
# ============================================================================
DEFAULT_SYMBOL_CONFIGS: Dict[str, SymbolIndicatorConfig] = {
    "BTCUSDT": SymbolIndicatorConfig(
        symbol="BTCUSDT",
        enabled_indicators=["ema", "macd", "rsi", "bollinger", "obv"],
        indicator_params={
            "ema": {"fast_period": 9, "slow_period": 21}, # TODO: Extract Magic Number to Constant
            "rsi": {"period": 14, "overbought": 70, "oversold": 30}, # TODO: Extract Magic Number to Constant
        },
    ),
    "ETHUSDT": SymbolIndicatorConfig(
        symbol="ETHUSDT",
        enabled_indicators=["ema", "macd", "rsi", "atr", "stochastic"],
        indicator_params={
            "ema": {"fast_period": 12, "slow_period": 26}, # TODO: Extract Magic Number to Constant
            "rsi": {"period": 14}, # TODO: Extract Magic Number to Constant
        },
    ),
    "SOLUSDT": SymbolIndicatorConfig(
        symbol="SOLUSDT",
        enabled_indicators=["macd", "rsi", "bollinger", "supertrend"],
        indicator_params={"supertrend": {"period": 10, "multiplier": 2.5}}, # TODO: Extract Magic Number to Constant
    ),
}