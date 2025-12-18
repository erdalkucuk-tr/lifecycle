"""
Multi-Timeframe Trend Signal Service
Analyzes trend across multiple timeframes for stronger signals.
"""
import httpx
import pandas as pd
import logging
from typing import Dict, List, Tuple
from datetime import datetime
from enum import Enum

logger = logging.getLogger("trend-service")


class TrendDirection(Enum):
    STRONG_UPTREND = "STRONG_UPTREND"
    UPTREND = "UPTREND"
    NEUTRAL = "NEUTRAL"
    DOWNTREND = "DOWNTREND"
    STRONG_DOWNTREND = "STRONG_DOWNTREND"


# Cache for trend data
_trend_cache: Dict[str, Dict] = {}


async def fetch_ohlcv(symbol: str, interval: str, limit: int = 100) -> pd.DataFrame:
    """Fetch OHLCV data from Binance."""
    url = f"https://api.binance.com/api/v3/klines"
    params = {
        "symbol": symbol,
        "interval": interval,
        "limit": limit
    }
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json()
                df = pd.DataFrame(data, columns=[
                    'time', 'open', 'high', 'low', 'close', 'volume',
                    'close_time', 'q_vol', 'trades', 'tb_base', 'tb_quote', 'ignore'
                ])
                for col in ['open', 'high', 'low', 'close', 'volume']:
                    df[col] = pd.to_numeric(df[col])
                return df
    except Exception as e:
        logger.warning(f"Failed to fetch {interval} data for {symbol}: {e}")
    
    return pd.DataFrame()


def calculate_ema(df: pd.DataFrame, period: int) -> pd.Series:
    """Calculate EMA."""
    return df['close'].ewm(span=period, adjust=False).mean()


def calculate_adx(df: pd.DataFrame, period: int = 14) -> float:
    """Calculate ADX (Average Directional Index) for trend strength."""
    try:
        high = df['high']
        low = df['low']
        close = df['close']
        
        # Calculate +DM and -DM
        plus_dm = high.diff()
        minus_dm = low.diff().abs()
        
        plus_dm[plus_dm < 0] = 0
        minus_dm[minus_dm < 0] = 0
        
        # Calculate TR
        tr1 = high - low
        tr2 = (high - close.shift()).abs()
        tr3 = (low - close.shift()).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # Smooth with EMA
        atr = tr.ewm(span=period, adjust=False).mean()
        plus_di = 100 * (plus_dm.ewm(span=period, adjust=False).mean() / atr)
        minus_di = 100 * (minus_dm.ewm(span=period, adjust=False).mean() / atr)
        
        # Calculate DX and ADX
        dx = 100 * (abs(plus_di - minus_di) / (plus_di + minus_di))
        adx = dx.ewm(span=period, adjust=False).mean()
        
        return float(adx.iloc[-1]) if not pd.isna(adx.iloc[-1]) else 0
    except:
        return 0


def analyze_single_timeframe(df: pd.DataFrame) -> Tuple[TrendDirection, float]:
    """
    Analyze trend for a single timeframe.
    Returns (direction, strength)
    """
    if df.empty or len(df) < 50:
        return TrendDirection.NEUTRAL, 0.0
    
    # Calculate EMAs
    ema_9 = calculate_ema(df, 9)
    ema_21 = calculate_ema(df, 21)
    ema_50 = calculate_ema(df, 50)
    
    current_price = float(df['close'].iloc[-1])
    ema_9_val = float(ema_9.iloc[-1])
    ema_21_val = float(ema_21.iloc[-1])
    ema_50_val = float(ema_50.iloc[-1])
    
    # Calculate ADX for trend strength
    adx = calculate_adx(df)
    
    # Determine trend direction
    score = 0
    
    # Price vs EMAs
    if current_price > ema_9_val:
        score += 1
    else:
        score -= 1
        
    if current_price > ema_21_val:
        score += 1
    else:
        score -= 1
        
    if current_price > ema_50_val:
        score += 1
    else:
        score -= 1
    
    # EMA alignment
    if ema_9_val > ema_21_val > ema_50_val:
        score += 2  # Perfect bullish alignment
    elif ema_9_val < ema_21_val < ema_50_val:
        score -= 2  # Perfect bearish alignment
    
    # EMA crossovers (recent)
    if len(ema_9) >= 2:
        if ema_9.iloc[-1] > ema_21.iloc[-1] and ema_9.iloc[-2] <= ema_21.iloc[-2]:
            score += 1  # Golden cross
        elif ema_9.iloc[-1] < ema_21.iloc[-1] and ema_9.iloc[-2] >= ema_21.iloc[-2]:
            score -= 1  # Death cross
    
    # Normalize score to [-1, 1]
    normalized_score = max(-1, min(1, score / 5))
    
    # Apply ADX as strength multiplier
    strength = abs(normalized_score) * min(1, adx / 50)  # ADX > 50 = max strength
    
    # Determine direction
    if normalized_score >= 0.6:
        direction = TrendDirection.STRONG_UPTREND
    elif normalized_score >= 0.2:
        direction = TrendDirection.UPTREND
    elif normalized_score <= -0.6:
        direction = TrendDirection.STRONG_DOWNTREND
    elif normalized_score <= -0.2:
        direction = TrendDirection.DOWNTREND
    else:
        direction = TrendDirection.NEUTRAL
    
    return direction, strength


