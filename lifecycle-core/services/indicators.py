"""
Dynamic Indicator System
Automatically selects and configures technical indicators per symbol
"""
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple
from pydantic import BaseModel, Field
from datetime import datetime
import pandas as pd
import numpy as np
import logging

logger = logging.getLogger("lifecycle-indicators")

# -------------------------------------------------------------------------
# INDICATOR TYPES
# -------------------------------------------------------------------------

from models import (
    IndicatorCategory, IndicatorSignal, IndicatorParam, 
    IndicatorConfig, IndicatorResult, MarketCondition, 
    SymbolIndicatorConfig
)


# -------------------------------------------------------------------------
# INDICATOR REGISTRY - All Available Indicators
# -------------------------------------------------------------------------

INDICATOR_REGISTRY: Dict[str, IndicatorConfig] = {
    # TREND INDICATORS
    "sma": IndicatorConfig(
        id="sma",
        name="Simple Moving Average",
        category=IndicatorCategory.TREND,
        params=[
            IndicatorParam(name="fast_period", value=10, min_value=5, max_value=50, step=1, description="Fast MA period"),
            IndicatorParam(name="slow_period", value=30, min_value=20, max_value=200, step=1, description="Slow MA period"),
        ]
    ),
    "ema": IndicatorConfig(
        id="ema",
        name="Exponential Moving Average",
        category=IndicatorCategory.TREND,
        params=[
            IndicatorParam(name="fast_period", value=12, min_value=5, max_value=50, step=1, description="Fast EMA period"),
            IndicatorParam(name="slow_period", value=26, min_value=20, max_value=200, step=1, description="Slow EMA period"),
        ]
    ),
    "macd": IndicatorConfig(
        id="macd",
        name="MACD",
        category=IndicatorCategory.TREND,
        params=[
            IndicatorParam(name="fast_period", value=12, min_value=5, max_value=30, step=1),
            IndicatorParam(name="slow_period", value=26, min_value=15, max_value=50, step=1),
            IndicatorParam(name="signal_period", value=9, min_value=5, max_value=20, step=1),
        ]
    ),
    "supertrend": IndicatorConfig(
        id="supertrend",
        name="Supertrend",
        category=IndicatorCategory.TREND,
        params=[
            IndicatorParam(name="period", value=10, min_value=5, max_value=30, step=1),
            IndicatorParam(name="multiplier", value=3.0, min_value=1.0, max_value=5.0, step=0.1),
        ]
    ),
    
    # MOMENTUM INDICATORS
    "rsi": IndicatorConfig(
        id="rsi",
        name="Relative Strength Index",
        category=IndicatorCategory.MOMENTUM,
        params=[
            IndicatorParam(name="period", value=14, min_value=7, max_value=30, step=1),
            IndicatorParam(name="overbought", value=70, min_value=60, max_value=85, step=1),
            IndicatorParam(name="oversold", value=30, min_value=15, max_value=40, step=1),
        ]
    ),
    "stochastic": IndicatorConfig(
        id="stochastic",
        name="Stochastic Oscillator",
        category=IndicatorCategory.MOMENTUM,
        params=[
            IndicatorParam(name="k_period", value=14, min_value=5, max_value=30, step=1),
            IndicatorParam(name="d_period", value=3, min_value=2, max_value=10, step=1),
            IndicatorParam(name="overbought", value=80, min_value=70, max_value=90, step=1),
            IndicatorParam(name="oversold", value=20, min_value=10, max_value=30, step=1),
        ]
    ),
    "cci": IndicatorConfig(
        id="cci",
        name="Commodity Channel Index",
        category=IndicatorCategory.MOMENTUM,
        params=[
            IndicatorParam(name="period", value=20, min_value=10, max_value=40, step=1),
            IndicatorParam(name="overbought", value=100, min_value=80, max_value=150, step=5),
            IndicatorParam(name="oversold", value=-100, min_value=-150, max_value=-80, step=5),
        ]
    ),
    "williams_r": IndicatorConfig(
        id="williams_r",
        name="Williams %R",
        category=IndicatorCategory.MOMENTUM,
        params=[
            IndicatorParam(name="period", value=14, min_value=7, max_value=28, step=1),
        ]
    ),
    "mfi": IndicatorConfig(
        id="mfi",
        name="Money Flow Index",
        category=IndicatorCategory.MOMENTUM,
        params=[
            IndicatorParam(name="period", value=14, min_value=7, max_value=28, step=1),
            IndicatorParam(name="overbought", value=80, min_value=70, max_value=90, step=1),
            IndicatorParam(name="oversold", value=20, min_value=10, max_value=30, step=1),
        ]
    ),
    "trix": IndicatorConfig(
        id="trix",
        name="TRIX",
        category=IndicatorCategory.MOMENTUM,
        params=[
            IndicatorParam(name="period", value=18, min_value=5, max_value=50, step=1),
        ]
    ),
    
    # VOLATILITY INDICATORS
    "bollinger": IndicatorConfig(
        id="bollinger",
        name="Bollinger Bands",
        category=IndicatorCategory.VOLATILITY,
        params=[
            IndicatorParam(name="period", value=20, min_value=10, max_value=50, step=1),
            IndicatorParam(name="std_dev", value=2.0, min_value=1.0, max_value=3.0, step=0.1),
        ]
    ),
    "atr": IndicatorConfig(
        id="atr",
        name="Average True Range",
        category=IndicatorCategory.VOLATILITY,
        params=[
            IndicatorParam(name="period", value=14, min_value=7, max_value=28, step=1),
        ]
    ),
    "keltner": IndicatorConfig(
        id="keltner",
        name="Keltner Channel",
        category=IndicatorCategory.VOLATILITY,
        params=[
            IndicatorParam(name="ema_period", value=20, min_value=10, max_value=40, step=1),
            IndicatorParam(name="atr_period", value=10, min_value=5, max_value=20, step=1),
            IndicatorParam(name="multiplier", value=2.0, min_value=1.0, max_value=3.0, step=0.1),
        ]
    ),
    
    # VOLUME INDICATORS
    "obv": IndicatorConfig(
        id="obv",
        name="On-Balance Volume",
        category=IndicatorCategory.VOLUME,
        params=[]
    ),
    "vwap": IndicatorConfig(
        id="vwap",
        name="VWAP",
        category=IndicatorCategory.VOLUME,
        params=[]
    ),
    "adl": IndicatorConfig(
        id="adl",
        name="Accumulation/Distribution Line",
        category=IndicatorCategory.VOLUME,
        params=[]
    ),
}

