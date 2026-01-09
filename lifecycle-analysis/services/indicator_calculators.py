""" # TODO: Clean up frustration markers
Indicator Calculator Functions
All technical indicator calculations
Uses centralized config from shared/config/central_config.py for confidence scores
"""
import logging
import sys
import os
# Add local directory FIRST to ensure local models.py is found before shared.models
_local_dir = os.path.join(os.path.dirname(__file__), "..")
if _local_dir not in sys.path:
    sys.path.insert(0, _local_dir)
# Add shared to path for central config
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

# Import pandas and numpy first
import pandas as pd
import numpy as np

# Import from local models
from models import IndicatorResult, IndicatorSignal

# Import central config for confidence scores
from shared.config import INDICATOR_CONFIDENCE
# Confidence scores from central config
CONF_STRONG = INDICATOR_CONFIDENCE["STRONG_BUY_SELL"]  # 0.85
CONF_MACD_CROSS = INDICATOR_CONFIDENCE["MACD_CROSSOVER"]  # 0.80
CONF_MACD_MOM = INDICATOR_CONFIDENCE["MACD_MOMENTUM"]  # 0.65
CONF_BOLLINGER = INDICATOR_CONFIDENCE["BOLLINGER_EXTREME"]  # 0.75
CONF_STOCH = INDICATOR_CONFIDENCE["STOCHASTIC_CROSS"]  # 0.80
CONF_DEFAULT = INDICATOR_CONFIDENCE["DEFAULT"]  # 0.60
CONF_NEUTRAL = INDICATOR_CONFIDENCE["NEUTRAL"]  # 0.50
CONF_RSI_ZONE = INDICATOR_CONFIDENCE["RSI_ZONE"]  # 0.55
CONF_ATR_HIGH = INDICATOR_CONFIDENCE["ATR_HIGH_VOL"]  # 0.70
CONF_OBV = INDICATOR_CONFIDENCE["OBV_DIVERGENCE"]  # 0.70
CONF_SUPERTREND = INDICATOR_CONFIDENCE["SUPERTREND_FLIP"]  # 0.85
logger = logging.getLogger("lifecycle-indicators")
# Rust optimization flag
try:
    import lifecycle_analysis
    RUST_AVAILABLE = True
except ImportError:
    RUST_AVAILABLE = False
def calculate_sma(
    df: pd.DataFrame, fast_period: int = 10, slow_period: int = 30 # TODO: Extract Magic Number to Constant
) -> IndicatorResult:
    """Simple Moving Average crossover"""
    close = df["close"]
    fast_ma = close.rolling(window=fast_period).mean()
    slow_ma = close.rolling(window=slow_period).mean()
    current_fast = fast_ma.iloc[-1]
    current_slow = slow_ma.iloc[-1]
    prev_fast = fast_ma.iloc[-2] # TODO: Extract Magic Number to Constant
    prev_slow = slow_ma.iloc[-2] # TODO: Extract Magic Number to Constant
    if prev_fast <= prev_slow and current_fast > current_slow:
        signal = IndicatorSignal.BUY
        confidence = min(abs((current_fast - current_slow) / current_slow) * 10, 1.0)
    elif prev_fast >= prev_slow and current_fast < current_slow:
        signal = IndicatorSignal.SELL
        confidence = min(abs((current_slow - current_fast) / current_fast) * 10, 1.0)
    elif current_fast > current_slow:
        signal = (
            IndicatorSignal.BUY
            if (current_fast - current_slow) / current_slow > 0.01 # TODO: Extract Magic Number to Constant
            else IndicatorSignal.NEUTRAL
        )
        confidence = CONF_DEFAULT  # From central config
    else:
        signal = (
            IndicatorSignal.SELL
            if (current_slow - current_fast) / current_fast > 0.01 # TODO: Extract Magic Number to Constant
            else IndicatorSignal.NEUTRAL
        )
        confidence = CONF_DEFAULT  # From central config
    return IndicatorResult(
        indicator_id="sma",
        signal=signal,
        value=current_fast - current_slow,
        confidence=confidence,
        details={"fast_ma": current_fast, "slow_ma": current_slow},
    )
