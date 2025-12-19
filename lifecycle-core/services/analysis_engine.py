"""
Smart Analysis Engine
AI-powered indicator selection and signal generation
"""
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import logging
import json
import asyncio

from models import (
    IndicatorCategory, IndicatorSignal, IndicatorResult, IndicatorConfig,
    SymbolIndicatorConfig, MarketCondition
)
from .indicators import (
    INDICATOR_REGISTRY, CONDITION_INDICATOR_SETS, 
    DEFAULT_SYMBOL_CONFIGS, INDICATOR_CALCULATORS
)

logger = logging.getLogger("lifecycle-analysis")

# -------------------------------------------------------------------------
# SIGNAL WEIGHTS
# -------------------------------------------------------------------------

SIGNAL_SCORES = {
    IndicatorSignal.STRONG_BUY: 2.0,
    IndicatorSignal.BUY: 1.0,
    IndicatorSignal.NEUTRAL: 0.0,
    IndicatorSignal.SELL: -1.0,
    IndicatorSignal.STRONG_SELL: -2.0,
}

# -------------------------------------------------------------------------
# MARKET CONDITION DETECTOR
# -------------------------------------------------------------------------

class MarketConditionDetector:
    """Detect current market condition for indicator selection"""
    
    @staticmethod
    def detect_trend(df: pd.DataFrame, period: int = 20) -> Tuple[str, float]:
        """Detect trend direction and strength"""
        close = df['close']
        
        # Linear regression slope
        x = np.arange(len(close[-period:]))
        y = close[-period:].values
        slope = np.polyfit(x, y, 1)[0]
        
        # Normalize slope
        avg_price = y.mean()
        normalized_slope = (slope / avg_price) * 100  # Percentage change per bar
        
        if normalized_slope > 0.5:
            return "UPTREND", min(normalized_slope / 2, 1.0)
        elif normalized_slope < -0.5:
            return "DOWNTREND", min(abs(normalized_slope) / 2, 1.0)
        else:
            return "RANGING", 1.0 - abs(normalized_slope)
    
    @staticmethod
    def detect_volatility(df: pd.DataFrame, period: int = 20) -> Tuple[str, float]:
        """Detect volatility level"""
        close = df['close']
        
        # Historical volatility
        returns = close.pct_change().dropna()
        volatility = returns[-period:].std() * np.sqrt(252) * 100  # Annualized
        
        # Compare to longer term
        long_volatility = returns[-period*3:].std() * np.sqrt(252) * 100
        
        vol_ratio = volatility / long_volatility if long_volatility > 0 else 1.0
        
        if vol_ratio > 1.5:
            return "HIGH_VOLATILITY", min(vol_ratio - 1, 1.0)
        elif vol_ratio < 0.7:
            return "LOW_VOLATILITY", 1 - vol_ratio
        else:
            return "NORMAL_VOLATILITY", 0.5
    
    @staticmethod
    def detect_condition(df: pd.DataFrame) -> MarketCondition:
        """Detect overall market condition"""
        trend, trend_strength = MarketConditionDetector.detect_trend(df)
        volatility, vol_strength = MarketConditionDetector.detect_volatility(df)
        
        # Priority: High volatility > Trend > Range
        if volatility == "HIGH_VOLATILITY" and vol_strength > 0.5:
            return MarketCondition.HIGH_VOLATILITY
        elif volatility == "LOW_VOLATILITY" and vol_strength > 0.5:
            return MarketCondition.LOW_VOLATILITY
        elif trend == "UPTREND" and trend_strength > 0.3:
            return MarketCondition.TRENDING_UP
        elif trend == "DOWNTREND" and trend_strength > 0.3:
            return MarketCondition.TRENDING_DOWN
        else:
            return MarketCondition.RANGING

# -------------------------------------------------------------------------
# SMART INDICATOR SELECTOR
# -------------------------------------------------------------------------

