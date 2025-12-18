"""
TimescaleDB Service - Ultra-Fast Time-Series Operations
For market ticks, OHLCV candles, trade executions, and bot logs
"""
import asyncio
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from decimal import Decimal
import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger("lifecycle-core.timescale")

# -------------------------------------------------------------------------
# MARKET TICKS
# -------------------------------------------------------------------------

async def insert_tick(
    db: AsyncSession,
    symbol: str,
    price: float,
    quantity: Optional[float] = None,
    is_buyer_maker: Optional[bool] = None,
    trade_id: Optional[int] = None,
    time: Optional[datetime] = None
) -> None:
    """Insert a single market tick"""
    await db.execute(
        text("""
            INSERT INTO market_ticks (time, symbol, price, quantity, is_buyer_maker, trade_id)
            VALUES (:time, :symbol, :price, :quantity, :is_buyer_maker, :trade_id)
        """),
        {
            "time": time or datetime.utcnow(),
            "symbol": symbol,
            "price": price,
            "quantity": quantity,
            "is_buyer_maker": is_buyer_maker,
            "trade_id": trade_id
        }
    )
    await db.commit()


async def insert_ticks_batch(
    db: AsyncSession,
    ticks: List[Dict[str, Any]]
) -> int:
    """Insert multiple ticks in a single batch (much faster)"""
    if not ticks:
        return 0
    
    # Use COPY for maximum insert speed
    values = []
    for tick in ticks:
        values.append({
            "time": tick.get("time", datetime.utcnow()),
            "symbol": tick["symbol"],
            "price": tick["price"],
            "quantity": tick.get("quantity"),
            "is_buyer_maker": tick.get("is_buyer_maker"),
            "trade_id": tick.get("trade_id")
        })
    
    await db.execute(
        text("""
            INSERT INTO market_ticks (time, symbol, price, quantity, is_buyer_maker, trade_id)
            VALUES (:time, :symbol, :price, :quantity, :is_buyer_maker, :trade_id)
        """),
        values
    )
    await db.commit()
    return len(ticks)


async def get_latest_price(db: AsyncSession, symbol: str) -> Optional[float]:
    """Get the most recent price for a symbol"""
    result = await db.execute(
        text("""
            SELECT price FROM market_ticks 
            WHERE symbol = :symbol 
            ORDER BY time DESC 
            LIMIT 1
        """),
        {"symbol": symbol}
    )
    row = result.fetchone()
    return float(row[0]) if row else None


async def get_ticks(
    db: AsyncSession,
    symbol: str,
    start_time: datetime,
    end_time: Optional[datetime] = None,
    limit: int = 10000
) -> List[Dict]:
    """Get ticks for a symbol in a time range"""
    result = await db.execute(
        text("""
            SELECT time, price, quantity, is_buyer_maker, trade_id
            FROM market_ticks
            WHERE symbol = :symbol 
              AND time >= :start_time
              AND time <= :end_time
            ORDER BY time ASC
            LIMIT :limit
        """),
        {
            "symbol": symbol,
            "start_time": start_time,
            "end_time": end_time or datetime.utcnow(),
            "limit": limit
        }
    )
    
    return [
        {
            "time": row[0],
            "price": float(row[1]),
            "quantity": float(row[2]) if row[2] else None,
            "is_buyer_maker": row[3],
            "trade_id": row[4]
        }
        for row in result.fetchall()
    ]


# -------------------------------------------------------------------------
# OHLCV CANDLES
# -------------------------------------------------------------------------

async def insert_candle(
    db: AsyncSession,
    symbol: str,
    interval: str,
    time: datetime,
    open: float,
    high: float,
    low: float,
    close: float,
    volume: float,
    quote_volume: Optional[float] = None,
    trades_count: Optional[int] = None
) -> None:
    """Insert a single OHLCV candle"""
    await db.execute(
        text("""
            INSERT INTO ohlcv_candles (time, symbol, interval, open, high, low, close, volume, quote_volume, trades_count)
            VALUES (:time, :symbol, :interval, :open, :high, :low, :close, :volume, :quote_volume, :trades_count)
            ON CONFLICT DO NOTHING
        """),
        {
            "time": time,
            "symbol": symbol,
            "interval": interval,
            "open": open,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
            "quote_volume": quote_volume,
            "trades_count": trades_count
        }
    )
    await db.commit()


async def insert_candles_batch(
    db: AsyncSession,
    candles: List[Dict[str, Any]]
) -> int:
    """Insert multiple candles in batch"""
    if not candles:
        return 0
    
    for candle in candles:
        await db.execute(
            text("""
                INSERT INTO ohlcv_candles (time, symbol, interval, open, high, low, close, volume, quote_volume, trades_count)
                VALUES (:time, :symbol, :interval, :open, :high, :low, :close, :volume, :quote_volume, :trades_count)
                ON CONFLICT DO NOTHING
            """),
            candle
        )
    
    await db.commit()
    return len(candles)


