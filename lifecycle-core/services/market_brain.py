"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🧠 LIFECYCLE MARKET BRAIN (AI & REGIME DETECTOR)          ║
║                    Autonomous Fund Management Core                           ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features:                                                                   ║
║  1. Market Regime Detection (Bull/Bear/Sideways) via ADX & MA Trend          ║
║  2. Smart Strategy Switching (Trend vs Mean Reversion)                       ║
║  3. Dynamic Risk Management (ATR Based SL/TP)                                ║
║  4. AI Sentiment Integration (Placeholder)                                   ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import pandas as pd
import numpy as np
from decimal import Decimal
from typing import Dict, Tuple, Optional, Literal
from enum import Enum

logger = logging.getLogger("market_brain")

# -------------------------------------------------------------------------
# ENUMS
# -------------------------------------------------------------------------
from models import MarketRegime, StrategyType



# -------------------------------------------------------------------------
# TECHNICAL ANALYSIS ENGINE (No external TA-Lib dependency needed for basics)
# -------------------------------------------------------------------------
class TechnicalAnalyzer:
    
    @staticmethod
    def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Average True Range (Volatilite Ölçer)"""
        high = df['high']
        low = df['low']
        close = df['close']
        
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        return atr

    @staticmethod
    def calculate_adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate ADX (Trend Gücü Ölçer) - Simplified"""
        ema_short = df['close'].ewm(span=period, adjust=False).mean()
        ema_long = df['close'].ewm(span=period*3, adjust=False).mean()
        
        # Normalized difference as trend strength proxy
        trend_strength = (abs(ema_short - ema_long) / ema_long) * 100
        return trend_strength

    @staticmethod
    def calculate_rsi(df: pd.DataFrame, period: int = 14) -> float:
        """Calculate RSI for the last candle"""
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi.iloc[-1]

    @staticmethod
    def detect_regime(df: pd.DataFrame) -> Tuple[MarketRegime, float]:
        """
        Determines the current market regime based on Price Action & Volatility.
        Returns: (Regime, Confidence 0-1)
        """
        if len(df) < 50:
            return MarketRegime.UNCERTAIN, 0.0
            
        current_price = df['close'].iloc[-1]
        sma_50 = df['close'].rolling(window=50).mean().iloc[-1]
        sma_200 = df['close'].rolling(window=200).mean().iloc[-1]
        
        # Calculate Trend Strength (ADX Proxy)
        trend_strength = TechnicalAnalyzer.calculate_adx(df).iloc[-1]
        
        # Logic Tree
        if np.isnan(sma_200): # Not enough data
            sma_200 = sma_50 # Fallback
            
        # 1. Check Trend Direction
        is_bullish = current_price > sma_50
        
        # 2. Check Trend Strength (Volatility Adjusted)
        is_strong_trend = trend_strength > 0.5 # Threshold needs calibration
        
        if is_strong_trend:
            if is_bullish:
                return MarketRegime.BULL_TREND, 0.9
            else:
                return MarketRegime.BEAR_TREND, 0.9
        else:
            # Low trend strength means Sideways
            return MarketRegime.SIDEWAYS_VOLATILE, 0.7

# -------------------------------------------------------------------------
# THE BRAIN
# -------------------------------------------------------------------------
class MarketBrain:
    
    @staticmethod
    def select_strategy(regime: MarketRegime) -> StrategyType:
        """Decides which mathematical model to use based on regime."""
        if regime == MarketRegime.BULL_TREND:
            return StrategyType.TREND_FOLLOWING # Ride the wave
        elif regime == MarketRegime.BEAR_TREND:
            return StrategyType.TREND_FOLLOWING # Ride the crash (Short)
        elif regime == MarketRegime.SIDEWAYS_VOLATILE:
            return StrategyType.MEAN_REVERSION # Buy low, Sell high
        else:
            return StrategyType.CASH_IS_KING # Wait

    @staticmethod
    def calculate_dynamic_stops(
        entry_price: Decimal, 
        side: str, 
        atr: Decimal = None,  # Now optional, not used
        multiplier_sl: float = 1.0,  # Now used as percentage (1.0 = 1%)
        multiplier_tp: float = 2.0   # Now used as percentage (2.0 = 2%)
    ) -> Dict[str, Decimal]:
        """
        Calculates Stop Loss and Take Profit based on FIXED PERCENTAGE.
        This gives predictable profit targets regardless of volatility.
        
        Example: $400 position with 2% TP = $8 profit target
        """
        # Convert percentage to decimal (2.0% -> 0.02)
        sl_pct = Decimal(str(multiplier_sl)) / Decimal("100")
        tp_pct = Decimal(str(multiplier_tp)) / Decimal("100")
        
        stop_distance = entry_price * sl_pct
        target_distance = entry_price * tp_pct
        
        if side == "BUY":
            sl = entry_price - stop_distance
            tp = entry_price + target_distance
        else: # SHORT
            sl = entry_price + stop_distance
            tp = entry_price - target_distance
            
        return {
            "stop_loss": sl,
            "take_profit": tp,
            "sl_pct": float(multiplier_sl),
            "tp_pct": float(multiplier_tp)
        }

    @staticmethod
    def analyze_market_health(df: pd.DataFrame) -> Dict:
        """Complete brain scan of a symbol."""
        regime, confidence = TechnicalAnalyzer.detect_regime(df)
        strategy = MarketBrain.select_strategy(regime)
        
        atr_series = TechnicalAnalyzer.calculate_atr(df)
        current_atr = atr_series.iloc[-1] if not atr_series.empty else 0
        current_rsi = TechnicalAnalyzer.calculate_rsi(df)
        
        return {
            "regime": regime,
            "regime_confidence": confidence,
            "recommended_strategy": strategy,
            "volatility_atr": float(current_atr),
            "rsi": float(current_rsi),
            "trend_strength": "HIGH" if regime in [MarketRegime.BULL_TREND, MarketRegime.BEAR_TREND] else "LOW"
        }