class SmartIndicatorSelector:
    """AI-powered indicator selection"""
    
    def __init__(self):
        self.performance_history: Dict[str, Dict[str, float]] = {}  # symbol -> {indicator: score}
    
    def select_indicators(
        self, 
        symbol: str, 
        df: pd.DataFrame,
        config: Optional[SymbolIndicatorConfig] = None
    ) -> List[str]:
        """
        Automatically select best indicators for current market condition.
        Uses:
        1. Market condition detection
        2. Historical performance of indicators for this symbol
        3. Symbol-specific configuration
        """
        # Get market condition
        condition = MarketConditionDetector.detect_condition(df)
        logger.info(f"Market condition for {symbol}: {condition.value}")
        
        # Get recommended indicators for this condition
        recommended = CONDITION_INDICATOR_SETS.get(condition, [])
        
        # If we have symbol-specific config and auto_select is off, use config
        if config and not config.auto_select:
            return config.enabled_indicators
        
        # If we have symbol-specific config, merge with recommendations
        if config:
            # Combine config indicators with recommended ones
            combined = list(set(config.enabled_indicators + recommended))
            # Limit to top 5-7 indicators
            if len(combined) > 7:
                combined = combined[:7]
            return combined
        
        # Use default symbol config if available
        if symbol in DEFAULT_SYMBOL_CONFIGS:
            default_config = DEFAULT_SYMBOL_CONFIGS[symbol]
            combined = list(set(default_config.enabled_indicators + recommended))[:7]
            return combined
        
        # Fallback to condition-based recommendations
        return recommended
    
    def get_indicator_params(
        self, 
        symbol: str, 
        indicator_id: str, 
        config: Optional[SymbolIndicatorConfig] = None
    ) -> Dict[str, Any]:
        """Get indicator parameters for a symbol"""
        # Check symbol config first
        if config and indicator_id in config.indicator_params:
            return config.indicator_params[indicator_id]
        
        # Check default symbol config
        if symbol in DEFAULT_SYMBOL_CONFIGS:
            default_config = DEFAULT_SYMBOL_CONFIGS[symbol]
            if indicator_id in default_config.indicator_params:
                return default_config.indicator_params[indicator_id]
        
        # Use default from registry
        if indicator_id in INDICATOR_REGISTRY:
            indicator = INDICATOR_REGISTRY[indicator_id]
            return {p.name: p.value for p in indicator.params}
        
        return {}
    
    def update_performance(self, symbol: str, indicator_id: str, success: bool):
        """Update indicator performance history for learning"""
        if symbol not in self.performance_history:
            self.performance_history[symbol] = {}
        
        current = self.performance_history[symbol].get(indicator_id, 0.5)
        # Simple exponential moving average
        adjustment = 0.1 if success else -0.1
        new_score = max(0, min(1, current + adjustment))
        self.performance_history[symbol][indicator_id] = new_score

# -------------------------------------------------------------------------
# ANALYSIS ENGINE
# -------------------------------------------------------------------------

class AnalysisResult:
    """Complete analysis result for a symbol"""
    def __init__(
        self,
        symbol: str,
        signal: IndicatorSignal,
        confidence: float,
        score: float,
        indicator_results: List[IndicatorResult],
        market_condition: MarketCondition,
        recommended_action: str,
        analysis_time: datetime = None
    ):
        self.symbol = symbol
        self.signal = signal
        self.confidence = confidence
        self.score = score
        self.indicator_results = indicator_results
        self.market_condition = market_condition
        self.recommended_action = recommended_action
        self.analysis_time = analysis_time or datetime.utcnow()
        self.metadata = {}  # Added for storing F&G data etc.
    
    def to_dict(self) -> Dict:
        return {
            "symbol": self.symbol,
            "signal": self.signal.value,
            "confidence": round(self.confidence, 4),
            "score": round(self.score, 4),
            "metadata": self.metadata,  # Serialize metadata
            "market_condition": self.market_condition.value,
            "recommended_action": self.recommended_action,
            "analysis_time": self.analysis_time.isoformat(),
            "indicators": [
                {
                    "id": r.indicator_id,
                    "signal": r.signal.value,
                    "value": round(r.value, 4) if isinstance(r.value, float) else r.value,
                    "confidence": round(r.confidence, 4),
                    "details": r.details
                }
                for r in self.indicator_results
            ]
        }