async def get_multi_timeframe_trend(symbol: str) -> Dict:
    """
    Analyze trend across multiple timeframes.
    Returns aggregated trend signal.
    """
    # Check cache (5 minute expiry)
    cache_key = symbol
    if cache_key in _trend_cache:
        cached = _trend_cache[cache_key]
        if (datetime.now() - cached["timestamp"]).seconds < 300:
            return cached["data"]
    
    timeframes = {
        "15m": {"weight": 0.15, "df": None},
        "1h": {"weight": 0.25, "df": None},
        "4h": {"weight": 0.35, "df": None},
        "1d": {"weight": 0.25, "df": None},
    }
    
    # Fetch data for each timeframe
    for tf in timeframes:
        df = await fetch_ohlcv(symbol, tf, limit=100)
        timeframes[tf]["df"] = df
    
    # Analyze each timeframe
    results = {}
    weighted_score = 0
    total_weight = 0
    
    for tf, data in timeframes.items():
        df = data["df"]
        weight = data["weight"]
        
        if df is not None and not df.empty:
            direction, strength = analyze_single_timeframe(df)
            
            # Convert direction to score
            direction_scores = {
                TrendDirection.STRONG_UPTREND: 1.0,
                TrendDirection.UPTREND: 0.5,
                TrendDirection.NEUTRAL: 0.0,
                TrendDirection.DOWNTREND: -0.5,
                TrendDirection.STRONG_DOWNTREND: -1.0,
            }
            
            tf_score = direction_scores[direction]
            weighted_score += tf_score * weight
            total_weight += weight
            
            results[tf] = {
                "direction": direction.value,
                "strength": round(strength, 2),
                "score": round(tf_score, 2)
            }
    
    # Calculate aggregate score
    if total_weight > 0:
        final_score = weighted_score / total_weight
    else:
        final_score = 0
    
    # Determine overall trend
    if final_score >= 0.5:
        overall_trend = TrendDirection.STRONG_UPTREND
        signal = "BUY"
        recommendation = "Strong uptrend across multiple timeframes. Good buying opportunity."
    elif final_score >= 0.2:
        overall_trend = TrendDirection.UPTREND
        signal = "BUY"
        recommendation = "Uptrend detected. Consider buying on pullbacks."
    elif final_score <= -0.5:
        overall_trend = TrendDirection.STRONG_DOWNTREND
        signal = "SELL"
        recommendation = "Strong downtrend across multiple timeframes. Avoid buying."
    elif final_score <= -0.2:
        overall_trend = TrendDirection.DOWNTREND
        signal = "SELL"
        recommendation = "Downtrend detected. Consider taking profits."
    else:
        overall_trend = TrendDirection.NEUTRAL
        signal = "HOLD"
        recommendation = "No clear trend. Wait for direction."
    
    result = {
        "symbol": symbol,
        "overall_trend": overall_trend.value,
        "signal": signal,
        "score": round(final_score, 3),
        "timeframes": results,
        "recommendation": recommendation,
        "timestamp": datetime.now().isoformat()
    }
    
    # Cache result
    _trend_cache[cache_key] = {
        "timestamp": datetime.now(),
        "data": result
    }
    
    return result


async def should_trade_based_on_trend(symbol: str, trade_side: str) -> Tuple[bool, str]:
    """
    Check if multi-timeframe trend supports the trade.
    Returns (should_trade, reason)
    """
    try:
        trend_data = await get_multi_timeframe_trend(symbol)
        
        overall_trend = trend_data["overall_trend"]
        trend_score = trend_data["score"]
        
        # Check trend alignment with trade direction
        if trade_side == "BUY":
            if overall_trend == TrendDirection.STRONG_DOWNTREND.value:
                return False, f"Strong downtrend ({trend_score:.2f}), avoid buying"
            elif overall_trend == TrendDirection.DOWNTREND.value and trend_score < -0.3:
                return False, f"Downtrend ({trend_score:.2f}), risky to buy"
        
        elif trade_side == "SELL":
            if overall_trend == TrendDirection.STRONG_UPTREND.value:
                return False, f"Strong uptrend ({trend_score:.2f}), avoid selling"
            elif overall_trend == TrendDirection.UPTREND.value and trend_score > 0.3:
                return False, f"Uptrend ({trend_score:.2f}), risky to sell"
        
        # Trend is aligned or neutral
        aligned = "aligned" if (
            (trade_side == "BUY" and trend_score > 0) or
            (trade_side == "SELL" and trend_score < 0)
        ) else "neutral"
        
        return True, f"Trend {aligned} ({overall_trend}, score: {trend_score:.2f})"
        
    except Exception as e:
        logger.warning(f"Trend check failed for {symbol}: {e}")
        return True, "Trend check unavailable, proceeding"
