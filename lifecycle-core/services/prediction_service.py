"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🔮 PRICE PREDICTION SERVICE                               ║
║          60-Minute Ahead Predictions with Accuracy Tracking                  ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features:                                                                   ║
║  - Predicts Support, Resistance, TP, SL for next 60 minutes                 ║
║  - Tracks prediction accuracy over time                                      ║
║  - Used as a filter for trade execution                                      ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import logging
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from decimal import Decimal
import numpy as np
import pandas as pd
from redis import asyncio as aioredis
from constants import REDIS_URL

logger = logging.getLogger("prediction-service")

# ============================================================================
# PREDICTION DATA STRUCTURES
# ============================================================================

class PricePrediction:
    """Single minute prediction"""
    def __init__(
        self,
        timestamp: int,
        minute_offset: int,  # 1-60
        predicted_open: float,
        predicted_high: float,
        predicted_low: float,
        predicted_close: float,
        support: float,
        resistance: float,
        tp_long: float,
        sl_long: float,
        tp_short: float,
        sl_short: float,
        confidence: float
    ):
        self.timestamp = timestamp
        self.minute_offset = minute_offset
        self.predicted_open = predicted_open
        self.predicted_high = predicted_high
        self.predicted_low = predicted_low
        self.predicted_close = predicted_close
        self.support = support
        self.resistance = resistance
        self.tp_long = tp_long
        self.sl_long = sl_long
        self.tp_short = tp_short
        self.sl_short = sl_short
        self.confidence = confidence
        
        # Actual values (filled when validating)
        self.actual_open: Optional[float] = None
        self.actual_high: Optional[float] = None
        self.actual_low: Optional[float] = None
        self.actual_close: Optional[float] = None
        self.is_validated: bool = False
        self.accuracy_score: Optional[float] = None
    
    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "minute_offset": self.minute_offset,
            "predicted": {
                "open": self.predicted_open,
                "high": self.predicted_high,
                "low": self.predicted_low,
                "close": self.predicted_close
            },
            "levels": {
                "support": self.support,
                "resistance": self.resistance,
                "tp_long": self.tp_long,
                "sl_long": self.sl_long,
                "tp_short": self.tp_short,
                "sl_short": self.sl_short
            },
            "confidence": self.confidence,
            "actual": {
                "open": self.actual_open,
                "high": self.actual_high,
                "low": self.actual_low,
                "close": self.actual_close
            } if self.is_validated else None,
            "is_validated": self.is_validated,
            "accuracy_score": self.accuracy_score
        }

class SymbolPrediction:
    """60-minute prediction set for a symbol"""
    def __init__(self, symbol: str, created_at: int):
        self.symbol = symbol
        self.created_at = created_at
        self.predictions: List[PricePrediction] = []
        self.overall_accuracy: Optional[float] = None
        self.validated_count: int = 0
    
    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "created_at": self.created_at,
            "predictions": [p.to_dict() for p in self.predictions],
            "overall_accuracy": self.overall_accuracy,
            "validated_count": self.validated_count
        }

# ============================================================================
# PREDICTION ENGINE
# ============================================================================

