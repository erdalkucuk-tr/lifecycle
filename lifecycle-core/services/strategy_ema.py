import pandas as pd
import ccxt.async_support as ccxt
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Tuple, Union, Dict
from ta.trend import EMAIndicator, MACD
from ta.momentum import RSIIndicator
from ta.volatility import BollingerBands

logger = logging.getLogger("backtest")

async def fetch_historical_data(symbol: str, timeframe: str = "1h", limit: int = 100) -> pd.DataFrame:
    """
    Fetches OHLCV data from Binance (Public API).
    """
    exchange = ccxt.binance()
    try:
        ohlcv = await exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
    except Exception as e:
        logger.error(f"Failed to fetch data for {symbol} ({timeframe}): {e}")
        return pd.DataFrame()
    finally:
        await exchange.close()

async def get_current_price(symbol: str) -> float:
    """Get current price from Binance."""
    exchange = ccxt.binance()
    try:
        ticker = await exchange.fetch_ticker(symbol)
        return float(ticker['last'])
    except Exception as e:
        logger.error(f"Failed to fetch price for {symbol}: {e}")
        return 0.0
    finally:
        await exchange.close()

def calculate_score_from_df(df: pd.DataFrame) -> Tuple[float, float]:
    """
    Calculate confidence score from a DataFrame with OHLCV data.
    Returns (score, current_price)
    """
    if df.empty:
        return 0.5, 0.0

    # Technical Indicators (using 'ta' library)
    # 1. EMA
    ema50 = EMAIndicator(close=df['close'], window=50)
    ema200 = EMAIndicator(close=df['close'], window=200)
    df['EMA_50'] = ema50.ema_indicator()
    df['EMA_200'] = ema200.ema_indicator()
    
    # 2. RSI
    rsi = RSIIndicator(close=df['close'], window=14)
    df['RSI_14'] = rsi.rsi()
    
    # 3. MACD
    macd = MACD(close=df['close'], window_slow=26, window_fast=12, window_sign=9)
    df['MACD_12_26_9'] = macd.macd()
    df['MACDs_12_26_9'] = macd.macd_signal()
    
    # 4. Bollinger Bands
    bb = BollingerBands(close=df['close'], window=20, window_dev=2)
    df['BBL_20_2.0'] = bb.bollinger_lband()
    df['BBU_20_2.0'] = bb.bollinger_hband()
    
    last = df.iloc[-1]
    
    price = float(last['close'])
    ema_50 = last.get('EMA_50', 0)
    ema_200 = last.get('EMA_200', 0)
    rsi = last.get('RSI_14', 50)
    macd_line = last.get('MACD_12_26_9', 0)
    macd_signal = last.get('MACDs_12_26_9', 0)
    bb_lower = last.get('BBL_20_2.0', 0)
    bb_upper = last.get('BBU_20_2.0', 0)
    
    score = 0.5

    # Trend (40%)
    if price > ema_200:
        score += 0.1
    if ema_50 > ema_200:
        score += 0.1
    if price < ema_200:
        score -= 0.1
    if ema_50 < ema_200:
        score -= 0.1
        
    # Momentum (40%)
    if rsi < 30:
        score += 0.15
    elif rsi > 70:
        score -= 0.15
        
    if macd_line > macd_signal:
        score += 0.1
    else:
        score -= 0.1
        
    # Mean Reversion (20%)
    if price < bb_lower and bb_lower > 0:
        score += 0.1
    elif price > bb_upper and bb_upper > 0:
        score -= 0.1
        
    return max(0.0, min(1.0, score)), price

async def run_multi_timeframe_analysis(symbol: str) -> Tuple[float, float, Dict[str, float]]:
    """
    Multi-Timeframe Analysis (MTF).
    Analyzes 1h, 4h, and 1d timeframes and combines scores.
    
    Returns:
        (weighted_score, current_price, timeframe_scores)
    """
    # Fetch all timeframes concurrently
    exchange = ccxt.binance()
    try:
        tasks = [
            exchange.fetch_ohlcv(symbol, "1h", limit=200),
            exchange.fetch_ohlcv(symbol, "4h", limit=100),
            exchange.fetch_ohlcv(symbol, "1d", limit=50),
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
    finally:
        await exchange.close()
    
    timeframes = ["1h", "4h", "1d"]
    weights = {"1h": 0.40, "4h": 0.35, "1d": 0.25}  # Short-term weighted higher
    
    scores = {}
    current_price = 0.0
    
    for i, tf in enumerate(timeframes):
        if isinstance(results[i], Exception):
            logger.error(f"MTF Error for {symbol} {tf}: {results[i]}")
            scores[tf] = 0.5
            continue
            
        df = pd.DataFrame(results[i], columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        
        score, price = calculate_score_from_df(df)
        scores[tf] = score
        if tf == "1h":
            current_price = price
    
    # Calculate weighted score
    weighted_score = sum(scores[tf] * weights[tf] for tf in timeframes)
    
    logger.info(f"MTF {symbol}: 1h={scores.get('1h', 0.5):.2f} 4h={scores.get('4h', 0.5):.2f} 1d={scores.get('1d', 0.5):.2f} → Combined={weighted_score:.2f}")
    
    return weighted_score, current_price, scores

async def run_vectorized_strategy(symbol: str, return_price: bool = False, use_mtf: bool = True) -> Union[float, Tuple[float, float]]:
    """
    Runs strategy to determine Confidence Score (0.0 to 1.0).
    
    Args:
        symbol: Trading pair in CCXT format (e.g., "BTC/USDT")
        return_price: If True, returns (confidence, current_price) tuple
        use_mtf: If True, uses Multi-Timeframe Analysis
    
    Returns:
        confidence score (float) or (confidence, price) tuple
    """
    if use_mtf:
        weighted_score, current_price, _ = await run_multi_timeframe_analysis(symbol)
        logger.info(f"Strategy Consensus (MTF): {weighted_score:.2f}")
        if return_price:
            return weighted_score, current_price
        return weighted_score
    
    # Fallback to single timeframe
    df = await fetch_historical_data(symbol)
    
    if df.empty:
        return (0.5, 0.0) if return_price else 0.5

    score, price = calculate_score_from_df(df)
    
    logger.info(f"Analyzing {symbol}: Price={price:.2f}")
    logger.info(f"Strategy Consensus: {score:.2f} (Trend/Mom/Vol)")
    
    if return_price:
        return score, price
    return score


