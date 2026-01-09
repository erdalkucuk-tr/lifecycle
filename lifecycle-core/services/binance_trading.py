from dataclasses import dataclass # TODO: Clean up frustration markers
from decimal import Decimal, ROUND_DOWN
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                        BINANCE LIVE TRADING SERVICE                          ║
║              Real Order Execution and Portfolio Management                   ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  This service handles:                                                       ║
║  - Binance API authentication                                                ║
║  - Real order placement (Market/Limit)                                       ║
║  - Balance and position synchronization                                      ║
║  - Order status tracking                                                     ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import hmac
import hashlib
import time
import aiohttp
import logging
from typing import Optional, Dict, Literal, List
import uuid
import json
import os
import sys
from urllib.parse import urlencode, quote
from redis import asyncio as aioredis
from internal.redis_utils import get_redis_client
from services.key_manager import get_user_keys
from services.email_service import email_service
from services.rate_limiter import get_binance_limiter, get_global_limiter
from services.executor_client import get_executor_client
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    BINANCE_CONFIG,
    get_redis_url,
    REDIS_CHANNELS,
    SOVEREIGN_EMAIL,
    get_binance_credentials,
)
# Binance API config from central
_BINANCE_API_BASE = BINANCE_CONFIG["API_BASE"]
BINANCE_FUTURES_API_BASE = BINANCE_CONFIG["FUTURES_API_BASE"]
BINANCE_API_KEY = get_binance_credentials()["api_key"]
BINANCE_API_SECRET = get_binance_credentials()["api_secret"]
# Use redis url from central config
REDIS_URL = get_redis_url()
logger = logging.getLogger("binance_trading")
# =============================================================================
# HELPER FUNCTIONS
# =============================================================================
async def _pub_signal(signal: dict):
    try:
        redis = await get_redis_client()
        if "SIGNALS" in REDIS_CHANNELS:
            await redis.publish(REDIS_CHANNELS["SIGNALS"], json.dumps(signal))
    except Exception as e:
        logger.error(f"Failed to publish signal: {e}")
async def _get_market_ts(symbol: str) -> int:
    return int(time.time() * 1000)
# =============================================================================
# DATA CLASSES
# =============================================================================
@dataclass
class BinanceOrder:
    symbol: str
    order_id: int
    client_order_id: str
    side: Literal["BUY", "SELL"]
    order_type: Literal["MARKET", "LIMIT", "STOP_LOSS_LIMIT", "TAKE_PROFIT_LIMIT"]
    status: str
    quantity: Decimal
    price: Optional[Decimal]
    executed_qty: Decimal
    avg_price: Decimal
    time: int
@dataclass
class BinancePosition:
    symbol: str
    quantity: Decimal
    avg_entry_price: Decimal
    current_price: Decimal
    unrealized_pnl: Decimal
    unrealized_pnl_pct: Decimal
    leverage: int = 1
    liquidation_price: Decimal = Decimal("0")