# -------------------------------------------------------------------------
# DEFAULT CONFIGURATIONS PER MARKET CONDITION
# -------------------------------------------------------------------------



# Recommended indicator sets for different market conditions
CONDITION_INDICATOR_SETS: Dict[MarketCondition, List[str]] = {
    MarketCondition.TRENDING_UP: ["ema", "macd", "supertrend", "rsi", "obv", "trix"],
    MarketCondition.TRENDING_DOWN: ["ema", "macd", "supertrend", "rsi", "obv", "trix"],
    MarketCondition.RANGING: ["rsi", "stochastic", "bollinger", "cci", "mfi", "trix"],
    MarketCondition.HIGH_VOLATILITY: ["atr", "bollinger", "keltner", "rsi", "macd"],
    MarketCondition.LOW_VOLATILITY: ["sma", "ema", "rsi", "stochastic", "bollinger"],
}

# -------------------------------------------------------------------------
# SYMBOL-SPECIFIC CONFIGURATION
# -------------------------------------------------------------------------



# Default configurations for major pairs
DEFAULT_SYMBOL_CONFIGS: Dict[str, SymbolIndicatorConfig] = {
    "BTCUSDT": SymbolIndicatorConfig(
        symbol="BTCUSDT",
        enabled_indicators=["ema", "macd", "rsi", "bollinger", "obv"],
        indicator_params={
            "ema": {"fast_period": 9, "slow_period": 21},
            "rsi": {"period": 14, "overbought": 70, "oversold": 30},
        }
    ),
    "ETHUSDT": SymbolIndicatorConfig(
        symbol="ETHUSDT",
        enabled_indicators=["ema", "macd", "rsi", "atr", "stochastic"],
        indicator_params={
            "ema": {"fast_period": 12, "slow_period": 26},
            "rsi": {"period": 14},
        }
    ),
    "SOLUSDT": SymbolIndicatorConfig(
        symbol="SOLUSDT",
        enabled_indicators=["macd", "rsi", "bollinger", "supertrend"],
        indicator_params={
            "supertrend": {"period": 10, "multiplier": 2.5},
        }
    ),
}

