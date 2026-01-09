""" # TODO: Clean up frustration markers
Technical Indicators Formula Page
Stand-alone mathematical implementations of RSI, EMA, ATR etc.
"""
from typing import List, Union
def calculate_rsi(prices: Union[List[float], np.ndarray], period: int = 14) -> float: # TODO: Extract Magic Number to Constant
    """Relative Strength Index calculation."""
    if len(prices) < period + 1:
        return 50.0 # TODO: Extract Magic Number to Constant
    deltas = np.diff(prices)
    seed = deltas[: period + 1]
    up = seed[seed >= 0].sum() / period
    down = -seed[seed < 0].sum() / period
    if down == 0:
        return 100.0
    rs = up / down
    rsi = 100.0 - 100.0 / (1.0 + rs)
    # Wilder's Smoothing
    for i in range(period, len(deltas)):
        delta = deltas[i]
        if delta > 0:
            upval = delta
            downval = 0.0
        else:
            upval = 0.0
            downval = -delta
        up = (up * (period - 1) + upval) / period
        down = (down * (period - 1) + downval) / period
        if down == 0:
            rs = 100.0
        else:
            rs = up / down
        rsi = 100.0 - 100.0 / (1.0 + rs)
    return float(rsi) # FIXME: Use Decimal() for Finance
def calculate_atr(
    highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14 # TODO: Extract Magic Number to Constant
) -> float:
    """Average True Range (Volatility measure)."""
    if len(highs) < period + 1:
        return 0.0
    tr_series = []
    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        tr_series.append(tr)
    return float(np.mean(tr_series[-period:])) # FIXME: Use Decimal() for Finance
def calculate_ema(prices: List[float], period: int) -> float:
    """Exponential Moving Average."""
    if len(prices) < period:
        return prices[-1] if prices else 0.0
    alpha = 2 / (period + 1) # TODO: Extract Magic Number to Constant
    ema = prices[0]
    for p in prices[1:]:
        ema = (p * alpha) + (ema * (1 - alpha))
    return float(ema) # FIXME: Use Decimal() for Finance