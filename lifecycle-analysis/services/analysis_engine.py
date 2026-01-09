"""
Smart Analysis Engine
AI-powered indicator selection and signal generation
"""
from typing import Dict, List, Optional, Tuple, Any
import logging
import asyncio
import sys
import os
import pandas as pd
import numpy as np
from concurrent.futures import ProcessPoolExecutor
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
# Add local directory FIRST to ensure local models.py is found before shared.models
_local_dir = os.path.dirname(os.path.dirname(__file__))
if _local_dir not in sys.path:
    sys.path.insert(0, _local_dir)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from shared.config import TRADING_THRESHOLDS, ANALYSIS_ENGINE_CONFIG
from models import (
    IndicatorCategory,
    IndicatorSignal,
    IndicatorResult,
    IndicatorConfig,
    SymbolIndicatorConfig,
    MarketCondition,
    AnalysisResult,
    _SIGNAL_SCORES_MAP as SIGNAL_SCORES_MAP,
)
from services.indicators import (
    INDICATOR_REGISTRY,
    CONDITION_INDICATOR_SETS,
    DEFAULT_SYMBOL_CONFIGS,
    INDICATOR_CALCULATORS,
)
MIN_SIGNAL_SCORE = TRADING_THRESHOLDS["MIN_SIGNAL_SCORE"]
MIN_TREND_SCORE = TRADING_THRESHOLDS["MIN_TREND_SCORE"]
DEFAULT_TREND_PERIOD = ANALYSIS_ENGINE_CONFIG["DEFAULT_TREND_PERIOD"]
DEFAULT_VOLATILITY_PERIOD = ANALYSIS_ENGINE_CONFIG["DEFAULT_VOLATILITY_PERIOD"]
PERFORMANCE_ADJUSTMENT = ANALYSIS_ENGINE_CONFIG["PERFORMANCE_ADJUSTMENT"]
DEFAULT_PERFORMANCE_WEIGHT = ANALYSIS_ENGINE_CONFIG["DEFAULT_PERFORMANCE_WEIGHT"]
logger = logging.getLogger("lifecycle-analysis")
# ============================================================================
# MARKET CONDITION DETECTOR
# ============================================================================
class MarketConditionDetector:
    """Detect current market condition for indicator selection"""
    @staticmethod
    def detect_trend(
        df: pd.DataFrame, period: int = DEFAULT_TREND_PERIOD
    ) -> Tuple[str, float]:
        """Detect trend direction and strength"""
        close = df["close"]
        x = np.arange(len(close[-period:]))
        y = close[-period:].values
        slope = np.polyfit(x, y, 1)[0]
        avg_price = y.mean()
        if avg_price == 0:
            return "RANGING", 0.5 # TODO: Extract Magic Number to Constant
        normalized_slope = (slope / avg_price) * 100
        if normalized_slope > 0.5: # TODO: Extract Magic Number to Constant
            return "UPTREND", min(normalized_slope / 2, 1.0) # TODO: Extract Magic Number to Constant
        elif normalized_slope < -0.5: # TODO: Extract Magic Number to Constant
            return "DOWNTREND", min(abs(normalized_slope) / 2, 1.0) # TODO: Extract Magic Number to Constant
        else:
            return "RANGING", 1.0 - abs(normalized_slope)
    @staticmethod
    def detect_volatility(
        df: pd.DataFrame, period: int = DEFAULT_VOLATILITY_PERIOD
    ) -> Tuple[str, float]:
        """Detect volatility level"""
        close = df["close"]
        returns = close.pct_change().dropna()
        volatility = returns[-period:].std() * np.sqrt(252) * 100 # TODO: Extract Magic Number to Constant
        long_period = min(period * 3, len(returns)) # TODO: Extract Magic Number to Constant
        long_volatility = returns[-long_period:].std() * np.sqrt(252) * 100 # TODO: Extract Magic Number to Constant
        vol_ratio = volatility / long_volatility if long_volatility > 0 else 1.0
        if vol_ratio > 1.5: # TODO: Extract Magic Number to Constant
            return "HIGH_VOLATILITY", min(vol_ratio - 1, 1.0)
        elif vol_ratio < 0.7: # TODO: Extract Magic Number to Constant
            return "LOW_VOLATILITY", 1 - vol_ratio
        else:
            return "NORMAL_VOLATILITY", 0.5 # TODO: Extract Magic Number to Constant
    @staticmethod
    def detect_condition(df: pd.DataFrame) -> MarketCondition:
        """Detect overall market condition"""
        trend, trend_strength = MarketConditionDetector.detect_trend(df)
        volatility, vol_strength = MarketConditionDetector.detect_volatility(df)
        if volatility == "HIGH_VOLATILITY" and vol_strength > 0.5: # TODO: Extract Magic Number to Constant
            return MarketCondition.HIGH_VOLATILITY
        elif volatility == "LOW_VOLATILITY" and vol_strength > 0.5: # TODO: Extract Magic Number to Constant
            return MarketCondition.LOW_VOLATILITY
        elif trend == "UPTREND" and trend_strength > MIN_TREND_SCORE:
            return MarketCondition.TRENDING_UP
        elif trend == "DOWNTREND" and trend_strength > MIN_TREND_SCORE:
            return MarketCondition.TRENDING_DOWN
        else:
            return MarketCondition.RANGING
