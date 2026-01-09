from typing import Dict
from typing import Optional
from decimal import Decimal
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    USER DATA STREAM MANAGER                                  ║
║                    Merkezi Konfigürasyon Entegrasyonu                        ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import json
import logging
import sys
import os
import time
import httpx
import websockets
from redis import asyncio as aioredis
from internal.utils.performance_monitor import monitor_performance
from internal.redis_utils import get_redis_client
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    get_istanbul_now,
    REDIS_CHANNELS,
    BINANCE_CONFIG,
    USER_DATA_STREAM_CONFIG,
)
REDIS_CHANNEL_GLOBAL_EVENTS = REDIS_CHANNELS["GLOBAL_EVENTS"]
BINANCE_API = BINANCE_CONFIG["API_BASE"]
_BINANCE_FAPI = BINANCE_CONFIG["FUTURES_API_BASE"]
BINANCE_WS = BINANCE_CONFIG["WS_BASE"]
_BINANCE_FWS = BINANCE_CONFIG["FUTURES_WS_BASE"]
_CENTRAL_CONFIG_LOADED = True
# User data stream config values
KEEPALIVE_INTERVAL = USER_DATA_STREAM_CONFIG["KEEPALIVE_INTERVAL_SECONDS"]
_API_TIMEOUT = USER_DATA_STREAM_CONFIG["API_TIMEOUT_SECONDS"]
WS_PING_INTERVAL = USER_DATA_STREAM_CONFIG["WS_PING_INTERVAL"]
WS_RECV_TIMEOUT = USER_DATA_STREAM_CONFIG["WS_RECV_TIMEOUT"]
RETRY_DELAY_INITIAL = USER_DATA_STREAM_CONFIG["RETRY_DELAY_SECONDS"]
MAX_RETRY_DELAY = USER_DATA_STREAM_CONFIG["MAX_RETRY_DELAY_SECONDS"]
logger = logging.getLogger("user-data-stream")
class DecimalEncoder(json.JSONEncoder):
    """Custom JSON encoder for Decimal objects with proper serialization."""
    def default(self, obj: any) -> any:
        """Convert Decimal objects to strings for JSON serialization.
        Args:
            obj: Object to serialize
        Returns:
            Serialized object
        """
        if isinstance(obj, Decimal):
            return str(obj)
        return super(DecimalEncoder, self).default(obj)
