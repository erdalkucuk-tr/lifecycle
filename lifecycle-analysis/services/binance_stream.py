from typing import Dict
from typing import Optional
from decimal import Decimal
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    BINANCE WEBSOCKET STREAM (ANALYSIS)                       ║
║                    Merkezi Konfigürasyon Entegrasyonu                        ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import json
import logging
import sys
import os
from datetime import datetime
import websockets
from redis import asyncio as aioredis
# =============================================================================
# MERKEZI KONFİGÜRASYON
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from shared.config import (
    get_redis_url,
    BINANCE_CONFIG,
    BINANCE_STREAM_CONFIG,
)
REDIS_URL = get_redis_url()
_BINANCE_WS_URL = BINANCE_CONFIG["WS_BASE"]
BINANCE_STREAM_URL = BINANCE_CONFIG["WS_COMBINED"]
BINANCE_FSTREAM_URL = BINANCE_CONFIG["FUTURES_WS_BASE"].replace("/ws", "/stream")
BINANCE_API_BASE = BINANCE_CONFIG["API_BASE"]
_CENTRAL_CONFIG_LOADED = True
# Stream config values
MAX_RECONNECT_DELAY = BINANCE_STREAM_CONFIG["MAX_RECONNECT_DELAY"]
LARGE_TRADE_THRESHOLD = BINANCE_STREAM_CONFIG["LARGE_TRADE_THRESHOLD"]
LARGE_LIQUIDATION_THRESHOLD = BINANCE_STREAM_CONFIG["LARGE_LIQUIDATION_THRESHOLD"]
_MIN_KLINES_FOR_ANALYSIS = BINANCE_STREAM_CONFIG["MIN_KLINES_FOR_ANALYSIS"]
logger = logging.getLogger("binance-stream")
# Global streams (no symbol specific)
GLOBAL_STREAMS = [
    "!ticker@arr",  # All tickers - real-time prices
    "!miniTicker@arr",  # Mini tickers - lightweight
    "!bookTicker",  # Best bid/ask for all symbols
]
# Futures global streams
FUTURES_GLOBAL_STREAMS = [
    "!forceOrder@arr",  # All liquidations
    "!markPrice@arr",  # All mark prices + funding rates
    "!ticker_1h@arr",  # 1h rolling window for all symbols
]
# Composite Index symbols (DEFI, BTCDOM etc.)
COMPOSITE_INDEX_SYMBOLS = ["DEFIUSDT", "BTCDOMUSDT"]
# Top coins for detailed streams (aggTrade, depth)
TOP_SYMBOLS_FOR_DEPTH = [
    "BTCUSDT",
    "ETHUSDT",
    "BNBUSDT",
    "SOLUSDT",
    "XRPUSDT",
    "DOGEUSDT",
    "ADAUSDT",
    "AVAXUSDT",
    "DOTUSDT",
    "MATICUSDT",
    "LINKUSDT",
    "LTCUSDT",
    "ATOMUSDT",
    "UNIUSDT",
    "APTUSDT",
]
# Multiple timeframes for klines
KLINE_INTERVALS = ["1m", "5m", "15m", "1h", "4h", "1d"]
class BinanceStreamManager:
    """
    Single WebSocket connection for all USDT klines.
    Stores data in Redis for analysis engine to consume.
    """
    def __init__(self):
        self._ws: Optional[websockets.WebSocketClientProtocol] = None
        self._redis: Optional[aioredis.Redis] = None
        self._running = False
        self._subscribed_symbols: set = set()
        self._blacklisted_symbols: set = set()  # 24h blacklist cache
        self._blacklist_refresh_time: float = 0
        self._kline_cache: Dict[str, list] = {}  # symbol -> list of klines
        self._reconnect_delay = 1
        self._max_reconnect_delay = MAX_RECONNECT_DELAY
    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(
                REDIS_URL,
                decode_responses=True,
                socket_timeout=30.0, # TODO: Extract Magic Number to Constant
                socket_connect_timeout=30.0, # TODO: Extract Magic Number to Constant
                health_check_interval=30, # TODO: Extract Magic Number to Constant
            )
        return self._redis
    async def _refresh_blacklist(self):
        """Refresh blacklist from Redis every 5 minutes"""
        import time
        now = time.time()
        if now - self._blacklist_refresh_time < 300:  # 5 min cache # TODO: Extract Magic Number to Constant
            return
        try:
            redis = await self._get_redis()
            # Get all blacklist keys
            keys = await redis.keys("blacklist:low_confidence:*")
            self._blacklisted_symbols = set()
            for key in keys:
                symbol = key.replace("blacklist:low_confidence:", "")
                self._blacklisted_symbols.add(symbol)
            self._blacklist_refresh_time = now
            if self._blacklisted_symbols:
                logger.info(
                    f"🚫 Blacklist refreshed: {len(self._blacklisted_symbols)} symbols blocked"
                )
        except Exception as e:
            logger.debug(f"Blacklist refresh failed: {e}")
    async def _is_blacklisted(self, symbol: str) -> bool:
        """Check if symbol is in blacklist (uses cached set)"""
        await self._refresh_blacklist()
        return symbol in self._blacklisted_symbols
    async def subscribe_symbols(self, symbols: list):
        """Subscribe to kline streams for given symbols"""
        # Binance combined stream format: symbol@kline_1h
        streams = [f"{s.lower()}@kline_1h" for s in symbols]
        self._subscribed_symbols.update(symbols)
        if self._ws and self._ws.open:
            # Send subscribe message
            subscribe_msg = {
                "method": "SUBSCRIBE",
                "params": streams,
                "id": int(datetime.now().timestamp()),
            }
            await self._ws.send(json.dumps(subscribe_msg))
            logger.info(f"📡 Subscribed to {len(streams)} kline streams")
    async def _process_message(self, message: str): # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (139 lines). Extract helper functions from _process_message()
    # TODO: Refactor - Function too long (138 lines). Extract helper functions from _process_message()
    # TODO: Refactor - Function too long (137 lines). Extract helper functions from _process_message()
    # TODO: Refactor - Function too long (136 lines). Extract helper functions from _process_message()
    # TODO: Refactor - Function too long (135 lines). Extract helper functions from _process_message()
    # TODO: Refactor - Function too long (134 lines). Extract helper functions from _process_message()
        """Process incoming WebSocket message"""
        try:
            data = json.loads(message)
            redis = await self._get_redis()
            # Combined stream format
            if "stream" in data and "data" in data:
                stream_name = data["stream"]
                stream_data = data["data"]
                # All Tickers Stream (!ticker@arr)
                if stream_name == "!ticker@arr":
                    await self._process_all_tickers(stream_data, redis)
                    return
                # Mini Tickers Stream (!miniTicker@arr)
                elif stream_name == "!miniTicker@arr":
                    await self._process_mini_tickers(stream_data, redis)
                    return
                # Book Ticker Stream (!bookTicker)
                elif stream_name == "!bookTicker" or (
                    isinstance(stream_data, dict)
                    and stream_data.get("e") == "bookTicker"
                ):
                    await self._process_book_ticker(stream_data, redis)
                    return
                # Aggregated Trade Stream
                elif "@aggTrade" in stream_name:
                    await self._process_agg_trade(stream_data, redis)
                    return
                # Depth Stream
                elif "@depth" in stream_name:
                    await self._process_depth(stream_data, redis)
                    return
                # Liquidation Stream (Futures)
                elif stream_name == "!forceOrder@arr" or "forceOrder" in stream_name:
                    await self._process_liquidation(stream_data, redis)
                    return
                # Mark Price Stream (Futures)
                elif stream_name == "!markPrice@arr" or "markPrice" in stream_name:
                    if isinstance(stream_data, list):
                        for item in stream_data:
                            await self._process_mark_price(item, redis)
                    else:
                        await self._process_mark_price(stream_data, redis)
                    return
                # 1h Rolling Window Ticker (Futures)
                elif stream_name == "!ticker_1h@arr":
                    await self._process_rolling_ticker(stream_data, redis, "1h")
                    return
                # Composite Index Stream
                elif "@compositeIndex" in stream_name:
                    await self._process_composite_index(stream_data, redis)
                    return
                # Kline stream
                elif "kline" in stream_name:
                    kline_data = stream_data
                else:
                    return
            elif "e" in data:
                event_type = data["e"]
                # Individual ticker
                if event_type == "24hrTicker":
                    await self._process_ticker(data, redis)
                    return
                # Individual mini ticker
                elif event_type == "24hrMiniTicker":
                    await self._process_mini_ticker(data, redis)
                    return
                # Book ticker
                elif event_type == "bookTicker":
                    await self._process_book_ticker(data, redis)
                    return
                # Aggregated trade
                elif event_type == "aggTrade":
                    await self._process_agg_trade(data, redis)
                    return
                # Depth update
                elif event_type == "depthUpdate":
                    await self._process_depth(data, redis)
                    return
                # Liquidation
                elif event_type == "forceOrder":
                    await self._process_liquidation(data, redis)
                    return
                # Mark price
                elif event_type == "markPriceUpdate":
                    await self._process_mark_price(data, redis)
                    return
                # Kline
                elif event_type == "kline":
                    kline_data = data
                else:
                    return
            else:
                return
            # Process kline data
            if kline_data.get("e") != "kline":
                return
            symbol = kline_data["s"]
            # 🛡️ Skip blacklisted symbols (24h ban for <70% confidence)
            if await self._is_blacklisted(symbol):
                return
            k = kline_data["k"]
            interval = k["i"]  # Get interval from kline data (1m, 5m, 15m, 1h, 4h, 1d)
            kline = {
                "open_time": k["t"],
                "open": k["o"],
                "high": k["h"],
                "low": k["l"],
                "close": k["c"],
                "volume": k["v"],
                "close_time": k["T"],
                "is_closed": k["x"],
            }
            redis_key = f"klines:{symbol}:{interval}:history"
            if kline["is_closed"]:
                await redis.rpush(redis_key, json.dumps(kline))
                # Keep different amounts based on interval
                limits = {
                    "1m": 500, # TODO: Extract Magic Number to Constant
                    "5m": 300, # TODO: Extract Magic Number to Constant
                    "15m": 200, # TODO: Extract Magic Number to Constant
                    "1h": 200, # TODO: Extract Magic Number to Constant
                    "4h": 100,
                    "1d": 100,
                }
                limit = limits.get(interval, 200) # TODO: Extract Magic Number to Constant
                await redis.ltrim(redis_key, -limit, -1)
                logger.debug(f"📊 {symbol} {interval} candle closed: {kline['close']}")
            else:
                await redis.set(
                    f"klines:{symbol}:{interval}:current", json.dumps(kline)
                )
            await redis.hset("market_prices", symbol, kline["close"])
        except Exception as e:
            logger.debug(f"Message processing error: {e}")
    async def _process_all_tickers(self, tickers: list, redis: aioredis.Redis):
        """Process all tickers stream - real-time prices for all symbols"""
        prices = {}
        ticker_data = {}
        for t in tickers:
            symbol = t.get("s", "")
            if not symbol.endswith("USDT"):
                continue
            prices[symbol] = t.get("c", "0")  # Last price
            ticker_data[symbol] = json.dumps(
                {
                    "price": t.get("c"),
                    "change": t.get("p"),
                    "changePercent": t.get("P"),
                    "high": t.get("h"),
                    "low": t.get("l"),
                    "volume": t.get("v"),
                    "quoteVolume": t.get("q"),
                }
            )
        if prices:
            await redis.hset("market_prices", mapping=prices)
            await redis.hset("market_tickers", mapping=ticker_data)
    async def _process_mini_tickers(self, tickers: list, redis: aioredis.Redis):
        """Process mini tickers - lightweight price updates"""
        prices = {}
        for t in tickers:
            symbol = t.get("s", "")
            if symbol.endswith("USDT"):
                prices[symbol] = t.get("c", "0")
        if prices:
            await redis.hset("market_prices", mapping=prices)
    async def _process_ticker(self, data: dict, redis: aioredis.Redis):
        """Process single ticker update"""
        symbol = data.get("s", "")
        if not symbol.endswith("USDT"):
            return
        await redis.hset("market_prices", symbol, data.get("c", "0"))
        await redis.hset(
            "market_tickers",
            symbol,
            json.dumps(
                {
                    "price": data.get("c"),
                    "change": data.get("p"),
                    "changePercent": data.get("P"),
                    "high": data.get("h"),
                    "low": data.get("l"),
                    "volume": data.get("v"),
                    "quoteVolume": data.get("q"),
                }
            ),
        )
    async def _process_mini_ticker(self, data: dict, redis: aioredis.Redis):
        """Process single mini ticker"""
        symbol = data.get("s", "")
        if symbol.endswith("USDT"):
            await redis.hset("market_prices", symbol, data.get("c", "0"))
    async def _process_book_ticker(self, data: dict, redis: aioredis.Redis):
        """Process book ticker - best bid/ask"""
        symbol = data.get("s", "")
        if not symbol.endswith("USDT"):
            return
        await redis.hset(
            "market_book",
            symbol,
            json.dumps(
                {
                    "bidPrice": data.get("b"),
                    "bidQty": data.get("B"),
                    "askPrice": data.get("a"),
                    "askQty": data.get("A"),
                }
            ),
        )
    async def _process_agg_trade(self, data: dict, redis: aioredis.Redis):
        """Process aggregated trade - whale detection"""
        symbol = data.get("s", "")
        if not symbol.endswith("USDT"):
            return
        price = Decimal(str(data.get("p", 0)))
        qty = Decimal(str(data.get("q", 0)))
        is_buyer_maker = data.get("m", False)  # True = sell, False = buy
        trade_value = price * qty
        # Only track large trades (>$50k)
        if trade_value >= LARGE_TRADE_THRESHOLD:
            trade_data = {
                "symbol": symbol,
                "price": price,
                "quantity": qty,
                "value": trade_value,
                "side": "SELL" if is_buyer_maker else "BUY",
                "timestamp": data.get("T"),
            }
            # Store in Redis list (last 100 whale trades)
            await redis.lpush("whale_trades", json.dumps(trade_data))
            await redis.ltrim("whale_trades", 0, 99) # TODO: Extract Magic Number to Constant
            # Publish for real-time alerts
            await redis.publish("whale_alerts", json.dumps(trade_data))
            logger.info(f"🐋 Whale {trade_data['side']}: {symbol} ${trade_value:,.0f}")
    async def _process_depth(self, data: dict, redis: aioredis.Redis):
        """Process order book depth"""
        symbol = data.get("s", "")
        if not symbol.endswith("USDT"):
            return
        # Get top 5 bids and asks
        bids = data.get("b", [])[:5] # TODO: Extract Magic Number to Constant
        asks = data.get("a", [])[:5] # TODO: Extract Magic Number to Constant
        depth_data = {
            "bids": [[Decimal(str(b[0])), Decimal(str(b[1]))] for b in bids],
            "asks": [[Decimal(str(a[0])), Decimal(str(a[1]))] for a in asks],
            "timestamp": data.get("E"),
        }
        await redis.hset("market_depth", symbol, json.dumps(depth_data))
    async def _process_liquidation(self, data: dict, redis: aioredis.Redis):
        """Process forced liquidation"""
        order = data.get("o", {})
        symbol = order.get("s", "") # TODO: Add stop_loss parameter
        if not symbol.endswith("USDT"):
            return
        side = order.get("S")  # SELL = long liquidated, BUY = short liquidated # TODO: Add stop_loss parameter
        price = Decimal(str(order.get("p", 0))) # TODO: Add stop_loss parameter
        qty = Decimal(str(order.get("q", 0))) # TODO: Add stop_loss parameter
        value = price * qty
        liq_data = {
            "symbol": symbol,
            "side": side,
            "price": price,
            "quantity": qty,
            "value": value,
            "liquidated": "LONG" if side == "SELL" else "SHORT",
            "timestamp": order.get("T"), # TODO: Add stop_loss parameter
        }
        # Store liquidations
        await redis.lpush("liquidations", json.dumps(liq_data))
        await redis.ltrim("liquidations", 0, 499)  # Keep last 500 # TODO: Extract Magic Number to Constant
        # Track liquidation volume per symbol
        await redis.hincrby("liquidation_volume", symbol, int(value))
        if value >= LARGE_LIQUIDATION_THRESHOLD:  # Large liquidation >$100k
            await redis.publish("liquidation_alerts", json.dumps(liq_data))
            logger.info(
                f"💀 {liq_data['liquidated']} Liquidation: {symbol} ${value:,.0f}"
            )
    async def _process_mark_price(self, data: dict, redis: aioredis.Redis):
        """Process mark price and funding rate"""
        symbol = data.get("s", "")
        if not symbol.endswith("USDT"):
            return
        mark_data = {
            "markPrice": data.get("p"),
            "indexPrice": data.get("i"),
            "fundingRate": data.get("r"),
            "nextFundingTime": data.get("T"),
        }
        await redis.hset("futures_mark", symbol, json.dumps(mark_data))
    async def _process_rolling_ticker(
        self, tickers: list, redis: aioredis.Redis, window: str
    ):
        """Process rolling window ticker (1h, 4h, 1d)"""
        rolling_data = {}
        for t in tickers:
            symbol = t.get("s", "")
            if not symbol.endswith("USDT"):
                continue
            rolling_data[symbol] = json.dumps(
                {
                    "priceChange": t.get("p"),
                    "priceChangePercent": t.get("P"),
                    "open": t.get("o"),
                    "high": t.get("h"),
                    "low": t.get("l"),
                    "close": t.get("c"),
                    "volume": t.get("v"),
                    "quoteVolume": t.get("q"),
                    "trades": t.get("n"),
                }
            )
        if rolling_data:
            await redis.hset(f"market_rolling_{window}", mapping=rolling_data)
    async def _process_composite_index(self, data: dict, redis: aioredis.Redis):
        """Process composite index information (DEFI, BTCDOM etc.)"""
        symbol = data.get("s", "")
        if not symbol:
            return
        composition = []
        for c in data.get("c", []):
            composition.append(
                {
                    "baseAsset": c.get("b"),
                    "quoteAsset": c.get("q"),
                    "weightQty": c.get("w"),
                    "weightPercent": c.get("W"),
                    "indexPrice": c.get("i"),
                }
            )
        index_data = {
            "price": data.get("p"),
            "composition": composition,
            "timestamp": data.get("E"),
        }
        await redis.hset("composite_index", symbol, json.dumps(index_data))
    async def _connect(self):
        """Establish WebSocket connection with all streams"""
        try:
            # Build stream list: global streams + kline streams + depth/aggTrade for top coins
            all_streams = list(
                GLOBAL_STREAMS
            )  # !ticker@arr, !miniTicker@arr, !bookTicker
            # Add multi-timeframe kline streams for top 50 symbols
            if self._subscribed_symbols:
                top_symbols = list(self._subscribed_symbols)[
                    :50 # TODO: Extract Magic Number to Constant
                ]  # Top 50 for multi-timeframe
                for symbol in top_symbols:
                    for interval in KLINE_INTERVALS:
                        all_streams.append(f"{symbol.lower()}@kline_{interval}")
                # Add 1h kline for remaining symbols (51-200)
                remaining_symbols = list(self._subscribed_symbols)[50:200] # TODO: Extract Magic Number to Constant
                for symbol in remaining_symbols:
                    all_streams.append(f"{symbol.lower()}@kline_1h")
            # Add aggTrade and depth for top coins
            for symbol in TOP_SYMBOLS_FOR_DEPTH:
                all_streams.append(f"{symbol.lower()}@aggTrade")
                all_streams.append(f"{symbol.lower()}@depth@100ms")
            # Build combined stream URL
            stream_path = "/".join(all_streams)
            url = f"{BINANCE_STREAM_URL}?streams={stream_path}"
            self._ws = await websockets.connect(
                url,
                ping_interval=20, # TODO: Extract Magic Number to Constant
                ping_timeout=10,
                close_timeout=5, # TODO: Extract Magic Number to Constant
                max_size=10 * 1024 * 1024,  # 10MB for large ticker arrays # TODO: Extract Magic Number to Constant
            )
            self._reconnect_delay = 1
            logger.info(
                f"✅ Connected to Binance Spot WebSocket ({len(all_streams)} streams)"
            )
            return True
        except Exception as e:
            logger.error(f"❌ WebSocket connection failed: {e}")
            return False
    async def _connect_futures(self):
        """Establish Futures WebSocket for liquidations and mark prices"""
        try:
            # Add composite index streams
            all_futures_streams = list(FUTURES_GLOBAL_STREAMS)
            for symbol in COMPOSITE_INDEX_SYMBOLS:
                all_futures_streams.append(f"{symbol.lower()}@compositeIndex")
            stream_path = "/".join(all_futures_streams)
            url = f"{BINANCE_FSTREAM_URL}?streams={stream_path}"
            self._futures_ws = await websockets.connect(
                url,
                ping_interval=20, # TODO: Extract Magic Number to Constant
                ping_timeout=10,
                close_timeout=5, # TODO: Extract Magic Number to Constant
                max_size=10 * 1024 * 1024, # TODO: Extract Magic Number to Constant
            )
            logger.info(
                f"✅ Connected to Binance Futures WebSocket ({len(all_futures_streams)} streams)"
            )
            return True
        except Exception as e:
            logger.error(f"❌ Futures WebSocket connection failed: {e}")
            return False
    async def _listen_loop(self):
        """Main listening loop with auto-reconnect"""
        while self._running:
            try:
                if not self._ws or not self._ws.open:
                    if not await self._connect():
                        await asyncio.sleep(self._reconnect_delay)
                        self._reconnect_delay = min(
                            self._reconnect_delay * 2, self._max_reconnect_delay # TODO: Extract Magic Number to Constant
                        )
                        continue
                async for message in self._ws:
                    if not self._running:
                        break
                    await self._process_message(message)
            except websockets.ConnectionClosed:
                logger.warning("⚠️ Spot WebSocket closed, reconnecting...")
                await asyncio.sleep(self._reconnect_delay)
            except Exception as e:
                logger.error(f"Spot stream error: {e}")
                await asyncio.sleep(self._reconnect_delay)
    async def _listen_futures_loop(self):
        """Futures WebSocket listening loop for liquidations"""
        while self._running:
            try:
                if (
                    not hasattr(self, "_futures_ws")
                    or not self._futures_ws
                    or not self._futures_ws.open
                ):
                    if not await self._connect_futures():
                        await asyncio.sleep(5) # TODO: Extract Magic Number to Constant
                        continue
                async for message in self._futures_ws:
                    if not self._running:
                        break
                    await self._process_message(message)
            except websockets.ConnectionClosed:
                logger.warning("⚠️ Futures WebSocket closed, reconnecting...")
                await asyncio.sleep(5) # TODO: Extract Magic Number to Constant
            except Exception as e:
                logger.error(f"Futures stream error: {e}")
                await asyncio.sleep(5) # TODO: Extract Magic Number to Constant
    async def start(self, symbols: list):
        """Start the stream manager"""
        if self._running:
            return
        self._running = True
        self._subscribed_symbols = set(symbols)
        logger.info(f"🚀 Starting Binance streams for {len(symbols)} symbols")
        # Fetch initial historical data via REST in BACKGROUND (Slowly to prevent ban)
        # Spreads 430 requests over ~4.5 minutes (0.6s delay per request)
        asyncio.create_task(self._fetch_initial_history(symbols))
        # Start both Spot and Futures streams
        asyncio.create_task(self._listen_loop())
        asyncio.create_task(self._listen_futures_loop())
    async def _fetch_initial_history(self, symbols: list):
        """Fetch initial historical klines via REST API - Rate Limited (4min/430coins)"""
        import httpx
        logger.info(f"📥 Fetching initial history for {len(symbols)} symbols...")
        redis = await self._get_redis()
        # Refresh blacklist before fetching
        await self._refresh_blacklist()
        async with httpx.AsyncClient() as client:
            for i, symbol in enumerate(symbols):
                # 🛡️ Skip blacklisted symbols
                if symbol in self._blacklisted_symbols:
                    continue
                try:
                    # Merkezi config'den API URL'ini al
                    # Merkezi config'den API URL'ini al
                    api_url = f"{BINANCE_API_BASE}/api/v3/klines"
                    resp = await client.get(
                        api_url,
                        params={"symbol": symbol, "interval": "1h", "limit": 100},
                        timeout=10.0,
                    )
                    if resp.status_code == 200: # TODO: Extract Magic Number to Constant
                        data = resp.json()
                        redis_key = f"klines:{symbol}:1h:history"
                        # Clear old data and insert new
                        await redis.delete(redis_key)
                        for k in data:
                            kline = {
                                "open_time": k[0],
                                "open": k[1],
                                "high": k[2], # TODO: Extract Magic Number to Constant
                                "low": k[3], # TODO: Extract Magic Number to Constant
                                "close": k[4], # TODO: Extract Magic Number to Constant
                                "volume": k[5], # TODO: Extract Magic Number to Constant
                                "close_time": k[6], # TODO: Extract Magic Number to Constant
                                "is_closed": True,
                            }
                            await redis.rpush(redis_key, json.dumps(kline))
                        # Update price
                        await redis.hset("market_prices", symbol, data[-1][4]) # TODO: Extract Magic Number to Constant
                    if (i + 1) % 50 == 0: # TODO: Extract Magic Number to Constant
                        logger.info(f"📥 Loaded {i + 1}/{len(symbols)} symbols")
                    # ULTRA CONSERVATIVE RATE LIMIT: 1.2s per request = ~50 req/min
                    # Total time for 200 symbols = ~4 minutes
                    # Binance limit: 6000 weight/min, we use ~50 weight/min (0.8%)
                    await asyncio.sleep(1.2) # TODO: Extract Magic Number to Constant
                except Exception as e:
                    logger.debug(f"Failed to fetch history for {symbol}: {e}")
        logger.info(
            f"✅ Initial history loaded for {len(symbols)} symbols (blacklisted: {len(self._blacklisted_symbols)})"
        )
    async def stop(self):
        """Stop the stream manager"""
        self._running = False
        if self._ws:
            await self._ws.close()
        if self._redis:
            await self._redis.close()
        logger.info("🛑 Binance stream stopped")
# Singleton
_binance_stream = BinanceStreamManager()

# Module-level wrappers
async def start(symbols):
    return await _binance_stream.start(symbols)

async def stop():
    return await _binance_stream.stop()

async def subscribe_symbols(symbols):
    return await _binance_stream.subscribe_symbols(symbols)