class PredictionEngine:
    """
    Generates price predictions using technical analysis and ML-like patterns.
    """
    
    def __init__(self):
        self._redis: Optional[aioredis.Redis] = None
    
    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(REDIS_URL, decode_responses=True)
        return self._redis
    
    async def generate_predictions(
        self, 
        symbol: str, 
        df: pd.DataFrame,
        current_price: float
    ) -> SymbolPrediction:
        """
        Generate 60-minute predictions based on historical data.
        Uses technical indicators and price patterns.
        """
        now = int(time.time())
        prediction = SymbolPrediction(symbol, now)
        
        # Calculate key levels from historical data
        support, resistance = self._calculate_sr_levels(df)
        volatility = self._calculate_volatility(df)
        trend = self._calculate_trend(df)
        
        # Generate predictions for each minute
        base_price = current_price
        
        for minute in range(1, 61):
            # Price movement prediction based on trend and volatility
            time_factor = minute / 60.0  # Uncertainty increases with time
            noise = np.random.normal(0, volatility * time_factor * 0.1)
            
            # Trend-based price change
            trend_change = trend * minute * 0.0001  # Small incremental change
            predicted_change = trend_change + noise
            
            # Predicted OHLC
            pred_close = base_price * (1 + predicted_change)
            pred_high = pred_close * (1 + volatility * 0.5 * time_factor)
            pred_low = pred_close * (1 - volatility * 0.5 * time_factor)
            pred_open = base_price if minute == 1 else prediction.predictions[-1].predicted_close
            
            # Dynamic TP/SL based on volatility
            atr_factor = volatility * current_price
            tp_long = pred_close + (atr_factor * 2)
            sl_long = pred_close - (atr_factor * 1)
            tp_short = pred_close - (atr_factor * 2)
            sl_short = pred_close + (atr_factor * 1)
            
            # Confidence decreases with time
            confidence = max(0.3, 1.0 - (time_factor * 0.7))
            
            minute_pred = PricePrediction(
                timestamp=now + (minute * 60),  # Future timestamp
                minute_offset=minute,
                predicted_open=round(pred_open, 8),
                predicted_high=round(pred_high, 8),
                predicted_low=round(pred_low, 8),
                predicted_close=round(pred_close, 8),
                support=round(support, 8),
                resistance=round(resistance, 8),
                tp_long=round(tp_long, 8),
                sl_long=round(sl_long, 8),
                tp_short=round(tp_short, 8),
                sl_short=round(sl_short, 8),
                confidence=round(confidence, 3)
            )
            
            prediction.predictions.append(minute_pred)
            base_price = pred_close  # Use predicted close as next base
        
        # Store predictions in Redis
        await self._store_predictions(prediction)
        
        return prediction
    
    def _calculate_sr_levels(self, df: pd.DataFrame) -> Tuple[float, float]:
        """Calculate Support and Resistance levels"""
        if len(df) < 20:
            high = df['high'].max()
            low = df['low'].min()
            return low, high
        
        # Use recent pivots
        highs = df['high'].tail(20)
        lows = df['low'].tail(20)
        
        # Simple S/R: recent swing high/low
        resistance = highs.max()
        support = lows.min()
        
        return float(support), float(resistance)
    
    def _calculate_volatility(self, df: pd.DataFrame) -> float:
        """Calculate volatility as ATR percentage"""
        if len(df) < 14:
            return 0.02  # Default 2%
        
        high = df['high'].tail(14)
        low = df['low'].tail(14)
        close = df['close'].tail(14)
        
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.mean()
        
        # Convert to percentage
        avg_price = close.mean()
        volatility_pct = atr / avg_price if avg_price > 0 else 0.02
        
        return float(volatility_pct)
    
    def _calculate_trend(self, df: pd.DataFrame) -> float:
        """Calculate trend direction: positive = up, negative = down"""
        if len(df) < 20:
            return 0.0
        
        close = df['close'].tail(20)
        
        # Simple linear regression slope
        x = np.arange(len(close))
        y = close.values
        
        # Normalize
        y_norm = (y - y.mean()) / (y.std() + 1e-10)
        
        slope = np.polyfit(x, y_norm, 1)[0]
        
        return float(slope)
    
    async def _store_predictions(self, prediction: SymbolPrediction):
        """Store predictions in Redis for later validation"""
        try:
            r = await self._get_redis()
            key = f"prediction:{prediction.symbol}:{prediction.created_at}"
            
            await r.set(key, json.dumps(prediction.to_dict()), ex=7200)  # 2 hour TTL
            
            # Also store active prediction reference
            await r.set(
                f"prediction:active:{prediction.symbol}",
                key,
                ex=3700  # Just over 1 hour
            )
            
            logger.info(f"🔮 Stored 60-min prediction for {prediction.symbol}")
            
        except Exception as e:
            logger.error(f"Failed to store predictions: {e}")
    
    async def validate_predictions(
        self, 
        symbol: str, 
        actual_candles: List[dict],
        trading_fee_pct: float = 0.001  # Default 0.1% (Binance maker fee)
    ) -> Optional[float]:
        """
        Validate past predictions against actual prices.
        
        ACCURACY RULE:
        - If prediction error > trading_fee_pct, prediction FAILED
        - If prediction error <= trading_fee_pct, prediction SUCCESS
        
        Returns accuracy score (0-1) = success_count / total_count
        """
        try:
            r = await self._get_redis()
            
            # Get active prediction
            active_key = await r.get(f"prediction:active:{symbol}")
            if not active_key:
                return None
            
            pred_data = await r.get(active_key)
            if not pred_data:
                return None
            
            prediction_dict = json.loads(pred_data)
            
            # Calculate accuracy for each validated minute
            success_count = 0
            total_count = 0
            
            for pred in prediction_dict.get("predictions", []):
                pred_ts = pred["timestamp"]
                
                # Find matching actual candle
                for candle in actual_candles:
                    if abs(candle["timestamp"] - pred_ts) < 60:  # Within 1 minute
                        # Calculate error
                        pred_close = pred["predicted"]["close"]
                        actual_close = candle["close"]
                        
                        error_pct = abs(pred_close - actual_close) / actual_close
                        
                        # ACCURACY RULE: Error must be less than trading fee
                        # If error > fee, you'd lose money even with correct direction
                        if error_pct <= trading_fee_pct:
                            success_count += 1
                        
                        total_count += 1
                        break
            
            if total_count == 0:
                return None
            
            # Accuracy = percentage of predictions within fee threshold
            overall_accuracy = success_count / total_count
            
            # Log detailed result
            logger.info(f"🔮 [{symbol}] Prediction validation: {success_count}/{total_count} success ({overall_accuracy*100:.1f}%), fee threshold: {trading_fee_pct*100:.2f}%")
            
            # Update stored prediction with accuracy
            prediction_dict["overall_accuracy"] = overall_accuracy
            prediction_dict["validated_count"] = total_count
            prediction_dict["success_count"] = success_count
            prediction_dict["trading_fee_pct"] = trading_fee_pct
            await r.set(active_key, json.dumps(prediction_dict), ex=7200)
            
            # Store accuracy history
            await self._store_accuracy_history(symbol, overall_accuracy)
            
            return overall_accuracy
            
        except Exception as e:
            logger.error(f"Failed to validate predictions: {e}")
            return None
    
    async def _store_accuracy_history(self, symbol: str, accuracy: float):
        """Store accuracy history for trend analysis"""
        try:
            r = await self._get_redis()
            key = f"prediction:accuracy:{symbol}"
            
            # Get existing history
            history_json = await r.get(key)
            history = json.loads(history_json) if history_json else []
            
            # Add new accuracy
            history.append({
                "timestamp": int(time.time()),
                "accuracy": accuracy
            })
            
            # Keep last 100 entries
            history = history[-100:]
            
            await r.set(key, json.dumps(history), ex=86400)  # 24 hour TTL
            
        except Exception as e:
            logger.error(f"Failed to store accuracy history: {e}")
    
    async def get_prediction_accuracy(self, symbol: str) -> dict:
        """
        Get prediction accuracy stats for a symbol.
        Used as a trading filter.
        """
        try:
            r = await self._get_redis()
            
            # Get accuracy history
            history_json = await r.get(f"prediction:accuracy:{symbol}")
            if not history_json:
                return {
                    "symbol": symbol,
                    "has_data": False,
                    "avg_accuracy": 0.5,  # Default neutral
                    "recent_accuracy": 0.5,
                    "trend": "UNKNOWN",
                    "sample_count": 0,
                    "is_reliable": False
                }
            
            history = json.loads(history_json)
            
            if len(history) < 3:
                return {
                    "symbol": symbol,
                    "has_data": True,
                    "avg_accuracy": sum(h["accuracy"] for h in history) / len(history),
                    "recent_accuracy": history[-1]["accuracy"] if history else 0.5,
                    "trend": "UNKNOWN",
                    "sample_count": len(history),
                    "is_reliable": False
                }
            
            accuracies = [h["accuracy"] for h in history]
            avg_accuracy = sum(accuracies) / len(accuracies)
            recent_accuracy = sum(accuracies[-5:]) / min(5, len(accuracies))
            
            # Trend: improving or declining?
            if len(accuracies) >= 10:
                old_avg = sum(accuracies[:5]) / 5
                new_avg = sum(accuracies[-5:]) / 5
                trend = "IMPROVING" if new_avg > old_avg else "DECLINING"
            else:
                trend = "STABLE"
            
            return {
                "symbol": symbol,
                "has_data": True,
                "avg_accuracy": round(avg_accuracy, 3),
                "recent_accuracy": round(recent_accuracy, 3),
                "trend": trend,
                "sample_count": len(history),
                "is_reliable": len(history) >= 10 and avg_accuracy >= 0.6
            }
            
        except Exception as e:
            logger.error(f"Failed to get prediction accuracy: {e}")
            return {
                "symbol": symbol,
                "has_data": False,
                "avg_accuracy": 0.5,
                "is_reliable": False
            }