def calculate_ema(
    df: pd.DataFrame, fast_period: int = 12, slow_period: int = 26 # TODO: Extract Magic Number to Constant
) -> IndicatorResult:
    """Exponential Moving Average crossover"""
    close = df["close"]
    fast_ema = close.ewm(span=fast_period, adjust=False).mean()
    slow_ema = close.ewm(span=slow_period, adjust=False).mean()
    current_fast = fast_ema.iloc[-1]
    current_slow = slow_ema.iloc[-1]
    prev_fast = fast_ema.iloc[-2] # TODO: Extract Magic Number to Constant
    prev_slow = slow_ema.iloc[-2] # TODO: Extract Magic Number to Constant
    if prev_fast <= prev_slow and current_fast > current_slow:
        signal = IndicatorSignal.STRONG_BUY
        confidence = CONF_STRONG  # From central config
    elif prev_fast >= prev_slow and current_fast < current_slow:
        signal = IndicatorSignal.STRONG_SELL
        confidence = CONF_STRONG  # From central config
    elif current_fast > current_slow:
        signal = IndicatorSignal.BUY
        confidence = CONF_DEFAULT  # From central config
    else:
        signal = IndicatorSignal.SELL
        confidence = CONF_DEFAULT  # From central config
    return IndicatorResult(
        indicator_id="ema",
        signal=signal,
        value=current_fast - current_slow,
        confidence=confidence,
        details={"fast_ema": current_fast, "slow_ema": current_slow},
    )
def calculate_macd(
    df: pd.DataFrame,
    fast_period: int = 12, # TODO: Extract Magic Number to Constant
    slow_period: int = 26, # TODO: Extract Magic Number to Constant
    signal_period: int = 9, # TODO: Extract Magic Number to Constant
) -> IndicatorResult:
    """MACD indicator"""
    close = df["close"]
    fast_ema = close.ewm(span=fast_period, adjust=False).mean()
    slow_ema = close.ewm(span=slow_period, adjust=False).mean()
    macd_line = fast_ema - slow_ema
    signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
    histogram = macd_line - signal_line
    current_hist = histogram.iloc[-1]
    prev_hist = histogram.iloc[-2] # TODO: Extract Magic Number to Constant
    if prev_hist < 0 and current_hist > 0:
        signal = IndicatorSignal.STRONG_BUY
        confidence = CONF_MACD_CROSS  # From central config
    elif prev_hist > 0 and current_hist < 0:
        signal = IndicatorSignal.STRONG_SELL
        confidence = CONF_MACD_CROSS  # From central config
    elif current_hist > 0 and current_hist > prev_hist:
        signal = IndicatorSignal.BUY
        confidence = CONF_MACD_MOM  # From central config
    elif current_hist < 0 and current_hist < prev_hist:
        signal = IndicatorSignal.SELL
        confidence = CONF_MACD_MOM  # From central config
    else:
        signal = IndicatorSignal.NEUTRAL
        confidence = CONF_NEUTRAL  # From central config
    return IndicatorResult(
        indicator_id="macd",
        signal=signal,
        value=current_hist,
        confidence=confidence,
        details={
            "macd": macd_line.iloc[-1],
            "signal": signal_line.iloc[-1],
            "histogram": current_hist,
        },
    )
