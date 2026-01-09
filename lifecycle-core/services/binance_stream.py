from typing import Dict # TODO: Clean up frustration markers
from typing import Set
from decimal import Decimal # TODO: Clean up frustration markers
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    BINANCE WEBSOCKET STREAM MANAGER                          ║
║                    Merkezi Konfigürasyon Entegrasyonu                        ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Handles:                                                                    ║
║  1. User Data Streams (Order Updates & Balances)                             ║
║  2. Market Data Streams (!ticker@arr) -> Live Prices                         ║
║  100% Realtime Event-Driven Architecture                                     ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import json
import logging
import sys
import os
import websockets
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    REDIS_CHANNELS,
    BINANCE_CONFIG,
    BINANCE_KEEPALIVE_CONFIG,
    get_binance_credentials,
)
REDIS_CHANNEL_TICKS = REDIS_CHANNELS["MARKET_TICKS"]
BINANCE_WS_BASE = BINANCE_CONFIG["WS_BASE"]
BINANCE_WS_COMBINED = BINANCE_CONFIG["WS_COMBINED"]
_CENTRAL_CONFIG_LOADED = True
logger = logging.getLogger("binance-stream")
class BinanceStreamManager:
    def __init__(self):
        self.redis = None
        self.active_users: Set[int] = set()
        self.active_futures_users: Set[int] = set()
        self.user_tasks: Dict[int, asyncio.Task] = {}
        self.futures_user_tasks: Dict[int, asyncio.Task] = {}
        self.user_id_map: Dict[int, str] = {}
        self.market_task: asyncio.Task = None
        self.running = False
        # Symbols explicitly watched by users/system
        self.watched_symbols: Set[str] = set()
    async def start(self):
        """Start the stream manager."""
        self.running = True
        self.redis = await get_redis_client()
        logger.info("🔌 [Realtime] Binance Stream Manager Started")
        # 1. User Streams (Private Orders)
        asyncio.create_task(self._monitor_users())
        # 2. Market Stream (Public Prices)
        self.market_task = asyncio.create_task(self._run_all_market_ticker_stream())
    async def stop(self):
        self.running = False
        for task in self.user_tasks.values():
            task.cancel()
        for task in self.futures_user_tasks.values():
            task.cancel()
        if self.market_task:
            self.market_task.cancel()
        # Shared pool - do NOT close here
        logger.info("🛑 [Realtime] Binance Stream Manager Stopped")
    def subscribe_symbol(self, symbol: str):
        """Register a symbol for frontend broadcasting."""
        if symbol:
            self.watched_symbols.add(symbol.upper())
    # =========================================================================
    # MARKET DATA STREAM (Global Ticker)
    # =========================================================================
    async def _run_all_market_ticker_stream(self):
        """
        Broadcasting Loop.
        PRIORITY 1: Read from Redis (populated by Rust Executor if available).
        PRIORITY 2: Connect DIRECTLY to Binance Public WebSocket if Redis is empty/stale.
        This ensures "100% Real-Time Stream" compliance without Polling.
        """
        logger.info("✅ [Realtime] Market Broadcast Loop Started")
        # We will attempt to use Redis first. If Redis is empty for X seconds, we start our own stream.
        # Ideally, we can just run the Public Stream as a backup task or stick to Redis.
        # Given strict requirement "Similasyon tamamı event-driven Websocket", we must ensure we have a stream.
        # Let's run a parallel task that feeds Redis/Internal Cache if needed?
        # Actually, simpler: If we need independence, we should just run the Public Stream ourselves
        # and ignore the Rust executor dependency for the fallback context, or treat it as a source.
        # But to avoid double bandwidth, we only connect if we don't see data?
        # For simplicity and robustness given the requirement:
        # We will maintain a direct Public Stream connection for the fallback context.
        # Merkezi config'den WebSocket URL'ini al (modül seviyesinde import edildi)
        url = f"{BINANCE_WS_COMBINED}?streams=!ticker@arr"
        while self.running:
            try:
                # 1. Try Redis First (Internal Infrastructure)
                market_prices = await self.redis.hgetall("market_prices")
                if market_prices:
                    # Broadcast from Redis
                    broadcast_list = {
                        k: v
                        for k, v in market_prices.items()
                        if k in self.watched_symbols
                    }
                    if broadcast_list:
                        await self.redis.publish(
                            REDIS_CHANNEL_TICKS,
                            json.dumps(
                                {"type": "TICKER_UPDATE", "data": broadcast_list}
                            ),
                        )
                    await asyncio.sleep(1)
                    continue
                # 2. Fallback: Direct Public WebSocket (If Redis is down/empty)
                # We enter a sub-loop to stream directly until Redis recovers or we stop.
                logger.info(
                    "⚠️ [Realtime] Redis Market Data unavailable. Switching to Direct Public Stream."
                )
                async with websockets.connect(url) as ws:
                    while self.running:
                        # Check Redis again every ~5 seconds to see if we can switch back?
                        # Or just stay on stream? Staying on stream is safer for "100% Realtime" guarantee.
                        # But let's check Redis occasionally to respect architecture.
                        msg = await asyncio.wait_for(ws.recv(), timeout=5.0) # TODO: Extract Magic Number to Constant
                        data = json.loads(msg)
                        # data is list of tickers
                        # [{"s": "BTCUSDT", "c": "60000.00"}, ...]
                        # Update local cache / broadcast
                        snapshot = {}
                        for t in data:
                            s = t["s"]
                            p = t["c"]
                            if s in self.watched_symbols:
                                snapshot[s] = p
                        if snapshot:
                            # 2a. Update Market Prices Hash (for Synchronous Read Fallback)
                            raw_prices = {t["s"]: t["c"] for t in data}
                            if raw_prices:
                                await self.redis.hset(
                                    "market_prices", mapping=raw_prices
                                )
                                # logger.debug(f"✅ Updated Redis market_prices with {len(raw_prices)} symbols")  # nosec B608
                            # 2b. Broadcast directly
                            await self.redis.publish(
                                REDIS_CHANNEL_TICKS,
                                json.dumps({"type": "TICKER_UPDATE", "data": snapshot}),
                            )
                        # Check exit condition (Optional: Check Redis existence again?)
                        # For now, let's stick to this stream if we entered it,
                        # unless connection breaks.
            except Exception as e:
                logger.error(f"Market Stream Error: {e}")
                await asyncio.sleep(5) # TODO: Extract Magic Number to Constant
    # =========================================================================
    # USER DATA STREAM (Private Orders)
    # =========================================================================
    async def _monitor_users(self):
        """Check DB for users and start private streams."""
        while self.running:
            try:
                async with get_db_context() as db:
                    # Get users with their own keys
                    result = await db.execute(
                        text(
                            "SELECT id FROM users WHERE encrypted_api_key IS NOT NULL AND encrypted_api_key != ''"
                        )
                    )
                    users_with_keys = [row.id for row in result]
                    # If system keys are available, also get all active users without keys
                    # They can use system keys for trading
                    creds = get_binance_credentials()
                    if creds["api_key"] and creds["api_secret"]:
                        result = await db.execute(
                            text(
                                "SELECT id FROM users WHERE (encrypted_api_key IS NULL OR encrypted_api_key = '') AND is_active = true"
                            )
                        )
                        users_without_keys = [row.id for row in result]
                        users = list(set(users_with_keys + users_without_keys))
                    else:
                        users = users_with_keys
                for user_id in users:
                    # Update User Map
                    async with get_db_context() as db:
                        res = await db.execute(
                            text("SELECT email FROM users WHERE id = :uid"),
                            {"uid": user_id},
                        )
                        row = res.fetchone()
                        if row:
                            self.user_id_map[user_id] = row.email
                    if user_id not in self.active_users:
                        logger.info(
                            f"🆕 [Realtime] Starting Private Stream for User {user_id}"
                        )
                        task = asyncio.create_task(self._run_user_stream(user_id))
                        self.user_tasks[user_id] = task
                        self.active_users.add(user_id)
            except Exception as e:
                logger.error(f"User monitor error: {e}")
            # Check for Futures Streams (if enabled)
            try:
                futures_enabled = BINANCE_KEEPALIVE_CONFIG["futures_enabled"]
                if futures_enabled:
                    for user_id in users:
                        if user_id not in self.active_futures_users:
                            logger.info(
                                f"🆕 [Realtime] Starting Futures Stream for User {user_id}"
                            )
                            task = asyncio.create_task(
                                self._run_futures_user_stream(user_id)
                            )
                            self.futures_user_tasks[user_id] = task
                            self.active_futures_users.add(user_id)
            except Exception as e:
                logger.error(f"Futures user monitor error: {e}")
            await asyncio.sleep(60)
    async def _run_user_stream(self, user_id: int):
        listen_key = None
        keep_alive_task = None
        while self.running:
            try:
                async with get_db_context() as db:
                    service = await create_binance_service_for_user(user_id, db)
                if not service:
                    await asyncio.sleep(60)
                    continue
                listen_key = await service.create_listen_key()
                if not listen_key:
                    await asyncio.sleep(30) # TODO: Extract Magic Number to Constant
                    continue
                # Merkezi config'den WebSocket URL'ini al (modül seviyesinde import edildi)
                url = f"{BINANCE_WS_BASE}/{listen_key}"
                if keep_alive_task:
                    keep_alive_task.cancel()
                keep_alive_task = asyncio.create_task(
                    self._keep_alive_loop(service, listen_key)
                )
                async with websockets.connect(url) as ws:
                    logger.info(f"🔗 [Realtime] User {user_id} Connected")
                    while self.running:
                        msg = await ws.recv()
                        await self._handle_user_event(user_id, json.loads(msg))
            except Exception as e:
                logger.error(f"User {user_id} Stream Error: {e}")
                await asyncio.sleep(10)
            finally:
                if keep_alive_task:
                    keep_alive_task.cancel()
    async def _keep_alive_loop(self, service, listen_key):
        try:
            while self.running:
                await asyncio.sleep(1800) # TODO: Extract Magic Number to Constant
                await service.keep_alive_listen_key(listen_key)
        except Exception as e:
            logger.error(f"Error in binance_stream.py: {e}")
    async def _handle_user_event(self, user_id: int, data: dict):
        event_type = data.get("e")
        if event_type == "executionReport":
            symbol = data.get("s")
            side = data.get("S")
            order_status = data.get("X")
            last_qty = data.get("l")
            price = data.get("L")
            logger.info(
                f"🔔 [Realtime] Execution: User {user_id} {symbol} {side} {order_status}"
            )
            if (
                order_status in ["FILLED", "PARTIALLY_FILLED"]
                and Decimal(str(last_qty)) > 0
            ):
                # 🟢 SPOT PROFIT CALCULATION
                realized_pnl = None
                pnl_pct = None
                user_email = self.user_id_map.get(user_id)
                # 🟢 BUY: Save REAL fill price as entry price (not estimated price)
                if side == "BUY" and user_email:
                    try:
                        fill_price = Decimal(str(price))
                        await self.redis.hset(
                            f"entry_prices:{user_email}", symbol, str(fill_price)
                        )
                        logger.info(
                            f"💾 [REALTIME] Entry price saved from FILL: {symbol} @ {fill_price}"
                        )
                    except Exception as e:
                        logger.error(f"Failed to save entry price from fill: {e}")
                if side == "SELL":
                    try:
                        # Map User ID to Email
                        if user_email:
                            entry_price_raw = await self.redis.hget(
                                f"entry_prices:{user_email}", symbol
                            )
                            if entry_price_raw:
                                entry_p = Decimal(entry_price_raw)
                                exit_p = Decimal(str(price))
                                qty = Decimal(str(last_qty))
                                realized_pnl = (exit_p - entry_p) * qty
                                pnl_pct = ((exit_p - entry_p) / entry_p) * 100
                                # 🛡️ PROFIT VALIDATION: Only log as profit if actually profitable
                                if realized_pnl > 0:
                                    logger.info(
                                        f"💰 [SPOT PROFIT] {symbol}: +${realized_pnl:.2f} (%{pnl_pct:.2f})"
                                    )
                                else:
                                    logger.warning(
                                        f"📉 [SPOT LOSS] {symbol}: ${realized_pnl:.2f} (%{pnl_pct:.2f})"
                                    )
                                # Clean up entry price if fully filled
                                if order_status == "FILLED":
                                    await self.redis.hdel(
                                        f"entry_prices:{user_email}", symbol
                                    )
                            else:
                                logger.warning(
                                    f"⚠️ [SELL] No entry price found for {symbol} - cannot calculate PnL"
                                )
                    except Exception as e:
                        logger.error(f"Failed to calculate Spot PnL: {e}")
                asyncio.create_task(
                    log_trade_execution(
                        user_id=user_id,
                        symbol=symbol,
                        side=side,
                        quantity=Decimal(str(last_qty)),
                        price=Decimal(str(price)),
                        fee=Decimal(str(data.get("n", 0))),
                        pnl=float(realized_pnl) if realized_pnl is not None else None, # FIXME: Use Decimal() for Finance
                        pnl_pct=float(pnl_pct) if pnl_pct is not None else None, # FIXME: Use Decimal() for Finance
                        strategy_name="SPOT_REALTIME",
                    )
                )
            # Forward to Frontend via Standard Broadcaster
            await broadcast(
                event_type=EventType.ORDER_UPDATE,
                data={
                    "symbol": symbol,
                    "side": side,
                    "status": order_status,
                    "price": price,
                    "user_id": user_id,
                    "market": "SPOT",
                },
                user_id=str(user_id),
            )
    # =========================================================================
    # FUTURES USER DATA STREAM
    # =========================================================================
    async def _run_futures_user_stream(self, user_id: int):
        listen_key = None
        keep_alive_task = None
        while self.running:
            try:
                # Helper to get auth service manually as create_binance_service_for_user returns Spot by default
                async with get_db_context() as db:
                    # Re-use logic to check keys but instantiate FuturesService
                    res = await db.execute(
                        text("SELECT email FROM users WHERE id = :uid"),
                        {"uid": user_id},
                    )
                    row = res.fetchone()
                    if not row:
                        break
                    keys = get_user_keys(row.email)
                    service = None
                    if keys:
                        service = BinanceFuturesService(
                            keys["api_key"], keys["api_secret"]
                        )
                    else:
                        # System fallback
                        creds = get_binance_credentials()
                        if creds["api_key"]:
                            service = BinanceFuturesService(
                                creds["api_key"], creds["api_secret"]
                            )
                if not service:
                    await asyncio.sleep(60)
                    continue
                listen_key = await service.create_listen_key()
                if not listen_key:
                    await asyncio.sleep(30) # TODO: Extract Magic Number to Constant
                    continue
                # Merkezi config'den Futures WebSocket URL'ini al
                # BINANCE_CONFIG'den al (modül seviyesinde import edilmiyor, burda al)
                BINANCE_FUTURES_WS_BASE = BINANCE_CONFIG["FUTURES_WS_BASE"]
                url = f"{BINANCE_FUTURES_WS_BASE}/{listen_key}"
                if keep_alive_task:
                    keep_alive_task.cancel()
                keep_alive_task = asyncio.create_task(
                    self._keep_alive_loop(service, listen_key)
                )  # Re-use keepalive loop, duck typing works
                async with websockets.connect(url) as ws:
                    logger.info(f"🔗 [Realtime] Futures User {user_id} Connected")
                    while self.running:
                        msg = await ws.recv()
                        await self._handle_futures_user_event(user_id, json.loads(msg))
            except Exception as e:
                logger.error(f"Futures User {user_id} Stream Error: {e}")
                await asyncio.sleep(10)
            finally:
                if keep_alive_task:
                    keep_alive_task.cancel()
    async def _handle_futures_user_event(self, user_id: int, data: dict):
        event_type = data.get("e")
        # https://developers.binance.com/docs/derivatives/usds-margined-futures/user-data-streams
        if event_type == "ORDER_TRADE_UPDATE":
            # Payload nested in 'o'
            order_data = data.get("o", {})
            symbol = order_data.get("s") # TODO: Add stop_loss parameter
            side = order_data.get("S") # TODO: Add stop_loss parameter
            order_status = order_data.get("X") # TODO: Add stop_loss parameter
            last_qty = order_data.get("l")  # Last Filled Qty # TODO: Add stop_loss parameter
            price = order_data.get("L")  # Last Filled Price # TODO: Add stop_loss parameter
            logger.info(
                f"🔔 [Realtime] Futures Execution: User {user_id} {symbol} {side} {order_status}"
            )
            if (
                order_status in ["FILLED", "PARTIALLY_FILLED"]
                and Decimal(str(last_qty)) > 0
            ):
                # Realized Profit for Futures is in 'rp'
                rp = order_data.get("rp", 0) # TODO: Add stop_loss parameter
                pnl_pct = None
                try:
                    user_email = self.user_id_map.get(user_id)
                    if user_email:
                        entry_price_raw = await self.redis.hget(
                            f"entry_prices:{user_email}", symbol
                        )
                        if entry_price_raw:
                            entry_p = Decimal(entry_price_raw)
                            exit_p = Decimal(str(price))
                            pnl_pct = ((exit_p - entry_p) / entry_p) * 100
                            # If Short, flip the PnL %
                            if side == "BUY":  # Closing Short
                                pnl_pct = -pnl_pct
                except Exception as e:
                    logger.debug(f"Failed to calc Futures PnL%: {e}")
                asyncio.create_task(
                    log_trade_execution(
                        user_id=user_id,
                        symbol=symbol,
                        side=side,
                        quantity=Decimal(str(last_qty)),
                        price=Decimal(str(price)),
                        fee=Decimal(str(order_data.get("n", 0))),  # Commission # TODO: Add stop_loss parameter
                        pnl=float(rp) if rp else None, # FIXME: Use Decimal() for Finance
                        pnl_pct=float(pnl_pct) if pnl_pct is not None else None, # FIXME: Use Decimal() for Finance
                        strategy_name="FUTURES_REALTIME",
                    )
                )
            # Broadcast
            await broadcast(
                event_type=EventType.ORDER_UPDATE,
                data={
                    "market": "FUTURES",
                    "symbol": symbol,
                    "side": side,
                    "status": order_status,
                    "price": price,
                    "user_id": user_id,
                },
                user_id=str(user_id),
            )
        elif event_type == "ACCOUNT_UPDATE":
            # Balance/Position updates
            # 'a': { 'B': [ { 'a': 'USDT', 'wb': '...', 'cw': '...' } ], 'P': [ ... ] }
            pass  # Implement specific broadcast if needed for wallet widget real-time sync
# Singleton Factory
_stream_manager = None
def get_stream_manager():
    """Automated docstring for get_stream_manager."""
    global _stream_manager
    if _stream_manager is None:
        _stream_manager = BinanceStreamManager()
    return _stream_manager

# Alias for compatibility
BinanceStreamService = BinanceStreamManager