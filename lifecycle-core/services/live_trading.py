"""
Live Trading Service
Execution is strictly LIVE.
"""
from typing import Dict, Optional, List, Literal, Union
import asyncio
import logging
import sys
import os
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    BINANCE_API_KEY,
    BINANCE_API_SECRET,
    BINANCE_KEEPALIVE_CONFIG,
    SOVEREIGN_EMAIL,
    WATCHDOG_CONFIG,
)
from enum import Enum
from dataclasses import dataclass
from decimal import Decimal
from services.redis_service import get_redis_client
logger = logging.getLogger("live-trading")
class TradingMode(Enum):
    LIVE = "LIVE"

@dataclass
class TradeResult:
    success: bool
    order_id: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    quantity: Optional[Decimal] = None
    price: Optional[Decimal] = None
    executed_qty: Optional[Decimal] = None
    status: Optional[str] = None
    mode: str = "LIVE"
    error: Optional[str] = None
    latency_ms: Optional[float] = None
    def to_dict(self) -> dict:
        """Automated docstring for to_dict."""
        return {
            "success": self.success,
            "order_id": self.order_id,
            "symbol": self.symbol,
            "side": self.side,
            "quantity": Decimal(str(self.quantity)) if self.quantity else None,
            "price": Decimal(str(self.price)) if self.price else None,
            "executed_qty": (
                Decimal(str(self.executed_qty)) if self.executed_qty else None
            ),
            "status": self.status,
            "mode": self.mode,
            "error": self.error,
            "latency_ms": self.latency_ms,
        }