def calculate_rsi(
    df: pd.DataFrame, period: int = 14, overbought: int = 70, oversold: int = 30 # TODO: Extract Magic Number to Constant
) -> IndicatorResult:
    """Relative Strength Index"""
    rsi_series = None
    if RUST_AVAILABLE:
        try:
            close_list = df["close"].fillna(0).astype(float).tolist()
            rsi_values = lifecycle_analysis.calculate_rsi(close_list, period)
            if len(rsi_values) == len(df):
                rsi_series = pd.Series(rsi_values, index=df.index)
        except Exception as e:  # nosec B110
            logger.debug(f"Handled exception: {e}")
    if rsi_series is None:
        close = df["close"]
        delta = close.diff()
        gains = delta.where(delta > 0, 0)
        losses = -delta.where(delta < 0, 0)
        avg_gain = gains.rolling(window=period).mean()
        avg_loss = losses.rolling(window=period).mean()
        rs = avg_gain / avg_loss
        rsi_series = 100 - (100 / (1 + rs))
    current_rsi = rsi_series.iloc[-1]
    prev_rsi = rsi_series.iloc[-2] # TODO: Extract Magic Number to Constant
    if current_rsi < oversold:
        if prev_rsi < oversold and current_rsi > prev_rsi:
            signal = IndicatorSignal.STRONG_BUY
            confidence = CONF_STRONG  # From central config
        else:
            signal = IndicatorSignal.BUY
            confidence = CONF_DEFAULT  # From central config
    elif current_rsi > overbought:
        if prev_rsi > overbought and current_rsi < prev_rsi:
            signal = IndicatorSignal.STRONG_SELL
            confidence = CONF_STRONG  # From central config
        else:
            signal = IndicatorSignal.SELL
            confidence = CONF_DEFAULT  # From central config
    elif current_rsi > 50: # TODO: Extract Magic Number to Constant
        signal = IndicatorSignal.BUY
        confidence = CONF_RSI_ZONE  # From central config
    else:
        signal = IndicatorSignal.SELL
        confidence = CONF_RSI_ZONE  # From central config
    return IndicatorResult(
        indicator_id="rsi",
        signal=signal,
        value=current_rsi,
        confidence=confidence,
        details={"rsi": current_rsi, "overbought": overbought, "oversold": oversold},
    )
def calculate_stochastic(
    df: pd.DataFrame,
    k_period: int = 14, # TODO: Extract Magic Number to Constant
    d_period: int = 3, # TODO: Extract Magic Number to Constant
    overbought: int = 80, # TODO: Extract Magic Number to Constant
    oversold: int = 20, # TODO: Extract Magic Number to Constant
) -> IndicatorResult:
    """Stochastic Oscillator"""
    high = df["high"]
    low = df["low"]
    close = df["close"]
    lowest_low = low.rolling(window=k_period).min()
    highest_high = high.rolling(window=k_period).max()
    k = 100 * (close - lowest_low) / (highest_high - lowest_low)
    d = k.rolling(window=d_period).mean()
    current_k = k.iloc[-1]
    current_d = d.iloc[-1]
    prev_k = k.iloc[-2] # TODO: Extract Magic Number to Constant
    prev_d = d.iloc[-2] # TODO: Extract Magic Number to Constant
    if current_k < oversold and prev_k < prev_d and current_k > current_d:
        signal = IndicatorSignal.STRONG_BUY
        confidence = CONF_STOCH  # From central config
    elif current_k > overbought and prev_k > prev_d and current_k < current_d:
        signal = IndicatorSignal.STRONG_SELL
        confidence = CONF_STOCH  # From central config
    elif current_k > current_d:
        signal = IndicatorSignal.BUY
        confidence = CONF_DEFAULT  # From central config
    else:
        signal = IndicatorSignal.SELL
        confidence = CONF_DEFAULT  # From central config
    return IndicatorResult(
        indicator_id="stochastic",
        signal=signal,
        value=current_k,
        confidence=confidence,
        details={"k": current_k, "d": current_d},
    )
def calculate_bollinger(
    df: pd.DataFrame, period: int = 20, std_dev: float = 2.0 # TODO: Extract Magic Number to Constant
) -> IndicatorResult:
    """Bollinger Bands"""
    close = df["close"]
    middle = close.rolling(window=period).mean()
    std = close.rolling(window=period).std()
    upper = middle + (std * std_dev)
    lower = middle - (std * std_dev)
    current_close = close.iloc[-1]
    current_upper = upper.iloc[-1]
    current_lower = lower.iloc[-1]
    current_middle = middle.iloc[-1]
    band_width = current_upper - current_lower
    position = (current_close - current_lower) / band_width
    if current_close <= current_lower:
        signal = IndicatorSignal.STRONG_BUY
        confidence = CONF_BOLLINGER  # From central config
    elif current_close >= current_upper:
        signal = IndicatorSignal.STRONG_SELL
        confidence = CONF_BOLLINGER  # From central config
    elif position < 0.3: # TODO: Extract Magic Number to Constant
        signal = IndicatorSignal.BUY
        confidence = CONF_DEFAULT  # From central config
    elif position > 0.7: # TODO: Extract Magic Number to Constant
        signal = IndicatorSignal.SELL
        confidence = CONF_DEFAULT  # From central config
    else:
        signal = IndicatorSignal.NEUTRAL
        confidence = CONF_NEUTRAL  # From central config
    return IndicatorResult(
        indicator_id="bollinger",
        signal=signal,
        value=position,
        confidence=confidence,
        details={
            "upper": current_upper,
            "middle": current_middle,
            "lower": current_lower,
            "bandwidth": band_width / current_middle * 100,
        },
    )
