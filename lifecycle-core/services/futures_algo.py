from typing import Dict
from typing import List
from typing import Optional
from decimal import Decimal
from enum import Enum
from pydantic import BaseModel
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         FUTURES ALGO ORDERS                                  ║
║                  TWAP, VP, and Advanced Futures Execution                    ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features: Futures TWAP, Volume Profile, Urgency-Based Execution             ║
║  Leverage: Supports up to 125x with liquidation protection                   ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import sys
import uuid
import time
from internal.config import (
    BINANCE_CONFIG,
    get_binance_credentials,
)
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
# Binance API base merkezi config'den
_BINANCE_API_BASE = BINANCE_CONFIG["API_BASE"]
logger = logging.getLogger("futures-algo")
class FuturesAlgoType(str, Enum):
    TWAP = "TWAP"  # Time-Weighted Average Price
    VP = "VP"  # Volume Profile based
    URGENCY = "URGENCY"  # Urgency-based execution
    SNIPER = "SNIPER"  # Price level sniper
class FuturesAlgoStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    LIQUIDATION_RISK = "LIQUIDATION_RISK"
class VolumeProfileLevel(BaseModel):
    price: Decimal
    volume: Decimal
    volume_pct: Decimal
    is_poc: bool = False  # Point of Control (highest volume)
    is_value_area: bool = False
class FuturesAlgoOrder(BaseModel):
    id: str
    user_id: int
    symbol: str
    side: str  # BUY (LONG) or SELL (SHORT)
    total_quantity: Decimal
    algo_type: FuturesAlgoType # TODO: Extract Magic Number to Constant
    mode: str = "LIVE"
    leverage: int = 3 # TODO: Extract Magic Number to Constant
    # TWAP specific
    duration_minutes: int = 60
    slice_count: int = 10
    # VP specific (Volume Profile)
    volume_profile: List[VolumeProfileLevel] = []
    poc_price: Optional[Decimal] = None  # Point of Control
    value_area_high: Optional[Decimal] = None
    value_area_low: Optional[Decimal] = None
    target_vp_zone: str = "POC"  # POC, VAH, VAL, CUSTOM # TODO: Extract Magic Number to Constant
    # Urgency specific
    urgency_level: int = 5  # 1-10, higher = faster execution # TODO: Extract Magic Number to Constant
    # Sniper specific
    target_prices: List[Decimal] = []
    # Execution
    executed_quantity: Decimal = Decimal("0")
    executed_value: Decimal = Decimal("0")
    avg_price: Decimal = Decimal("0")
    slices_completed: int = 0
    margin_used: Decimal = Decimal("0")
    liquidation_price: Optional[Decimal] = None
    # Timing
    created_at: float
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    next_slice_at: Optional[float] = None
    status: FuturesAlgoStatus = FuturesAlgoStatus.PENDING