class UserDataStreamConnection:
    """Manages a single user's Binance data stream connection with automatic reconnection.
    This class handles:
    - User-specific order updates and balance changes
    - Automatic reconnection on connection failures
    - Publishing events to Redis for real-time updates
    """
    @monitor_performance("user_data_stream_init")
    def __init__(self, user_email: str, api_key: str, api_secret: str) -> None:
        self.user_email = user_email
        self.api_key = api_key
        self.api_secret = api_secret
        self.listen_key: Optional[str] = None
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self.running = False
        self._last_keepalive = 0
        self._redis: Optional[aioredis.Redis] = None
    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = await get_redis_client()
        return self._redis
    async def _get_listen_key(self) -> Optional[str]:
        """Get listenKey from Binance"""
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    f"{BINANCE_API}/api/v3/userDataStream",
                    headers={"X-MBX-APIKEY": self.api_key},
                    timeout=10.0,
                )
                if resp.status_code == 200: # TODO: Extract Magic Number to Constant
                    data = resp.json()
                    return data.get("listenKey")
                else:
                    logger.error(
                        f"[{self.user_email}] Failed to get listenKey: {resp.text}"
                    )
        except Exception as e:
            logger.error(f"[{self.user_email}] listenKey error: {e}")
        return None
    async def _keepalive_listen_key(self) -> bool:
        """Keepalive listenKey (every 30 min)"""
        if not self.listen_key:
            return False
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.put(
                    f"{BINANCE_API}/api/v3/userDataStream",
                    params={"listenKey": self.listen_key},
                    headers={"X-MBX-APIKEY": self.api_key},
                    timeout=10.0,
                )
                if resp.status_code == 200: # TODO: Extract Magic Number to Constant
                    self._last_keepalive = time.time()
                    logger.debug(f"[{self.user_email}] listenKey renewed")
                    return True
        except Exception as e:
            logger.error(f"[{self.user_email}] keepalive error: {e}")
        return False
    async def _process_message(self, message: str):
        """Process incoming user data message"""
        try:
            data = json.loads(message)
            event_type = data.get("e")
            redis = await self._get_redis()
            timestamp = get_istanbul_now().isoformat()
            if event_type == "outboundAccountPosition":
                # Balance update
                balances = {}
                for b in data.get("B", []):
                    asset = b["a"]
                    free = Decimal(str(b["f"]))
                    locked = Decimal(str(b["l"]))
                    if free > 0 or locked > 0:
                        balances[asset] = {"free": free, "locked": locked}
                # Store in Redis
                await redis.hset(
                    f"user:{self.user_email}:balances",
                    mapping={
                        k: json.dumps(v, cls=DecimalEncoder)
                        for k, v in balances.items()
                    },
                )
                # Broadcast
                await redis.publish(
                    REDIS_CHANNEL_GLOBAL_EVENTS,
                    json.dumps(
                        {
                            "type": "BALANCE_UPDATE",
                            "user_id": self.user_email,
                            "data": {"balances": balances},
                            "timestamp": timestamp,
                        },
                        cls=DecimalEncoder,
                    ),
                )
                logger.info(
                    f"[{self.user_email}] Balance updated: {len(balances)} assets"
                )  # nosec B608
            elif event_type == "executionReport":
                # Order update
                order_data = {
                    "symbol": data.get("s"),
                    "order_id": data.get("i"),
                    "client_order_id": data.get("c"),
                    "side": data.get("S"),
                    "type": data.get("o"),
                    "status": data.get("X"),
                    "price": Decimal(str(data.get("p", 0))),
                    "quantity": Decimal(str(data.get("q", 0))),
                    "executed_qty": Decimal(str(data.get("z", 0))),
                    "commission": Decimal(str(data.get("n", 0))),
                    "commission_asset": data.get("N"),
                    "timestamp": timestamp,
                }
                # Broadcast
                await redis.publish(
                    REDIS_CHANNEL_GLOBAL_EVENTS,
                    json.dumps(
                        {
                            "type": "ORDER_UPDATE",
                            "user_id": self.user_email,
                            "data": order_data,
                            "timestamp": timestamp,
                        },
                        cls=DecimalEncoder,
                    ),
                )
                status = order_data["status"]
                logger.info(
                    f"[{self.user_email}] Order {order_data['symbol']}: {status}"
                )
            elif event_type == "balanceUpdate":
                # Single balance change
                asset = data.get("a")
                delta = Decimal(str(data.get("d", 0)))
                await redis.publish(
                    REDIS_CHANNEL_GLOBAL_EVENTS,
                    json.dumps(
                        {
                            "type": "BALANCE_UPDATE",
                            "user_id": self.user_email,
                            "data": {"asset": asset, "delta": delta},
                            "timestamp": timestamp,
                        },
                        cls=DecimalEncoder,
                    ),
                )
        except Exception as e:
            logger.error(f"[{self.user_email}] Message processing error: {e}")
    async def _listen_loop(self):
        """Main WebSocket listening loop with exponential backoff"""
        retry_delay = RETRY_DELAY_INITIAL  # From central config
        max_retry_delay = MAX_RETRY_DELAY  # From central config
        while self.running:
            try:
                # Get listenKey if needed
                if not self.listen_key:
                    self.listen_key = await self._get_listen_key()
                    if not self.listen_key:
                        # Exponential backoff on failure
                        logger.warning(
                            f"[{self.user_email}] listenKey failed, retry in {retry_delay}s"
                        )
                        await asyncio.sleep(retry_delay)
                        retry_delay = min(retry_delay * 2, max_retry_delay) # TODO: Extract Magic Number to Constant
                        continue
                # Reset retry delay on success
                retry_delay = RETRY_DELAY_INITIAL
                # Connect WebSocket
                ws_url = f"{BINANCE_WS}/{self.listen_key}"
                self.ws = await websockets.connect(ws_url, ping_interval=WS_PING_INTERVAL)
                logger.info(f"[{self.user_email}] User Data Stream connected")
                self._last_keepalive = time.time()
                # Listen for messages
                while self.running:
                    try:
                        # Check keepalive
                        if time.time() - self._last_keepalive > KEEPALIVE_INTERVAL:
                            await self._keepalive_listen_key()
                        # Receive with timeout
                        message = await asyncio.wait_for(self.ws.recv(), timeout=WS_RECV_TIMEOUT)
                        await self._process_message(message)
                    except asyncio.TimeoutError:
                        continue
                    except websockets.ConnectionClosed:
                        logger.warning(
                            f"[{self.user_email}] WebSocket closed, reconnecting..."
                        )
                        break
            except Exception as e:
                logger.error(f"[{self.user_email}] Stream error: {e}")
                self.listen_key = None  # Force new listenKey
                await asyncio.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, max_retry_delay) # TODO: Extract Magic Number to Constant
    async def start(self):
        """Start the user data stream"""
        if self.running:
            return
        self.running = True
        asyncio.create_task(self._listen_loop())
        logger.info(f"[{self.user_email}] User Data Stream started")
    async def stop(self):
        """Stop the user data stream"""
        self.running = False
        if self.ws:
            await self.ws.close()
        logger.info(f"[{self.user_email}] User Data Stream stopped")
class UserDataStreamManager:
    """Manages all user data stream connections"""
    def __init__(self):
        self._connections: Dict[str, UserDataStreamConnection] = {}
    async def start_stream(self, user_email: str, api_key: str, api_secret: str):
        """Start stream for a user"""
        if user_email in self._connections:
            return  # Already running
        conn = UserDataStreamConnection(user_email, api_key, api_secret)
        self._connections[user_email] = conn
        await conn.start()
    async def stop_stream(self, user_email: str):
        """Stop stream for a user"""
        if user_email in self._connections:
            await self._connections[user_email].stop()
            del self._connections[user_email]
    async def stop_all(self):
        """Stop all streams"""
        for email in list(self._connections.keys()):
            await self.stop_stream(email)
    def is_connected(self, user_email: str) -> bool:
        """Check if user stream is connected"""
        return user_email in self._connections and self._connections[user_email].running
    def get_active_count(self) -> int:
        """Get number of active connections"""
        return len(self._connections)
# Singleton
user_data_stream_manager = UserDataStreamManager()
def get_user_data_stream_manager() -> UserDataStreamManager:
    """Automated docstring for get_user_data_stream_manager."""
    return user_data_stream_manager