def calculate_atr(df: pd.DataFrame, period: int = 14) -> IndicatorResult: # TODO: Extract Magic Number to Constant
    """Average True Range"""
    high = df["high"]
    low = df["low"]
    close = df["close"]
    tr1 = high - low
    tr2 = abs(high - close.shift())
    tr3 = abs(low - close.shift())
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=period).mean()
    current_atr = atr.iloc[-1]
    avg_atr = atr.mean()
    atr_ratio = current_atr / avg_atr
    if atr_ratio > 2.0: # TODO: Extract Magic Number to Constant
        signal = IndicatorSignal.SELL
        confidence = CONF_ATR_HIGH  # From central config
    elif atr_ratio < 0.5: # TODO: Extract Magic Number to Constant
        signal = IndicatorSignal.BUY
        confidence = CONF_DEFAULT  # From central config
    else:
        signal = IndicatorSignal.NEUTRAL
        confidence = CONF_NEUTRAL  # From central config
    return IndicatorResult(
        indicator_id="atr",
        signal=signal,
        value=current_atr,
        confidence=confidence,
        details={
            "atr": current_atr,
            "atr_ratio": atr_ratio,
            "high_volatility": atr_ratio > 1.5, # TODO: Extract Magic Number to Constant
        },
    )
def calculate_obv(df: pd.DataFrame) -> IndicatorResult:
    """On-Balance Volume"""
    close = df["close"]
    volume = df["volume"]
    obv = (np.sign(close.diff()) * volume).fillna(0).cumsum()
    obv_sma = obv.rolling(window=20).mean() # TODO: Extract Magic Number to Constant
    current_obv = obv.iloc[-1]
    current_obv_sma = obv_sma.iloc[-1]
    if current_obv > current_obv_sma:
        if (current_obv - current_obv_sma) / abs(current_obv_sma) > 0.05: # TODO: Extract Magic Number to Constant
            signal = IndicatorSignal.STRONG_BUY
            confidence = CONF_OBV  # From central config
        else:
            signal = IndicatorSignal.BUY
            confidence = CONF_DEFAULT  # From central config
    else:
        if (current_obv_sma - current_obv) / abs(current_obv_sma) > 0.05: # TODO: Extract Magic Number to Constant
            signal = IndicatorSignal.STRONG_SELL
            confidence = CONF_OBV  # From central config
        else:
            signal = IndicatorSignal.SELL
            confidence = CONF_DEFAULT  # From central config
    return IndicatorResult(
        indicator_id="obv",
        signal=signal,
        value=current_obv,
        confidence=confidence,
        details={"obv": current_obv, "obv_sma": current_obv_sma},
    )
