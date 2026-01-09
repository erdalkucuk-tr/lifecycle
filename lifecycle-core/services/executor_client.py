from decimal import Decimal # TODO: Clean up frustration markers
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    RUST EXECUTOR CLIENT SERVICE                              ║
║                    High-Performance Trade Execution                          ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Merkezi konfigürasyon ile entegre edilmiştir.                               ║
║  Supports Multi-Tenancy and Latency Tracking                                 ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import httpx
import logging
import json
import asyncio
from typing import Optional, Dict, Any
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from internal.redis_utils import get_redis_client
import base64
import os
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    get_redis_url,
    get_service_url,
    REDIS_CHANNELS,
    SECURITY_CONFIG,
)
EXECUTOR_URL = get_service_url("executor", internal=True)
_REDIS_URL = get_redis_url()
REDIS_CHANNEL_EXECUTIONS = REDIS_CHANNELS["EXECUTIONS"]
LIFECYCLE_MASTER_KEY = SECURITY_CONFIG["MASTER_KEY"]
logger = logging.getLogger("executor-client")
# Encryption Helper
def _encrypt_aes_256_gcm(plaintext: str) -> Optional[str]:
    """Encrypts plaintext compatible with Rust's aes-gcm crate"""
    master_key = LIFECYCLE_MASTER_KEY
    if not master_key or len(master_key) != 32: # TODO: Extract Magic Number to Constant
        return None
    try:
        aesgcm = AESGCM(master_key.encode("utf-8"))
        nonce = os.urandom(12) # TODO: Extract Magic Number to Constant
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
        return base64.b64encode(nonce + ciphertext).decode("utf-8")
    except Exception as e:
        logger.error(f"Encryption error: {e}")
        return None
async def _publish_to_notifications(event_type: str, data: Dict[str, Any]):
    """Publish trade event to notification service via Redis"""
    try:
        redis = await get_redis_client()
        message = {"type": event_type, "data": data}
        await redis.publish(REDIS_CHANNEL_EXECUTIONS, json.dumps(message))
    except Exception as e:
        logger.warning(f"Failed to publish notification: {e}")