class FuturesAlgoService:
    """
    Futures-specific algorithmic order execution.
    Features:
    - TWAP with leverage-aware position sizing
    - Volume Profile based execution
    - Urgency-based dynamic execution
    - Liquidation monitoring
    """
    def __init__(self):
        self.orders: Dict[str, FuturesAlgoOrder] = {}
        self.slices: Dict[str, List[dict]] = {}
        self._load_state()
    def _get_storage_path(self):
        return os.path.join("data", "futures_algo_orders.json")
    def _save_state(self):
        """Save all orders to disk."""
        import json
        try:
            os.makedirs("data", exist_ok=True)
            path = self._get_storage_path()
            data = {
                "orders": {k: v.dict() for k, v in self.orders.items()},
                "slices": self.slices,
            } # TODO: Extract Magic Number to Constant
            with open(path, "w") as f:
                json.dump(data, f, default=str, indent=2) # TODO: Extract Magic Number to Constant
        except Exception as e:
            logger.error(f"Failed to save futures algo state: {e}")
    def _load_state(self):
        """Load orders from disk."""
        try:
            path = self._get_storage_path()
            if not os.path.exists(path):
                return
            with open(path, "r") as f:
                data = json.load(f)
            if "orders" in data:
                for k, v in data["orders"].items():
                    # Reconstruct pydantic models
                    try:
                        self.orders[k] = FuturesAlgoOrder(**v)
                    except Exception as e:
                        logger.error(f"Failed to restore order {k}: {e}")
            if "slices" in data:
                self.slices = data["slices"]
            logger.info(f"Loaded {len(self.orders)} futures algo orders from disk")
        except Exception as e:
            logger.error(f"Failed to load futures algo state: {e}")
    async def create_futures_twap(
        self,
        user_id: int,
        symbol: str,
        side: str, # TODO: Extract Magic Number to Constant
        total_quantity: Decimal,
        leverage: int = 3, # TODO: Extract Magic Number to Constant
        mode: str = "LIVE",
        duration_minutes: int = 60,
        slice_count: int = 10,
    ) -> Dict:
        """Create a Futures TWAP order with leverage."""
        order_id = str(uuid.uuid4())
        order = FuturesAlgoOrder(
            id=order_id,
            user_id=user_id,
            symbol=symbol,
            side=side,
            total_quantity=total_quantity,
            algo_type=FuturesAlgoType.TWAP,
            mode=mode,
            leverage=leverage,
            duration_minutes=duration_minutes,
            slice_count=slice_count,
            created_at=time.time(),
        )
        self.orders[order_id] = order
        self.slices[order_id] = []
        qty_per_slice = total_quantity / slice_count
        interval = duration_minutes / slice_count # TODO: Extract Magic Number to Constant
        # SECURITY: Sanitize log output to prevent log injection (CWE-117)
        safe_symbol = str(symbol).replace("\n", "").replace("\r", "")[:20] # TODO: Extract Magic Number to Constant
        safe_side = str(side).replace("\n", "").replace("\r", "")[:10]
        logger.info(
            f"📊 Futures TWAP Created: {safe_side} {total_quantity} {safe_symbol} @ {leverage}x | {slice_count} slices over {duration_minutes}min"
        )
        self._save_state()
        return {
            "order_id": order_id,
            "algo_type": "FUTURES_TWAP",
            "symbol": symbol,
            "side": side,
            "total_quantity": str(total_quantity),
            "leverage": leverage,
            "duration_minutes": duration_minutes,
            "slice_count": slice_count,
            "quantity_per_slice": str(qty_per_slice),
            "interval_minutes": interval,
            "status": "PENDING",
        }
    async def create_volume_profile_order(
        self,
        user_id: int,
        symbol: str,
        side: str, # TODO: Extract Magic Number to Constant
        total_quantity: Decimal,
        leverage: int = 3, # TODO: Extract Magic Number to Constant
        mode: str = "LIVE", # TODO: Extract Magic Number to Constant
        target_zone: str = "POC",
        duration_minutes: int = 120, # TODO: Extract Magic Number to Constant
    ) -> Dict:
        """Create a Volume Profile based order."""
        order_id = str(uuid.uuid4())
        # Fetch volume profile data
        volume_profile = await self._fetch_volume_profile(symbol)
        poc_price = None
        vah = None
        val = None
        if volume_profile:
            poc = max(volume_profile, key=lambda x: x.volume)
            poc_price = poc.price
            poc.is_poc = True
            # Calculate Value Area (70% of volume)
            sorted_vp = sorted(volume_profile, key=lambda x: x.volume, reverse=True)
            total_vol = sum(v.volume for v in volume_profile)
            cumulative = Decimal("0")
            value_area_levels = []
            for level in sorted_vp:
                cumulative += level.volume
                level.is_value_area = True
                value_area_levels.append(level)
                if cumulative >= total_vol * Decimal("0.7"):
                    break
            if value_area_levels:
                prices = [l.price for l in value_area_levels]
                vah = max(prices)
                val = min(prices)
        order = FuturesAlgoOrder(
            id=order_id,
            user_id=user_id,
            symbol=symbol,
            side=side,
            total_quantity=total_quantity,
            algo_type=FuturesAlgoType.VP,
            mode=mode,
            leverage=leverage,
            duration_minutes=duration_minutes,
            volume_profile=volume_profile,
            poc_price=poc_price,
            value_area_high=vah,
            value_area_low=val,
            target_vp_zone=target_zone,
            created_at=time.time(),
        )
        self.orders[order_id] = order
        self.slices[order_id] = []
        logger.info(
            f"📊 VP Order Created: {side} {total_quantity} {symbol} @ {leverage}x | Target: {target_zone} | POC: {poc_price}"
        )
        self._save_state()
        return {
            "order_id": order_id,
            "algo_type": "VOLUME_PROFILE",
            "symbol": symbol,
            "side": side,
            "total_quantity": str(total_quantity),
            "leverage": leverage,
            "target_zone": target_zone,
            "poc_price": str(poc_price) if poc_price else None,
            "value_area_high": str(vah) if vah else None,
            "value_area_low": str(val) if val else None,
            "status": "PENDING",
        }
    async def create_urgency_order(
        self,
        user_id: int,
        symbol: str,
        side: str, # TODO: Extract Magic Number to Constant
        total_quantity: Decimal,
        leverage: int = 3, # TODO: Extract Magic Number to Constant
        mode: str = "LIVE",
        urgency_level: int = 5, # TODO: Extract Magic Number to Constant
    ) -> Dict:
        """Create an urgency-based execution order."""
        order_id = str(uuid.uuid4())
        # Calculate execution parameters based on urgency
        # 1 = slow (2 hours), 10 = fast (5 minutes) # TODO: Extract Magic Number to Constant
        duration_map = { # TODO: Extract Magic Number to Constant
            1: 120, # TODO: Extract Magic Number to Constant
            2: 90, # TODO: Extract Magic Number to Constant
            3: 60, # TODO: Extract Magic Number to Constant
            4: 45, # TODO: Extract Magic Number to Constant
            5: 30, # TODO: Extract Magic Number to Constant
            6: 20, # TODO: Extract Magic Number to Constant
            7: 15, # TODO: Extract Magic Number to Constant
            8: 10, # TODO: Extract Magic Number to Constant
            9: 7, # TODO: Extract Magic Number to Constant
            10: 5, # TODO: Extract Magic Number to Constant
        }
        duration = duration_map.get(urgency_level, 30) # TODO: Extract Magic Number to Constant
        # More urgency = bigger slices, less time between
        slice_count = max(3, 15 - urgency_level) # TODO: Extract Magic Number to Constant
        order = FuturesAlgoOrder(
            id=order_id,
            user_id=user_id,
            symbol=symbol,
            side=side,
            total_quantity=total_quantity,
            algo_type=FuturesAlgoType.URGENCY,
            mode=mode,
            leverage=leverage,
            duration_minutes=duration,
            slice_count=slice_count,
            urgency_level=urgency_level,
            created_at=time.time(),
        )
        self.orders[order_id] = order
        self.slices[order_id] = []
        logger.info(
            f"⚡ Urgency Order Created: {side} {total_quantity} {symbol} @ {leverage}x | Urgency: {urgency_level}/10 | Est. {duration}min"
        )
        self._save_state()
        return {
            "order_id": order_id,
            "algo_type": "URGENCY",
            "symbol": symbol,
            "side": side,
            "total_quantity": str(total_quantity),
            "leverage": leverage,
            "urgency_level": urgency_level,
            "estimated_duration_minutes": duration,
            "slice_count": slice_count,
            "status": "PENDING",
        }
    async def _fetch_volume_profile(
        self, symbol: str, periods: int = 24
    ) -> List[VolumeProfileLevel]:
        """Fetch and calculate volume profile from Redis cache (WebSocket stream data)."""
        try:
            # Fetch hourly candles from Redis cache
            df = await market_data_service.fetch_candles(symbol, "1h", periods)
            if df.empty:
                return []
            # Group volume by price levels
            price_volume: Dict[Decimal, Decimal] = {}
            for _, row in df.iterrows():
                high = Decimal(str(row["high"]))
                low = Decimal(str(row["low"]))
                volume = Decimal(str(row["volume"])) # TODO: Extract Magic Number to Constant
                # Distribute volume across price range # TODO: Extract Magic Number to Constant
                step = (high - low) / 5 if high > low else Decimal("0.01") # TODO: Extract Magic Number to Constant
                for i in range(5): # TODO: Extract Magic Number to Constant
                    level_price = (low + step * i).quantize(Decimal("0.01")) # TODO: Extract Magic Number to Constant
                    price_volume[level_price] = (
                        price_volume.get(level_price, Decimal("0")) + volume / 5 # TODO: Extract Magic Number to Constant
                    )
            # Convert to VolumeProfileLevel list
            total_vol = sum(price_volume.values())
            profile = []
            for price, vol in sorted(price_volume.items()):
                profile.append(
                    VolumeProfileLevel(
                        price=price,
                        volume=vol,
                        volume_pct=(
                            (vol / total_vol * 100) if total_vol > 0 else Decimal("0")
                        ),
                    )
                )
            return profile
        except Exception as e:
            logger.error(f"Failed to fetch volume profile for {symbol}: {e}")
            return []
    async def start_order(self, order_id: str) -> bool:
        """Start executing a futures algo order."""
        order = self.orders.get(order_id)
        if not order or order.status != FuturesAlgoStatus.PENDING:
            return False
        order.status = FuturesAlgoStatus.RUNNING
        order.started_at = time.time()
        order.next_slice_at = time.time()
        logger.info(f"▶️ Futures Algo Started: {order.algo_type.value} {order.symbol}")
        self._save_state()
        return True
    async def process_price_update(self, order_id: str, current_price: Decimal):
        """Process price update for a futures algo order."""
        order = self.orders.get(order_id)
        if not order or order.status != FuturesAlgoStatus.RUNNING:
            return
        now = time.time()
        # Check completion
        if order.executed_quantity >= order.total_quantity:
            await self._complete_order(order_id)
            return
        # Check time limit
        if order.started_at:
            elapsed = (now - order.started_at) / 60
            if elapsed >= order.duration_minutes:
                await self._complete_order(order_id)
                return
        # Check liquidation risk
        if order.liquidation_price:
            side = OrderSide.BUY if order.side == "BUY" else OrderSide.SELL
            if FuturesCalculator.is_approaching_liquidation(
                current_price, order.liquidation_price, side
            ):
                order.status = FuturesAlgoStatus.LIQUIDATION_RISK
                logger.warning(
                    f"⚠️ Liquidation Risk! {order.symbol} approaching {order.liquidation_price}"
                )
                return
        # Execute next slice if due
        if order.next_slice_at and now >= order.next_slice_at:
            qty = await self._calculate_slice(order, current_price)
            if qty > 0:
                # RESOLVE KEYS FOR LIVE TRADING
                api_key = None
                api_secret = None
                is_live = order.mode == "LIVE"
                if is_live:
                    try:
                        # get_binance_credentials already imported above
                        # Get user email first
                        async with get_db_context() as db:
                            res = await db.execute(
                                text("SELECT email FROM users WHERE id = :uid"),
                                {"uid": order.user_id},
                            )
                            row = res.fetchone()
                            if row:
                                keys = get_user_keys(row.email)
                                if keys:
                                    api_key = keys["api_key"]
                                    api_secret = keys["api_secret"]
                                else:
                                    # Use central config fallback
                                    creds = get_binance_credentials()
                                    if creds["api_key"] and creds["api_secret"]:
                                        api_key = creds["api_key"]
                                        api_secret = creds["api_secret"]
                                    else:
                                        logger.error(
                                            f"❌ LIVE Algo Order {order.id}: No API keys found for user {order.user_id}"
                                        )
                                        is_live = False
                            else:
                                logger.error(
                                    f"❌ LIVE Algo Order {order.id}: User {order.user_id} not found"
                                )
                                is_live = False
                    except Exception as e:
                        logger.error(
                            f"❌ LIVE Algo Order {order.id}: Key resolution failed: {e}"
                        )
                        is_live = False
                await self._execute_futures_slice(
                    order,
                    qty,
                    current_price,
                    live_mode=is_live,
                    user_api_key=api_key,
                    user_api_secret=api_secret,
                )
            self._schedule_next(order)
            self._save_state()
    async def _calculate_slice(
        self, order: FuturesAlgoOrder, price: Decimal
    ) -> Decimal:
        """Calculate next slice quantity."""
        remaining = order.total_quantity - order.executed_quantity
        if order.algo_type == FuturesAlgoType.VP:
            # Check if price is in target zone
            in_zone = False
            if order.target_vp_zone == "POC" and order.poc_price:
                tolerance = order.poc_price * Decimal("0.002")  # 0.2%
                in_zone = abs(price - order.poc_price) <= tolerance
            elif order.target_vp_zone == "VAH" and order.value_area_high:
                tolerance = order.value_area_high * Decimal("0.002")
                in_zone = abs(price - order.value_area_high) <= tolerance
            elif order.target_vp_zone == "VAL" and order.value_area_low:
                tolerance = order.value_area_low * Decimal("0.002")
                in_zone = abs(price - order.value_area_low) <= tolerance
            else:
                in_zone = True  # Default to allow
            if not in_zone:
                return Decimal("0")
            # Execute larger portion when in zone
            return min(remaining, remaining * Decimal("0.3"))
        elif order.algo_type == FuturesAlgoType.URGENCY:
            # Higher urgency = bigger slices
            pct = Decimal(str(order.urgency_level * 10)) / 100
            return min(remaining, order.total_quantity * pct)
        else:  # TWAP
            return order.total_quantity / order.slice_count
    async def _execute_futures_slice(
        self,
        order: FuturesAlgoOrder,
        quantity: Decimal,
        price: Decimal,
        live_mode: bool = False,
        user_api_key: str = None,
        user_api_secret: str = None,
    ):
        """Execute a futures slice with leverage."""
        actual_price = price
        actual_quantity = quantity
        # Execute real trade if live mode
        if live_mode and user_api_key and user_api_secret:
            try:
                trading_service = BinanceFuturesService(user_api_key, user_api_secret)
                # 1. Set Leverage (Enforce Min 3) # TODO: Extract Magic Number to Constant
                try:
                    target_lev = max(3, order.leverage) # TODO: Extract Magic Number to Constant
                    await trading_service.change_leverage(order.symbol, target_lev)
                except Exception as e:
                    logger.warning(f"⚠️ Failed to set leverage for {order.symbol}: {e}")
                # 2. Place Futures Order
                # We use market order for slices
                result = await trading_service.place_futures_order(
                    symbol=order.symbol,
                    side=order.side,
                    position_side="BOTH",  # Default One-Way Mode
                    quantity=quantity,
                    order_type="MARKET",
                )
                if (
                    result.status == "FILLED" or result.status == "NEW"
                ):  # Market orders might be filled immediately
                    actual_price = (
                        result.avg_price if result.avg_price > 0 else result.price
                    )
                    if actual_price == 0:
                        actual_price = price  # Fallback if API returns 0
                    actual_quantity = result.executed_qty
                    logger.info(
                        f"✅ LIVE Futures Slice: {order.side} {actual_quantity} {order.symbol} @ {actual_price}"
                    )
                else:
                    logger.warning(f"⚠️ Futures slice order not filled: {result}")
                    return
            except Exception as e:
                logger.error(f"❌ Futures slice trade failed: {e}")
                return
        value = actual_quantity * actual_price
        margin = value / order.leverage
        # Calculate liquidation price
        side = OrderSide.BUY if order.side == "BUY" else OrderSide.SELL
        liq_price = FuturesCalculator.calculate_liquidation_price(
            actual_price, order.leverage, side
        )
        # Update order
        order.executed_quantity += actual_quantity
        order.executed_value += value
        order.margin_used += margin
        order.slices_completed += 1
        order.avg_price = order.executed_value / order.executed_quantity
        order.liquidation_price = liq_price
        # Record slice
        self.slices[order.id].append(
            {
                "slice": order.slices_completed,
                "quantity": str(actual_quantity),
                "price": str(actual_price),
                "margin": str(margin),
                "liquidation_price": str(liq_price),
                "timestamp": time.time(),
            }
        )
        pct = (order.executed_quantity / order.total_quantity) * 100
        logger.info(
            f"✂️ Futures {order.algo_type.value} Slice #{order.slices_completed}: {order.side} {actual_quantity} {order.symbol} @ {actual_price} (Liq: {liq_price:.2f}) | {pct:.1f}%"
        )
    def _schedule_next(self, order: FuturesAlgoOrder):
        """Schedule next slice."""
        if order.algo_type == FuturesAlgoType.VP: # TODO: Extract Magic Number to Constant
            # Check frequently for VP orders
            order.next_slice_at = time.time() + 5 # TODO: Extract Magic Number to Constant
        elif order.algo_type == FuturesAlgoType.URGENCY: # TODO: Extract Magic Number to Constant
            # Faster for higher urgency
            delay = max(5, 60 / order.urgency_level) # TODO: Extract Magic Number to Constant
            order.next_slice_at = time.time() + delay
        else:  # TWAP
            interval = (order.duration_minutes * 60) / order.slice_count
            order.next_slice_at = time.time() + interval
    async def _complete_order(self, order_id: str):
        """Complete a futures algo order."""
        order = self.orders.get(order_id)
        if order:
            order.status = FuturesAlgoStatus.COMPLETED
            order.completed_at = time.time()
            duration = (
                order.completed_at - (order.started_at or order.created_at)
            ) / 60
            logger.info(
                f"✅ Futures Algo Completed: {order.algo_type.value} | {order.executed_quantity}/{order.total_quantity} @ avg {order.avg_price:.4f} | Margin: {order.margin_used:.2f}"
            )
            self._save_state()
    def get_order_status(self, order_id: str) -> Dict:
        """Get status of a futures algo order."""
        order = self.orders.get(order_id)
        if not order:
            return {"error": "Order not found"}
        return {
            "order_id": order_id,
            "algo_type": order.algo_type.value,
            "symbol": order.symbol,
            "side": order.side,
            "leverage": order.leverage,
            "status": order.status.value,
            "total_quantity": str(order.total_quantity),
            "executed_quantity": str(order.executed_quantity),
            "avg_price": str(order.avg_price),
            "margin_used": str(order.margin_used),
            "liquidation_price": (
                str(order.liquidation_price) if order.liquidation_price else None
            ),
            "slices_completed": order.slices_completed,
            "progress_pct": f"{(order.executed_quantity / order.total_quantity * 100):.1f}%",
        }
    def get_all_orders(self, user_id: Optional[int] = None) -> List[Dict]:
        """Get all futures algo orders."""
        result = []
        for order_id, order in self.orders.items():
            if user_id is None or order.user_id == user_id:
                result.append(self.get_order_status(order_id))
        return result
    def cancel_order(self, order_id: str) -> bool:
        """Cancel a futures algo order."""
        order = self.orders.get(order_id)
        if order and order.status in [
            FuturesAlgoStatus.PENDING,
            FuturesAlgoStatus.RUNNING,
            FuturesAlgoStatus.PAUSED,
        ]:
            order.status = FuturesAlgoStatus.CANCELLED
            logger.info(f"❌ Futures Algo Cancelled: {order_id}")
            self._save_state()
            return True
        return False
    def get_statistics(self) -> Dict:
        """Get overall statistics."""
        total = len(self.orders)
        completed = sum(
            1 for o in self.orders.values() if o.status == FuturesAlgoStatus.COMPLETED
        )
        running = sum(
            1 for o in self.orders.values() if o.status == FuturesAlgoStatus.RUNNING
        )
        total_margin = sum(o.margin_used for o in self.orders.values())
        return {
            "total_orders": total,
            "completed": completed,
            "running": running,
            "total_margin_used": str(total_margin),
        }
# Singleton
_futures_algo_service = None
def get_futures_algo_service() -> FuturesAlgoService:
    """Automated docstring for get_futures_algo_service."""
    global _futures_algo_service
    if _futures_algo_service is None:
        _futures_algo_service = FuturesAlgoService()
    return _futures_algo_service