async def get_ohlcv(
    db: AsyncSession,
    symbol: str,
    interval: str = "1h",
    limit: int = 100,
    start_time: Optional[datetime] = None
) -> List[Dict]:
    """Get OHLCV candles for a symbol"""
    query = """
        SELECT time, open, high, low, close, volume
        FROM ohlcv_candles
        WHERE symbol = :symbol AND interval = :interval
    """
    
    params = {"symbol": symbol, "interval": interval, "limit": limit}
    
    if start_time:
        query += " AND time >= :start_time"
        params["start_time"] = start_time
    
    query += " ORDER BY time DESC LIMIT :limit"
    
    result = await db.execute(text(query), params)
    
    candles = [
        {
            "time": int(row[0].timestamp()),
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
            "volume": float(row[5])
        }
        for row in result.fetchall()
    ]
    
    return list(reversed(candles))  # Return in chronological order


async def get_ohlcv_from_ticks(
    db: AsyncSession,
    symbol: str,
    interval: str = "1m",
    limit: int = 100
) -> List[Dict]:
    """
    Get OHLCV by aggregating from raw ticks using TimescaleDB time_bucket.
    This is powerful for custom intervals.
    """
    interval_map = {
        "1m": "1 minute",
        "5m": "5 minutes",
        "15m": "15 minutes",
        "30m": "30 minutes",
        "1h": "1 hour",
        "4h": "4 hours",
        "1d": "1 day"
    }
    
    pg_interval = interval_map.get(interval, "1 hour")
    
    result = await db.execute(
        text(f"""
            SELECT 
                time_bucket('{pg_interval}', time) AS bucket,
                first(price, time) AS open,
                max(price) AS high,
                min(price) AS low,
                last(price, time) AS close,
                sum(quantity) AS volume
            FROM market_ticks
            WHERE symbol = :symbol
            GROUP BY bucket
            ORDER BY bucket DESC
            LIMIT :limit
        """),
        {"symbol": symbol, "limit": limit}
    )
    
    candles = [
        {
            "time": int(row[0].timestamp()),
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
            "volume": float(row[5]) if row[5] else 0
        }
        for row in result.fetchall()
    ]
    
    return list(reversed(candles))


# -------------------------------------------------------------------------
# TRADE EXECUTIONS
# -------------------------------------------------------------------------

async def insert_execution(
    db: AsyncSession,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float,
    status: str,
    signal_id: Optional[str] = None,
    commission: float = 0,
    commission_asset: Optional[str] = None,
    realized_pnl: Optional[float] = None,
    is_trailing_stop: bool = False,
    binance_order_id: Optional[int] = None,
    user_id: Optional[int] = None,
    time: Optional[datetime] = None
) -> str:
    """Insert a trade execution record"""
    from uuid import uuid4
    execution_id = str(uuid4())
    
    await db.execute(
        text("""
            INSERT INTO trade_executions 
            (time, execution_id, signal_id, symbol, side, order_type, quantity, price, 
             commission, commission_asset, realized_pnl, is_trailing_stop, status, 
             binance_order_id, user_id)
            VALUES 
            (:time, :execution_id, :signal_id, :symbol, :side, :order_type, :quantity, :price,
             :commission, :commission_asset, :realized_pnl, :is_trailing_stop, :status,
             :binance_order_id, :user_id)
        """),
        {
            "time": time or datetime.utcnow(),
            "execution_id": execution_id,
            "signal_id": signal_id,
            "symbol": symbol,
            "side": side,
            "order_type": order_type,
            "quantity": quantity,
            "price": price,
            "commission": commission,
            "commission_asset": commission_asset,
            "realized_pnl": realized_pnl,
            "is_trailing_stop": is_trailing_stop,
            "status": status,
            "binance_order_id": binance_order_id,
            "user_id": user_id
        }
    )
    await db.commit()
    return execution_id


async def get_executions(
    db: AsyncSession,
    symbol: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    limit: int = 100
) -> List[Dict]:
    """Get trade executions"""
    query = "SELECT * FROM trade_executions WHERE 1=1"
    params = {"limit": limit}
    
    if symbol:
        query += " AND symbol = :symbol"
        params["symbol"] = symbol
    
    if start_time:
        query += " AND time >= :start_time"
        params["start_time"] = start_time
    
    if end_time:
        query += " AND time <= :end_time"
        params["end_time"] = end_time
    
    query += " ORDER BY time DESC LIMIT :limit"
    
    result = await db.execute(text(query), params)
    columns = result.keys()
    
    return [dict(zip(columns, row)) for row in result.fetchall()]