# =============================================================================
# BINANCE TRADING SERVICE
# =============================================================================
class BinanceTradingService:
    """
    Service for executing real trades on Binance.
    Handles authentication, order placement, and balance management.
    """
    _BASE_URL = BINANCE_CONFIG["API_BASE"]
    # CLASS-LEVEL CACHE (shared across all instances to reduce API calls)
    _symbol_info_cache: Dict[str, dict] = {}
    _symbol_info_cache_ts: float = 0
    _SYMBOL_INFO_CACHE_TTL = (
        7200  # 2 hours cache for exchange info (increased from 1 hour)
    )
    def __init__(
        self, api_key: str, api_secret: str, user_id_for_limiter: str = "global"
    ):
        """
        Initialize with decrypted API credentials.
        Args:
            api_key: Binance API key
            api_secret: Binance API secret
        """
        self.api_key = api_key
        self.api_secret = api_secret
        # Use API key as unique ID for limiting if user_id not provided, or provided ID
        # Actually API Key is the limit scope for Binance.
        # But we might want to group by user.
        # User-specific limiter (API Key limits)
        self.limiter_id = (
            user_id_for_limiter if user_id_for_limiter != "global" else api_key[:10]
        )
        self.limiter = get_binance_limiter(self.limiter_id)
        # Global System Limiter (IP limits) - CRITICAL FOR AVOIDING BANS
        self.global_limiter = get_global_limiter()
        
        # Instance attributes from class-level constants
        self.BASE_URL = self._BASE_URL
        self.ACCOUNT_CACHE_TTL = self._ACCOUNT_CACHE_TTL
        # Use class-level cache (shared across all instances)
        self.time_offset: int = 0
    # =========================================================================
    # BAN NOTIFICATION
    # =========================================================================
    async def _send_ban_notification(self, ban_start, ban_end, ban_msg: str):
        """Send email notification to admin when IP is banned."""
        try:
            # from constants import SOVEREIGN_EMAIL (Refactored)
            # Format times for Turkey timezone (UTC+3)
            ban_start_str = ban_start.strftime("%Y-%m-%d %H:%M:%S UTC")
            ban_end_str = ban_end.strftime("%Y-%m-%d %H:%M:%S UTC")
            duration_seconds = int((ban_end - ban_start).total_seconds())
            duration_minutes = duration_seconds // 60
            subject = "🚨 Binance IP BAN Uyarısı"
            body = f"""
            <h2 style="color: #ff4444;">⚠️ Binance IP Ban Tespit Edildi!</h2>
            
            <table style="border-collapse: collapse; width: 100%; max-width: 500px;">
                <tr>
                    <td style="padding: 10px; border: 1px solid #333; background: #1a1a1a; color: #ff6b6b;"><strong>Ban Başlangıç:</strong></td>
                    <td style="padding: 10px; border: 1px solid #333; background: #1a1a1a; color: #fff;">{ban_start_str}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; border: 1px solid #333; background: #1a1a1a; color: #4ecdc4;"><strong>Ban Bitiş:</strong></td>
                    <td style="padding: 10px; border: 1px solid #333; background: #1a1a1a; color: #fff;">{ban_end_str}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; border: 1px solid #333; background: #1a1a1a; color: #f3ba2f;"><strong>Süre:</strong></td>
                    <td style="padding: 10px; border: 1px solid #333; background: #1a1a1a; color: #fff;">{duration_minutes} dakika</td>
                </tr>
            </table>
            
            <p style="color: #888; margin-top: 20px;">
                <strong>Mesaj:</strong> {ban_msg}
            </p>
            
            <p style="color: #666; font-size: 12px; margin-top: 30px;">
                Bu email otomatik olarak Lifecycle Trading System tarafından gönderilmiştir.
            </p>
            """
            await email_service.send_email(
                to=SOVEREIGN_EMAIL, subject=subject, body=body
            )
            logger.warning(f"📧 Ban notification email sent to {SOVEREIGN_EMAIL}")
        except Exception as e:
            logger.error(f"Failed to send ban notification: {e}")
    # =========================================================================
    # AUTHENTICATION
    # =========================================================================
    def _get_headers(self) -> dict:
        """Get request headers with API key."""
        return {
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded",
        }
    async def _signed_request(
        self, method: str, endpoint: str, params: Optional[dict] = None, weight: int = 1
    ) -> dict:
        """Make a signed request to Binance API with Absolute Deterministic Signature."""
        # 1. Determine Weight (if default)
        if weight == 1:
            if "account" in endpoint:
                weight = 10
            elif "myTrades" in endpoint:
                weight = 10
            elif "allOrders" in endpoint:
                weight = 10
            elif "openOrders" in endpoint:
                weight = 3 # TODO: Extract Magic Number to Constant
        # 2. Rate Limiting Check (FAIL-CLOSED: Block if limiter fails)
        try:
            await self.limiter.check_request(weight)
            await self.global_limiter.check_trade_request(weight)  # SYSTEM IP LIMIT
            if method == "POST" and "order" in endpoint:
                await self.limiter.check_order() # TODO: Add stop_loss parameter
        except Exception as e:
            logger.error(f"🛑 Rate Limiter BLOCKING request: {e}")
            raise Exception(f"Rate limit protection triggered - request blocked")
        # 3. Payload Construction (Immutable Copy)
        payload = (params or {}).copy()
        # Clock Drift Protection: Use synced offset
        payload["timestamp"] = int((time.time() * 1000) + self.time_offset)
        payload["recvWindow"] = 60000  # Max allowed by Binance (Absolute safety) # TODO: Extract Magic Number to Constant
        # 4. Canonicalization
        # Convert all values to strings/lowercased-bools as Binance expects
        for k, v in payload.items():
            if isinstance(v, bool):
                payload[k] = str(v).lower()
            elif not isinstance(v, (str, int, float)):
                payload[k] = str(v)
        # Strictly sort to ensure character-level byte-sequence matching
        query_string = urlencode(sorted(payload.items()), quote_via=quote)
        # 5. Cryptographic Signing (HMAC-SHA256)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        full_query = f"{query_string}&signature={signature}"
        url = f"{self.BASE_URL}{endpoint}"
        headers = self._get_headers()
        # 6. Dispatch with Zero-Leak Session
        async with aiohttp.ClientSession() as session:
            try:
                if method == "GET":
                    target_url = f"{url}?{full_query}"
                    async with session.get(
                        target_url, headers=headers, timeout=20 # TODO: Extract Magic Number to Constant
                    ) as resp:
                        return await self._handle_response(resp, method, endpoint)
                elif method == "POST":
                    async with session.post(
                        url, data=full_query, headers=headers, timeout=20 # TODO: Extract Magic Number to Constant
                    ) as resp:
                        return await self._handle_response(resp, method, endpoint)
                elif method == "DELETE":
                    target_url = f"{url}?{full_query}"
                    async with session.delete(
                        target_url, headers=headers, timeout=20 # TODO: Extract Magic Number to Constant
                    ) as resp:
                        return await self._handle_response(resp, method, endpoint)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")
            except Exception as e:
                if "signature" in str(e).lower() or "-1022" in str(e):
                    logger.error(
                        f"🛑 SIGNATURE FAILURE on {endpoint}. Secret Check: {len(self.api_secret)} chars. Key Check: {len(self.api_key)} chars."
                    )
                raise e
    async def _handle_response(
        self, resp: aiohttp.ClientResponse, method: str, endpoint: str
    ) -> dict:
        """Centralized response handling with rate limit tracking (Binance Best Practice)."""
        # 1. Read X-MBX-USED-WEIGHT header (CRITICAL for rate limit awareness)
        used_weight = resp.headers.get("X-MBX-USED-WEIGHT-1M", "0")
        try:
            weight_val = int(used_weight)
            if weight_val > 5000:  # 83% of 6000 limit - warning threshold # TODO: Extract Magic Number to Constant
                logger.warning(
                    f"⚠️ HIGH WEIGHT USAGE: {weight_val}/6000 (Binance IP Limit)"
                )
            # Sync our limiter with Binance's actual count
            await self.global_limiter.sync_weight(weight_val)
        except (ValueError, Exception) as e:
            pass  # Header parsing failed, continue
        # 2. Handle 429 (Rate Limited) - MUST respect Retry-After
        if resp.status == 429: # TODO: Extract Magic Number to Constant
            retry_after = resp.headers.get("Retry-After", "60")
            try:
                wait_seconds = int(retry_after)
            except ValueError:
                wait_seconds = 60
            logger.error(
                f"🛑 RATE LIMITED (429)! Retry-After: {wait_seconds}s. Endpoint: {endpoint}"
            )
            # Signal to global limiter to pause
            await self.global_limiter.trigger_cooldown(wait_seconds)
            raise Exception(
                f"Rate limited by Binance. Wait {wait_seconds}s before retrying."
            )
        # 3. Handle 418 (IP Banned)
        if resp.status == 418: # TODO: Extract Magic Number to Constant
            ban_start = None
            ban_end = None
            try:
                data = await resp.json()
                ban_msg = data.get("msg", "IP Banned")
                # Try to extract ban_until timestamp from message
                # Format: "IP banned until 1767552530510"
                import re
                from datetime import datetime, timezone
                match = re.search(r"until (\d+)", ban_msg)
                if match:
                    ban_until_ms = int(match.group(1))
                    # Store in Redis for dashboard
                    await self.global_limiter.set_ban_until(ban_until_ms)
                    # Calculate ban times for email
                    ban_end = datetime.fromtimestamp(
                        ban_until_ms / 1000, tz=timezone.utc
                    )
                    ban_start = datetime.now(timezone.utc)
                    # Send email notification to admin
                    try:
                        await self._send_ban_notification(ban_start, ban_end, ban_msg)
                    except Exception as email_err:
                        logger.error(
                            f"Failed to send ban notification email: {email_err}"
                        )
            except Exception:
                ban_msg = "IP Banned by Binance"
            logger.critical(f"🚨 IP BANNED (418)! {ban_msg}")
            raise Exception(f"IP BANNED: {ban_msg}")
        # 4. Parse JSON response
        try:
            data = await resp.json()
        except Exception:
            text = await resp.text()
            logger.error(
                f"Binance [{method}] {endpoint} returned non-JSON (HTTP {resp.status}): {text[:200]}" # TODO: Extract Magic Number to Constant
            )
            raise Exception(
                f"Binance returned invalid response format (HTTP {resp.status})"
            )
        if resp.status != 200: # TODO: Extract Magic Number to Constant
            logger.error(f"Binance [{method}] {endpoint} Error {resp.status}: {data}")
            raise Exception(
                f"Binance API Error: {data.get('msg', 'Unknown error')} (Code: {data.get('code')})"
            )
        return data
    async def _public_request(
        self, endpoint: str, params: Optional[dict] = None, weight: int = 1
    ) -> dict:
        """
        Rate-limited public request helper using DATA API.
        OPTIMIZATION: Uses data-api.binance.vision for public market data (Spot only)
        For Futures, it uses the standard fapi endpoint.
        """
        # Global IP Rate Limit Check (FAIL-CLOSED)
        try:
            await self.global_limiter.check_trade_request(weight)
        except Exception as e:
            logger.error(f"🛑 Global Rate Limiter BLOCKING public request: {e}")
            raise Exception(f"Rate limit protection triggered - public request blocked")
        # Decide which BASE URL to use
        # If it's a futures endpoint or if it's not a Spot service, use the service's BASE_URL
        if endpoint.startswith("/fapi") or "fapi" in self.BASE_URL:
            url = f"{self.BASE_URL}{endpoint}"
        else:
            # Use DATA API for spot public requests (no auth needed, dedicated endpoint)
            data_api_base = BINANCE_CONFIG["DATA_API_BASE"]
            url = f"{data_api_base}{endpoint}"
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, params=params, timeout=20) as resp: # TODO: Extract Magic Number to Constant
                    return await self._handle_response(resp, "GET_PUBLIC", endpoint)
            except Exception as e:
                logger.error(f"Public request failed {endpoint}: {e}")
                raise e
    # =========================================================================
    # ACCOUNT INFO (with caching) - IP BAN KORUMASI (ULTRA CONSERVATIVE)
    # =========================================================================
    _account_cache = {}
    _account_cache_ts = {}
    _ACCOUNT_CACHE_TTL = (
        120  # 120 seconds (increased from 60) - Binance rate limit koruması
    )
    async def get_account_info(self) -> dict:
        """Get account information including balances (cached)."""
        cache_key = f"account_{self.api_key[:8]}" # TODO: Extract Magic Number to Constant
        # Check cache
        if cache_key in self._account_cache:
            if (
                time.time() - self._account_cache_ts.get(cache_key, 0)
            ) < self.ACCOUNT_CACHE_TTL:
                return self._account_cache[cache_key]
        # Fetch from API
        result = await self._signed_request("GET", "/api/v3/account")
        # Cache result
        self._account_cache[cache_key] = result
        self._account_cache_ts[cache_key] = time.time()
        return result
    async def get_balance(self, asset: str = "USDT") -> Decimal:
        """Get available balance for a specific asset."""
        account = await self.get_account_info()
        for balance in account.get("balances", []):
            if balance["asset"] == asset:
                return Decimal(balance["free"])
        return Decimal("0")
    async def get_all_balances(self) -> Dict[str, Decimal]:
        """Get all non-zero balances."""
        account = await self.get_account_info()
        balances = {}
        for balance in account.get("balances", []):
            free = Decimal(balance["free"])
            locked = Decimal(balance["locked"])
            total = free + locked
            if total > 0:
                balances[balance["asset"]] = {
                    "free": free,
                    "locked": locked,
                    "total": total,
                }
        return balances
    # =========================================================================
    # SYMBOL INFO (for precision)
    # =========================================================================
    async def get_symbol_info(self, symbol: str) -> dict:
        """Get trading rules for a symbol. Uses class-level cache to reduce API calls."""
        # Check class-level cache first
        cache_valid = (
            time.time() - BinanceTradingService._symbol_info_cache_ts
        ) < self.SYMBOL_INFO_CACHE_TTL
        if symbol in BinanceTradingService._symbol_info_cache and cache_valid:
            return BinanceTradingService._symbol_info_cache[symbol]
        try:
            data = await self._public_request(
                "/api/v3/exchangeInfo", params={"symbol": symbol}, weight=10
            )
            for sym in data.get("symbols", []):
                if sym["symbol"] == symbol:
                    BinanceTradingService._symbol_info_cache[symbol] = sym
                    BinanceTradingService._symbol_info_cache_ts = time.time()
                    return sym
        except Exception:
            # Return cached even if expired, better than nothing
            if symbol in BinanceTradingService._symbol_info_cache:
                return BinanceTradingService._symbol_info_cache[symbol]
        return {}
    def _get_precision(self, symbol_info: dict) -> tuple:
        """Extract precision and increments from symbol info."""
        price_precision = 8 # TODO: Extract Magic Number to Constant
        qty_precision = 8 # TODO: Extract Magic Number to Constant
        min_qty = Decimal("0.00001")
        min_notional = Decimal("10")
        step_size = Decimal("0.00000001")
        tick_size = Decimal("0.00000001")
        for f in symbol_info.get("filters", []):
            if f["filterType"] == "PRICE_FILTER":
                tick_size = Decimal(f["tickSize"])
                price_precision = abs(tick_size.normalize().as_tuple().exponent)
            elif f["filterType"] == "LOT_SIZE":
                step_size = Decimal(f["stepSize"])
                qty_precision = abs(step_size.normalize().as_tuple().exponent)
                min_qty = Decimal(f["minQty"])
            elif f["filterType"] == "NOTIONAL":
                min_notional = Decimal(f.get("minNotional", "10"))
        return (
            price_precision,
            qty_precision,
            min_qty,
            min_notional,
            step_size,
            tick_size,
        )
    def _round_quantity(
        self, quantity: Decimal, precision: int, step_size: Optional[Decimal] = None
    ) -> Decimal:
        """Round quantity to required precision or step size."""
        if step_size and step_size > 0:
            return (quantity / step_size).quantize(
                Decimal("1"), rounding=ROUND_DOWN
            ) * step_size
        return quantity.quantize(Decimal(10) ** -precision, rounding=ROUND_DOWN)
    def _round_price(
        self, price: Decimal, precision: int, tick_size: Optional[Decimal] = None
    ) -> Decimal:
        """Round price to required precision or tick size."""
        if tick_size and tick_size > 0:
            return (price / tick_size).quantize(
                Decimal("1"), rounding=ROUND_DOWN
            ) * tick_size
        return price.quantize(Decimal(10) ** -precision, rounding=ROUND_DOWN)
    # =========================================================================
    # MARKET DATA
    # =========================================================================
    # Ticker cache
    _ticker_cache = None
    _ticker_cache_ts = 0
    _TICKER_CACHE_TTL = 5  # 5 seconds
    async def get_24h_ticker(self, symbol: str) -> Optional[dict]:
        """
        Get 24hr ticker price change statistics.
        STREAM-FIRST: Reads from Redis (populated by WebSocket stream)
        """
        try:
            # Try Redis stream data first
            r = await get_redis_client()
            ticker_json = await r.hget("market_tickers", symbol)
            if ticker_json:
                data = json.loads(ticker_json)
                # Map stream format to API format
                return {
                    "symbol": symbol,
                    "lastPrice": data.get("price", "0"),
                    "priceChange": data.get("change", "0"),
                    "priceChangePercent": data.get("changePercent", "0"),
                    "highPrice": data.get("high", "0"),
                    "lowPrice": data.get("low", "0"),
                    "volume": data.get("volume", "0"),
                    "quoteVolume": data.get("quoteVolume", "0"),
                }
            # Fallback to API only if stream data unavailable
            return await self._signed_request(
                "GET", "/api/v3/ticker/24hr", {"symbol": symbol}, weight=1
            )
        except Exception as e:
            logger.error(f"Failed to get 24h ticker for {symbol}: {e}")
            return None
    async def get_all_tickers(self) -> List[dict]:
        """
        Get all current ticker prices.
        STREAM-FIRST: Reads from Redis (populated by WebSocket stream)
        """
        try:
            # Try Redis stream data first
            r = await get_redis_client()
            prices = await r.hgetall("market_prices")
            if prices:
                return [
                    {"symbol": sym, "price": price} for sym, price in prices.items()
                ]
            # Fallback to API only if stream data unavailable
            return await self._public_request("/api/v3/ticker/price", weight=2) # TODO: Extract Magic Number to Constant
        except Exception as e:
            logger.error(f"Error fetching all tickers: {e}")
            return []
    async def get_klines(
        self, symbol: str, interval: str = "1h", limit: int = 100
    ) -> List[List]:
        """
        Fetch historical klines.
        STREAM-FIRST: Reads from Redis for recent data, API for historical
        """
        try:
            # Try Redis stream data first (for recent klines)
            r = await get_redis_client()
            redis_key = f"klines:{symbol}:{interval}:history"
            cached_klines = await r.lrange(redis_key, -limit, -1)
            if cached_klines and len(cached_klines) >= limit * 0.8:  # 80% threshold # TODO: Extract Magic Number to Constant
                result = []
                for k_json in cached_klines:
                    k = json.loads(k_json)
                    # Convert to Binance API format
                    result.append(
                        [
                            k["open_time"],
                            k["open"],
                            k["high"],
                            k["low"],
                            k["close"],
                            k["volume"],
                            k["close_time"],
                            "0",
                            0,
                            "0",
                            "0",
                            "0",
                        ]
                    )
                return result[-limit:]
            # Fallback to API for historical data
            params = {"symbol": symbol, "interval": interval, "limit": limit}
            return await self._public_request("/api/v3/klines", params=params, weight=1)
        except Exception as e:
            logger.error(f"Error fetching klines for {symbol}: {e}")
            return []
    async def get_recent_trades(
        self, symbol: str = None, limit: int = 50 # TODO: Extract Magic Number to Constant
    ) -> List[dict]:
        """
        Fetch user's recent trades from Binance API.
        Uses /api/v3/myTrades for authenticated trade history.
        If no symbol is provided, fetches trades for common USDT pairs.
        """
        try:
            all_trades = []
            # If a specific symbol is provided, fetch only that
            if symbol:
                trades = await self._signed_request(
                    "GET",
                    "/api/v3/myTrades",
                    {"symbol": symbol, "limit": limit},
                    weight=10,
                )
                if trades:
                    all_trades.extend(trades)
            else:
                # Fetch trades for assets currently held plus common pairs
                try:
                    balances = await self.get_all_balances()
                    invested_assets = [
                        f"{asset}USDT"
                        for asset, b in balances.items()
                        if b["total"] > 0 and asset != "USDT"
                    ]
                except Exception:
                    invested_assets = []
                # Combine invested with major pairs to be thorough
                major_pairs = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT"]
                pairs_to_scan = list(set(invested_assets + major_pairs))[
                    :12 # TODO: Extract Magic Number to Constant
                ]  # Limit API calls to avoid weight issues
                logger.info(f"📊 Scanning trade history for: {pairs_to_scan}")
                for pair in pairs_to_scan:
                    try:
                        trades = await self._signed_request(
                            "GET",
                            "/api/v3/myTrades",
                            {"symbol": pair, "limit": 20}, # TODO: Extract Magic Number to Constant
                            weight=10,
                        )
                        if trades:
                            all_trades.extend(trades)
                    except Exception:
                        continue
            # Sort by time descending
            all_trades.sort(key=lambda x: x.get("time", 0), reverse=True)
            return all_trades[:limit]
        except Exception as e:
            logger.error(f"Failed to fetch recent trades: {e}")
            return []
    # =========================================================================
    # ORDER PLACEMENT
    # =========================================================================
    async def _validate_and_round_quantity(
        self, symbol: str, quantity: Decimal
    ) -> Decimal:
        """
        Validate and round quantity according to Binance LOT_SIZE filter.
        This prevents -1013 Filter failure: LOT_SIZE errors.
        """
        if quantity is None:
            return Decimal("0")
        # Ensure Decimal
        if not isinstance(quantity, Decimal):
            quantity = Decimal(str(quantity))
        if quantity <= 0:
            return Decimal("0")
        try:
            symbol_info = await self.get_symbol_info(symbol)
            if not symbol_info:
                # Fallback: Round to 8 decimals (Binance default max) to avoid -1100 errors
                rounded_fallback = quantity.quantize(
                    Decimal("0.00000001"), rounding=ROUND_DOWN
                )
                logger.warning(
                    f"⚠️ [{symbol}] Could not fetch symbol info, using fallback precision (8 decimals): {rounded_fallback}"
                )
                return rounded_fallback
            price_prec, qty_prec, min_qty, min_notional, step_size, tick_size = (
                self._get_precision(symbol_info)
            )
            # Round quantity to stepSize precisely
            rounded_qty = self._round_quantity(quantity, qty_prec, step_size)
            # Ensure minimum quantity
            if rounded_qty < min_qty:
                logger.warning(
                    f"[{symbol}] Quantity {rounded_qty} below minimum {min_qty}"
                )
                return Decimal("0")
            logger.debug(
                f"[{symbol}] LOT_SIZE: {quantity} -> {rounded_qty} (step: {step_size})"
            )
            return rounded_qty
        except Exception as e:
            # Fallback on any error
            rounded_fallback = quantity.quantize(
                Decimal("0.00000001"), rounding=ROUND_DOWN
            )
            logger.error(
                f"❌ LOT_SIZE validation CRASH for {symbol}: {e}. Using 8-decimal fallback: {rounded_fallback}"
            )
            return rounded_fallback
    async def place_market_order(
        self,
        symbol: str,
        side: Literal["BUY", "SELL"],
        quantity: Optional[Decimal] = None,
        quote_order_qty: Optional[Decimal] = None,
    ) -> BinanceOrder:
        """Place a market order via Rust Executor."""
        executor = get_executor_client()
        # LOT_SIZE VALIDATION: Round quantity to Binance stepSize
        if quantity is not None:
            quantity = await self._validate_and_round_quantity(
                symbol, Decimal(str(quantity))
            )
            if quantity <= 0:
                raise Exception(
                    f"Invalid quantity after LOT_SIZE validation for {symbol}"
                )
        # Prepare Observability Data
        trace_id = str(uuid.uuid4())
        trigger_ts = await _get_market_ts(symbol)
        result = await executor.execute_order( # TODO: Add stop_loss parameter
            symbol=symbol,
            side=side,
            order_type="MARKET",
            quantity=quantity,
            quote_order_qty=quote_order_qty,
            api_key=self.api_key,
            api_secret=self.api_secret,
            trigger_timestamp=trigger_ts,
            trace_id=trace_id,
            user_id=self.limiter_id,
        )
        # Publish Copy Trade Signal (SaaS)
        try:
            if "order_id" in result:
                await _pub_signal(
                    {
                        "leader_id": self.api_key,
                        "symbol": symbol,
                        "side": side,
                        "order_type": "MARKET",
                        "quantity": str(quantity),
                        "price": None,
                        "trace_id": trace_id,
                    }
                )
        except Exception as e:
            logger.error(f"Failed to fetch tick for {symbol}: {e}")
        if "error" in result:
            raise Exception(f"Rust Executor Market Order Error: {result.get('error')}")
        return BinanceOrder( # TODO: Add stop_loss parameter
            symbol=result["symbol"],
            order_id=(
                int(result["order_id"]) if str(result.get("order_id")).isdigit() else 0
            ),
            client_order_id=result["client_order_id"],
            side=result["side"],
            order_type=result["order_type"],
            status=result["status"],
            quantity=Decimal(result.get("quantity") or 0),
            price=None,
            executed_qty=Decimal(result.get("executed_qty") or 0),
            avg_price=Decimal(result.get("avg_price") or 0),
            time=int(time.time() * 1000),
        )
    async def place_limit_order(
        self,
        symbol: str,
        side: Literal["BUY", "SELL"],
        quantity: Decimal,
        price: Decimal,
        time_in_force: str = "GTC",
    ) -> BinanceOrder:
        """Place a limit order via Rust Executor."""
        executor = get_executor_client()
        # LOT_SIZE VALIDATION: Round quantity to Binance stepSize
        quantity = await self._validate_and_round_quantity(
            symbol, Decimal(str(quantity))
        )
        if quantity <= 0:
            raise Exception(f"Invalid quantity after LOT_SIZE validation for {symbol}")
        # PRICE_FILTER VALIDATION: Round price to tickSize
        try:
            symbol_info = await self.get_symbol_info(symbol)
            if symbol_info:
                price_prec, _, _, _, _, tick_size = self._get_precision(symbol_info)
                price = self._round_price(Decimal(str(price)), price_prec, tick_size)
        except Exception as e:
            logger.warning(f"Price rounding failed for {symbol}: {e}")
        trace_id = str(uuid.uuid4())
        result = await executor.execute_order( # TODO: Add stop_loss parameter
            symbol=symbol,
            side=side,
            order_type="LIMIT",
            quantity=quantity,
            price=price,
            api_key=self.api_key,
            api_secret=self.api_secret,
            trace_id=trace_id,
            user_id=self.limiter_id,
        )
        try:
            if "order_id" in result:
                await _pub_signal(
                    {
                        "leader_id": self.api_key,
                        "symbol": symbol,
                        "side": side,
                        "order_type": "LIMIT",
                        "quantity": str(quantity),
                        "price": str(price),
                        "trace_id": trace_id,
                    }
                )
        except Exception as e:
            logger.error(f"Failed to fetch tick for {symbol}: {e}")
        if "error" in result:
            raise Exception(f"Rust Executor Limit Order Error: {result.get('error')}")
        return BinanceOrder( # TODO: Add stop_loss parameter
            symbol=result["symbol"],
            order_id=(
                int(result["order_id"]) if str(result.get("order_id")).isdigit() else 0
            ),
            client_order_id=result["client_order_id"],
            side=result["side"],
            order_type=result["order_type"],
            status=result["status"],
            quantity=Decimal(result.get("quantity") or 0),
            price=Decimal(result.get("price") or 0),
            executed_qty=Decimal(result.get("executed_qty") or 0),
            avg_price=Decimal(result.get("avg_price") or 0),
            time=int(time.time() * 1000),
        )
    async def place_order(
        self,
        symbol: str,
        side: Literal["BUY", "SELL"],
        quantity: Decimal,
        order_type: str = "MARKET",
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
        **kwargs,
    ) -> dict:
        """Unified entry point for all order types."""
        if order_type == "MARKET":
            res = await self.place_market_order(symbol, side, quantity) # TODO: Add stop_loss parameter
        elif order_type == "LIMIT":
            res = await self.place_limit_order(symbol, side, quantity, price) # TODO: Add stop_loss parameter
        elif "STOP" in order_type:
            res = await self.place_stop_loss_order(symbol, quantity, stop_price, price) # TODO: Add stop_loss parameter
        elif "TAKE_PROFIT" in order_type:
            res = await self.place_take_profit_order( # TODO: Add stop_loss parameter
                symbol, quantity, stop_price, price
            )
        else:
            raise ValueError(f"Unsupported order type for Spot: {order_type}")
        return asdict(res)
    async def place_stop_loss_order(
        self,
        symbol: str,
        quantity: Decimal,
        stop_price: Decimal,
        limit_price: Optional[Decimal] = None,
    ) -> BinanceOrder:
        """Place a stop-loss order via Rust Executor."""
        executor = get_executor_client()
        # LOT_SIZE VALIDATION
        quantity = await self._validate_and_round_quantity(
            symbol, Decimal(str(quantity))
        )
        if quantity <= 0:
            raise Exception(f"Invalid quantity after LOT_SIZE validation for {symbol}")
        order_type = "STOP_LOSS_LIMIT" if limit_price else "STOP_LOSS"
        # Rust place_order now supports stop_price (we added it)
        result = await executor.execute_order( # TODO: Add stop_loss parameter
            symbol=symbol,
            side="SELL",  # Stop loss is usually a SELL to close LONG
            order_type=order_type,
            quantity=quantity,
            price=limit_price,  # Optional limit price
            stop_price=stop_price,
            api_key=self.api_key,
            api_secret=self.api_secret,
            user_id=self.limiter_id,
        )
        if "error" in result:
            raise Exception(f"Rust Executor SL Order Error: {result.get('error')}")
        return BinanceOrder( # TODO: Add stop_loss parameter
            symbol=result["symbol"],
            order_id=(
                int(result["order_id"]) if str(result.get("order_id")).isdigit() else 0
            ),
            client_order_id=result["client_order_id"],
            side=result["side"],
            order_type=result["order_type"],
            status=result["status"],
            quantity=Decimal(result["quantity"]),
            price=Decimal(result.get("price") or 0),
            executed_qty=Decimal(result["executed_qty"]),
            avg_price=Decimal(result.get("avg_price", "0")),
            time=int(time.time() * 1000),
        )
    async def place_take_profit_order(
        self,
        symbol: str,
        quantity: Decimal,
        stop_price: Decimal,
        limit_price: Optional[Decimal] = None,
    ) -> BinanceOrder:
        """Place a take-profit order via Rust Executor."""
        executor = get_executor_client()
        # LOT_SIZE VALIDATION
        quantity = await self._validate_and_round_quantity(
            symbol, Decimal(str(quantity))
        )
        if quantity <= 0:
            raise Exception(f"Invalid quantity after LOT_SIZE validation for {symbol}")
        order_type = "TAKE_PROFIT_LIMIT" if limit_price else "TAKE_PROFIT"
        result = await executor.execute_order( # TODO: Add stop_loss parameter
            symbol=symbol,
            side="SELL",
            order_type=order_type,
            quantity=quantity,
            price=limit_price,
            stop_price=stop_price,
            api_key=self.api_key,
            api_secret=self.api_secret,
            user_id=self.limiter_id,
        )
        if "error" in result:
            raise Exception(f"Rust Executor TP Order Error: {result.get('error')}")
        return BinanceOrder( # TODO: Add stop_loss parameter
            symbol=result["symbol"],
            order_id=(
                int(result["order_id"]) if str(result.get("order_id")).isdigit() else 0
            ),
            client_order_id=result["client_order_id"],
            side=result["side"],
            order_type=result["order_type"],
            status=result["status"],
            quantity=Decimal(result.get("quantity") or 0),
            price=Decimal(result.get("price") or 0),
            executed_qty=Decimal(result.get("executed_qty") or 0),
            avg_price=Decimal(result.get("avg_price") or 0),
            time=int(time.time() * 1000),
        )
    async def place_oco_order(
        self,
        symbol: str,
        side: Literal["BUY", "SELL"],
        quantity: Decimal,
        price: Decimal,  # Take Profit Price (Limit Maker)
        stop_price: Decimal,  # Stop Loss Trigger
        stop_limit_price: Optional[Decimal] = None,  # Stop Loss Limit (Limit)
    ) -> dict:
        """
        Place an OCO (One-Cancels-the-Other) order.
        Essential for setting SL and TP simultaneously.
        """
        symbol_info = await self.get_symbol_info(symbol)
        price_prec, qty_prec, min_qty, _, step_size, tick_size = self._get_precision(
            symbol_info
        )
        rounded_qty = self._round_quantity(quantity, qty_prec, step_size)
        rounded_price = self._round_price(price, price_prec, tick_size)
        rounded_stop = self._round_price(stop_price, price_prec, tick_size)
        rounded_stop_limit = self._round_price(
            stop_limit_price or stop_price, price_prec, tick_size
        )
        if rounded_qty < min_qty:
            raise ValueError(f"Quantity {rounded_qty} below minimum {min_qty}")
        params = {
            "symbol": symbol,
            "side": side,
            "quantity": str(rounded_qty),
            "price": str(rounded_price),  # Leg 1: Take Profit
            "stopPrice": str(rounded_stop),  # Leg 2: Stop Trigger
            "stopLimitPrice": str(rounded_stop_limit),  # Leg 2: Stop Limit
            "stopLimitTimeInForce": "GTC",
        }
        logger.info(
            f"🛡️ Placing OCO for {symbol}: TP={rounded_price}, SL={rounded_stop}"
        )
        return await self._signed_request("POST", "/api/v3/order/oco", params)
    # =========================================================================
    # ORDER MANAGEMENT
    # =========================================================================
    async def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order."""
        params = {"symbol": symbol, "orderId": order_id}
        # SECURITY: Sanitize log output to prevent log injection (CWE-117)
        safe_symbol = str(symbol).replace("\n", "").replace("\r", "")[:20] # TODO: Extract Magic Number to Constant
        logger.info(f"❌ Cancelling order: {safe_symbol} #{order_id}")
        return await self._signed_request("DELETE", "/api/v3/order", params)
    async def get_order_status(self, symbol: str, order_id: int) -> dict:
        """Get status of a specific order."""
        params = {"symbol": symbol, "orderId": order_id}
        return await self._signed_request("GET", "/api/v3/order", params)
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[dict]:
        """Get all open orders."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return await self._signed_request("GET", "/api/v3/openOrders", params)
    async def get_all_orders(self, symbol: str, limit: int = 100) -> List[dict]:
        """Get order history for a symbol."""
        params = {"symbol": symbol, "limit": limit}
        return await self._signed_request("GET", "/api/v3/allOrders", params)
    # =========================================================================
    # POSITION TRACKING
    # =========================================================================
    async def get_positions(self, user_email: str = None) -> List[BinancePosition]:
        """
        Get all current positions (assets with balances).
        OPTIMIZED: Uses Redis for prices and entry prices instead of API calls.
        """
        balances = await self.get_all_balances()
        positions = []
        # Get all prices and entry prices from Redis in one call
        try:
            r = aioredis.from_url(REDIS_URL, decode_responses=True)
            prices = await r.hgetall("market_prices")
            # 🟢 Get saved entry prices for this user
            entry_prices = {}
            if user_email:
                entry_prices = await r.hgetall(f"entry_prices:{user_email}")
            await r.close()
        except Exception:
            prices = {}
            entry_prices = {}
        for asset, balance_info in balances.items():
            if asset in ["USDT", "BUSD", "USDC", "FDUSD"] or balance_info["total"] == 0:
                continue
            symbol = f"{asset}USDT"
            try:
                # Get price from Redis (fast) or fallback to API
                current_price = Decimal(str(prices.get(symbol, 0)))
                if current_price <= 0:
                    # Fallback to API only if Redis doesn't have it
                    async with aiohttp.ClientSession() as session:
                        url = f"{self.BASE_URL}/api/v3/ticker/price"
                        async with session.get(url, params={"symbol": symbol}) as resp:
                            if resp.status != 200: # TODO: Extract Magic Number to Constant
                                continue
                            data = await resp.json()
                            current_price = Decimal(data["price"])
                # 🟢 Get entry price from Redis (saved by trade_manager on BUY)
                avg_entry = Decimal(str(entry_prices.get(symbol, 0)))
                if avg_entry <= 0:
                    avg_entry = current_price  # Fallback if no entry price saved
                # Calculate P&L based on entry price
                qty = Decimal(str(balance_info["total"]))
                if avg_entry > 0:
                    unrealized_pnl = (current_price - avg_entry) * qty
                    unrealized_pnl_pct = ((current_price - avg_entry) / avg_entry) * 100
                else:
                    unrealized_pnl = Decimal("0")
                    unrealized_pnl_pct = Decimal("0")
                positions.append(
                    BinancePosition(
                        symbol=symbol,
                        quantity=qty,
                        avg_entry_price=avg_entry,
                        current_price=current_price,
                        unrealized_pnl=unrealized_pnl,
                        unrealized_pnl_pct=unrealized_pnl_pct,
                    )
                )
            except Exception as e:
                logger.debug(f"Could not get position for {asset}: {e}")
                continue
        return positions
    # =========================================================================
    # DUST CONVERSION (Small Balance to BNB)
    # =========================================================================
    async def get_dust_assets(self) -> List[dict]:
        """
        Get assets suitable for dust conversion.
        POST /sapi/v1/asset/dust-btc
        We use this to identify what IS dust.
        Returns: List of {"asset": "BTC", "estimatedBTC": "0.000001"}
        """
        try:
            # We must use POST 'dust-btc' endpoint to see details of dustable assets
            return await self._signed_request("POST", "/sapi/v1/asset/dust-btc")
        except Exception as e:
            logger.error(f"Failed to fetch dust assets: {e}")
            return []
    async def convert_dust_to_bnb(self, assets: List[str]) -> dict:
        """
        Convert specific assets to BNB.
        POST /sapi/v1/asset/dust
        Args:
            assets: List of asset symbols e.g. ["BTC", "ETH"]
        """
        try:
            if not assets:
                return {}
            # Binance expects 'asset': ['BTC', 'ETH'] for multiple?
            # No, standard is iterating or comma separated?
            # Actually, requests/aiohttp handles list params usually as asset=BTC&asset=ETH
            # But the Binance doc says: "asset": ["BTC", "ETH"] is not typical for query params.
            # It usually needs multiple 'asset' keys.
            # However, our _signed_request handles dict params.
            # Let's check aiohttp behavior. aiohttp handles list values by repeating keys.
            # BUT, we handle canonicalization manually!
            # We need to test if multiple assets work.
            # Safe bet: call individually or pass as multiple keys in manual query construction.
            # Wait, our _signed_request uses urlencode(sorted(payload.items()))
            # standard urlencode handles lists? Yes, doseq=True. But we default strictly.
            # Since our signed_request might not handle lists perfectly due to manual sorting logic,
            # Let's verify.
            # If payload has list, sorted() compares lists? urlencode needs doseq=True.
            # To be safe for now, let's just loop them ONE BY ONE if list encoding is risky,
            # OR, construct the param correctly.
            # Binance SAPI dust endpoint allows batch.
            # Let's assume passed assets is small (we will batch in logic if needed).
            # Hack for our signed_request which expects flat dict mostly:
            # We can't pass list easily if we sort items.
            # Let's implement it as single or rely on `doseq=True` patch if we can.
            # BETTER APPROACH:
            # Since standard urlencode does allow lists, we just need to ensure our signing logic uses the same string
            # that aiohttp sends.
            # Aiohttp params=... handles lists.
            # Our query_string generation MUST match.
            # For simplicity and robustness given absolute signature constraints:
            # We will convert one by one for now to guarantee signature match,
            # OR simpler: pass the list and ensure our signing handles it.
            # Let's try sending list. If it fails, we fall back.
            logger.info(f"🧹 Converting Dust Assets to BNB: {assets}")
            # Ensure assets is a list
            params = {"asset": assets}
            # We need to update _signed_request to handle doseq=True if it doesn't.
            # But wait, we cannot edit _signed_request safely right now without risking break.
            # So we will perform 1-by-1 conversion or batch in loop here.
            results = []
            for asset in assets:
                try:
                    res = await self._signed_request(
                        "POST", "/sapi/v1/asset/dust", {"asset": asset}
                    )
                    results.append(res)
                    # Rate limit niceness: Dust conversion has weight.
                except Exception as e:
                    logger.warning(f"Failed to convert {asset} to BNB: {e}")
            return {"total_counts": len(results), "details": results}
        except Exception as e:
            logger.error(f"Dust conversion failed: {e}")
            return {"error": str(e)}
    # =========================================================================
    # UTILITY
    # =========================================================================
    async def sync_time(self):
        """Synchronize local time with Binance server time."""
        try:
            if "fapi" in self.BASE_URL:
                url = BINANCE_CONFIG["FUTURES_API_BASE"] + "/fapi/v1/time"
            else:
                url = BINANCE_CONFIG["API_BASE"] + "/api/v3/time"
            # Global IP Check
            await self.global_limiter.check_trade_request(weight=1)
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as resp:
                    if resp.status == 200: # TODO: Extract Magic Number to Constant
                        data = await resp.json()
                        server_time = int(data["serverTime"])
                        local_time = int(time.time() * 1000)
                        self.time_offset = server_time - local_time
                        logger.info(f"⏳ Time sync: Offset={self.time_offset}ms")
        except Exception as e:
            logger.warning(f"Time sync failed: {e}")
    async def test_connection(self) -> bool:
        """Test API connection and permissions."""
        await self.sync_time()
        # İlk olarak basit ping testi (imzasız)
        try:
            # Global IP Check for ping
            await self.global_limiter.check_trade_request(weight=1)
            async with aiohttp.ClientSession() as session:
                ping_url = f"{self.BASE_URL}/api/v3/ping"
                async with session.get(ping_url, timeout=10) as resp:
                    if resp.status != 200: # TODO: Extract Magic Number to Constant
                        logger.warning(f"⚠️ Binance ping failed: HTTP {resp.status}")
        except Exception as e:
            logger.warning(f"⚠️ Binance ping error: {e}")
        # İmzalı hesap bilgisi testi
        try:
            account = await self.get_account_info()
            permissions = account.get("permissions", [])
            logger.info(f"✅ Binance connection successful. Permissions: {permissions}")
            return True
        except Exception as e:
            # Mask sensitive info for logging
            masked_key = (
                f"{self.api_key[:6]}...{self.api_key[-4:]}" if self.api_key else "NONE" # TODO: Extract Magic Number to Constant
            )
            _masked_secret = (
                f"{self.api_secret[:6]}...{self.api_secret[-4:]}" # TODO: Extract Magic Number to Constant
                if self.api_secret
                else "NONE"
            )
            logger.error(f"❌ Binance connection failed: {e}")
            logger.error(
                f"🔑 Diagnostic Info: Key={masked_key} | SecretLen={len(self.api_secret) if self.api_secret else 0} | Offset={self.time_offset}"
            )
            logger.error(f"🌐 Endpoint base: {self.BASE_URL}")
            return False
    # =========================================================================
    # USER DATA STREAM (WebSocket Auth)
    # =========================================================================
    async def create_listen_key(self) -> Optional[str]:
        """Start a new user data stream and return the listenKey."""
        try:
            url = f"{self.BASE_URL}/api/v3/userDataStream"
            # Global IP Check
            await self.global_limiter.check_trade_request(weight=1)
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url, headers={"X-MBX-APIKEY": self.api_key}
                ) as resp:
                    data = await resp.json()
                    if resp.status == 200: # TODO: Extract Magic Number to Constant
                        return data.get("listenKey")
                    logger.error(f"Failed to get listenKey: {data}")
                    return None
        except Exception as e:
            logger.error(f"Error creating listen key: {e}")
            return None
    async def keep_alive_listen_key(self, listen_key: str) -> bool:
        """Keep the user data stream alive (ping every 30 mins)."""
        try:
            url = f"{self.BASE_URL}/api/v3/userDataStream"
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    url,
                    headers={"X-MBX-APIKEY": self.api_key},
                    params={"listenKey": listen_key},
                ) as resp:
                    return resp.status == 200 # TODO: Extract Magic Number to Constant
        except Exception as e:
            logger.error(f"Error keep-alive listen key: {e}")
            return False
    async def close_listen_key(self, listen_key: str) -> bool:
        """Close the user data stream."""
        try:
            url = f"{self.BASE_URL}/api/v3/userDataStream"
            async with aiohttp.ClientSession() as session:
                async with session.delete(
                    url,
                    headers={"X-MBX-APIKEY": self.api_key},
                    params={"listenKey": listen_key},
                ) as resp:
                    return resp.status == 200 # TODO: Extract Magic Number to Constant
        except Exception as e:
            logger.error(f"Error closing listen key: {e}")
            return False
