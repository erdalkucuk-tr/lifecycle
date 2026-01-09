"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         ALGO ORDER SERVICE                                   ║
║                  Advanced Order Execution Algorithms                         ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features: TWAP, VWAP, Iceberg, POV (Percent of Volume)                      ║
║  Purpose: Execute large orders with minimal market impact                    ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import uuid
import time
import sys
import os
from typing import Dict, List, Optional
from internal.config import (
    ALGO_ORDER_CONFIG,
    get_binance_credentials,
)
from enum import Enum
from decimal import Decimal, ROUND_DOWN
from pydantic import BaseModel
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
# Algo order defaults from central config
DEFAULT_TWAP_DURATION = ALGO_ORDER_CONFIG["DEFAULT_TWAP_DURATION_MINUTES"]
DEFAULT_SLICE_COUNT = ALGO_ORDER_CONFIG["DEFAULT_SLICE_COUNT"]
DEFAULT_RANDOMIZE_PCT = Decimal(str(ALGO_ORDER_CONFIG["DEFAULT_RANDOMIZE_PCT"]))
DEFAULT_VOLUME_PARTICIPATION_PCT = Decimal(
    str(ALGO_ORDER_CONFIG["DEFAULT_VOLUME_PARTICIPATION_PCT"])
)
DEFAULT_POV_PARTICIPATION_PCT = Decimal(
    str(ALGO_ORDER_CONFIG["DEFAULT_POV_PARTICIPATION_PCT"])
)
DEFAULT_POV_DURATION = ALGO_ORDER_CONFIG["DEFAULT_POV_DURATION_MINUTES"]
DEFAULT_MAX_SLIPPAGE_PCT = Decimal(str(ALGO_ORDER_CONFIG["DEFAULT_MAX_SLIPPAGE_PCT"]))
logger = logging.getLogger("algo-order")
class AlgoType(str, Enum):
    TWAP = "TWAP"  # Time-Weighted Average Price
    VWAP = "VWAP"  # Volume-Weighted Average Price
    ICEBERG = "ICEBERG"  # Iceberg/Hidden Order
    POV = "POV"  # Percent of Volume
class AlgoStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"
class AlgoOrder(BaseModel):
    id: str
    user_id: int
    symbol: str
    side: str  # BUY or SELL
    total_quantity: Decimal
    algo_type: AlgoType
    # TWAP specific
    duration_minutes: int = DEFAULT_TWAP_DURATION  # Total execution window
    slice_count: int = DEFAULT_SLICE_COUNT  # Number of slices
    randomize_pct: Decimal = DEFAULT_RANDOMIZE_PCT  # Randomize timing ±5%
    # VWAP specific
    volume_participation_pct: Decimal = (
        DEFAULT_VOLUME_PARTICIPATION_PCT  # Max 10% of volume
    )
    # Iceberg specific
    visible_quantity: Optional[Decimal] = None  # Visible portion
    # POV specific
    target_participation_pct: Decimal = (
        DEFAULT_POV_PARTICIPATION_PCT  # 5% of market volume
    )
    # Limits
    price_limit: Optional[Decimal] = None  # Max buy / Min sell price
    max_slippage_pct: Decimal = DEFAULT_MAX_SLIPPAGE_PCT  # Max slippage per slice
    # Execution
    executed_quantity: Decimal = Decimal("0")
    executed_value: Decimal = Decimal("0")
    avg_price: Decimal = Decimal("0")
    slices_completed: int = 0
    # Timing
    created_at: float
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    next_slice_at: Optional[float] = None
    status: AlgoStatus = AlgoStatus.PENDING
class AlgoSlice(BaseModel):
    id: str
    order_id: str
    slice_number: int
    quantity: Decimal
    price: Decimal
    executed_at: float
    slippage_pct: Decimal