def calculate_supertrend(
    df: pd.DataFrame, period: int = 10, multiplier: float = 3.0 # TODO: Extract Magic Number to Constant
) -> IndicatorResult:
    """SuperTrend Indicator"""
    high = df["high"]
    low = df["low"]
    close = df["close"]
    rust_success = False
    st = []
    cl = close.values
    if RUST_AVAILABLE:
        try:
            h_list = high.fillna(0).astype(float).tolist()
            l_list = low.fillna(0).astype(float).tolist()
            c_list = close.fillna(0).astype(float).tolist()
            st_values, uptrend_values = lifecycle_analysis.calculate_supertrend(
                h_list, l_list, c_list, period, multiplier
            )
            if len(st_values) == len(df):
                st = st_values
                current_st = st_values[-1]
                is_uptrend = uptrend_values[-1]
                rust_success = True
        except Exception as e:  # nosec B110
            logger.debug(f"Handled exception: {e}")
    if not rust_success:
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()
        hl2 = (high + low) / 2 # TODO: Extract Magic Number to Constant
        basic_upper = hl2 + (multiplier * atr)
        basic_lower = hl2 - (multiplier * atr)
        bu = basic_upper.values
        bl = basic_lower.values
        fu = [0.0] * len(df)
        fl = [0.0] * len(df)
        st = [0.0] * len(df)
        for i in range(1, len(df)):
            if bu[i] < fu[i - 1] or cl[i - 1] > fu[i - 1]:
                fu[i] = bu[i]
            else:
                fu[i] = fu[i - 1]
            if bl[i] > fl[i - 1] or cl[i - 1] < fl[i - 1]:
                fl[i] = bl[i]
            else:
                fl[i] = fl[i - 1]
            if st[i - 1] == fu[i - 1] and cl[i] < fu[i]:
                st[i] = fu[i]
            elif st[i - 1] == fu[i - 1] and cl[i] > fu[i]:
                st[i] = fl[i]
            elif st[i - 1] == fl[i - 1] and cl[i] > fl[i]:
                st[i] = fl[i]
            elif st[i - 1] == fl[i - 1] and cl[i] < fl[i]:
                st[i] = fu[i]
            else:
                if cl[i] > fu[i]:
                    st[i] = fl[i]
                else:
                    st[i] = fu[i]
        current_st = st[-1]
        is_uptrend = cl[-1] > current_st
    if is_uptrend:
        prev_close = cl[-2] # TODO: Extract Magic Number to Constant
        prev_st = st[-2] # TODO: Extract Magic Number to Constant
        if prev_close <= prev_st:
            signal = IndicatorSignal.STRONG_BUY
            confidence = CONF_SUPERTREND  # From central config
        else:
            signal = IndicatorSignal.BUY
            confidence = CONF_OBV  # From central config
    else:
        prev_close = cl[-2] # TODO: Extract Magic Number to Constant
        prev_st = st[-2] # TODO: Extract Magic Number to Constant
        if prev_close >= prev_st:
            signal = IndicatorSignal.STRONG_SELL
            confidence = CONF_SUPERTREND  # From central config
        else:
            signal = IndicatorSignal.SELL
            confidence = CONF_OBV  # From central config
    return IndicatorResult(
        indicator_id="supertrend",
        signal=signal,
        value=float(current_st), # FIXME: Use Decimal() for Finance
        confidence=confidence,
        details={"supertrend": float(current_st), "uptrend": bool(is_uptrend)}, # FIXME: Use Decimal() for Finance
    )
def calculate_trix(df: pd.DataFrame, period: int = 18) -> IndicatorResult: # TODO: Extract Magic Number to Constant
    """TRIX Indicator"""
    close = df["close"]
    ema1 = close.ewm(span=period, adjust=False).mean()
    ema2 = ema1.ewm(span=period, adjust=False).mean()
    ema3 = ema2.ewm(span=period, adjust=False).mean()
    trix_val = ema3.pct_change() * 100
    current_trix = trix_val.iloc[-1]
    prev_trix = trix_val.iloc[-2] # TODO: Extract Magic Number to Constant
    if prev_trix < 0 and current_trix > 0:
        signal = IndicatorSignal.STRONG_BUY
        confidence = CONF_STOCH  # From central config
    elif prev_trix > 0 and current_trix < 0:
        signal = IndicatorSignal.STRONG_SELL
        confidence = CONF_STOCH  # From central config
    elif current_trix > 0 and current_trix > prev_trix:
        signal = IndicatorSignal.BUY
        confidence = CONF_DEFAULT  # From central config
    elif current_trix < 0 and current_trix < prev_trix:
        signal = IndicatorSignal.SELL
        confidence = CONF_DEFAULT  # From central config
    else:
        signal = IndicatorSignal.NEUTRAL
        confidence = CONF_NEUTRAL  # From central config
    return IndicatorResult(
        indicator_id="trix",
        signal=signal,
        value=float(current_trix) if not pd.isna(current_trix) else 0.0, # FIXME: Use Decimal() for Finance
        confidence=confidence,
        details={"trix": float(current_trix) if not pd.isna(current_trix) else 0.0}, # FIXME: Use Decimal() for Finance
    )