async def get_performance_stats(
    db: AsyncSession,
    symbol: Optional[str] = None,
    days: int = 30
) -> Dict:
    """Get trading performance statistics"""
    start_time = datetime.utcnow() - timedelta(days=days)
    
    query = """
        SELECT
            count(*) as total_trades,
            sum(CASE WHEN realized_pnl > 0 THEN 1 ELSE 0 END) as winning_trades,
            sum(CASE WHEN realized_pnl < 0 THEN 1 ELSE 0 END) as losing_trades,
            sum(realized_pnl) as total_pnl,
            avg(realized_pnl) as avg_pnl,
            max(realized_pnl) as max_profit,
            min(realized_pnl) as max_loss,
            sum(quantity * price) as total_volume
        FROM trade_executions
        WHERE time >= :start_time AND status = 'FILLED'
    """
    params = {"start_time": start_time}
    
    if symbol:
        query += " AND symbol = :symbol"
        params["symbol"] = symbol
    
    result = await db.execute(text(query), params)
    row = result.fetchone()
    
    if not row or row[0] == 0:
        return {
            "total_trades": 0,
            "winning_trades": 0,
            "losing_trades": 0,
            "win_rate": 0,
            "total_pnl": 0,
            "avg_pnl": 0,
            "max_profit": 0,
            "max_loss": 0,
            "total_volume": 0
        }
    
    return {
        "total_trades": row[0],
        "winning_trades": row[1] or 0,
        "losing_trades": row[2] or 0,
        "win_rate": round((row[1] or 0) / row[0] * 100, 2) if row[0] > 0 else 0,
        "total_pnl": float(row[3]) if row[3] else 0,
        "avg_pnl": float(row[4]) if row[4] else 0,
        "max_profit": float(row[5]) if row[5] else 0,
        "max_loss": float(row[6]) if row[6] else 0,
        "total_volume": float(row[7]) if row[7] else 0
    }


# -------------------------------------------------------------------------
# BOT LOGS
# -------------------------------------------------------------------------

async def insert_log(
    db: AsyncSession,
    level: str,
    component: str,
    message: str,
    metadata: Optional[Dict] = None,
    trace_id: Optional[str] = None
) -> None:
    """Insert a bot log entry"""
    import json
    
    await db.execute(
        text("""
            INSERT INTO bot_logs (time, level, component, message, metadata, trace_id)
            VALUES (:time, :level, :component, :message, :metadata, :trace_id)
        """),
        {
            "time": datetime.utcnow(),
            "level": level.upper(),
            "component": component,
            "message": message,
            "metadata": json.dumps(metadata) if metadata else None,
            "trace_id": trace_id
        }
    )
    await db.commit()


async def get_logs(
    db: AsyncSession,
    level: Optional[str] = None,
    component: Optional[str] = None,
    limit: int = 100
) -> List[Dict]:
    """Get bot logs"""
    query = "SELECT time, level, component, message, metadata FROM bot_logs WHERE 1=1"
    params = {"limit": limit}
    
    if level:
        query += " AND level = :level"
        params["level"] = level.upper()
    
    if component:
        query += " AND component = :component"
        params["component"] = component
    
    query += " ORDER BY time DESC LIMIT :limit"
    
    result = await db.execute(text(query), params)
    
    return [
        {
            "time": row[0].isoformat(),
            "level": row[1],
            "component": row[2],
            "message": row[3],
            "metadata": row[4]
        }
        for row in result.fetchall()
    ]


# -------------------------------------------------------------------------
# ANALYTICS (Using Continuous Aggregates)
# -------------------------------------------------------------------------

async def get_hourly_stats(
    db: AsyncSession,
    symbol: str,
    hours: int = 24
) -> List[Dict]:
    """Get hourly price statistics from continuous aggregate"""
    result = await db.execute(
        text("""
            SELECT hour, open_price, close_price, high, low, change_pct
            FROM hourly_stats
            WHERE symbol = :symbol AND hour >= NOW() - INTERVAL ':hours hours'
            ORDER BY hour DESC
        """.replace(":hours", str(hours))),
        {"symbol": symbol}
    )
    
    return [
        {
            "hour": row[0].isoformat(),
            "open": float(row[1]),
            "close": float(row[2]),
            "high": float(row[3]),
            "low": float(row[4]),
            "change_pct": float(row[5]) if row[5] else 0
        }
        for row in result.fetchall()
    ]


async def get_daily_performance(
    db: AsyncSession,
    symbol: Optional[str] = None,
    days: int = 30
) -> List[Dict]:
    """Get daily trading performance from continuous aggregate"""
    query = """
        SELECT day, symbol, total_trades, winning_trades, losing_trades, total_pnl, volume_usdt
        FROM daily_performance
        WHERE day >= NOW() - INTERVAL ':days days'
    """.replace(":days", str(days))
    
    params = {}
    if symbol:
        query += " AND symbol = :symbol"
        params["symbol"] = symbol
    
    query += " ORDER BY day DESC"
    
    result = await db.execute(text(query), params)
    
    return [
        {
            "day": row[0].isoformat(),
            "symbol": row[1],
            "total_trades": row[2],
            "winning_trades": row[3],
            "losing_trades": row[4],
            "total_pnl": float(row[5]) if row[5] else 0,
            "volume_usdt": float(row[6]) if row[6] else 0
        }
        for row in result.fetchall()
    ]