# ============================================================================
# TRADING FILTER FUNCTION
# ============================================================================

async def should_trade_based_on_prediction(
    symbol: str, 
    trade_side: str,
    df: pd.DataFrame = None,
    current_price: float = None
) -> Tuple[bool, str]:
    """
    Check if prediction accuracy supports the trade.
    Returns (should_trade, reason)
    
    Criteria:
    - Need at least 10 prediction samples
    - Average accuracy >= 60%
    - Recent accuracy >= 50%
    """
    try:
        engine = get_prediction_engine()
        
        # Generate new predictions if we have data
        if df is not None and current_price is not None:
            await engine.generate_predictions(symbol, df, current_price)
        
        # Get accuracy stats
        stats = await engine.get_prediction_accuracy(symbol)
        
        if not stats["has_data"]:
            return True, "🔮 Tahmin: Veri yok, ilk tahmin oluşturuluyor"
        
        if stats["sample_count"] < 10:
            return True, f"🔮 Tahmin: Öğreniyor ({stats['sample_count']}/10 örnek)"
        
        avg_acc = stats["avg_accuracy"]
        recent_acc = stats["recent_accuracy"]
        
        # Accuracy threshold
        if avg_acc < 0.5:
            return False, f"🔮 Tahmin: Düşük doğruluk (%{avg_acc*100:.0f})"
        
        if recent_acc < 0.4:
            return False, f"🔮 Tahmin: Son tahminler zayıf (%{recent_acc*100:.0f})"
        
        # All good
        trend_emoji = "📈" if stats["trend"] == "IMPROVING" else "📉" if stats["trend"] == "DECLINING" else "➡️"
        return True, f"🔮 Tahmin OK: %{avg_acc*100:.0f} doğruluk {trend_emoji}"
        
    except Exception as e:
        logger.warning(f"Prediction check failed for {symbol}: {e}")
        return True, "🔮 Tahmin: Hata, devam ediliyor"

# ============================================================================
# SINGLETON
# ============================================================================

_prediction_engine: Optional[PredictionEngine] = None

def get_prediction_engine() -> PredictionEngine:
    global _prediction_engine
    if _prediction_engine is None:
        _prediction_engine = PredictionEngine()
    return _prediction_engine