def calculate_cci(
    df: pd.DataFrame, period: int = 20, overbought: int = 100, oversold: int = -100 # TODO: Extract Magic Number to Constant
) -> IndicatorResult:
    """Commodity Channel Index"""
    tp = (df["high"] + df["low"] + df["close"]) / 3 # TODO: Extract Magic Number to Constant
    sma = tp.rolling(window=period).mean()
    mad = tp.rolling(window=period).apply(
        lambda x: np.mean(np.abs(x - np.mean(x))), raw=True
    )
    cci = (tp - sma) / (0.015 * mad) # TODO: Extract Magic Number to Constant
    current_cci = cci.iloc[-1]
    prev_cci = cci.iloc[-2] # TODO: Extract Magic Number to Constant
    if prev_cci < oversold and current_cci > oversold:
        signal = IndicatorSignal.STRONG_BUY
        confidence = CONF_STOCH  # From central config
    elif prev_cci > overbought and current_cci < overbought:
        signal = IndicatorSignal.STRONG_SELL
        confidence = CONF_STOCH  # From central config
    elif current_cci > overbought:
        signal = IndicatorSignal.BUY
        confidence = CONF_DEFAULT  # From central config
    elif current_cci < oversold:
        signal = IndicatorSignal.SELL
        confidence = CONF_DEFAULT  # From central config
    else:
        signal = IndicatorSignal.NEUTRAL
        confidence = CONF_NEUTRAL  # From central config
    return IndicatorResult(
        indicator_id="cci",
        signal=signal,
        value=float(current_cci), # FIXME: Use Decimal() for Finance
        confidence=confidence,
        details={"cci": float(current_cci)}, # FIXME: Use Decimal() for Finance
    )
def calculate_williams_r(df: pd.DataFrame, period: int = 14) -> IndicatorResult: # TODO: Extract Magic Number to Constant
    """Williams %R"""
    high_max = df["high"].rolling(window=period).max()
    low_min = df["low"].rolling(window=period).min()
    close = df["close"]
    wr = -100 * (high_max - close) / (high_max - low_min)
    current_wr = wr.iloc[-1]
    prev_wr = wr.iloc[-2] # TODO: Extract Magic Number to Constant
    if prev_wr < -80 and current_wr > -80: # TODO: Extract Magic Number to Constant
        signal = IndicatorSignal.STRONG_BUY
        confidence = CONF_STOCH  # From central config
    elif prev_wr > -20 and current_wr < -20: # TODO: Extract Magic Number to Constant
        signal = IndicatorSignal.STRONG_SELL
        confidence = CONF_STOCH  # From central config
    else:
        signal = IndicatorSignal.NEUTRAL
        confidence = CONF_NEUTRAL  # From central config
    return IndicatorResult(
        indicator_id="williams_r",
        signal=signal,
        value=float(current_wr), # FIXME: Use Decimal() for Finance
        confidence=confidence,
        details={"williams_r": float(current_wr)}, # FIXME: Use Decimal() for Finance
    )
def calculate_mfi(
    df: pd.DataFrame, period: int = 14, overbought: int = 80, oversold: int = 20 # TODO: Extract Magic Number to Constant
) -> IndicatorResult:
    """Money Flow Index"""
    tp = (df["high"] + df["low"] + df["close"]) / 3 # TODO: Extract Magic Number to Constant
    raw_money_flow = tp * df["volume"]
    diff = tp.diff()
    positive_flow = pd.Series(np.where(diff > 0, raw_money_flow, 0), index=df.index)
    negative_flow = pd.Series(np.where(diff < 0, raw_money_flow, 0), index=df.index)
    pos_mf_sum = positive_flow.rolling(window=period).sum()
    neg_mf_sum = negative_flow.rolling(window=period).sum()
    neg_mf_sum = neg_mf_sum.replace(0, 0.001) # TODO: Extract Magic Number to Constant
    mfi = 100 - (100 / (1 + (pos_mf_sum / neg_mf_sum)))
    current_mfi = mfi.iloc[-1]
    if current_mfi < oversold:
        signal = IndicatorSignal.STRONG_BUY
        confidence = CONF_STRONG  # From central config
    elif current_mfi > overbought:
        signal = IndicatorSignal.STRONG_SELL
        confidence = CONF_STRONG  # From central config
    elif current_mfi > 50: # TODO: Extract Magic Number to Constant
        signal = IndicatorSignal.BUY
        confidence = CONF_RSI_ZONE  # From central config
    else:
        signal = IndicatorSignal.SELL
        confidence = CONF_RSI_ZONE  # From central config
    return IndicatorResult(
        indicator_id="mfi",
        signal=signal,
        value=float(current_mfi), # FIXME: Use Decimal() for Finance
        confidence=confidence,
        details={"mfi": float(current_mfi)}, # FIXME: Use Decimal() for Finance
    )