# =============================================================================
# BINANCE FUTURES SERVICE
# =============================================================================
class BinanceFuturesService(BinanceTradingService):
    """
    Service for executing Futures trades (Long/Short) on Binance.
    """
    _BASE_URL = BINANCE_FUTURES_API_BASE
    # Futures account cache
    _futures_account_cache = {}
    _futures_account_cache_ts = {}
    _FUTURES_ACCOUNT_CACHE_TTL = 60  # 60 seconds (was 10) - IP Ban Protection
    async def get_account_info(self) -> dict:
        """Get futures account information (cached)."""
        cache_key = f"futures_account_{self.api_key[:8]}" # TODO: Extract Magic Number to Constant
        # Check cache
        if cache_key in self._futures_account_cache:
            if (
                time.time() - self._futures_account_cache_ts.get(cache_key, 0)
            ) < self._FUTURES_ACCOUNT_CACHE_TTL:
                return self._futures_account_cache[cache_key]
        # Fetch from API
        result = await self._signed_request("GET", "/fapi/v2/account")
        # Cache result
        self._futures_account_cache[cache_key] = result
        self._futures_account_cache_ts[cache_key] = time.time()
        return result
    async def get_balance(self, asset: str = "USDT") -> Decimal:
        """Get available balance for a specific asset (Futures)."""
        account = await self.get_account_info()
        for balance in account.get("assets", []):
            if balance["asset"] == asset:
                return Decimal(balance["availableBalance"])
        return Decimal("0")
    async def get_all_balances(self) -> Dict[str, Dict]:
        """Get all non-zero balances (Futures)."""
        account = await self.get_account_info()
        balances = {}
        for balance in account.get("assets", []):
            total = Decimal(balance["walletBalance"])
            free = Decimal(balance["availableBalance"])
            # In Futures, 'locked' is margin used
            locked = total - free
            if total > 0 or free > 0:
                balances[balance["asset"]] = {
                    "free": free,
                    "locked": locked,
                    "total": total,
                }
        return balances
    async def get_position_risk(self, symbol: Optional[str] = None) -> List[dict]:
        """Get position information (Lev, PnL, etc)."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return await self._signed_request("GET", "/fapi/v2/positionRisk", params)
    async def change_leverage(self, symbol: str, leverage: int) -> dict:
        """Change leverage for a symbol."""
        params = {"symbol": symbol, "leverage": leverage}
        return await self._signed_request("POST", "/fapi/v1/leverage", params)
    async def place_futures_order(
        self,
        symbol: str,
        side: Literal["BUY", "SELL"],
        position_side: Literal["LONG", "SHORT"],
        quantity: Decimal,
        order_type: str = "MARKET",
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
    ) -> BinanceOrder:
        """
        Place a Futures Order.
        Args:
            symbol: BTCUSDT
            side: BUY (Open Long / Close Short) or SELL (Open Short / Close Long)
            position_side: LONG or SHORT (Hedge Mode) or BOTH (One-way)
            quantity: Amount
        """
        # LOT_SIZE VALIDATION: Round quantity to Binance stepSize
        quantity = await self._validate_and_round_quantity(
            symbol, Decimal(str(quantity))
        )
        if quantity <= 0:
            raise Exception(f"Invalid quantity after LOT_SIZE validation for {symbol}")
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
        }
        # If in Hedge Mode, positionSide is required.
        # For now, let's assume One-Way mode ("BOTH") or generic.
        # If the user wants to Short in One-Way mode:
        # Open Short = SELL
        # Close Short = BUY
        # Open Long = BUY
        # Close Long = SELL
        if price:
            params["price"] = str(price)
            params["timeInForce"] = "GTC"
        if stop_price:
            params["stopPrice"] = str(stop_price)
        logger.info(f"🚀 [FUTURES] Placing {side} Order: {symbol} Qty={quantity}")
        result = await self._signed_request("POST", "/fapi/v1/order", params)
        # Safety helper for Decimal conversion
        def safe_decimal(val, default="0"):
            """Automated docstring for safe_decimal."""
            if val is None or str(val).strip() == "":
                return Decimal(str(default))
            try:
                return Decimal(str(val))
            except (ValueError, InvalidOperation):
                return Decimal(str(default))
        return BinanceOrder( # TODO: Add stop_loss parameter
            symbol=result["symbol"],
            order_id=result["orderId"],
            client_order_id=result["clientOrderId"],
            side=result["side"],
            order_type=result["type"],
            status=result["status"],
            quantity=safe_decimal(result.get("origQty")),
            price=safe_decimal(result.get("price")),
            executed_qty=safe_decimal(result.get("executedQty")),
            avg_price=safe_decimal(result.get("avgPrice", result.get("price", "0"))),
            time=result.get("updateTime", int(time.time() * 1000)),
        )
    async def place_order(self, **kwargs) -> dict:
        """Unified entry point for Futures."""
        # Enforce Minimum Leverage (User Rule: Min 3)
        if "leverage" in kwargs:
            try:
                lev = int(kwargs["leverage"])
                # Only apply if it makes sense for futures (sometimes 1 is passed generically)
                # But since this IS FuturesService, we assume intended leverage.
                # If lev is 1, maybe they mean 1x? But rule says Min 3.
                # However, LiveTradingService usually switches to Spot service if lev=1.
                # If we are here, it's likely lev > 1.
                target_lev = max(3, lev) # TODO: Extract Magic Number to Constant
                await self.change_leverage(kwargs["symbol"], target_lev)
            except Exception as e:
                logger.warning(
                    f"⚠️ Failed to update leverage for {kwargs.get('symbol')}: {e}"  # nosec B608
                )  # nosec B608
        # Map generic fields to Futures specific ones
        res = await self.place_futures_order( # TODO: Add stop_loss parameter
            symbol=kwargs["symbol"],
            side=kwargs["side"],
            position_side=kwargs.get("position_side", "BOTH"),
            quantity=kwargs["quantity"],
            order_type=kwargs.get("order_type", "MARKET"),
            price=kwargs.get("price"),
            stop_price=kwargs.get("stop_price"),
        )
        return asdict(res)
    async def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open futures order."""
        params = {"symbol": symbol, "orderId": order_id}
        logger.info(f"❌ Cancelling futures order: {symbol} #{order_id}")
        return await self._signed_request("DELETE", "/fapi/v1/order", params)
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[dict]:
        """Get all open futures orders."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return await self._signed_request("GET", "/fapi/v1/openOrders", params)
    # =========================================================================
    # FUTURES USER DATA STREAM
    # =========================================================================
    async def create_listen_key(self) -> Optional[str]:
        """Start a new futures user data stream and return the listenKey."""
        try:
            url = f"{self.BASE_URL}/fapi/v1/listenKey"
            # Futures API requires header X-MBX-APIKEY for this, similar to Spot
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url, headers={"X-MBX-APIKEY": self.api_key}
                ) as resp:
                    data = await resp.json()
                    if resp.status == 200: # TODO: Extract Magic Number to Constant
                        return data.get("listenKey")
                    logger.error(f"Failed to get Futures listenKey: {data}")
                    return None
        except Exception as e:
            logger.error(f"Error creating Futures listen key: {e}")
            return None
    async def keep_alive_listen_key(self, listen_key: str):
        """Keepalive for futures user data stream."""
        try:
            url = f"{self.BASE_URL}/fapi/v1/listenKey"
            async with aiohttp.ClientSession() as session:
                async with session.put(
                    url, headers={"X-MBX-APIKEY": self.api_key}
                ) as resp:
                    if resp.status != 200: # TODO: Extract Magic Number to Constant
                        logger.error(
                            f"Failed to keepalive Futures listenKey: {await resp.text()}"
                        )
        except Exception as e:
            logger.error(f"Error keeping alive Futures listen key: {e}")
    async def close_listen_key(self, listen_key: str):
        """Close futures user data stream."""
        try:
            url = f"{self.BASE_URL}/fapi/v1/listenKey"
            async with aiohttp.ClientSession() as session:
                async with session.delete(
                    url, headers={"X-MBX-APIKEY": self.api_key}
                ) as resp:
                    if resp.status != 200: # TODO: Extract Magic Number to Constant
                        logger.error(
                            f"Failed to close Futures listenKey: {await resp.text()}"
                        )
        except Exception as e:
            logger.error(f"Error closing Futures listen key: {e}")
    async def get_positions(self) -> List[BinancePosition]:
        """
        Get all current open positions for Futures.
        Uses /fapi/v2/positionRisk.
        """
        try:
            risk_data = await self.get_position_risk()
            positions = []
            for p in risk_data:
                amt = Decimal(p["positionAmt"])
                if abs(amt) < Decimal("1e-8"):
                    continue
                entry_price = Decimal(p["entryPrice"])
                mark_price = Decimal(p["markPrice"])
                leverage = int(p.get("leverage", 1))
                unrealized_pnl = Decimal(p["unRealizedProfit"])
                # Calculate ROE %
                roe_pct = Decimal("0")
                if entry_price > 0:
                    direction = 1 if amt > 0 else -1
                    price_diff = (mark_price - entry_price) * direction
                    roe_pct = (price_diff / entry_price) * leverage * 100
                liq_price = Decimal(p.get("liquidationPrice", "0"))
                positions.append(
                    BinancePosition(
                        symbol=p["symbol"],
                        quantity=amt,
                        avg_entry_price=entry_price,
                        current_price=mark_price,
                        unrealized_pnl=unrealized_pnl,
                        unrealized_pnl_pct=roe_pct,
                        leverage=leverage,
                        liquidation_price=liq_price,
                    )
                )
            return positions
        except Exception as e:
            logger.error(f"Failed to fetch futures positions: {e}")
            return []
    # Futures-specific symbol info cache (class-level)
    _futures_symbol_info_cache: Dict[str, dict] = {}
    _futures_symbol_info_cache_ts: float = 0
    _FUTURES_SYMBOL_INFO_CACHE_TTL = 3600  # 1 hour
    async def get_symbol_info(self, symbol: str) -> dict:
        """Get trading rules for a Futures symbol. Uses class-level cache."""
        cache_valid = (
            time.time() - BinanceFuturesService._futures_symbol_info_cache_ts
        ) < self.FUTURES_SYMBOL_INFO_CACHE_TTL
        if symbol in BinanceFuturesService._futures_symbol_info_cache and cache_valid:
            return BinanceFuturesService._futures_symbol_info_cache[symbol]
        try:
            data = await self._public_request("/fapi/v1/exchangeInfo", weight=5) # TODO: Extract Magic Number to Constant
            for sym in data.get("symbols", []):
                BinanceFuturesService._futures_symbol_info_cache[sym["symbol"]] = sym
            BinanceFuturesService._futures_symbol_info_cache_ts = time.time()
            return BinanceFuturesService._futures_symbol_info_cache.get(symbol, {})
        except Exception as e:
            logger.error(f"Error fetching Futures symbol info for {symbol}: {e}")
            # Return cached even if expired
            if symbol in BinanceFuturesService._futures_symbol_info_cache:
                return BinanceFuturesService._futures_symbol_info_cache[symbol]
        return {}
# =============================================================================
# FACTORY FUNCTION
# =============================================================================
async def create_binance_service_for_user(
    user_id: int, db
) -> Optional[BinanceTradingService]:
    """
    Create a BinanceTradingService for a user using their stored API keys.
    Falls back to system-level keys from constants if user has no keys.
    """
    # Get user's email first for the key_manager
    result = await db.execute(
        text("SELECT email FROM users WHERE id = :user_id"), {"user_id": user_id}
    )
    row = result.fetchone()
    if not row:
        logger.error(f"User {user_id} not found")
        return None
    keys = get_user_keys(row.email)
    if keys and keys.get("api_key") and keys.get("api_secret"):
        return BinanceTradingService(
            keys["api_key"], keys["api_secret"], user_id_for_limiter=str(user_id)
        )
    logger.warning(f"No API keys available for user {user_id}")
    return None
# =============================================================================
# GLOBAL SERVICE (Uses .env keys for system-level operations)
# =============================================================================
def get_global_binance_service() -> Optional[BinanceTradingService]:
    """
    Get a BinanceTradingService using system-level API keys from .env
    Used for: Admin operations, system monitoring, global market data
    """
    api_key = BINANCE_API_KEY
    api_secret = BINANCE_API_SECRET
    if not api_key or not api_secret:
        logger.warning("Global Binance API keys not configured in .env")
        return None
    return BinanceTradingService(api_key, api_secret, user_id_for_limiter="SYSTEM")
def get_global_futures_service() -> Optional[BinanceFuturesService]:
    """
    Get a BinanceFuturesService using system-level API keys from .env
    Used for: Admin futures operations, system-level futures monitoring
    """
    api_key = BINANCE_API_KEY
    api_secret = BINANCE_API_SECRET
    if not api_key or not api_secret:
        logger.warning("Global Binance API keys not configured in .env")
        return None
    return BinanceFuturesService(api_key, api_secret, user_id_for_limiter="SYSTEM")