class AlgoOrderService:
    """
    Advanced Order Execution Algorithms.
    Algorithms:
    - TWAP: Split order evenly across time
    - VWAP: Match volume profile of the market
    - Iceberg: Hide true order size
    - POV: Execute as percentage of market volume
    """
    def __init__(self):
        self.orders: Dict[str, AlgoOrder] = {}
        self.slices: Dict[str, List[AlgoSlice]] = {}
        self.volume_cache: Dict[str, Decimal] = {}  # For VWAP/POV
    async def create_twap_order(
        self,
        user_id: int,
        symbol: str,
        side: str,
        total_quantity: Decimal,
        duration_minutes: int = DEFAULT_TWAP_DURATION,
        slice_count: int = DEFAULT_SLICE_COUNT,
        price_limit: Optional[Decimal] = None,
    ) -> Dict:
        """Create a TWAP (Time-Weighted Average Price) order."""
        order_id = str(uuid.uuid4())
        order = AlgoOrder(
            id=order_id,
            user_id=user_id,
            symbol=symbol,
            side=side,
            total_quantity=total_quantity,
            algo_type=AlgoType.TWAP,
            duration_minutes=duration_minutes,
            slice_count=slice_count,
            price_limit=price_limit,
            created_at=time.time(),
            status=AlgoStatus.PENDING,
        )
        self.orders[order_id] = order
        self.slices[order_id] = []
        # SECURITY: Sanitize log output to prevent log injection (CWE-117)
        safe_symbol = str(symbol).replace("\n", "").replace("\r", "")[:20] # TODO: Extract Magic Number to Constant
        safe_side = str(side).replace("\n", "").replace("\r", "")[:10]
        logger.info(
            f"📊 TWAP Order Created: {safe_side} {total_quantity} {safe_symbol} over {duration_minutes}min in {slice_count} slices"
        )
        return {
            "order_id": order_id,
            "algo_type": "TWAP",
            "symbol": symbol,
            "side": side,
            "total_quantity": str(total_quantity),
            "duration_minutes": duration_minutes,
            "slice_count": slice_count,
            "quantity_per_slice": str(total_quantity / slice_count),
            "status": "PENDING",
        }
    async def create_vwap_order(
        self,
        user_id: int,
        symbol: str,
        side: str,
        total_quantity: Decimal,
        duration_minutes: int = DEFAULT_TWAP_DURATION,
        volume_participation_pct: Decimal = DEFAULT_VOLUME_PARTICIPATION_PCT,
    ) -> Dict:
        """Create a VWAP (Volume-Weighted Average Price) order."""
        order_id = str(uuid.uuid4())
        order = AlgoOrder(
            id=order_id,
            user_id=user_id,
            symbol=symbol,
            side=side,
            total_quantity=total_quantity,
            algo_type=AlgoType.VWAP,
            duration_minutes=duration_minutes,
            volume_participation_pct=volume_participation_pct,
            created_at=time.time(),
            status=AlgoStatus.PENDING,
        )
        self.orders[order_id] = order
        self.slices[order_id] = []
        logger.info(
            f"📊 VWAP Order Created: {side} {total_quantity} {symbol} | Max {volume_participation_pct}% participation"
        )
        return {
            "order_id": order_id,
            "algo_type": "VWAP",
            "symbol": symbol,
            "side": side,
            "total_quantity": str(total_quantity),
            "duration_minutes": duration_minutes,
            "volume_participation_pct": str(volume_participation_pct),
            "status": "PENDING",
        }
    async def create_iceberg_order(
        self,
        user_id: int,
        symbol: str,
        side: str,
        total_quantity: Decimal,
        visible_quantity: Decimal,
        price_limit: Optional[Decimal] = None,
    ) -> Dict:
        """Create an Iceberg (hidden) order."""
        order_id = str(uuid.uuid4())
        order = AlgoOrder(
            id=order_id,
            user_id=user_id,
            symbol=symbol,
            side=side,
            total_quantity=total_quantity,
            algo_type=AlgoType.ICEBERG,
            visible_quantity=visible_quantity,
            price_limit=price_limit,
            created_at=time.time(),
            status=AlgoStatus.PENDING,
        )
        self.orders[order_id] = order
        self.slices[order_id] = []
        hidden_qty = total_quantity - visible_quantity
        logger.info(
            f"🧊 Iceberg Order Created: {side} {total_quantity} {symbol} | Visible: {visible_quantity}, Hidden: {hidden_qty}"
        )
        return {
            "order_id": order_id,
            "algo_type": "ICEBERG",
            "symbol": symbol,
            "side": side,
            "total_quantity": str(total_quantity),
            "visible_quantity": str(visible_quantity),
            "hidden_quantity": str(hidden_qty),
            "price_limit": str(price_limit) if price_limit else None,
            "status": "PENDING",
        }
    async def create_pov_order(
        self,
        user_id: int,
        symbol: str,
        side: str,
        total_quantity: Decimal,
        target_participation_pct: Decimal = DEFAULT_POV_PARTICIPATION_PCT,
        duration_minutes: int = DEFAULT_POV_DURATION,
    ) -> Dict:
        """Create a POV (Percent of Volume) order."""
        order_id = str(uuid.uuid4())
        order = AlgoOrder(
            id=order_id,
            user_id=user_id,
            symbol=symbol,
            side=side,
            total_quantity=total_quantity,
            algo_type=AlgoType.POV,
            target_participation_pct=target_participation_pct,
            duration_minutes=duration_minutes,
            created_at=time.time(),
            status=AlgoStatus.PENDING,
        )
        self.orders[order_id] = order
        self.slices[order_id] = []
        logger.info(
            f"📊 POV Order Created: {side} {total_quantity} {symbol} | Target {target_participation_pct}% of volume"
        )
        return {
            "order_id": order_id,
            "algo_type": "POV",
            "symbol": symbol,
            "side": side,
            "total_quantity": str(total_quantity),
            "target_participation_pct": str(target_participation_pct),
            "max_duration_minutes": duration_minutes,
            "status": "PENDING",
        }
    async def start_order(self, order_id: str) -> bool:
        """Start executing an algo order."""
        order = self.orders.get(order_id)
        if not order or order.status != AlgoStatus.PENDING:
            return False
        order.status = AlgoStatus.RUNNING
        order.started_at = time.time()
        # Schedule first slice
        order.next_slice_at = time.time()
        logger.info(f"▶️ Algo Order Started: {order.algo_type.value} {order.symbol}")
        return True
    async def process_order_cycle(
        self,
        order_id: str,
        current_price: Decimal,
        current_volume: Decimal = Decimal("0"),
    ):
        """Process next slice of an algo order."""
        order = self.orders.get(order_id)
        if not order or order.status != AlgoStatus.RUNNING:
            return
        now = time.time()
        # Check if order should be complete
        if order.executed_quantity >= order.total_quantity:
            await self._complete_order(order_id)
            return
        # Check time limit
        if order.started_at:
            elapsed_minutes = (now - order.started_at) / 60
            if elapsed_minutes >= order.duration_minutes:
                await self._complete_order(order_id)
                return
        # Check if next slice is due
        if order.next_slice_at and now >= order.next_slice_at:
            slice_qty = await self._calculate_slice_quantity(
                order, current_price, current_volume
            )
            if slice_qty > 0:
                # Check price limit
                if order.price_limit:
                    if order.side == "BUY" and current_price > order.price_limit:
                        logger.debug(
                            f"Price {current_price} above limit {order.price_limit}, skipping slice"
                        )
                        self._schedule_next_slice(order)
                        return
                    elif order.side == "SELL" and current_price < order.price_limit:
                        logger.debug(
                            f"Price {current_price} below limit {order.price_limit}, skipping slice"
                        )
                        self._schedule_next_slice(order)
                        return
                # Execute slice
                await self._execute_slice(order, slice_qty, current_price)
            self._schedule_next_slice(order)
    async def _calculate_slice_quantity(
        self, order: AlgoOrder, price: Decimal, volume: Decimal
    ) -> Decimal:
        """Calculate quantity for next slice based on algo type."""
        remaining = order.total_quantity - order.executed_quantity
        if order.algo_type == AlgoType.TWAP:
            # Even distribution
            base_qty = order.total_quantity / order.slice_count
            # Apply randomization
            import random
            rand_factor = (
                1
                + (random.random() - 0.5) * 2 * Decimal(str(order.randomize_pct)) / 100 # TODO: Extract Magic Number to Constant
            )  # nosec B311 - not for crypto
            qty = base_qty * Decimal(str(rand_factor))
        elif order.algo_type == AlgoType.VWAP:
            # Proportional to market volume
            if volume > 0:
                max_qty = volume * (order.volume_participation_pct / 100)
                qty = min(remaining, max_qty)
            else:
                qty = remaining / 10  # Fallback
        elif order.algo_type == AlgoType.ICEBERG:
            # Fixed visible chunks
            qty = order.visible_quantity or (order.total_quantity / 10)
        elif order.algo_type == AlgoType.POV:
            # Match market volume percentage
            if volume > 0:
                target_qty = volume * (order.target_participation_pct / 100)
                qty = min(remaining, target_qty)
            else:
                qty = remaining / 20  # Conservative fallback # TODO: Extract Magic Number to Constant
        else:
            qty = remaining / 10
        return min(qty, remaining).quantize(Decimal("0.00001"), rounding=ROUND_DOWN)
    async def _execute_slice(
        self,
        order: AlgoOrder,
        quantity: Decimal,
        price: Decimal,
        live_mode: bool = False,
        user_api_key: str = None,
        user_api_secret: str = None,
    ):
        """Execute a single slice."""
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
        slice_num = order.slices_completed + 1
        actual_price = price
        actual_quantity = quantity
        # Resolve API keys - user keys or system fallback
        api_key = user_api_key
        api_secret = user_api_secret
        if not api_key or not api_secret:
            creds = get_binance_credentials()
            api_key = creds["api_key"]
            api_secret = creds["api_secret"]
        # Execute real trade if live mode and keys available
        if live_mode and api_key and api_secret:
            try:
                trading_service = BinanceTradingService(api_key, api_secret)
                result = await trading_service.place_order(
                    symbol=order.symbol,
                    side=order.side,
                    order_type="MARKET",
                    quantity=Decimal(str(quantity)),
                )
                if result.get("status") == "FILLED":
                    actual_price = Decimal(str(result.get("avgPrice", price)))
                    actual_quantity = Decimal(str(result.get("executedQty", quantity)))
                    logger.info(
                        f"✅ LIVE Algo Slice: {order.side} {actual_quantity} {order.symbol} @ {actual_price}"
                    )
                else:
                    logger.warning(f"⚠️ Algo slice order not filled: {result}")
                    return
            except Exception as e:
                logger.error(f"❌ Algo slice trade failed: {e}")
                return
        value = actual_quantity * actual_price
        # Calculate slippage
        slippage = ((actual_price - price) / price * 100) if price > 0 else Decimal("0")
        slice_record = AlgoSlice(
            id=str(uuid.uuid4()),
            order_id=order.id,
            slice_number=slice_num,
            quantity=actual_quantity,
            price=actual_price,
            executed_at=time.time(),
            slippage_pct=slippage,
        )
        self.slices[order.id].append(slice_record)
        # Update order totals
        order.executed_quantity += actual_quantity
        order.executed_value += value
        order.slices_completed += 1
        order.avg_price = (
            order.executed_value / order.executed_quantity
            if order.executed_quantity > 0
            else Decimal("0")
        )
        pct_complete = (order.executed_quantity / order.total_quantity) * 100
        logger.info(
            f"✂️ {order.algo_type.value} Slice #{slice_num}: {order.side} {actual_quantity} {order.symbol} @ {actual_price} | {pct_complete:.1f}% complete"
        )
    def _schedule_next_slice(self, order: AlgoOrder):
        """Schedule the next slice execution."""
        if order.algo_type == AlgoType.TWAP:
            # Even intervals
            interval_sec = (order.duration_minutes * 60) / order.slice_count
            # Apply randomization
            rand_factor = (
                1
                + (random.random() - 0.5) * 2 * Decimal(str(order.randomize_pct)) / 100 # TODO: Extract Magic Number to Constant
            )  # nosec B311 - not for crypto
            order.next_slice_at = time.time() + interval_sec * rand_factor
        elif order.algo_type == AlgoType.ICEBERG:
            # Execute next slice immediately when filled
            order.next_slice_at = time.time() + 1  # 1 second delay
        else:  # VWAP, POV
            # Check every 10 seconds
            order.next_slice_at = time.time() + 10
    async def _complete_order(self, order_id: str):
        """Mark order as complete."""
        order = self.orders.get(order_id)
        if order:
            order.status = AlgoStatus.COMPLETED
            order.completed_at = time.time()
            duration = (
                order.completed_at - (order.started_at or order.created_at)
            ) / 60
            logger.info(
                f"✅ Algo Order Completed: {order.algo_type.value} | {order.executed_quantity}/{order.total_quantity} {order.symbol} @ avg {order.avg_price:.6f} | Duration: {duration:.1f}min"
            )
    async def cancel_order(self, order_id: str) -> bool:
        """Cancel an algo order."""
        order = self.orders.get(order_id)
        if not order or order.status in [AlgoStatus.COMPLETED, AlgoStatus.CANCELLED]:
            return False
        order.status = AlgoStatus.CANCELLED
        logger.info(
            f"❌ Algo Order Cancelled: {order_id} | Executed: {order.executed_quantity}/{order.total_quantity}"
        )
        return True
    def pause_order(self, order_id: str) -> bool:
        """Pause an algo order."""
        order = self.orders.get(order_id)
        if order and order.status == AlgoStatus.RUNNING:
            order.status = AlgoStatus.PAUSED
            logger.info(f"⏸️ Algo Order Paused: {order_id}")
            return True
        return False
    def resume_order(self, order_id: str) -> bool:
        """Resume a paused order."""
        order = self.orders.get(order_id)
        if order and order.status == AlgoStatus.PAUSED:
            order.status = AlgoStatus.RUNNING
            order.next_slice_at = time.time()
            logger.info(f"▶️ Algo Order Resumed: {order_id}")
            return True
        return False
    def get_order_status(self, order_id: str) -> Dict:
        """Get status of an algo order."""
        order = self.orders.get(order_id)
        if not order:
            return {"error": "Order not found"}
        _slices = self.slices.get(order_id, [])
        return {
            "order_id": order_id,
            "algo_type": order.algo_type.value,
            "symbol": order.symbol,
            "side": order.side,
            "status": order.status.value,
            "total_quantity": str(order.total_quantity),
            "executed_quantity": str(order.executed_quantity),
            "remaining_quantity": str(order.total_quantity - order.executed_quantity),
            "avg_price": str(order.avg_price),
            "executed_value": str(order.executed_value),
            "slices_completed": order.slices_completed,
            "progress_pct": f"{(order.executed_quantity / order.total_quantity * 100):.1f}%",
            "duration_minutes": order.duration_minutes,
        }
    def get_all_orders(self, user_id: Optional[int] = None) -> List[Dict]:
        """Get all algo orders."""
        result = []
        for order_id, order in self.orders.items():
            if user_id is None or order.user_id == user_id:
                result.append(self.get_order_status(order_id))
        return result
    def get_statistics(self) -> Dict:
        """Get overall algo order statistics."""
        total = len(self.orders)
        completed = sum(
            1 for o in self.orders.values() if o.status == AlgoStatus.COMPLETED
        )
        running = sum(1 for o in self.orders.values() if o.status == AlgoStatus.RUNNING)
        total_value = sum(o.executed_value for o in self.orders.values())
        by_type = {}
        for algo_type in AlgoType:
            count = sum(1 for o in self.orders.values() if o.algo_type == algo_type)
            by_type[algo_type.value] = count
        return {
            "total_orders": total,
            "completed": completed,
            "running": running,
            "total_executed_value": str(total_value),
            "by_type": by_type,
        }
# Singleton
_algo_service = None
def get_algo_order_service() -> AlgoOrderService:
    """Automated docstring for get_algo_order_service."""
    global _algo_service
    if _algo_service is None:
        _algo_service = AlgoOrderService()
    return _algo_service