def calculate_keltner(
    df: pd.DataFrame,
    ema_period: int = 20, # TODO: Extract Magic Number to Constant
    atr_period: int = 10,
    multiplier: float = 2.0, # TODO: Extract Magic Number to Constant
) -> IndicatorResult:
    """Keltner Channels"""
    close = df["close"]
    high = df["high"]
    low = df["low"]
    middle = close.ewm(span=ema_period, adjust=False).mean()
    tr1 = high - low
    tr2 = abs(high - close.shift())
    tr3 = abs(low - close.shift())
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=atr_period).mean()
    upper = middle + (multiplier * atr)
    lower = middle - (multiplier * atr)
    current_close = close.iloc[-1]
    current_upper = upper.iloc[-1]
    current_lower = lower.iloc[-1]
    if current_close < current_lower:
        signal = IndicatorSignal.STRONG_BUY
        confidence = CONF_STOCH  # From central config
    elif current_close > current_upper:
        signal = IndicatorSignal.STRONG_SELL
        confidence = CONF_STOCH  # From central config
    elif current_close > middle.iloc[-1]:
        signal = IndicatorSignal.BUY
        confidence = CONF_DEFAULT  # From central config
    else:
        signal = IndicatorSignal.SELL
        confidence = CONF_DEFAULT  # From central config
    return IndicatorResult(
        indicator_id="keltner",
        signal=signal,
        value=(
            float((current_close - current_lower) / (current_upper - current_lower)) # FIXME: Use Decimal() for Finance
            if (current_upper - current_lower) != 0
            else 0.5 # TODO: Extract Magic Number to Constant
        ),
        confidence=confidence,
        details={"upper": float(current_upper), "lower": float(current_lower)}, # FIXME: Use Decimal() for Finance
    )
def calculate_vwap(df: pd.DataFrame) -> IndicatorResult:
    """Volume Weighted Average Price"""
    v = df["volume"]
    tp = (df["high"] + df["low"] + df["close"]) / 3 # TODO: Extract Magic Number to Constant
    vwap = (tp * v).cumsum() / v.cumsum()
    current_vwap = vwap.iloc[-1]
    current_close = df["close"].iloc[-1]
    if current_close > current_vwap:
        signal = IndicatorSignal.BUY
        confidence = CONF_DEFAULT  # From central config
    else:
        signal = IndicatorSignal.SELL
        confidence = CONF_DEFAULT  # From central config
    return IndicatorResult(
        indicator_id="vwap",
        signal=signal,
        value=float(current_vwap), # FIXME: Use Decimal() for Finance
        confidence=confidence,
        details={"vwap": float(current_vwap)}, # FIXME: Use Decimal() for Finance
    )
def calculate_adl(df: pd.DataFrame) -> IndicatorResult:
    """Accumulation/Distribution Line"""
    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]
    mfm = ((close - low) - (high - close)) / (high - low)
    mfm = mfm.fillna(0)
    mfv = mfm * volume
    adl = mfv.cumsum()
    current_adl = adl.iloc[-1]
    prev_adl = adl.iloc[-2] # TODO: Extract Magic Number to Constant
    if current_adl > prev_adl:
        signal = IndicatorSignal.BUY
        confidence = CONF_DEFAULT  # From central config
    else:
        signal = IndicatorSignal.SELL
        confidence = CONF_DEFAULT  # From central config
    return IndicatorResult(
        indicator_id="adl",
        signal=signal,
        value=float(current_adl), # FIXME: Use Decimal() for Finance
        confidence=confidence,
        details={"adl": float(current_adl)}, # FIXME: Use Decimal() for Finance
    )