class LiveTradingService:
    """
    Service for live trading execution.
    Features:
    - Binance API integration
    - Precision execution
    - Redis event broadcasting
    - Response caching to prevent IP bans
    """
    # Cache settings - IP BAN KORUMASI (ULTRA CONSERVATIVE)
    # Binance REST API çağrılarını minimize et, WebSocket stream kullan
    _CACHE_TTL_POSITIONS = 60  # 60 seconds (increased from 30)
    _CACHE_TTL_ORDERS = 60  # 60 seconds (increased from 30)
    _CACHE_TTL_BALANCE = 120  # 120 seconds (increased from 60)
    def __init__(self, user_email: str, db_session=None):
        self.user_email = user_email
        self.db_session = db_session
        self._mode = TradingMode.LIVE
        self._binance_spot_service = None
        self._binance_futures_service = None
        self._market_type = "HYBRID"
        # Response cache
        self._cache = {}
        self._cache_timestamps = {}
        self.BALANCE_CACHE_TTL = self._BALANCE_CACHE_TTL
    async def initialize(self) -> bool:
        """
        Initialize the service, checking if live trading is available.
        Priority for ADMIN (erdalkucuk.tr@gmail.com):
        1. ALWAYS use constants.py API keys (hard-coded or env)
        Priority for other users:
        1. Environment variables (BINANCE_API_KEY, BINANCE_API_SECRET)
        2. Database user keys
        This ensures admin always works with the system API keys.
        """
        try:
            from services.key_manager import get_user_keys
            from services.trading_mode_manager import get_trading_mode_manager
            manager = get_trading_mode_manager(self.user_email)
            market_type = (
                manager.market_type.value
                if hasattr(manager.market_type, "value")
                else str(manager.market_type)
            )
            # ✅ ADMIN SPECIAL HANDLING - ALWAYS use central config API keys
            if self.user_email == SOVEREIGN_EMAIL:
                if BINANCE_API_KEY and BINANCE_API_SECRET:
                    api_key = BINANCE_API_KEY
                    api_secret = BINANCE_API_SECRET
                    logger.info(
                        f"🔑 ADMIN: Using CENTRAL CONFIG API keys for {self.user_email}"
                    )
                else:
                    logger.error(f"❌ ADMIN: Central config API keys MISSING!")
                    return False
            # Regular users: env vars -> database
            elif BINANCE_API_KEY and BINANCE_API_SECRET:
                api_key = BINANCE_API_KEY
                api_secret = BINANCE_API_SECRET
                logger.info(f"🔑 Using ENVIRONMENT API keys for {self.user_email}")
            else:
                # Fallback to database for non-admin users
                keys = get_user_keys(self.user_email)
                if keys:
                    api_key = keys["api_key"]
                    api_secret = keys["api_secret"]
                    logger.info(f"🔑 Using DATABASE API keys for {self.user_email}")
                else:
                    logger.error(f"❌ NO API KEYS FOUND for {self.user_email}")
                    logger.error(
                        f"   - Environment: BINANCE_API_KEY={'SET' if BINANCE_API_KEY else 'MISSING'}"
                    )
                    logger.error(f"   - Database: NOT FOUND")
                    logger.error(f"   👉 Add keys in Coolify Environment Variables!")
                    return False
            self._market_type = market_type
            # Futures bağlantısı (sadece futures_enabled=True ise)
            futures_enabled = BINANCE_KEEPALIVE_CONFIG["futures_enabled"]
            if futures_enabled and (
                market_type == "FUTURES" or market_type == "HYBRID"
            ):
                try:
                    from services.binance_trading import BinanceFuturesService
                    self._binance_futures_service = BinanceFuturesService(
                        api_key, api_secret
                    )
                    if not await self._binance_futures_service.test_connection():
                        logger.warning(
                            f"Futures connection failed for {self.user_email}"
                        )
                        self._binance_futures_service = None
                except Exception as e:
                    logger.warning(f"Futures init skipped for {self.user_email}: {e}")
                    self._binance_futures_service = None
            elif not futures_enabled:
                logger.info(f"ℹ️ Futures disabled in config for {self.user_email}")
            # Spot bağlantısı (öncelikli)
            if market_type == "SPOT" or market_type == "HYBRID":
                try:
                    from services.binance_trading import BinanceTradingService
                    self._binance_spot_service = BinanceTradingService(
                        api_key, api_secret
                    )
                    if not await self._binance_spot_service.test_connection():
                        logger.warning(f"Spot connection failed for {self.user_email}")
                        self._binance_spot_service = None
                except Exception as e:
                    logger.warning(f"Spot init failed for {self.user_email}: {e}")
                    self._binance_spot_service = None
            if self._binance_spot_service or self._binance_futures_service:
                self._mode = TradingMode.LIVE
                logger.info(
                    f"✅ Live {market_type} trading enabled for {self.user_email}"
                )
                return True
            else:
                logger.warning(
                    f"Both Spot and Futures connections failed for {self.user_email}"
                )
                return False
        except Exception as e:
            logger.error(f"Failed to initialize live trading: {e}")
            return False
    @property
    def mode(self) -> TradingMode:
        """Automated docstring for mode."""
        return self._mode
    @property
    def is_live(self) -> bool:
        """Automated docstring for is_live."""
        return self._mode == TradingMode.LIVE
    async def get_balance(self, asset: str = "USDT") -> Decimal:
        """Get balance for a specific asset (Priority: Spot)."""
        if self._binance_spot_service:
            return await self._binance_spot_service.get_balance(asset)
        elif self._binance_futures_service:
            return await self._binance_futures_service.get_balance(asset)
        return Decimal("0")
    # Balance cache to reduce API calls (ULTRA CONSERVATIVE)
    _balance_cache: Dict[str, Dict] = {}
    _balance_cache_ts: float = 0
    _BALANCE_CACHE_TTL = 60  # 60 seconds cache (increased from 30)
    async def get_all_balances(self) -> Dict[str, Dict]:
        """Aggregate all non-zero balances from Spot and Futures (CACHED)."""
        import time
        # Check cache first
        cache_key = self.user_email
        if cache_key in LiveTradingService._balance_cache:
            if (
                time.time() - LiveTradingService._balance_cache_ts
            ) < self.BALANCE_CACHE_TTL:
                return LiveTradingService._balance_cache[cache_key]
        aggregated = {}
        # PERFORMANCE: Paralel API çağrıları
        async def fetch_spot():
            if self._binance_spot_service:
                try:
                    return await self._binance_spot_service.get_all_balances()
                except Exception as e:
                    logger.error(f"Failed to fetch Spot balances: {e}")
            return {}
        async def fetch_futures():
            if self._binance_futures_service:
                try:
                    return await self._binance_futures_service.get_all_balances()
                except Exception as e:
                    logger.error(f"Failed to fetch Futures balances: {e}")
            return {}
        spot_balances, futures_balances = await asyncio.gather(
            fetch_spot(), fetch_futures()
        )
        # 1. Process Spot
        for asset, info in spot_balances.items():
            aggregated[asset] = {
                "free": Decimal(str(info["free"])),
                "locked": Decimal(str(info["locked"])),
                "total": Decimal(str(info["total"])),
                "market_type": "SPOT",
            }
        # 2. Process Futures (merge if exists)
        for asset, info in futures_balances.items():
            if asset in aggregated:
                existing = aggregated[asset]
                aggregated[asset] = {
                    "free": existing["free"] + Decimal(str(info["free"])),
                    "locked": existing["locked"] + Decimal(str(info["locked"])),
                    "total": existing["total"] + Decimal(str(info["total"])),
                    "market_type": "HYBRID",
                }
            else:
                aggregated[asset] = {
                    "free": Decimal(str(info["free"])),
                    "locked": Decimal(str(info["locked"])),
                    "total": Decimal(str(info["total"])),
                    "market_type": "FUTURES",
                }
        # Save to cache
        LiveTradingService._balance_cache[cache_key] = aggregated
        LiveTradingService._balance_cache_ts = time.time()
        return aggregated
    def _is_cache_valid(self, key: str, ttl: int) -> bool:
        """Check if cache is still valid."""
        if key not in self._cache_timestamps:
            return False
        return (time.time() - self._cache_timestamps[key]) < ttl
    def _set_cache(self, key: str, value):
        """Set cache value with timestamp."""
        self._cache[key] = value
        self._cache_timestamps[key] = time.time()
    async def get_positions(self, force_refresh: bool = False) -> list: # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (152 lines). Extract helper functions from get_positions()
    # TODO: Refactor - Function too long (151 lines). Extract helper functions from get_positions()
    # TODO: Refactor - Function too long (150 lines). Extract helper functions from get_positions()
    # TODO: Refactor - Function too long (149 lines). Extract helper functions from get_positions()
    # TODO: Refactor - Function too long (148 lines). Extract helper functions from get_positions()
        """Get all open positions (Spot + Futures) with caching.
        
        Args:
            force_refresh: If True, bypass cache and fetch fresh data from Binance.
                          Useful after manual trades on Binance.com
        """
        cache_key = "positions"
        if not force_refresh and self._is_cache_valid(cache_key, self.CACHE_TTL_POSITIONS):
            return self._cache.get(cache_key, [])
        all_positions = []
        # Invalid symbols to exclude
        EXCLUDED_SYMBOLS = {"USDT", "USDC", "BUSD", "TUSD", "FDUSD", "USD"}
        # Get 24h price changes from Redis stream data (market_tickers)
        price_changes_24h = {}
        try:
            r = await get_redis_client()
            # Analysis service writes to market_tickers from WebSocket stream
            market_tickers = await r.hgetall("market_tickers")
            if market_tickers:
                for symbol, data_json in market_tickers.items():
                    try:
                        import json
                        data = (
                            json.loads(data_json)
                            if isinstance(data_json, str)
                            else data_json
                        )
                        # Stream uses "changePercent" key
                        price_changes_24h[symbol] = Decimal(
                            str(data.get("changePercent", 0))
                        )
                    except Exception as e:  # nosec B110
                        logger.debug(f"Handled exception: {e}")
        except Exception as e:
            logger.debug(f"Could not fetch 24h changes: {e}")
        # 1. Spot Positions
        if self._binance_spot_service:
            try:
                spot_positions = await self._binance_spot_service.get_positions(
                    user_email=self.user_email
                )
                for p in spot_positions:
                    # Skip zero quantity or invalid symbols (Stablecoins)
                    if Decimal(str(p.quantity)) <= 0:
                        continue
                    # Universal Stablecoin Filter
                    is_stable = any(s in p.symbol for s in EXCLUDED_SYMBOLS)
                    # If it's a stable-to-stable pair (e.g. USDCUSDT), skip it
                    if is_stable and (p.symbol.replace("USDT", "") in EXCLUDED_SYMBOLS):
                        continue
                    # Enrich with market type and frontend compatibility fields
                    avg_entry = Decimal(str(p.avg_entry_price))
                    # Target price = entry * 1.022 (2% profit + 0.2% fees)
                    target_price = (
                        avg_entry * Decimal("1.022") if avg_entry > 0 else Decimal("0")
                    )
                    p_dict = {
                        "symbol": p.symbol,
                        "quantity": Decimal(str(p.quantity)),
                        "amount": Decimal(str(p.quantity)),  # Alias for frontend
                        "avg_entry_price": avg_entry,
                        "entry_price": avg_entry,  # Alias for frontend compatibility
                        "target_price": target_price,  # +2.2% hedef fiyat
                        "current_price": Decimal(str(p.current_price)),
                        "mark_price": Decimal(
                            str(p.current_price)
                        ),  # Alias for frontend
                        "price_change_24h": price_changes_24h.get(p.symbol, 0),
                        "unrealized_pnl": Decimal(str(p.unrealized_pnl)),
                        "unrealized_pnl_pct": Decimal(str(p.unrealized_pnl_pct)),
                        "market_type": "SPOT",
                        "leverage": 1,
                        "liquidation_price": 0,
                    }
                    all_positions.append(p_dict)
            except Exception as e:
                logger.error(f"Failed to fetch Spot positions: {e}")
        # 2. Futures Positions
        if self._binance_futures_service:
            try:
                futures_positions = await self._binance_futures_service.get_positions()
                for p in futures_positions:
                    # Skip zero quantity positions
                    if Decimal(str(p.quantity)) == 0:
                        continue
                    avg_entry_futures = Decimal(str(p.avg_entry_price))
                    target_price_futures = (
                        avg_entry_futures * Decimal("1.022")
                        if avg_entry_futures > 0
                        else Decimal("0")
                    )
                    p_dict = {
                        "symbol": p.symbol,
                        "quantity": Decimal(str(p.quantity)),
                        "amount": Decimal(str(p.quantity)),  # Alias for frontend
                        "avg_entry_price": avg_entry_futures,
                        "entry_price": avg_entry_futures,  # Alias for frontend compatibility
                        "target_price": target_price_futures,  # +2.2% hedef fiyat
                        "current_price": Decimal(str(p.current_price)),
                        "mark_price": Decimal(
                            str(p.current_price)
                        ),  # Alias for frontend
                        "price_change_24h": price_changes_24h.get(p.symbol, 0),
                        "unrealized_pnl": Decimal(str(p.unrealized_pnl)),
                        "unrealized_pnl_pct": Decimal(str(p.unrealized_pnl_pct)),
                        "market_type": "FUTURES",
                        "leverage": p.leverage,
                        "liquidation_price": Decimal(str(p.liquidation_price or 0)),
                    }
                    all_positions.append(p_dict)
            except Exception as e:
                logger.error(f"Failed to fetch Futures positions: {e}")
        # 3. SOVEREIGN HEALTH GUARD: Auto-cleanup anomalies
        # Request: boyutu yada giriş fiyatı değeri 0 olan pozisyon otomatik kapatılır
        valid_positions = []
        for p in all_positions:
            qty = abs(p.get("quantity", 0))
            entry = p.get("avg_entry_price", 0)
            symbol = p.get("symbol")
            # 🛡️ SOVEREIGN HEALTH GUARD: Auto-cleanup anomalies
            # Request: boyutu yada giriş fiyatı değeri 0 olan pozisyon otomatik kapatılır
            # 1. Calc Value in USDT
            try:
                current_price = Decimal(str(p.get("current_price", 0)))
            except Exception:
                current_price = 0
            qty = abs(p.get("quantity", 0))
            value = qty * current_price
            entry = p.get("avg_entry_price", 0)
            symbol = p.get("symbol", "")
            # 2. Strict Dust Filter (Value < $5 USDT - Binance minimum trade limit)
            # $5 altındaki coinler satılamaz, pozisyonlarda gösterilmez
            if value < 5.0: # TODO: Extract Magic Number to Constant
                # Silently filter out - these cannot be traded
                continue
            if qty < 1e-8: # TODO: Extract Magic Number to Constant
                continue
            # 3. Zero Entry Price Guard (Non-Dust Only)
            if entry <= 0:
                # If value is significant (> $5), we shouldn't just close it as it might be a valid hold with missing history
                # But for now, we filter it from view to avoid PnL errors, unless it's very large
                logger.warning(
                    f"🛡️ [Position Guard] Hiding {symbol} due to 0 entry price (Value: ${value:.2f})"
                )
                continue
            valid_positions.append(p)
        self._set_cache("positions", valid_positions)
        return valid_positions
    async def place_order( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (294 lines). Extract helper functions from place_order()
    # TODO: Refactor - Function too long (293 lines). Extract helper functions from place_order()
    # TODO: Refactor - Function too long (292 lines). Extract helper functions from place_order()
    # TODO: Refactor - Function too long (291 lines). Extract helper functions from place_order()
    # TODO: Refactor - Function too long (290 lines). Extract helper functions from place_order()
        self,
        symbol: str,
        side: Literal["BUY", "SELL"],
        quantity: float,
        order_type: str = "MARKET",
        price: Optional[float] = None,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
        leverage: int = 1,
        market_condition: Optional[str] = None,
        use_executor: bool = False,
        ai_score: Optional[float] = None,
        total_balance: Optional[Decimal] = None,
        algo_type: Optional[str] = None,
        algo_params: Optional[Dict] = None,
        use_take_profit: bool = False,
        take_profit_percent: Optional[Decimal] = None,
    ) -> TradeResult:
        """
        Place an order in live mode.
        Args:
            symbol: Trading pair (e.g., "BTCUSDT")
            side: "BUY" or "SELL"
            quantity: Order quantity
            order_type: "MARKET" or "LIMIT"
            price: Limit price (required for LIMIT orders)
            stop_loss: Optional SL price
            take_profit: Optional TP price
            use_executor: Try Rust executor for low-latency execution
        """
        start_time = time.perf_counter()
        try:
            # ---------------------------------------------------------------------
            # IDEMPOTENCY GUARD (Prevent Duplicate Orders / Double Clicks)
            # ---------------------------------------------------------------------
            # Blocks identical orders (same symbol, side, qty) for 5 seconds
            try:
                r_lock = await get_redis_client()
                # Lock key includes user, symbol, side, and roughly quantity to differentiate valid distinct orders
                # Using quantity ensures we don't block valid scaling-in orders with diff sizes
                lock_key = f"trade_lock:{getattr(self, 'user_email', 'system')}:{symbol}:{side}:{quantity}"
                # NX=True (Only set if not exists), EX=5 (Expire in 5s)
                is_unique = await r_lock.set(lock_key, "1", ex=5, nx=True) # TODO: Extract Magic Number to Constant
                # Shared pool - do NOT close
                if not is_unique:
                    logger.warning(
                        f"⚠️ [Idempotency] Duplicate trade blocked: {symbol} {side} {quantity}"
                    )
                    return TradeResult(
                        success=False,
                        error="Mükerrer İşlem Engellendi (Güvenlik Kilidi)",
                        mode=self._mode.value,
                    )
            except Exception as e:
                logger.warning(f"Idempotency check warning: {e}")
            # ---------------------------------------------------------------------
            # VALIDATION: Reject zero or negative quantity (Sovereign Quality Requirement)
            if quantity is None or quantity <= 0:
                logger.warning(f"🛡️ [Trade Guard] rejected 0 dose for {symbol}")
                return TradeResult(
                    success=False,
                    error=f"İşlem Başarısız: Miktar 0 veya geçersiz. ({quantity})",
                    mode=self._mode.value,
                )
            # VALIDATION: Reject invalid symbols
            INVALID_SYMBOLS = {"USDT", "USDC", "BUSD", "TUSD", "FDUSD", "USD"}
            base_symbol = (
                symbol.replace("USDT", "").replace("USDC", "").replace("BUSD", "")
            )
            if base_symbol in INVALID_SYMBOLS or not base_symbol:
                return TradeResult(
                    success=False,
                    error=f"Geçersiz sembol veya stabil coin işlemi reddedildi: {symbol}",
                    mode=self._mode.value,
                )
            # 0. BILLING LIMIT CHECK (Unify here for all execution paths)
            user_id_num = None
            try:
                from services.billing import get_billing_service
                from services.admin_utils import get_user_id_by_email
                user_id_num = await get_user_id_by_email(self.user_email)
                if user_id_num:
                    billing = get_billing_service()
                    limit_check = await billing.check_limit(user_id_num, "trades")
                    if not limit_check.get("allowed"):
                        return TradeResult(
                            success=False,
                            error=f"SaaS Sınırı: {limit_check.get('upgrade_hint', 'Paket limitine ulaşıldı')}",
                            mode=self._mode.value,
                        )
            except Exception as e:
                logger.warning(f"Billing limit check failed in LiveTradingService: {e}")
            # 0.1 LATENCY GUARD (Sovereign HFT Protocol)
            try:
                # WATCHDOG_CONFIG already imported above
                max_allowed_lag = WATCHDOG_CONFIG["max_latency_ms"]
                # Fetch latest market timestamp from Redis (Injected by Websocket Ingestor)
                from services.binance_trading import _get_market_ts
                market_ts = await _get_market_ts(symbol)
                if market_ts:
                    current_ms = int(time.time() * 1000)
                    actual_lag = current_ms - market_ts
                    if actual_lag > max_allowed_lag:
                        msg = f"🛡️ [Latency Guard] REJECTED: Market lag {actual_lag}ms > {max_allowed_lag}ms for {symbol}"
                        logger.warning(msg)
                        return TradeResult(
                            success=False,
                            error=f"Gecikme Çok Yüksek: {actual_lag}ms (Sınır: {max_allowed_lag}ms). İşlem Güvenlik İçin İptal Edildi.",
                            mode=self._mode.value,
                        )
            except Exception as latency_err:
                logger.debug(f"Latency Guard non-critical failure: {latency_err}")
            # 0.5 Handle Futures Algorithms
            if algo_type:
                if not user_id_num:
                    return TradeResult(
                        success=False,
                        error="User ID required for algo orders",
                        mode=self._mode.value,
                    )
                from services.futures_algo import (
                    get_futures_algo_service,
                )
                algo_service = get_futures_algo_service()
                algo_res = None
                if algo_type == "TWAP":
                    # Extract TWAP params
                    duration = (algo_params or {}).get("duration_minutes", 60)
                    slices = (algo_params or {}).get("slice_count", 10)
                    algo_res = await algo_service.create_futures_twap(
                        user_id=user_id_num,
                        symbol=symbol,
                        side=side,
                        total_quantity=Decimal(str(quantity)),
                        leverage=leverage,
                        mode=self._mode.value,
                        duration_minutes=duration,
                        slice_count=slices,
                    )
                elif algo_type == "VP":
                    # Extract Volume Profile params
                    target_zone = (algo_params or {}).get("target_zone", "POC")
                    duration = (algo_params or {}).get("duration_minutes", 120) # TODO: Extract Magic Number to Constant
                    algo_res = await algo_service.create_volume_profile_order( # TODO: Add stop_loss parameter
                        user_id=user_id_num,
                        symbol=symbol,
                        side=side,
                        total_quantity=Decimal(str(quantity)),
                        leverage=leverage,
                        mode=self._mode.value,
                        target_zone=target_zone,
                        duration_minutes=duration,
                    )
                elif algo_type == "URGENCY":
                    # Extract Urgency params
                    urgency = (algo_params or {}).get("urgency_level", 5) # TODO: Extract Magic Number to Constant
                    algo_res = await algo_service.create_urgency_order( # TODO: Add stop_loss parameter
                        user_id=user_id_num,
                        symbol=symbol,
                        side=side,
                        total_quantity=Decimal(str(quantity)),
                        leverage=leverage,
                        mode=self._mode.value,
                        urgency_level=urgency,
                    )
                if algo_res:
                    # Start the algo immediately
                    order_id = algo_res.get("order_id")
                    if order_id:
                        await algo_service.start_order(order_id, stop_loss=None)
                    return TradeResult(
                        success=True,
                        order_id=order_id,
                        symbol=symbol,
                        side=side,
                        quantity=Decimal(str(quantity)),
                        status="ALGO_STARTED",
                        mode=self._mode.value,
                        latency_ms=(time.perf_counter() - start_time) * 1000,
                    )
                else:
                    return TradeResult(
                        success=False,
                        error=f"Unknown or failed algo type: {algo_type}",
                        mode=self._mode.value,
                    )
            # 1. Try Rust executor if requested
            if use_executor:
                # Detect if futures
                is_futures = (leverage > 1) or (
                    getattr(self, "_market_type", "") == "FUTURES"
                )
                # BUY_WITH_TP: Use take profit strategy for BUY orders
                if use_take_profit and side.upper() == "BUY":
                    result = await self._execute_buy_with_take_profit(
                        symbol=symbol,
                        quantity=Decimal(str(quantity)) if quantity else None,
                        take_profit_percent=take_profit_percent or Decimal("5"),
                        ai_score=ai_score,
                        total_balance=total_balance,
                    )
                    if result.success:
                        result.latency_ms = (time.perf_counter() - start_time) * 1000
                        await self._broadcast_trade(result)
                        return result
                result = await self._execute_via_rust(
                    symbol,
                    side,
                    quantity,
                    order_type,
                    price,
                    ai_score=ai_score,
                    total_balance=total_balance,
                    is_futures=is_futures,
                )
                if result.success:
                    result.latency_ms = (time.perf_counter() - start_time) * 1000
                    await self._broadcast_trade(result)
                    return result
                # Fallback to regular execution if Rust fails
                logger.warning(
                    "Rust executor failed, falling back to regular execution"
                )
            # 2. Execute based on mode
            # Decide which service to use
            is_futures = leverage > 1
            service = (
                self._binance_futures_service
                if is_futures
                else self._binance_spot_service
            )
            if not service:
                # Fallback if specific service missing but in hybrid mode
                service = self._binance_spot_service or self._binance_futures_service
            if service:
                result = await self._execute_live(
                    symbol, side, quantity, order_type, price, service=service
                )
            else:
                return TradeResult(
                    success=False, error="Binance service not initialized", mode="LIVE"
                )
            result.latency_ms = (time.perf_counter() - start_time) * 1000
            # 3. Broadcast trade event
            await self._broadcast_trade(result)
            # 3.5 PERSIST TRADE (Critical for History)
            if result.success:
                try:
                    user_id_num = await get_user_id_by_email(self.user_email)
                    from datetime import datetime
                    async with get_db_context() as db:
                        trade_entry = TradeExecutionTable(
                            user_id=user_id_num or 0,
                            symbol=result.symbol,
                            side=result.side,
                            quantity=Decimal(str(result.quantity or 0)),
                            price=Decimal(str(result.price or 0)),
                            executed_qty=Decimal(str(result.executed_qty or 0)),
                            order_id=str(result.order_id),
                            status=result.status,
                            pnl_pct=0.0,
                            realized_pnl=0.0,
                            commission=0.0,
                            time=datetime.utcnow(),
                            mode="LIVE",
                        )
                        db.add(trade_entry)
                        await db.commit()
                        # Usage recording
                        if user_id_num:
                            billing = get_billing_service()
                            await billing.record_usage(user_id_num, "trade", count=1)
                except Exception as e:
                    logger.error(f"Failed to persist trade to history: {e}")
            # 4. Place SL/TP orders for live trading
            if self._mode == TradingMode.LIVE and result.success:
                if stop_loss or take_profit:
                    await self._place_sl_tp_orders( # TODO: Add stop_loss parameter
                        symbol, side, quantity, stop_loss, take_profit
                    )
            return result
        except Exception as e:
            logger.error(f"Order execution failed: {e}")
            return TradeResult(
                success=False,
                error=str(e),
                mode=self._mode.value,
                latency_ms=(time.perf_counter() - start_time) * 1000,
            )
    # ... (other methods) ...
    async def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """Get all open orders for live mode (Spot + Futures) with caching."""
        cache_key = f"orders_{symbol or 'all'}"
        if self._is_cache_valid(cache_key, self.CACHE_TTL_ORDERS):
            return self._cache.get(cache_key, [])
        all_orders = []
        # 1. Futures Orders
        if self._binance_futures_service:
            try:
                f_orders = await self._binance_futures_service.get_open_orders(symbol) # TODO: Add stop_loss parameter
                for o in f_orders:
                    o["market_type"] = "FUTURES"
                all_orders.extend(f_orders) # TODO: Add stop_loss parameter
            except Exception as e:
                logger.error(f"Failed to get Futures orders: {e}")
        # 2. Spot Orders
        if self._binance_spot_service:
            try:
                s_orders = await self._binance_spot_service.get_open_orders(symbol) # TODO: Add stop_loss parameter
                for o in s_orders:
                    o["market_type"] = "SPOT"
                all_orders.extend(s_orders) # TODO: Add stop_loss parameter
            except Exception as e:
                logger.error(f"Failed to get Spot orders: {e}")
        # Normalize Binance orders for frontend
        result = [
            {
                "order_id": str(o.get("orderId")),
                "symbol": o.get("symbol"),
                "side": o.get("side"),
                "quantity": Decimal(str(o.get("origQty", 0))),
                "amount": Decimal(str(o.get("origQty", 0))),  # Frontend alias
                "price": Decimal(str(o.get("price", 0))),
                "status": o.get("status"),
                "type": o.get("type"),
                "market_type": o.get("market_type", "SPOT"),
                "created_at": int(o.get("time", 0)),
            }
            for o in all_orders
        ]
        self._set_cache(cache_key, result)
        return result
    async def get_trade_history(self, limit: int = 50) -> list: # TODO: Extract Magic Number to Constant
        """Get recent trade history from database OR Binance API."""
        try:
            # First, try to get user_id
            user_id = None
            async with get_db_context() as db:
                stmt = select(UserTable.id).where(UserTable.email == self.user_email)
                result = await db.execute(stmt)
                user_id = result.scalar()
            # Try database first (for internal trade records)
            db_trades = []
            if user_id:
                async with get_db_context() as db:
                    stmt = (
                        select(TradeExecutionTable) # TODO: Add stop_loss parameter
                        .where(TradeExecutionTable.user_id == user_id)
                        .order_by(desc(TradeExecutionTable.time))
                        .limit(limit)
                    )
                    result = await db.execute(stmt)
                    db_trades = [
                        {
                            "symbol": t.symbol,
                            "side": t.side,
                            "quantity": Decimal(str(t.quantity)),
                            "price": Decimal(str(t.price)),
                            "cost": Decimal(str(t.quantity * t.price)),
                            "pnl": (
                                Decimal(str(t.realized_pnl)) if t.realized_pnl else 0.0
                            ),
                            "pnl_pct": Decimal(str(t.pnl_pct)) if t.pnl_pct else 0.0,
                            "fee": Decimal(str(t.commission)) if t.commission else 0.0,
                            "timestamp": t.time.isoformat(),
                            "status": "FILLED",
                            "mode": "LIVE",
                        }
                        for t in result.scalars()
                    ]
            # If database is empty, try fetching from Binance API
            if not db_trades and self._binance_spot_service:
                try:
                    api_trades = await self._binance_spot_service.get_recent_trades(
                        limit=limit
                    )
                    if api_trades:
                        from datetime import datetime, timezone
                        db_trades = []
                        for t in api_trades:
                            # Convert Binance milliseconds timestamp to ISO format
                            ts = t.get("time", 0)
                            if isinstance(ts, (int, float)) and ts > 0:
                                ts_iso = datetime.fromtimestamp(
                                    ts / 1000, tz=timezone.utc
                                ).isoformat()
                            else:
                                ts_iso = str(ts)
                            db_trades.append(
                                {
                                    "symbol": t.get("symbol", ""),
                                    "side": "BUY" if t.get("isBuyer") else "SELL",
                                    "quantity": Decimal(str(t.get("qty", 0))),
                                    "price": Decimal(str(t.get("price", 0))),
                                    "cost": Decimal(str(t.get("qty", 0)))
                                    * Decimal(str(t.get("price", 0))),
                                    "pnl": 0.0,
                                    "pnl_pct": 0.0,
                                    "fee": Decimal(str(t.get("commission", 0))),
                                    "timestamp": ts_iso,
                                    "status": "FILLED",
                                    "mode": "LIVE",
                                }
                            )
                except Exception as api_err:
                    logger.warning(f"Binance API trade fetch failed: {api_err}")
            return db_trades
        except Exception as e:
            logger.error(f"Failed to fetch live trades: {e}")
            return []
    async def close_position(self, symbol: str) -> TradeResult:
        """Close an open position (SPOT or FUTURES)."""
        logger = logging.getLogger("live_trading")
        try:
            # First try SPOT (more common for this app)
            if self._binance_spot_service:
                # Get balance directly instead of positions (faster, more reliable)
                asset = symbol.replace("USDT", "")
                balances = await self._binance_spot_service.get_all_balances()
                balance_info = balances.get(asset, {})
                quantity = Decimal(str(balance_info.get("free", 0)))
                logger.info(
                    f"🔍 [close_position] {symbol} - Balance: {quantity} {asset}"
                )
                if quantity > 0:
                    # LOT_SIZE FIX: Round quantity to Binance stepSize
                    rounded_qty = (
                        await self._binance_spot_service._validate_and_round_quantity(
                            symbol, quantity
                        )
                    )
                    logger.info(
                        f"🔍 [close_position] {symbol} - Rounded quantity: {rounded_qty}"
                    )
                    if rounded_qty <= 0:
                        return TradeResult(
                            success=False,
                            error=f"Miktar çok düşük: {quantity} (min lot size karşılanmıyor)",
                        )
                    return await self.place_order( # TODO: Add stop_loss parameter
                        symbol=symbol,
                        side="SELL",
                        quantity=rounded_qty,
                        order_type="MARKET",
                    )
                else:
                    return TradeResult(
                        success=False, error=f"{asset} bakiyesi yok veya 0"
                    )
            # Then try FUTURES
            if self._binance_futures_service:
                positions = await self._binance_futures_service.get_positions()
                position = next((p for p in positions if p.symbol == symbol), None)
                if position and Decimal(str(position.quantity)) != 0:
                    side = "SELL" if Decimal(str(position.quantity)) > 0 else "BUY"
                    quantity = abs(Decimal(str(position.quantity)))
                    # LOT_SIZE FIX: Round quantity to Binance stepSize
                    rounded_qty = await self._binance_futures_service._validate_and_round_quantity(
                        symbol, quantity
                    )
                    if rounded_qty <= 0:
                        return TradeResult(
                            success=False,
                            error=f"Miktar çok düşük: {quantity} (min lot size karşılanmıyor)",
                        )
                    return await self.place_order( # TODO: Add stop_loss parameter
                        symbol=symbol,
                        side=side,
                        quantity=rounded_qty,
                        order_type="MARKET",
                    )
            error_msg = f"Position not found for {symbol}"
            if not self._binance_spot_service and not self._binance_futures_service:
                error_msg = (
                    "Binance services not initialized (Check API Keys & Permissions)"
                )
            elif not self._binance_spot_service:
                error_msg = f"Spot service unavailable. Cannot close {symbol} (Spot)"
            return TradeResult(success=False, error=error_msg)
        except Exception as e:
            logger.error(f"❌ [close_position] {symbol} - Error: {e}")
            return TradeResult(success=False, error=str(e))
    async def get_avg_entry_price(self, symbol: str) -> Optional[Decimal]:
        """Get average entry price from recent Binance trades."""
        try:
            if not self._binance_spot_service:
                return None
            trades = await self._binance_spot_service._signed_request(
                "GET", "/api/v3/myTrades", {"symbol": symbol, "limit": 50} # TODO: Extract Magic Number to Constant
            )
            if not trades:
                return None
            # Calculate weighted average of BUY trades
            total_qty = Decimal("0")
            total_cost = Decimal("0")
            for trade in trades:
                if trade.get("isBuyer"):
                    qty = Decimal(str(trade["qty"]))
                    price = Decimal(str(trade["price"]))
                    total_qty += qty
                    total_cost += qty * price
            if total_qty > 0:
                return total_cost / total_qty
            return None
        except Exception as e:
            logging.getLogger("live_trading").debug(
                f"get_avg_entry_price error for {symbol}: {e}"
            )
            return None
    async def cancel_order(self, order_id: str, symbol: Optional[str] = None) -> dict:
        """Cancel an open order on Binance."""
        service = self._binance_futures_service or self._binance_spot_service
        if not service:
            return {"success": False, "error": "Live service not initialized"}
        if not symbol:
            return {
                "success": False,
                "error": "Symbol is required for cancelling live orders",
            }
        return await service.cancel_order(symbol, int(order_id), stop_loss=None)
    async def cancel_all_orders(self, symbol: str) -> dict:
        """Cancel all open orders for a symbol on Binance."""
        service = self._binance_spot_service or self._binance_futures_service
        if not service:
            return {
                "success": False,
                "error": "Live service not initialized",
                "cancelled": 0,
            }
        try:
            # Get all open orders for this symbol
            open_orders = await self.get_open_orders(symbol) # TODO: Add stop_loss parameter
            cancelled_count = 0
            for order in open_orders:
                order_id = order.get("orderId") or order.get("order_id") # TODO: Add stop_loss parameter
                if order_id:
                    try:
                        result = await service.cancel_order(symbol, int(order_id), stop_loss=None)
                        if result.get("success", False):
                            cancelled_count += 1
                    except Exception:
                        pass  # Continue cancelling other orders
            return {"success": True, "cancelled": cancelled_count}
        except Exception as e:
            logger.warning(f"Error cancelling all orders for {symbol}: {e}")
            return {"success": False, "error": str(e), "cancelled": 0}
    async def get_key_status(self) -> dict:
        """Check if user has valid API keys configured (user-specific or system-level)."""
        # System keys always available (from central config)
        if BINANCE_API_KEY and BINANCE_API_SECRET:
            return {"has_keys": True}
        if not self.db_session:
            return {"has_keys": False}
        result = await self.db_session.execute(
            text(
                "SELECT encrypted_api_key, encrypted_api_secret FROM users WHERE email = :email"
            ),
            {"email": self.user_email},
        )
        row = result.fetchone()
        has_keys = bool(row and row.encrypted_api_key and row.encrypted_api_secret)
        return {"has_keys": has_keys}
    async def _execute_live(
        self, symbol, side, quantity, order_type, price, service
    ) -> TradeResult:
        """Execute order directly via Binance service."""
        try:
            # Execute
            res = await service.place_order( # TODO: Add stop_loss parameter
                symbol=symbol,
                side=side,
                quantity=quantity,
                order_type=order_type,
                price=price,
            )
            # Helper to safely get value from either snake_case or camelCase
            def gf(k_snake, k_camel, default=0):
                """Automated docstring for gf."""
                val = res.get(k_snake, res.get(k_camel, default))
                if val is None or val == "":
                    return default
                return val
            price_val = Decimal(str(gf("price", "price", 0)))
            if price_val == 0:
                price_val = Decimal(str(gf("avg_price", "avgPrice", 0)))
            if price_val == 0 and price:
                price_val = Decimal(str(price))
            return TradeResult(
                success=True,
                order_id=str(gf("order_id", "orderId")),
                symbol=gf("symbol", "symbol"),
                side=gf("side", "side"),
                quantity=Decimal(str(gf("quantity", "origQty", 0))),
                price=price_val,
                executed_qty=Decimal(str(gf("executed_qty", "executedQty", 0))),
                status=gf("status", "status"),
                mode="LIVE",
            )
        except Exception as e:
            logger.error(f"Binance execution failed: {e}")
            return TradeResult(success=False, error=str(e), mode="LIVE")
    async def _broadcast_trade(self, result: TradeResult):
        """Broadcast trade event to frontend."""
        try:
            if not result.success:
                return
            event = create_trade_event(
                {
                    "symbol": result.symbol,
                    "side": result.side,
                    "price": Decimal(str(result.price or 0)),
                    "quantity": Decimal(str(result.quantity or 0)),
                    "order_id": result.order_id,
                    "pnl": 0,  # Initial PnL is 0
                    "status": "FILLED",
                }
            )
            redis = await get_redis_client()
            await redis.publish("bot_events", event.to_json())
        except Exception as e:
            logger.warning(f"Failed to broadcast trade: {e}")
    async def _place_sl_tp_orders(self, symbol, side, quantity, sl, tp):
        """Place Stop Loss and Take Profit orders."""
        # Check market type first
        is_futures = self._binance_futures_service is not None
        service = (
            self._binance_futures_service if is_futures else self._binance_spot_service
        )
        if not service:
            return
        try:
            # Determine exit side
            exit_side = "SELL" if side == "BUY" else "BUY"
            # Simple Spot Limit logic if Spot
            if not is_futures:
                # Spot SL/TP logic is complex with OCO, skipping for now to avoid errors
                # Log it though
                logger.info(
                    f"ℹ️ SPOT SL/TP orders not auto-placed (Platform limitation). Please manage manually: SL={sl}, TP={tp}"
                )
                return
            if sl:
                await service.place_order( # TODO: Add stop_loss parameter
                    symbol=symbol,
                    side=exit_side,
                    quantity=quantity,
                    order_type="STOP_MARKET",
                    stop_price=sl,
                )
                logger.info(f"🛑 SL Order placed for {symbol} at {sl}")
            if tp:
                await service.place_order( # TODO: Add stop_loss parameter
                    symbol=symbol,
                    side=exit_side,
                    quantity=quantity,
                    order_type="TAKE_PROFIT_MARKET",
                    stop_price=tp,
                )
                logger.info(f"🎯 TP Order placed for {symbol} at {tp}")
        except Exception as e:
            logger.warning(f"Failed to place SL/TP orders: {e}")
    async def _execute_via_rust(
        self,
        symbol,
        side,
        quantity,
        order_type,
        price,
        ai_score=None,
        total_balance=None,
        is_futures=False,
    ):
        """Execute order via Rust executor for low-latency trading."""
        try:
            # BINANCE_API_KEY/SECRET imported at module level from central config
            executor = get_executor_client()
            # Check if executor is available
            if not await executor.is_available():
                logger.warning("Rust executor not available, falling back")
                return TradeResult(
                    success=False, error="Executor unavailable", mode="LIVE"
                )
            result = await executor.execute_order( # TODO: Add stop_loss parameter
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=Decimal(str(quantity)) if quantity else None,
                price=Decimal(str(price)) if price else None,
                api_key=BINANCE_API_KEY,
                api_secret=BINANCE_API_SECRET,
                user_id=self.user_email,
                ai_score=ai_score,
                total_balance=total_balance,
                is_futures=is_futures,
            )
            if result.get("error"):
                return TradeResult(
                    success=False, error=result.get("error"), mode="LIVE"
                )
            return TradeResult(
                success=True,
                order_id=str(result.get("order_id", "")),
                symbol=result.get("symbol", symbol),
                side=result.get("side", side),
                quantity=Decimal(str(result.get("quantity", quantity or 0))),
                price=(
                    Decimal(str(result.get("avg_price", 0)))
                    if result.get("avg_price")
                    else None
                ),
                executed_qty=Decimal(str(result.get("executed_qty", 0))),
                status=result.get("status", "FILLED"),
                mode="LIVE",
            )
        except Exception as e:
            logger.error(f"Rust executor error: {e}")
            return TradeResult(success=False, error=str(e), mode="LIVE")
    async def _execute_buy_with_take_profit(
        self,
        symbol: str,
        quantity: Optional[Decimal] = None,
        quote_order_qty: Optional[Decimal] = None,
        take_profit_percent: Decimal = Decimal("5"),
        ai_score: Optional[float] = None,
        total_balance: Optional[Decimal] = None,
    ) -> TradeResult:
        """
        Execute BUY with automatic LIMIT SELL at +X% profit.
        Flow:
        1. MARKET BUY executed via Rust executor
        2. Wait for coin in wallet
        3. LIMIT SELL placed at entry_price * (1 + take_profit_percent/100)
        4. LIMIT SELL waits in open orders until filled
        5. Email notification sent
        """
        try:
            # BINANCE_API_KEY/SECRET imported at module level from central config
            executor = get_executor_client()
            # Ensure minimum 5% take profit
            if take_profit_percent < Decimal("5"):
                take_profit_percent = Decimal("5")
            result = await executor.execute_buy_with_take_profit(
                symbol=symbol,
                quantity=quantity,
                quote_order_qty=quote_order_qty,
                take_profit_percent=take_profit_percent,
                api_key=BINANCE_API_KEY,
                api_secret=BINANCE_API_SECRET,
                user_id=self.user_email,
                user_email=self.user_email,
                ai_score=ai_score,
                total_balance=total_balance,
            )
            if result.get("error"):
                return TradeResult(
                    success=False, error=result.get("error"), mode="LIVE"
                )
            logger.info(
                f"🎯 BUY_WITH_TP: {symbol} entry={result.get('avg_price')} TP={result.get('take_profit_price')} ({take_profit_percent}%)"
            )
            return TradeResult(
                success=True,
                order_id=str(result.get("order_id", "")),
                symbol=symbol,
                side="BUY",
                quantity=Decimal(str(result.get("executed_qty", quantity or 0))),
                price=(
                    Decimal(str(result.get("avg_price", 0)))
                    if result.get("avg_price")
                    else None
                ),
                executed_qty=Decimal(str(result.get("executed_qty", 0))),
                status="FILLED_WITH_TP",
                mode="LIVE",
            )
        except Exception as e:
            logger.error(f"BUY_WITH_TP error: {e}")
            return TradeResult(success=False, error=str(e), mode="LIVE")
    async def sweep_dust_to_usdt(self) -> dict:
        """
        Convert small balances (dust) to BNB, and sell BNB to USDT.
        Orchestrates the entire flow:
        1. Identify Dust -> 2. Convert to BNB -> 3. Sell BNB -> USDT
        """
        if not self._binance_spot_service:
            # Try to init or fail
            try:
                if not await self.initialize():
                    return {"error": "Failed to initialize Spot service"}
            except Exception as e:
                return {"error": f"Failed to initialize: {e}"}
        try:
            # 1. Fetch eligible dust
            dust_assets_info = await self._binance_spot_service.get_dust_assets()
            eligibles = dust_assets_info.get("details", [])
            if not eligibles:
                return {"success": True, "message": "No dust found", "converted": []}
            assets_to_convert = [d["asset"] for d in eligibles]
            if not assets_to_convert:
                return {
                    "success": True,
                    "message": "No eligible dust assets",
                    "converted": [],
                }
            logger.info(f"🧹 [Auto-Sweep] Converting dust to BNB: {assets_to_convert}")
            # 2. Convert to BNB
            convert_result = await self._binance_spot_service.convert_dust_to_bnb(
                assets_to_convert
            )
            bnb_sold = False
            if not convert_result.get("error"):
                # 3. Try to sell BNB to USDT
                try:
                    await asyncio.sleep(2.0)  # Wait for balance update # TODO: Extract Magic Number to Constant
                    bnb_balance = await self._binance_spot_service.get_balance("BNB")
                    price_info = await self._binance_spot_service.get_24h_ticker(
                        "BNBUSDT"
                    )
                    bnb_usdt_price = (
                        Decimal(str(price_info.get("lastPrice", 0)))
                        if price_info
                        else 0
                    )
                    if bnb_usdt_price == 0:
                        # Fallback
                        tickers = await self._binance_spot_service.get_all_tickers()
                        for t in tickers:
                            if t["symbol"] == "BNBUSDT":
                                bnb_usdt_price = Decimal(str(t["price"]))
                                break
                    bnb_value = Decimal(str(bnb_balance)) * bnb_usdt_price
                    MIN_TRADE = 10.0
                    if bnb_value > MIN_TRADE:
                        await self._binance_spot_service.place_market_order( # TODO: Add stop_loss parameter
                            "BNBUSDT", "SELL", quantity=bnb_balance
                        )
                        bnb_sold = True
                        logger.info(
                            f"🧹 [Auto-Sweep] Sold {bnb_balance} BNB for ~${bnb_value:.2f} USDT"
                        )
                    else:
                        logger.info(
                            f"🧹 [Auto-Sweep] BNB value ${bnb_value:.2f} too low to sell (Min ${MIN_TRADE})"
                        )
                except Exception as e:
                    logger.warning(f"Failed to sell BNB in sweep: {e}")
            return {
                "success": True,
                "converted": assets_to_convert,
                "bnb_sold": bnb_sold,
                "details": convert_result,
            }
        except Exception as e:
            logger.error(f"Sweep failed: {e}")
            return {"error": str(e)}
    async def sweep_small_balances_to_usdt(self, max_value_usdt: float = 5.0) -> dict: # TODO: Extract Magic Number to Constant
        """
        USDT ve büyük coinler HARİÇ tüm küçük coinleri direkt USDT'ye sat.
        BNB'ye dönüştürme YOK - sadece direkt satış.
        Args:
            max_value_usdt: Bu değerden küçük coinler temizlenir (default: $5)
        """
        if not self._binance_spot_service:
            try:
                if not await self.initialize():
                    return {"error": "Failed to initialize Spot service"}
            except Exception as e:
                return {"error": f"Failed to initialize: {e}"}
        try:
            # Tüm bakiyeleri al
            balances = await self.get_all_balances()
            # Fiyatları al
            all_tickers = await self._binance_spot_service.get_all_tickers()
            prices = {t["symbol"]: Decimal(str(t["price"])) for t in all_tickers}
            # USDT ve stablecoin'leri hariç tut
            EXCLUDED = {"USDT", "BUSD", "USDC", "FDUSD", "TUSD", "USD", "BNB"}
            sold_direct = []
            skipped = []
            for asset, balance in balances.items():
                if asset in EXCLUDED:
                    continue
                bal = Decimal(str(balance))
                if bal <= 0:
                    continue
                symbol = f"{asset}USDT"
                price = prices.get(symbol, Decimal("0"))
                if price <= 0:
                    continue
                value_usdt = bal * price
                # max_value_usdt'dan büyükse atla (büyük pozisyonları koru)
                if value_usdt > Decimal(str(max_value_usdt)):
                    continue
                # Direkt USDT'ye satmayı dene
                try:
                    symbol_info = await self._binance_spot_service.get_symbol_info(
                        symbol
                    )
                    if symbol_info:
                        _, qty_prec, min_qty, _, step_size, min_notional = (
                            self._binance_spot_service._get_precision(symbol_info)
                        )
                        # Quantity'yi step_size'a yuvarla
                        qty = (bal / step_size).quantize(
                            Decimal("1"), rounding=ROUND_DOWN
                        ) * step_size
                        notional = qty * price
                        # Binance minimum notional kontrolü
                        if qty >= Decimal(str(min_qty)) and notional >= Decimal(
                            str(min_notional)
                        ):
                            result = (
                                await self._binance_spot_service.place_market_order( # TODO: Add stop_loss parameter
                                    symbol, "SELL", quantity=qty
                                )
                            )
                            if result and result.order_id:
                                sold_direct.append(asset)
                                logger.info(
                                    f"🧹 [Direct Sell] {asset}: {qty} @ ${value_usdt:.2f}"
                                )
                            else:
                                skipped.append(
                                    {"asset": asset, "reason": "Order failed"}
                                )
                        else:
                            skipped.append(
                                {
                                    "asset": asset,
                                    "reason": f"Below min: qty={qty} < {min_qty} or notional=${notional:.2f} < ${min_notional}",
                                }
                            )
                except Exception as e:
                    skipped.append({"asset": asset, "reason": str(e)})
                    logger.debug(f"Direct sell failed for {asset}: {e}")
            return {
                "success": True,
                "sold_direct": sold_direct,
                "skipped": skipped,
                "converted": [],
                "bnb_sold": False,
            }
        except Exception as e:
            logger.error(f"Sweep small balances error: {e}")
            return {"error": str(e)}
# Singleton cache
_live_services: Dict[str, LiveTradingService] = {}
_initialized_services: Dict[str, bool] = {}
def get_live_trading_service(user_email: str) -> LiveTradingService:
    """Get or create a LiveTradingService for a user."""
    if user_email not in _live_services:
        _live_services[user_email] = LiveTradingService(user_email)
    return _live_services[user_email]
async def create_live_trading_service(
    user_email: str, db_session=None
) -> LiveTradingService:
    """Get or create and initialize a LiveTradingService (singleton with lazy init)."""
    # Use singleton
    if user_email not in _live_services:
        _live_services[user_email] = LiveTradingService(user_email, db_session)
    service = _live_services[user_email]
    # Only initialize once
    if user_email not in _initialized_services or not _initialized_services[user_email]:
        await service.initialize()
        _initialized_services[user_email] = True
    return service