class SmartAnalysisEngine:
    """Main analysis engine that combines all indicators"""
    
    def __init__(self):
        self.selector = SmartIndicatorSelector()
        self.symbol_configs: Dict[str, SymbolIndicatorConfig] = {}
    
    def set_symbol_config(self, symbol: str, config: SymbolIndicatorConfig):
        """Set custom configuration for a symbol"""
        self.symbol_configs[symbol] = config
        logger.info(f"Updated config for {symbol}: {config.enabled_indicators}")
    
    def get_symbol_config(self, symbol: str) -> Optional[SymbolIndicatorConfig]:
        """Get configuration for a symbol"""
        if symbol in self.symbol_configs:
            return self.symbol_configs[symbol]
        if symbol in DEFAULT_SYMBOL_CONFIGS:
            return DEFAULT_SYMBOL_CONFIGS[symbol]
        return None
    
    def _analyze_sync(
        self, 
        symbol: str, 
        df: pd.DataFrame,
        custom_indicators: Optional[List[str]] = None
    ) -> AnalysisResult:
        """Synchronous implementation of complete analysis"""
        if len(df) < 50:
            raise ValueError(f"Need at least 50 candles for analysis, got {len(df)}")
        
        # Get config
        config = self.get_symbol_config(symbol)
        
        # Detect market condition
        market_condition = MarketConditionDetector.detect_condition(df)
        
        # Select indicators
        if custom_indicators:
            indicators_to_use = custom_indicators
        else:
            indicators_to_use = self.selector.select_indicators(symbol, df, config)
        
        logger.info(f"Analyzing {symbol} with indicators: {indicators_to_use}")
        
        # Calculate all indicators
        results: List[IndicatorResult] = []
        for indicator_id in indicators_to_use:
            if indicator_id not in INDICATOR_CALCULATORS:
                logger.warning(f"No calculator for indicator: {indicator_id}")
                continue
            
            try:
                # Get params
                params = self.selector.get_indicator_params(symbol, indicator_id, config)
                
                # Calculate
                calculator = INDICATOR_CALCULATORS[indicator_id]
                result = calculator(df, **params)
                results.append(result)
                
            except Exception as e:
                logger.error(f"Error calculating {indicator_id}: {e}")
                continue
        
        if not results:
            raise ValueError("No indicators calculated successfully")
        
        # Aggregate signals
        total_score = 0.0
        total_weight = 0.0
        total_confidence = 0.0
        
        for result in results:
            # Get weight from registry
            weight = INDICATOR_REGISTRY.get(result.indicator_id, IndicatorConfig(
                id=result.indicator_id, name="", category=IndicatorCategory.TREND
            )).weight
            
            score = SIGNAL_SCORES[result.signal] * result.confidence * weight
            total_score += score
            total_weight += weight
            total_confidence += result.confidence
        
        # Normalize
        avg_score = total_score / total_weight if total_weight > 0 else 0
        avg_confidence = total_confidence / len(results) if results else 0
        
        # Determine final signal (Aggressive thresholds for scalping)
        # Determine final signal (Aggressive thresholds for scalping)
        if avg_score >= 0.7: # Strong
            final_signal = IndicatorSignal.STRONG_BUY
            recommended_action = "STRONG_BUY"
        elif avg_score >= 0.35:  # Moderate
            final_signal = IndicatorSignal.BUY
            recommended_action = "BUY"
        elif avg_score <= -0.7:
            final_signal = IndicatorSignal.STRONG_SELL
            recommended_action = "STRONG_SELL"
        elif avg_score <= -0.35: # Moderate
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
            recommended_action=recommended_action
        )

    async def analyze(
        self, 
        symbol: str, 
        df: pd.DataFrame,
        custom_indicators: Optional[List[str]] = None
    ) -> AnalysisResult:
        """
        Run complete analysis on a symbol (Non-blocking).
        """
        loop = asyncio.get_running_loop()
        # Offload CPU-bound analysis to a thread
        return await loop.run_in_executor(
            None, 
            self._analyze_sync, 
            symbol, df, custom_indicators
        )
    
    async def analyze_all_pairs(
        self, 
        pairs: List[str], 
        get_ohlcv_func
    ) -> Dict[str, AnalysisResult]:
        """Analyze multiple pairs"""
        results = {}
        for symbol in pairs:
            try:
                df = await get_ohlcv_func(symbol)
                result = await self.analyze(symbol, df)
                results[symbol] = result
            except Exception as e:
                logger.error(f"Error analyzing {symbol}: {e}")
        
        return results

# -------------------------------------------------------------------------
# DATABASE OPERATIONS - Store/Load Configurations
# -------------------------------------------------------------------------

async def save_symbol_config(db: AsyncSession, config: SymbolIndicatorConfig):
    """Save symbol indicator configuration to database"""
    query = text("""
        INSERT INTO symbol_indicator_configs (symbol, config, updated_at)
        VALUES (:symbol, :config, NOW())
        ON CONFLICT (symbol) DO UPDATE SET
            config = EXCLUDED.config,
            updated_at = NOW()
    """)
    
    await db.execute(query, {
        "symbol": config.symbol,
        "config": json.dumps(config.dict())
    })
    await db.commit()

async def load_symbol_config(db: AsyncSession, symbol: str) -> Optional[SymbolIndicatorConfig]:
    """Load symbol indicator configuration from database"""
    query = text("""
        SELECT config FROM symbol_indicator_configs WHERE symbol = :symbol
    """)
    
    result = await db.execute(query, {"symbol": symbol})
    row = result.fetchone()
    
    if row:
        config_dict = json.loads(row[0]) if isinstance(row[0], str) else row[0]
        return SymbolIndicatorConfig(**config_dict)
    
    return None

async def save_analysis_result(db: AsyncSession, result: AnalysisResult):
    """Save analysis result to database for backtesting/learning"""
    query = text("""
        INSERT INTO analysis_history (symbol, signal, confidence, score, 
                                       market_condition, indicators, created_at)
        VALUES (:symbol, :signal, :confidence, :score, 
                :market_condition, :indicators, NOW())
    """)
    
    await db.execute(query, {
        "symbol": result.symbol,
        "signal": result.signal.value,
        "confidence": result.confidence,
        "score": result.score,
        "market_condition": result.market_condition.value,
        "indicators": json.dumps([r.dict() for r in result.indicator_results])
    })
    await db.commit()

# Global engine instance
analysis_engine = SmartAnalysisEngine()