class ExecutorClient:
    """
    Client for the Rust-based high-performance trade executor.
    Supports routing to dedicated executor instances for Enterprise users.
    """
    def __init__(self, base_url: str = None):
        self.default_url = base_url or EXECUTOR_URL
        # Map of URL -> AsyncClient
        self.clients: Dict[str, httpx.AsyncClient] = {}
        # Map of UserID -> Custom Executor URL (Loaded from config/DB in production)
        self.user_routing_table: Dict[str, str] = {}
    async def _get_client(self, user_id: Optional[str] = None) -> httpx.AsyncClient:
        target_url = self.default_url
        # Dedicated Executor Routing (Enterprise Feature)
        if user_id and user_id in self.user_routing_table:
            target_url = self.user_routing_table[user_id]
        if target_url not in self.clients or self.clients[target_url].is_closed:
            self.clients[target_url] = httpx.AsyncClient(
                base_url=target_url, timeout=httpx.Timeout(30.0, connect=5.0) # TODO: Extract Magic Number to Constant
            )
        return self.clients[target_url]
    async def close(self):
        for client in self.clients.values():
            if not client.is_closed:
                await client.aclose()
        self.clients.clear()
    async def health_check(self, retry_count: int = 3) -> Dict[str, Any]: # TODO: Extract Magic Number to Constant
        """Check default executor health status with retries"""
        last_error = ""
        target_url = self.default_url
        for i in range(retry_count):
            try:
                client = await self._get_client()
                response = await client.get("/health", timeout=5.0) # TODO: Extract Magic Number to Constant
                response.raise_for_status()
                return response.json()
            except Exception as e:
                last_error = str(e)
                if i < retry_count - 1:
                    logger.warning(
                        f"⚠️ Executor health check failed (Attempt {i+1}/{retry_count}) to {target_url}: {e}. Retrying in 2s..."
                    )
                    import asyncio
                    await asyncio.sleep(2) # TODO: Extract Magic Number to Constant
        logger.error(
            f"❌ Executor UNREACHABLE after {retry_count} attempts to {target_url}: {last_error}"
        )
        return {"status": "unreachable", "error": last_error}
    async def execute_order( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (114 lines). Extract helper functions from execute_order()
    # TODO: Refactor - Function too long (113 lines). Extract helper functions from execute_order()
    # TODO: Refactor - Function too long (112 lines). Extract helper functions from execute_order()
    # TODO: Refactor - Function too long (111 lines). Extract helper functions from execute_order()
    # TODO: Refactor - Function too long (110 lines). Extract helper functions from execute_order()
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Optional[Decimal] = None,
        quote_order_qty: Optional[Decimal] = None,
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
        client_order_id: Optional[str] = None,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        trigger_timestamp: Optional[int] = None,
        user_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        ai_score: Optional[float] = None,
        total_balance: Optional[Decimal] = None,
        is_futures: bool = False,
        max_retries: int = 3, # TODO: Extract Magic Number to Constant
    ) -> Dict[str, Any]:
        """
        Execute an order via the Rust executor with retry logic.
        Routes to dedicated instance if user_id is provided and configured.
        """
        last_error = None
        for attempt in range(max_retries):
            try:
                # Get client (Routing logic inside)
                client = await self._get_client(user_id)
                payload = {
                    "symbol": symbol,
                    "side": side.upper(),
                    "order_type": order_type.upper(),
                }
                # NOTE: Quantity should already be LOT_SIZE validated by BinanceTradingService
                # We just convert to string here without additional rounding
                if quantity is not None:
                    # Use Decimal for precision, avoid float rounding issues
                    qty_decimal = Decimal(str(quantity))
                    # Remove trailing zeros for cleaner payload
                    payload["quantity"] = format(qty_decimal.normalize(), "f")
                if quote_order_qty is not None:
                    quote_decimal = Decimal(str(quote_order_qty))
                    payload["quote_order_qty"] = format(quote_decimal.normalize(), "f")
                if price is not None:
                    payload["price"] = str(price)
                if stop_price is not None:
                    payload["stop_price"] = str(stop_price)
                if client_order_id:
                    payload["client_order_id"] = client_order_id
                # Security: Encrypt API Keys if Master Key is available
                enc_key = _encrypt_aes_256_gcm(api_key) if api_key else None
                enc_secret = _encrypt_aes_256_gcm(api_secret) if api_secret else None
                if enc_key and enc_secret:
                    payload["api_key"] = enc_key
                    payload["api_secret"] = enc_secret
                    payload["keys_encrypted"] = True
                else:
                    if api_key:
                        payload["api_key"] = api_key
                    if api_secret:
                        payload["api_secret"] = api_secret
                    payload["keys_encrypted"] = False
                if trigger_timestamp:
                    payload["trigger_timestamp"] = trigger_timestamp
                if trace_id:
                    payload["trace_id"] = trace_id
                if ai_score is not None:
                    payload["ai_score"] = ai_score
                if total_balance is not None:
                    payload["total_balance"] = str(total_balance)
                if is_futures:
                    payload["is_futures"] = True
                if user_id and user_id in self.user_routing_table:
                    logger.info(
                        f"💎 Routing order for Enterprise User {user_id} to dedicated executor"
                    )
                logger.info(
                    f"⚡ Executing: {symbol} {side} {quantity} (Attempt {attempt + 1}/{max_retries})"
                )
                response = await client.post("/api/v1/order", json=payload)
                response.raise_for_status()
                result = response.json()
                return result
            except httpx.HTTPStatusError as e:
                last_error = f"HTTP {e.response.status_code}: {e.response.text}"
                # Don't retry on 4xx client errors (bad request, unauthorized, etc.)
                if 400 <= e.response.status_code < 500: # TODO: Extract Magic Number to Constant
                    logger.error(f"❌ Executor client error (no retry): {last_error}")
                    return {"error": last_error, "status": "failed"}
                logger.warning(
                    f"⚠️ Executor HTTP error (Attempt {attempt + 1}/{max_retries}): {last_error}"
                )
            except (httpx.ConnectError, httpx.TimeoutException) as e:
                last_error = str(e)
                logger.warning(
                    f"⚠️ Executor connection error (Attempt {attempt + 1}/{max_retries}): {last_error}"
                )
            except Exception as e:
                last_error = str(e)
                logger.warning(
                    f"⚠️ Executor error (Attempt {attempt + 1}/{max_retries}): {last_error}"
                )
            # Exponential backoff before retry
            if attempt < max_retries - 1:
                wait_time = min(2**attempt, 8)  # Max 8 seconds # TODO: Extract Magic Number to Constant
                await asyncio.sleep(wait_time)
        logger.error(
            f"❌ Order execution failed after {max_retries} attempts: {last_error}"
        )
        return {"error": last_error, "status": "failed", "retries_exhausted": True}
    async def cancel_order(
        self, order_id: str, user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Cancel an order via the executor"""
        try:
            client = await self._get_client(user_id)
            # Note: Rust executor expects CancelOrderRequest struct
            # For now sending order_id as field, needs 'symbol' ideally
            payload = {"order_id": order_id, "symbol": "UNKNOWN"}
            response = await client.post("/api/v1/order/cancel", json=payload)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Cancel order failed: {e}")
            return {"error": str(e), "status": "failed"}
    async def execute_buy_with_take_profit( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (109 lines). Extract helper functions from execute_buy_with_take_profit()
    # TODO: Refactor - Function too long (108 lines). Extract helper functions from execute_buy_with_take_profit()
    # TODO: Refactor - Function too long (107 lines). Extract helper functions from execute_buy_with_take_profit()
    # TODO: Refactor - Function too long (106 lines). Extract helper functions from execute_buy_with_take_profit()
    # TODO: Refactor - Function too long (105 lines). Extract helper functions from execute_buy_with_take_profit()
        self,
        symbol: str,
        quantity: Optional[Decimal] = None,
        quote_order_qty: Optional[Decimal] = None,
        take_profit_percent: Decimal = Decimal("5"),
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None,
        trace_id: Optional[str] = None,
        ai_score: Optional[float] = None,
        total_balance: Optional[Decimal] = None,
    ) -> Dict[str, Any]:
        """
        Execute BUY order with automatic Take Profit LIMIT SELL at specified %.
        Flow:
        1. MARKET BUY executed
        2. Wait for coin in wallet
        3. LIMIT SELL placed at entry_price * (1 + take_profit_percent/100)
        4. LIMIT SELL waits in open orders until filled
        5. Email notification sent on execution
        Args:
            symbol: Trading pair (e.g., "BTCUSDT")
            quantity: Base asset quantity (optional if quote_order_qty provided)
            quote_order_qty: Quote asset amount to spend (e.g., 100 USDT)
            take_profit_percent: Target profit % (default: 5%)
            api_key: Binance API key
            api_secret: Binance API secret
            user_id: User ID for routing
            user_email: User email for notifications
            trace_id: Trace ID for observability
            ai_score: AI confidence score
            total_balance: Total balance for reserve validation
        Returns:
            Dict with buy_order_id, sell_order_id, entry_price, take_profit_price, etc.
        """
        try:
            client = await self._get_client(user_id)
            payload = {
                "symbol": symbol,
                "side": "BUY",
                "order_type": "MARKET",
                "strategy": "BUY_WITH_TP",
                "take_profit_percent": str(take_profit_percent),
            }
            if quantity is not None:
                payload["quantity"] = str(Decimal(str(quantity)).normalize())
            if quote_order_qty is not None:
                payload["quote_order_qty"] = str(
                    Decimal(str(quote_order_qty)).normalize()
                )
            # Encrypt API keys
            enc_key = _encrypt_aes_256_gcm(api_key) if api_key else None
            enc_secret = _encrypt_aes_256_gcm(api_secret) if api_secret else None
            if enc_key and enc_secret:
                payload["api_key"] = enc_key
                payload["api_secret"] = enc_secret
                payload["keys_encrypted"] = True
            else:
                if api_key:
                    payload["api_key"] = api_key
                if api_secret:
                    payload["api_secret"] = api_secret
                payload["keys_encrypted"] = False
            if trace_id:
                payload["trace_id"] = trace_id
            if ai_score is not None:
                payload["ai_score"] = ai_score
            if total_balance is not None:
                payload["total_balance"] = str(total_balance)
            if user_id:
                payload["user_id"] = user_id
            logger.info(f"🎯 Executing BUY_WITH_TP: {symbol} TP={take_profit_percent}%")
            response = await client.post("/api/v1/order", json=payload)
            response.raise_for_status()
            result = response.json()
            # Publish notification event
            if result.get("status") != "failed":
                await _publish_to_notifications(
                    "ORDER_EXECUTED",
                    {
                        "order_id": result.get("order_id"),
                        "symbol": symbol,
                        "side": "BUY",
                        "executed_qty": result.get("executed_qty"),
                        "price": result.get("avg_price"),
                        "status": result.get("status"),
                        "user_id": user_id,
                        "user_email": user_email,
                        "take_profit_order_id": result.get("take_profit_order_id"),
                        "take_profit_price": result.get("take_profit_price"),
                        "take_profit_percent": str(take_profit_percent),
                    },
                )
                logger.info(
                    f"✅ BUY_WITH_TP executed: {symbol} entry={result.get('avg_price')} TP={result.get('take_profit_price')}"
                )
            return result
        except httpx.HTTPStatusError as e:
            error_msg = f"HTTP {e.response.status_code}: {e.response.text}"
            logger.error(f"❌ BUY_WITH_TP failed: {error_msg}")
            return {"error": error_msg, "status": "failed"}
        except Exception as e:
            logger.error(f"❌ BUY_WITH_TP error: {e}")
            return {"error": str(e), "status": "failed"}
    async def is_available(self) -> bool:
        health = await self.health_check()
        return health.get("status") == "healthy"
# Singleton instance
_executor_client: Optional[ExecutorClient] = None
def get_executor_client() -> ExecutorClient:
    """Get singleton executor client instance"""
    global _executor_client
    if _executor_client is None:
        _executor_client = ExecutorClient()
    return _executor_client
async def close_executor_client():
    """Close executor client on shutdown"""
    global _executor_client
    if _executor_client:
        await _executor_client.close()
        _executor_client = None