# -------------------------------------------------------------------------
# INDICATOR CALCULATOR
# -------------------------------------------------------------------------

class IndicatorCalculator:
    """Calculate technical indicators on OHLCV data"""
    
    @staticmethod
    def calculate_sma(df: pd.DataFrame, fast_period: int = 10, slow_period: int = 30) -> IndicatorResult:
        """Simple Moving Average crossover"""
        close = df['close']
        fast_ma = close.rolling(window=fast_period).mean()
        slow_ma = close.rolling(window=slow_period).mean()
        
        current_fast = fast_ma.iloc[-1]
        current_slow = slow_ma.iloc[-1]
        prev_fast = fast_ma.iloc[-2]
        prev_slow = slow_ma.iloc[-2]
        
        # Crossover detection
        if prev_fast <= prev_slow and current_fast > current_slow:
            signal = IndicatorSignal.BUY
            confidence = min((current_fast - current_slow) / current_slow * 100, 1.0)
        elif prev_fast >= prev_slow and current_fast < current_slow:
            signal = IndicatorSignal.SELL
            confidence = min((current_slow - current_fast) / current_fast * 100, 1.0)
        elif current_fast > current_slow:
            signal = IndicatorSignal.BUY if (current_fast - current_slow) / current_slow > 0.01 else IndicatorSignal.NEUTRAL
            confidence = 0.6
        else:
            signal = IndicatorSignal.SELL if (current_slow - current_fast) / current_fast > 0.01 else IndicatorSignal.NEUTRAL
            confidence = 0.6
        
        return IndicatorResult(
            indicator_id="sma",
            signal=signal,
            value=current_fast - current_slow,
            confidence=confidence,
            details={"fast_ma": current_fast, "slow_ma": current_slow}
        )
    
    @staticmethod
    def calculate_ema(df: pd.DataFrame, fast_period: int = 12, slow_period: int = 26) -> IndicatorResult:
        """Exponential Moving Average crossover"""
        close = df['close']
        fast_ema = close.ewm(span=fast_period, adjust=False).mean()
        slow_ema = close.ewm(span=slow_period, adjust=False).mean()
        
        current_fast = fast_ema.iloc[-1]
        current_slow = slow_ema.iloc[-1]
        prev_fast = fast_ema.iloc[-2]
        prev_slow = slow_ema.iloc[-2]
        
        # Crossover
        if prev_fast <= prev_slow and current_fast > current_slow:
            signal = IndicatorSignal.STRONG_BUY
            confidence = 0.85
        elif prev_fast >= prev_slow and current_fast < current_slow:
            signal = IndicatorSignal.STRONG_SELL
            confidence = 0.85
        elif current_fast > current_slow:
            signal = IndicatorSignal.BUY
            confidence = 0.6
        else:
            signal = IndicatorSignal.SELL
            confidence = 0.6
        
        return IndicatorResult(
            indicator_id="ema",
            signal=signal,
            value=current_fast - current_slow,
            confidence=confidence,
            details={"fast_ema": current_fast, "slow_ema": current_slow}
        )
    
    @staticmethod
    def calculate_macd(df: pd.DataFrame, fast_period: int = 12, slow_period: int = 26, signal_period: int = 9) -> IndicatorResult:
        """MACD indicator"""
        close = df['close']
        
        fast_ema = close.ewm(span=fast_period, adjust=False).mean()
        slow_ema = close.ewm(span=slow_period, adjust=False).mean()
        macd_line = fast_ema - slow_ema
        signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
        histogram = macd_line - signal_line
        
        current_macd = macd_line.iloc[-1]
        current_signal = signal_line.iloc[-1]
        current_hist = histogram.iloc[-1]
        prev_hist = histogram.iloc[-2]
        
        # Signal detection
        if prev_hist < 0 and current_hist > 0:
            signal = IndicatorSignal.STRONG_BUY
            confidence = 0.8
        elif prev_hist > 0 and current_hist < 0:
            signal = IndicatorSignal.STRONG_SELL
            confidence = 0.8
        elif current_hist > 0 and current_hist > prev_hist:
            signal = IndicatorSignal.BUY
            confidence = 0.65
        elif current_hist < 0 and current_hist < prev_hist:
            signal = IndicatorSignal.SELL
            confidence = 0.65
        else:
            signal = IndicatorSignal.NEUTRAL
            confidence = 0.5
        
        return IndicatorResult(
            indicator_id="macd",
            signal=signal,
            value=current_hist,
            confidence=confidence,
            details={"macd": current_macd, "signal": current_signal, "histogram": current_hist}
        )
    
    @staticmethod
    def calculate_rsi(df: pd.DataFrame, period: int = 14, overbought: int = 70, oversold: int = 30) -> IndicatorResult:
        """Relative Strength Index"""
        close = df['close']
        delta = close.diff()
        
        gains = delta.where(delta > 0, 0)
        losses = -delta.where(delta < 0, 0)
        
        avg_gain = gains.rolling(window=period).mean()
        avg_loss = losses.rolling(window=period).mean()
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        current_rsi = rsi.iloc[-1]
        prev_rsi = rsi.iloc[-2]
        
        # Signal
        if current_rsi < oversold:
            if current_rsi < prev_rsi:
                signal = IndicatorSignal.NEUTRAL  # Still falling
                confidence = 0.5
            else:
                signal = IndicatorSignal.STRONG_BUY  # Reversing from oversold
                confidence = 0.85
        elif current_rsi > overbought:
            if current_rsi > prev_rsi:
                signal = IndicatorSignal.NEUTRAL  # Still rising
                confidence = 0.5
            else:
                signal = IndicatorSignal.STRONG_SELL  # Reversing from overbought
                confidence = 0.85
        elif current_rsi > 50:
            signal = IndicatorSignal.BUY
            confidence = 0.55
        else:
            signal = IndicatorSignal.SELL
            confidence = 0.55
        
        return IndicatorResult(
            indicator_id="rsi",
            signal=signal,
            value=current_rsi,
            confidence=confidence,
            details={"rsi": current_rsi, "overbought": overbought, "oversold": oversold}
        )
    
    @staticmethod
    def calculate_stochastic(df: pd.DataFrame, k_period: int = 14, d_period: int = 3, 
                            overbought: int = 80, oversold: int = 20) -> IndicatorResult:
        """Stochastic Oscillator"""
        high = df['high']
        low = df['low']
        close = df['close']
        
        lowest_low = low.rolling(window=k_period).min()
        highest_high = high.rolling(window=k_period).max()
        
        k = 100 * (close - lowest_low) / (highest_high - lowest_low)
        d = k.rolling(window=d_period).mean()
        
        current_k = k.iloc[-1]
        current_d = d.iloc[-1]
        prev_k = k.iloc[-2]
        prev_d = d.iloc[-2]
        
        # K/D crossover in oversold/overbought zones
        if current_k < oversold and prev_k < prev_d and current_k > current_d:
            signal = IndicatorSignal.STRONG_BUY
            confidence = 0.8
        elif current_k > overbought and prev_k > prev_d and current_k < current_d:
            signal = IndicatorSignal.STRONG_SELL
            confidence = 0.8
        elif current_k > current_d:
            signal = IndicatorSignal.BUY
            confidence = 0.6
        else:
            signal = IndicatorSignal.SELL
            confidence = 0.6
        
        return IndicatorResult(
            indicator_id="stochastic",
            signal=signal,
            value=current_k,
            confidence=confidence,
            details={"k": current_k, "d": current_d}
        )
    
    @staticmethod
    def calculate_bollinger(df: pd.DataFrame, period: int = 20, std_dev: float = 2.0) -> IndicatorResult:
        """Bollinger Bands"""
        close = df['close']
        
        middle = close.rolling(window=period).mean()
        std = close.rolling(window=period).std()
        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)
        
        current_close = close.iloc[-1]
        current_upper = upper.iloc[-1]
        current_lower = lower.iloc[-1]
        current_middle = middle.iloc[-1]
        
        # Position within bands
        band_width = current_upper - current_lower
        position = (current_close - current_lower) / band_width  # 0-1
        
        if current_close <= current_lower:
            signal = IndicatorSignal.STRONG_BUY
            confidence = 0.75
        elif current_close >= current_upper:
            signal = IndicatorSignal.STRONG_SELL
            confidence = 0.75
        elif position < 0.3:
            signal = IndicatorSignal.BUY
            confidence = 0.6
        elif position > 0.7:
            signal = IndicatorSignal.SELL
            confidence = 0.6
        else:
            signal = IndicatorSignal.NEUTRAL
            confidence = 0.5
        
        return IndicatorResult(
            indicator_id="bollinger",
            signal=signal,
            value=position,
            confidence=confidence,
            details={
                "upper": current_upper, 
                "middle": current_middle, 
                "lower": current_lower,
                "bandwidth": band_width / current_middle * 100
            }
        )
    
    @staticmethod
    def calculate_atr(df: pd.DataFrame, period: int = 14) -> IndicatorResult:
        """Average True Range - Volatility indicator"""
        high = df['high']
        low = df['low']
        close = df['close']
        
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        
        current_atr = atr.iloc[-1]
        avg_atr = atr.mean()
        
        # ATR ratio (current vs average)
        atr_ratio = current_atr / avg_atr
        
        # ATR doesn't give direction, just volatility
        signal = IndicatorSignal.NEUTRAL
        confidence = 0.5
        
        return IndicatorResult(
            indicator_id="atr",
            signal=signal,
            value=current_atr,
            confidence=confidence,
            details={"atr": current_atr, "atr_ratio": atr_ratio, "high_volatility": atr_ratio > 1.5}
        )
    
    @staticmethod
    def calculate_obv(df: pd.DataFrame) -> IndicatorResult:
        """On-Balance Volume"""
        close = df['close']
        volume = df['volume']
        
        obv = (np.sign(close.diff()) * volume).fillna(0).cumsum()
        
        obv_sma = obv.rolling(window=20).mean()
        
        current_obv = obv.iloc[-1]
        current_obv_sma = obv_sma.iloc[-1]
        
        # Trend detection
        if current_obv > current_obv_sma:
            if (current_obv - current_obv_sma) / abs(current_obv_sma) > 0.05:
                signal = IndicatorSignal.STRONG_BUY
                confidence = 0.7
            else:
                signal = IndicatorSignal.BUY
                confidence = 0.6
        else:
            if (current_obv_sma - current_obv) / abs(current_obv_sma) > 0.05:
                signal = IndicatorSignal.STRONG_SELL
                confidence = 0.7
            else:
                signal = IndicatorSignal.SELL
                confidence = 0.6
        
        return IndicatorResult(
            indicator_id="obv",
            signal=signal,
            value=current_obv,
            confidence=confidence,
            details={"obv": current_obv, "obv_sma": current_obv_sma}
        )

    @staticmethod
    def calculate_supertrend(df: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> IndicatorResult:
        """SuperTrend Indicator"""
        high = df['high']
        low = df['low']
        close = df['close']
        
        # Calculate ATR
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        
        # Basic Bands
        hl2 = (high + low) / 2
        basic_upper = hl2 + (multiplier * atr)
        basic_lower = hl2 - (multiplier * atr)
        
        # SuperTrend lists
        # We need to use numpy or a loop because SuperTrend is recursive
        final_upper = pd.Series(0.0, index=df.index)
        final_lower = pd.Series(0.0, index=df.index)
        supertrend = pd.Series(0.0, index=df.index)
        
        # Iterate (Slow in Python but necessary for recursive logic)
        # Using simple lists for speed
        bu = basic_upper.values
        bl = basic_lower.values
        cl = close.values
        fu = [0.0] * len(df)
        fl = [0.0] * len(df)
        st = [0.0] * len(df)
        
        for i in range(1, len(df)):
            # Final Upper
            if bu[i] < fu[i-1] or cl[i-1] > fu[i-1]:
                fu[i] = bu[i]
            else:
                fu[i] = fu[i-1]
                
            # Final Lower
            if bl[i] > fl[i-1] or cl[i-1] < fl[i-1]:
                fl[i] = bl[i]
            else:
                fl[i] = fl[i-1]
                
            # SuperTrend
            if st[i-1] == fu[i-1] and cl[i] < fu[i]:
                st[i] = fu[i]
            elif st[i-1] == fu[i-1] and cl[i] > fu[i]:
                st[i] = fl[i]
            elif st[i-1] == fl[i-1] and cl[i] > fl[i]:
                st[i] = fl[i]
            elif st[i-1] == fl[i-1] and cl[i] < fl[i]:
                st[i] = fu[i]
            else:
                # Initial trend setup or defaulting
                if cl[i] > fu[i]:
                    st[i] = fl[i]
                else:
                    st[i] = fu[i]
                    
        current_st = st[-1]
        current_close = cl[-1]
        is_uptrend = current_close > current_st
        
        # Signal
        if is_uptrend:
            prev_st = st[-2]
            prev_close = cl[-2]
            if prev_close <= prev_st:
                signal = IndicatorSignal.STRONG_BUY
                confidence = 0.85
            else:
                signal = IndicatorSignal.BUY
                confidence = 0.7
        else:
            prev_st = st[-2]
            prev_close = cl[-2]
            if prev_close >= prev_st:
                signal = IndicatorSignal.STRONG_SELL
                confidence = 0.85
            else:
                signal = IndicatorSignal.SELL
                confidence = 0.7

        return IndicatorResult(
            indicator_id="supertrend",
            signal=signal,
            value=float(current_st),
            confidence=confidence,
            details={"supertrend": float(current_st), "uptrend": bool(is_uptrend)}
        )

    @staticmethod
    def calculate_trix(df: pd.DataFrame, period: int = 18) -> IndicatorResult:
        """TRIX Indicator"""
        close = df['close']
        
        ema1 = close.ewm(span=period, adjust=False).mean()
        ema2 = ema1.ewm(span=period, adjust=False).mean()
        ema3 = ema2.ewm(span=period, adjust=False).mean()
        
        trix_val = ema3.pct_change() * 100
        
        current_trix = trix_val.iloc[-1]
        prev_trix = trix_val.iloc[-2]
        
        if prev_trix < 0 and current_trix > 0:
            signal = IndicatorSignal.STRONG_BUY
            confidence = 0.8
        elif prev_trix > 0 and current_trix < 0:
            signal = IndicatorSignal.STRONG_SELL
            confidence = 0.8
        elif current_trix > 0 and current_trix > prev_trix:
            signal = IndicatorSignal.BUY
            confidence = 0.6
        elif current_trix < 0 and current_trix < prev_trix:
            signal = IndicatorSignal.SELL
            confidence = 0.6
        else:
            signal = IndicatorSignal.NEUTRAL
            confidence = 0.5
            
        return IndicatorResult(
            indicator_id="trix",
            signal=signal,
            value=float(current_trix) if not pd.isna(current_trix) else 0.0,
            confidence=confidence,
            details={"trix": float(current_trix) if not pd.isna(current_trix) else 0.0}
        )

# Map of indicator IDs to calculation functions
INDICATOR_CALCULATORS = {
    "sma": IndicatorCalculator.calculate_sma,
    "ema": IndicatorCalculator.calculate_ema,
    "macd": IndicatorCalculator.calculate_macd,
    "rsi": IndicatorCalculator.calculate_rsi,
    "stochastic": IndicatorCalculator.calculate_stochastic,
    "bollinger": IndicatorCalculator.calculate_bollinger,
    "atr": IndicatorCalculator.calculate_atr,
    "obv": IndicatorCalculator.calculate_obv,
    "supertrend": IndicatorCalculator.calculate_supertrend,
    "trix": IndicatorCalculator.calculate_trix,
}