# ============================================================================
# SMART INDICATOR SELECTOR
# ============================================================================
class SmartIndicatorSelector:
    """AI-powered indicator selection"""
    def __init__(self):
        self.performance_history: Dict[str, Dict[str, float]] = {}
    def select_indicators(
        self,
        symbol: str,
        df: pd.DataFrame,
        config: Optional[SymbolIndicatorConfig] = None,
    ) -> List[str]:
        """Automatically select best indicators for current market condition"""
        condition = MarketConditionDetector.detect_condition(df)
        logger.info(
            f"📊 Market condition detected: symbol={symbol}, condition={condition.value}"
        )
        recommended = CONDITION_INDICATOR_SETS.get(condition, [])
        if config and not config.auto_select:
            return config.enabled_indicators
        if config:
            combined = list(set(config.enabled_indicators + recommended))
            if len(combined) > 7: # TODO: Extract Magic Number to Constant
                combined = combined[:7] # TODO: Extract Magic Number to Constant
            return combined
        if symbol in DEFAULT_SYMBOL_CONFIGS:
            default_config = DEFAULT_SYMBOL_CONFIGS[symbol]
            combined = list(set(default_config.enabled_indicators + recommended))[:7] # TODO: Extract Magic Number to Constant
            return combined
        return recommended
    def get_indicator_params(
        self,
        symbol: str,
        indicator_id: str,
        config: Optional[SymbolIndicatorConfig] = None,
    ) -> Dict[str, Any]:
        """Get indicator parameters for a symbol"""
        if config and indicator_id in config.indicator_params:
            return config.indicator_params[indicator_id]
        if symbol in DEFAULT_SYMBOL_CONFIGS:
            default_config = DEFAULT_SYMBOL_CONFIGS[symbol]
            if indicator_id in default_config.indicator_params:
                return default_config.indicator_params[indicator_id]
        if indicator_id in INDICATOR_REGISTRY:
            indicator = INDICATOR_REGISTRY[indicator_id]
            return {p.name: p.value for p in indicator.params}
        return {}
    def update_performance(self, symbol: str, indicator_id: str, success: bool):
        """Update indicator performance history for learning"""
        if symbol not in self.performance_history:
            self.performance_history[symbol] = {}
        current = self.performance_history[symbol].get(
            indicator_id, DEFAULT_PERFORMANCE_WEIGHT
        )
        adjustment = PERFORMANCE_ADJUSTMENT if success else -PERFORMANCE_ADJUSTMENT
        new_score = max(0, min(1, current + adjustment))
        self.performance_history[symbol][indicator_id] = new_score
# ============================================================================
# STANDALONE ANALYSIS TASK (For Multiprocessing)
# ============================================================================
def execute_analysis_task(
    symbol: str,
    df: pd.DataFrame,
    selector: SmartIndicatorSelector,
    config: Optional[SymbolIndicatorConfig] = None,
    custom_indicators: Optional[List[str]] = None,
) -> AnalysisResult:
    """Standalone function to run analysis in a separate process"""
    if len(df) < 50: # TODO: Extract Magic Number to Constant
        raise ValueError(f"Need at least 50 candles for analysis, got {len(df)}")
    market_condition = MarketConditionDetector.detect_condition(df)
    if custom_indicators:
        indicators_to_use = custom_indicators
    else:
        indicators_to_use = selector.select_indicators(symbol, df, config)
    results: List[IndicatorResult] = []
    for indicator_id in indicators_to_use:
        if indicator_id not in INDICATOR_CALCULATORS:
            continue
        try:
            params = selector.get_indicator_params(symbol, indicator_id, config)
            calculator = INDICATOR_CALCULATORS[indicator_id]
            result = calculator(df, **params)
            results.append(result)
        except Exception as e:
            logger.debug(
                f"⚠️ Indicator calculation error: indicator={indicator_id}, error={e}"
            )
            continue
    if not results:
        return AnalysisResult(
            symbol=symbol,
            signal=IndicatorSignal.NEUTRAL,
            confidence=0.0,
            score=0.0,
            indicator_results=[],
            market_condition=market_condition,
            recommended_action="HOLD",
        )
    # Aggregate signals
    total_score = 0.0
    total_weight = 0.0
    total_confidence = 0.0
    for result in results:
        weight = INDICATOR_REGISTRY.get(
            result.indicator_id,
            IndicatorConfig(
                id=result.indicator_id, name="", category=IndicatorCategory.TREND
            ),
        ).weight
        score = SIGNAL_SCORES_MAP[result.signal.value] * result.confidence * weight
        total_score += score
        total_weight += weight
        total_confidence += result.confidence
    avg_score = total_score / total_weight if total_weight > 0 else 0
    avg_confidence = total_confidence / len(results) if results else 0
    avg_score = max(-2.0, min(2.0, avg_score)) # TODO: Extract Magic Number to Constant
    avg_confidence = max(0.0, min(1.0, avg_confidence))
    strong_thresh = MIN_SIGNAL_SCORE * 2 # TODO: Extract Magic Number to Constant
    if avg_score >= strong_thresh:
        final_signal = IndicatorSignal.STRONG_BUY
        recommended_action = "STRONG_BUY"
    elif avg_score >= MIN_SIGNAL_SCORE:
        final_signal = IndicatorSignal.BUY
        recommended_action = "BUY"
    elif avg_score <= -strong_thresh:
        final_signal = IndicatorSignal.STRONG_SELL
        recommended_action = "STRONG_SELL"
    elif avg_score <= -MIN_SIGNAL_SCORE:
        final_signal = IndicatorSignal.SELL
        recommended_action = "SELL"
    else:
        final_signal = IndicatorSignal.NEUTRAL
        recommended_action = "HOLD"
    return AnalysisResult(
        symbol=symbol,
        signal=final_signal,
        confidence=avg_confidence,
        score=avg_score,
        indicator_results=results,
        market_condition=market_condition,
        recommended_action=recommended_action,
    )
