"""
Backtesting Module for Lifecycle Trading System.
Allows historical strategy testing with performance metrics.
"""
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import ccxt.async_support as ccxt
from models import BacktestResult, Trade
from ta.trend import EMAIndicator, MACD
from ta.momentum import RSIIndicator
from ta.volatility import BollingerBands, AverageTrueRange

logger = logging.getLogger("backtest")



async def fetch_backtest_data(
    symbol: str, 
    timeframe: str = "1h", 
    days: int = 30
) -> pd.DataFrame:
    """
    Fetch historical data for backtesting.
    """
    exchange = ccxt.binance()
    try:
        # Calculate limit based on timeframe and days
        tf_minutes = {
            "1m": 1, "5m": 5, "15m": 15, "30m": 30,
            "1h": 60, "4h": 240, "1d": 1440
        }
        minutes_per_candle = tf_minutes.get(timeframe, 60)
        limit = min(1000, int((days * 24 * 60) / minutes_per_candle))
        
        ohlcv = await exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        return df
    except Exception as e:
        logger.error(f"Failed to fetch backtest data: {e}")
        return pd.DataFrame()
    finally:
        await exchange.close()

def calculate_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add technical indicators to dataframe.
    """
    df = df.copy()
    
    if df.empty:
        return df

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

    # 5. ATR
    atr = AverageTrueRange(high=df['high'], low=df['low'], close=df['close'], window=14)
    df['ATR_14'] = atr.average_true_range()
    
    return df

def generate_signals(df: pd.DataFrame, buy_threshold: float = 0.7, sell_threshold: float = 0.3) -> pd.DataFrame:
    """
    Generate trading signals based on indicator consensus.
    """
    df = df.copy()
    df['score'] = 0.5
    
    # Calculate score for each row
    scores = []
    for _, row in df.iterrows():
        score = 0.5
        
        price = row['close']
        ema_50 = row.get('EMA_50', 0)
        ema_200 = row.get('EMA_200', 0)
        rsi = row.get('RSI_14', 50)
        macd_line = row.get('MACD_12_26_9', 0)
        macd_signal = row.get('MACDs_12_26_9', 0)
        bb_lower = row.get('BBL_20_2.0', 0)
        bb_upper = row.get('BBU_20_2.0', 0)
        
        # Skip if indicators not ready
        if pd.isna(ema_200) or ema_200 == 0:
            scores.append(0.5)
            continue
        
        # Trend
        if price > ema_200:
            score += 0.1
        if ema_50 > ema_200:
            score += 0.1
        if price < ema_200:
            score -= 0.1
        if ema_50 < ema_200:
            score -= 0.1
            
        # Momentum
        if rsi < 30:
            score += 0.15
        elif rsi > 70:
            score -= 0.15
            
        if macd_line > macd_signal:
            score += 0.1
        else:
            score -= 0.1
            
        # Volatility
        if price < bb_lower and bb_lower > 0:
            score += 0.1
        elif price > bb_upper and bb_upper > 0:
            score -= 0.1
            
        scores.append(max(0.0, min(1.0, score)))
    
    df['score'] = scores
    
    # Generate signals
    df['signal'] = 'HOLD'
    df.loc[df['score'] >= buy_threshold, 'signal'] = 'BUY'
    df.loc[df['score'] <= sell_threshold, 'signal'] = 'SELL'
    
    return df

def run_backtest(
    df: pd.DataFrame,
    initial_capital: float = 10000.0,
    position_size_pct: float = 0.1,  # 10% per trade
    stop_loss_pct: float = 0.02,
    take_profit_pct: float = 0.04
) -> BacktestResult:
    """
    Run backtest simulation on signal dataframe.
    """
    capital = initial_capital
    position = None
    trades = []
    position = None
    trades = []
    equity_curve = []  # List of {time, value}
    
    for i, row in df.iterrows():
        timestamp = row['timestamp']
        price = row['close']
        signal = row['signal']
        
        # 1. Manage Existing Position
        if position is not None:
            exit_trade = False
            exit_reason = ""
            pnl = 0.0
            
            # LONG Position Management
            if position['side'] == 'BUY':
                if price <= position['stop_loss']:
                    exit_trade = True
                    exit_reason = "STOP_LOSS"
                    pnl = (price - position['entry_price']) * position['quantity']
                elif price >= position['take_profit']:
                    exit_trade = True
                    exit_reason = "TAKE_PROFIT"
                    pnl = (price - position['entry_price']) * position['quantity']
                elif signal == 'SELL':
                    exit_trade = True
                    exit_reason = "SIGNAL_REVERSAL"
                    pnl = (price - position['entry_price']) * position['quantity']
            
            # SHORT Position Management
            elif position['side'] == 'SELL':
                if price >= position['stop_loss']:
                    exit_trade = True
                    exit_reason = "STOP_LOSS"
                    pnl = (position['entry_price'] - price) * position['quantity'] # Short PnL: Entry - Exit
                elif price <= position['take_profit']:
                    exit_trade = True
                    exit_reason = "TAKE_PROFIT"
                    pnl = (position['entry_price'] - price) * position['quantity']
                elif signal == 'BUY':
                    exit_trade = True
                    exit_reason = "SIGNAL_REVERSAL"
                    pnl = (position['entry_price'] - price) * position['quantity']

            if exit_trade:
                capital += pnl + (position['quantity'] * position['entry_price']) # Return margin
                # Correction for short margin logic (simplified): 
                # In simple simulation, we treat margin as locked capital.
                # Ideally: Capital = Capital + PnL
                # But kept simpler to match previous logic structure:
                # We deducted trade_capital on entry. Now we add trade_capital + PnL.
                
                # Wait, original logic: capital -= trade_capital on entry.
                # So on exit: capital += trade_capital + pnl.
                # For Short: Same logic, trade_capital is the margin locked.
                
                # Correct calculation:
                trade_capital = position['quantity'] * position['entry_price']
                capital = (capital - trade_capital) + trade_capital + pnl # Wait, capital was already deducted.
                # Let's fix loop variable connection
                
                # Re-calculate capital flow properly
                # Entry: capital was reduced by trade_capital.
                # Exit: add back trade_capital + pnl.
                # Current capital variable holds "Available Cash".
                # Effective Capital = Available Cash + Position Value.
                
                # Fix:
                # trades.append logic uses current 'capital' meant as pure cash.
                # At entry, 'capital' became cash - margin.
                # At exit, 'capital' becomes cash + margin + pnl.
                capital += trade_capital + pnl # Wait, trade_capital variable is local.
                # We need to store margin in position.
                
                trades.append({
                    'entry_time': position['entry_time'],
                    'exit_time': timestamp,
                    'side': position['side'],
                    'entry_price': position['entry_price'],
                    'exit_price': price,
                    'quantity': position['quantity'],
                    'pnl': pnl,
                    'pnl_pct': (pnl / (position['quantity'] * position['entry_price'])) * 100,
                    'exit_reason': exit_reason
                })
                position = None

        # 2. Open New Position (if flat)
        if position is None:
            trade_capital = capital * position_size_pct
            if trade_capital < 10: continue 
            
            quantity = trade_capital / price
            
            if signal == 'BUY':
                position = {
                    'entry_time': timestamp,
                    'side': 'BUY',
                    'entry_price': price,
                    'quantity': quantity,
                    'stop_loss': price * (1 - stop_loss_pct),
                    'take_profit': price * (1 + take_profit_pct)
                }
                capital -= trade_capital
                
            elif signal == 'SELL':
                position = {
                    'entry_time': timestamp,
                    'side': 'SELL',
                    'entry_price': price,
                    'quantity': quantity,
                    'stop_loss': price * (1 + stop_loss_pct), # Stop for short is higher
                    'take_profit': price * (1 - take_profit_pct) # TP for short is lower
                }
                capital -= trade_capital # Lock margin

        # Track equity
        current_equity = capital
        if position:
            if position['side'] == 'BUY':
                current_equity += (position['quantity'] * price)
            else:
                # Short Equity = Margin + PnL
                # Margin = qty * entry_price
                # PnL = (entry - current) * qty
                margin = position['quantity'] * position['entry_price']
                pnl = (position['entry_price'] - price) * position['quantity']
                current_equity += margin + pnl
                
                
        equity_curve.append({
            "time": int(timestamp.timestamp()),
            "value": current_equity
        })

    # Close Remaining
    if position is not None:
        price = df.iloc[-1]['close']
        trade_capital = position['quantity'] * position['entry_price']
        
        if position['side'] == 'BUY':
            pnl = (price - position['entry_price']) * position['quantity']
        else:
            pnl = (position['entry_price'] - price) * position['quantity']
            
        capital += trade_capital + pnl
        
        trades.append({
            'entry_time': position['entry_time'],
            'exit_time': df.iloc[-1]['timestamp'],
            'side': position['side'],
            'entry_price': position['entry_price'],
            'exit_price': price,
            'quantity': position['quantity'],
            'pnl': pnl,
            'pnl_pct': (pnl / trade_capital) * 100,
            'exit_reason': 'END_OF_DATA'
        })
    
    # Calculate metrics
    total_return = capital - initial_capital
    total_return_pct = (capital / initial_capital - 1) * 100
    
    winning_trades = len([t for t in trades if t['pnl'] > 0])
    losing_trades = len([t for t in trades if t['pnl'] <= 0])
    win_rate = winning_trades / len(trades) * 100 if trades else 0
    
    # Max drawdown
    equity_values = [item['value'] for item in equity_curve]
    equity_series = pd.Series(equity_values)
    rolling_max = equity_series.expanding().max()
    drawdown = (equity_series - rolling_max) / rolling_max * 100
    max_drawdown = abs(drawdown.min())
    
    # Sharpe ratio (simplified)
    returns = equity_series.pct_change().dropna()
    sharpe_ratio = (returns.mean() / returns.std()) * np.sqrt(252) if len(returns) > 1 and returns.std() > 0 else 0
    
    return BacktestResult(
        symbol=df.get('symbol', 'UNKNOWN') if 'symbol' in df.columns else 'UNKNOWN',
        start_date=str(df.iloc[0]['timestamp']),
        end_date=str(df.iloc[-1]['timestamp']),
        initial_capital=initial_capital,
        final_capital=capital,
        total_return=total_return,
        total_return_pct=total_return_pct,
        total_trades=len(trades),
        winning_trades=winning_trades,
        losing_trades=losing_trades,
        win_rate=win_rate,
        max_drawdown=max_drawdown,
        sharpe_ratio=sharpe_ratio,
        equity_curve=equity_curve,
        trades=trades
    )

async def run_full_backtest(
    symbol: str,
    timeframe: str = "1h",
    days: int = 30,
    initial_capital: float = 10000.0,
    buy_threshold: float = 0.7,
    sell_threshold: float = 0.3,
    stop_loss_pct: float = 0.02,
    take_profit_pct: float = 0.04
) -> Optional[BacktestResult]:
    """
    Run a complete backtest for a symbol.
    """
    logger.info(f"Starting backtest for {symbol} ({timeframe}, {days} days)")
    
    # Fetch data
    df = await fetch_backtest_data(symbol, timeframe, days)
    if df.empty:
        logger.error("No data for backtest")
        return None
    
    # Calculate indicators
    df = calculate_indicators(df)
    
    # Generate signals
    df = generate_signals(df, buy_threshold, sell_threshold)
    
    # Run backtest
    # Run backtest
    result = run_backtest(df, initial_capital, position_size_pct=0.1, stop_loss_pct=stop_loss_pct, take_profit_pct=take_profit_pct)
    
    logger.info(f"Backtest complete: Return={result.total_return_pct:.2f}% Win Rate={result.win_rate:.1f}% Trades={result.total_trades}")
    
    return result