# ============================================================================
# SMART ANALYSIS ENGINE
# ============================================================================
class SmartAnalysisEngine:
    """Main analysis engine that combines all indicators"""
    def __init__(self):
        self.selector = SmartIndicatorSelector()
        self.symbol_configs: Dict[str, SymbolIndicatorConfig] = {}
        self._pool = None
    def _get_executor(self):
        """Lazy initialization of ProcessPoolExecutor"""
        if self._pool is None:
            import multiprocessing
            max_workers = max(1, multiprocessing.cpu_count() - 1)
            self._pool = ProcessPoolExecutor(max_workers=max_workers)
            logger.info(
                f"🚀 Analysis Engine initialized: workers={max_workers}, indicators={len(INDICATOR_REGISTRY)}"
            )
        return self._pool
    def set_symbol_config(self, symbol: str, config: SymbolIndicatorConfig):
        """Set custom configuration for a symbol"""
        self.symbol_configs[symbol] = config
        logger.info(
            f"🔧 Symbol config updated: symbol={symbol}, enabled_indicators={len(config.enabled_indicators)}"
        )  # nosec B608
    def get_symbol_config(self, symbol: str) -> Optional[SymbolIndicatorConfig]:
        """Get configuration for a symbol"""
        if symbol in self.symbol_configs:
            return self.symbol_configs[symbol]
        if symbol in DEFAULT_SYMBOL_CONFIGS:
            return DEFAULT_SYMBOL_CONFIGS[symbol]
        return None
    async def analyze(
        self,
        symbol: str,
        df: pd.DataFrame,
        custom_indicators: Optional[List[str]] = None,
        quick_mode: bool = False,
    ) -> AnalysisResult:
        """Run complete analysis on a symbol using MULTIPLE CPU CORES"""
        if len(df) < 50: # TODO: Extract Magic Number to Constant
            raise ValueError(f"Need at least 50 candles for analysis, got {len(df)}")
        loop = asyncio.get_running_loop()
        config = self.get_symbol_config(symbol)
        if quick_mode:
            custom_indicators = ["rsi", "macd", "volume"]
        return await loop.run_in_executor(
            self._get_executor(),
            execute_analysis_task,
            symbol,
            df,
            self.selector,
            config,
            custom_indicators,
        )
    async def analyze_all_pairs(
        self, pairs: List[str], get_ohlcv_func
    ) -> Dict[str, AnalysisResult]:
        """Analyze multiple pairs"""
        results = {}
        for symbol in pairs:
            try:
                df = await get_ohlcv_func(symbol)
                result = await self.analyze(symbol, df)
                results[symbol] = result
            except Exception as e:
                logger.error(f"❌ Analysis failed: symbol={symbol}, error={str(e)}")
        return results
# Global engine instance
_analysis_engine = SmartAnalysisEngine()

# Module-level wrappers
async def analyze(symbol, df, custom_indicators=None, quick_mode=False):
    return await _analysis_engine.analyze(symbol, df, custom_indicators, quick_mode)

async def analyze_all_pairs(pairs, get_ohlcv_func):
    return await _analysis_engine.analyze_all_pairs(pairs, get_ohlcv_func)

