from decimal import Decimal
from enum import Enum
from pydantic import BaseModel
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         POSITION SNOWBALL BOT                                ║
║                  Compound Growth with Floating Profits                       ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features: Auto-add to winners, Trailing Profit Lock, Compound Interest      ║
║  Strategy: Reinvest profits into winning positions for exponential growth    ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import uuid
import time
import sys
import os
from typing import Dict, List, Optional
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("snowball")
class SnowballMode(str, Enum):
    FIXED_AMOUNT = "FIXED_AMOUNT"  # Add fixed amount on profit
    PERCENTAGE = "PERCENTAGE"  # Add percentage of profit
    COMPOUND = "COMPOUND"  # Reinvest all profits
    TRAILING = "TRAILING"  # Lock profits with trailing
class SnowballStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    STOPPED = "STOPPED"
class SnowballConfig(BaseModel):
    id: str
    user_id: int
    symbol: str
    initial_quantity: Decimal
    mode: SnowballMode = SnowballMode.PERCENTAGE
    # Trigger settings
    profit_threshold_pct: Decimal = Decimal("3.0")  # Add when profit >= 3%
    add_amount_pct: Decimal = Decimal("50")  # Add 50% of profit to position
    fixed_add_amount: Optional[Decimal] = None  # For FIXED_AMOUNT mode
    # Safety settings
    max_position_size: Decimal = Decimal("10000")  # Max position value in USDT
    max_adds: int = 10  # Maximum additions
    stop_loss_pct: Decimal = Decimal("5.0")  # Stop loss percentage
    trailing_stop_pct: Optional[Decimal] = None  # Trailing stop
    # Market type
    market_type: str = "SPOT"  # SPOT or FUTURES
    leverage: int = 1
class SnowballPosition(BaseModel):
    id: str
    config_id: str
    symbol: str
    entry_price: Decimal
    current_price: Decimal
    quantity: Decimal
    avg_entry_price: Decimal
    unrealized_pnl: Decimal
    unrealized_pnl_pct: Decimal
    additions: int = 0
    total_invested: Decimal
    highest_price: Decimal
    locked_profit: Decimal = Decimal("0")
    status: str = "OPEN"
    opened_at: float
    closed_at: Optional[float] = None
class SnowballEvent(BaseModel):
    id: str
    position_id: str
    event_type: str  # OPENED, ADDED, PROFIT_LOCKED, STOPPED, CLOSED
    price: Decimal
    quantity: Decimal
    pnl: Optional[Decimal] = None
    timestamp: float
class PositionSnowball:
    """
    Position Snowball Bot - Compounds growth with floating profits.
    Strategy:
    1. Enter initial position
    2. When profit reaches threshold, add to position
    3. Lock profits with trailing stop
    4. Compound until max size or stop triggered
    """
    def __init__(self):
        self.configs: Dict[str, SnowballConfig] = {}
        self.positions: Dict[str, SnowballPosition] = {}
        self.events: Dict[str, List[SnowballEvent]] = {}
        self.status: Dict[str, SnowballStatus] = {}
    async def create_snowball( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (119 lines). Extract helper functions from create_snowball()
    # TODO: Refactor - Function too long (118 lines). Extract helper functions from create_snowball()
    # TODO: Refactor - Function too long (117 lines). Extract helper functions from create_snowball()
    # TODO: Refactor - Function too long (116 lines). Extract helper functions from create_snowball()
    # TODO: Refactor - Function too long (115 lines). Extract helper functions from create_snowball()
        self,
        config: SnowballConfig,
        entry_price: Decimal,
        live_mode: bool = False,
        user_api_key: str = None,
        user_api_secret: str = None,
        db=None,
    ) -> Dict:
        """Create a new snowball position."""
        config_id = config.id or str(uuid.uuid4())
        config.id = config_id
        position_id = str(uuid.uuid4())
        _initial_value = config.initial_quantity * entry_price
        actual_fill_price = entry_price
        actual_quantity = config.initial_quantity
        # Resolve API keys - user keys or system fallback
        # get_binance_credentials already imported at module level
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
                    symbol=config.symbol,
                    side="BUY",
                    order_type="MARKET",
                    quantity=Decimal(str(config.initial_quantity)),
                )
                if result.get("status") == "FILLED":
                    actual_fill_price = Decimal(
                        str(result.get("avgPrice", entry_price))
                    )
                    actual_quantity = Decimal(
                        str(result.get("executedQty", config.initial_quantity))
                    )
                    logger.info(
                        f"✅ LIVE Snowball Entry: BUY {actual_quantity} {config.symbol} @ {actual_fill_price}"
                    )
                else:
                    raise Exception(f"Order not filled: {result}")
            except Exception as e:
                logger.error(f"❌ Snowball live trade failed: {e}")
                raise
        position = SnowballPosition(
            id=position_id,
            config_id=config_id,
            symbol=config.symbol,
            entry_price=actual_fill_price,
            current_price=actual_fill_price,
            quantity=actual_quantity,
            avg_entry_price=actual_fill_price,
            unrealized_pnl=Decimal("0"),
            unrealized_pnl_pct=Decimal("0"),
            additions=0,
            total_invested=actual_quantity * actual_fill_price,
            highest_price=actual_fill_price,
            opened_at=time.time(),
        )
        self.configs[config_id] = config
        self.positions[position_id] = position
        self.status[config_id] = SnowballStatus.ACTIVE
        self.events[position_id] = []
        # Save to DB
        if db:
            try:
                db_config = SnowballConfigTable(
                    id=config_id,
                    user_id=config.user_id,
                    symbol=config.symbol,
                    mode=config.mode.value,
                    market_type=config.market_type,
                    leverage=config.leverage,
                    profit_threshold_pct=config.profit_threshold_pct,
                    add_amount_pct=config.add_amount_pct,
                    max_position_size=config.max_position_size,
                    max_adds=config.max_adds,
                    stop_loss_pct=config.stop_loss_pct,
                    status="ACTIVE",
                )
                db.add(db_config)
                db_position = SnowballPositionTable(
                    id=position_id,
                    config_id=config_id,
                    user_id=config.user_id,
                    symbol=config.symbol,
                    entry_price=actual_fill_price,
                    avg_entry_price=actual_fill_price,
                    quantity=actual_quantity,
                    total_invested=actual_quantity * actual_fill_price,
                    status="OPEN",
                )
                db.add(db_position)
                await db.commit()
                logger.info(f"💾 Snowball {position_id} saved to DB")
            except Exception as e:
                logger.error(f"❌ Snowball DB save failed: {e}")
        # Log opening event
        self._add_event(position_id, "OPENED", actual_fill_price, actual_quantity)
        logger.info(
            f"❄️ Snowball Created: {config.symbol} | Qty: {actual_quantity} @ {actual_fill_price}"
        )
        return {
            "config_id": config_id,
            "position_id": position_id,
            "symbol": config.symbol,
            "entry_price": str(actual_fill_price),
            "quantity": str(actual_quantity),
            "mode": config.mode.value,
            "profit_threshold": str(config.profit_threshold_pct),
        }
    async def process_price_update( # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (113 lines). Extract helper functions from process_price_update()
    # TODO: Refactor - Function too long (112 lines). Extract helper functions from process_price_update()
    # TODO: Refactor - Function too long (111 lines). Extract helper functions from process_price_update()
    # TODO: Refactor - Function too long (110 lines). Extract helper functions from process_price_update()
    # TODO: Refactor - Function too long (109 lines). Extract helper functions from process_price_update()
        self,
        symbol: str,
        current_price: Decimal,
        live_mode: bool = False,
        user_api_key: str = None,
        user_api_secret: str = None,
    ):
        """Process price update for all snowball positions."""
        # Resolve API keys - user keys or system fallback
        # get_binance_credentials already imported at module level
        api_key = user_api_key
        api_secret = user_api_secret
        if not api_key or not api_secret:
            creds = get_binance_credentials()
            api_key = creds["api_key"]
            api_secret = creds["api_secret"]
        for pos_id, position in list(self.positions.items()):
            if position.symbol != symbol or position.status != "OPEN":
                continue
            config = self.configs.get(position.config_id)
            if (
                not config
                or self.status.get(position.config_id) != SnowballStatus.ACTIVE
            ):
                continue
            # Update current price and calculate PnL
            position.current_price = current_price
            position.unrealized_pnl = (
                current_price - position.avg_entry_price
            ) * position.quantity
            position.unrealized_pnl_pct = (
                (current_price - position.avg_entry_price) / position.avg_entry_price
            ) * 100
            # Track highest price for trailing
            if current_price > position.highest_price:
                position.highest_price = current_price
            # Check stop loss
            if position.unrealized_pnl_pct <= -config.stop_loss_pct:
                await self._close_position(
                    pos_id,
                    current_price,
                    "STOP_LOSS",
                    live_mode,
                    user_api_key,
                    user_api_secret,
                )
                continue
            # Check trailing stop
            if config.trailing_stop_pct:
                trailing_trigger = position.highest_price * (
                    1 - config.trailing_stop_pct / 100
                )
                if current_price <= trailing_trigger and position.unrealized_pnl > 0:
                    await self._close_position(
                        pos_id,
                        current_price,
                        "TRAILING_STOP",
                        live_mode,
                        user_api_key,
                        user_api_secret,
                    )
                    continue
            # Check for profit threshold to add
            if (
                position.unrealized_pnl_pct >= config.profit_threshold_pct
                and position.additions < config.max_adds
            ):
                add_qty = await self._calculate_add_quantity(
                    config, position, current_price
                )
                if add_qty > 0:
                    # Execute real trade if live mode and keys available
                    if live_mode and api_key and api_secret:
                        try:
                            trading_service = BinanceTradingService(api_key, api_secret)
                            result = await trading_service.place_order(
                                symbol=symbol,
                                side="BUY",
                                order_type="MARKET",
                                quantity=Decimal(str(add_qty)),
                            )
                            if result.get("status") != "FILLED":
                                logger.warning(
                                    f"⚠️ Snowball add order not filled: {result}"
                                )
                                continue
                            add_qty = Decimal(str(result.get("executedQty", add_qty)))
                            logger.info(f"✅ LIVE Snowball Add: BUY {add_qty} {symbol}")
                        except Exception as e:
                            logger.error(f"❌ Snowball add trade failed: {e}")
                            continue
                    new_value = (
                        position.quantity * position.avg_entry_price
                        + add_qty * current_price
                    )
                    new_qty = position.quantity + add_qty
                    position.avg_entry_price = new_value / new_qty
                    position.quantity = new_qty
                    position.total_invested += add_qty * current_price
                    position.additions += 1
                    # Lock some profit if in TRAILING mode
                    if config.mode == SnowballMode.TRAILING:
                        position.locked_profit = position.unrealized_pnl * Decimal(
                            "0.5"
                        )
                    self._add_event(pos_id, "ADDED", current_price, add_qty)
                    logger.info(
                        f"❄️ Snowball Add #{position.additions}: {symbol} +{add_qty} @ {current_price}"
                    )
    async def _calculate_add_quantity(
        self, config: SnowballConfig, position: SnowballPosition, price: Decimal
    ) -> Decimal:
        """Calculate quantity to add based on mode."""
        # Check max position size
        current_value = position.quantity * price
        if current_value >= config.max_position_size:
            return Decimal("0")
        if config.mode == SnowballMode.FIXED_AMOUNT:
            add_value = config.fixed_add_amount or Decimal("100")
        elif config.mode == SnowballMode.PERCENTAGE:
            add_value = position.unrealized_pnl * (config.add_amount_pct / 100)
        elif config.mode == SnowballMode.COMPOUND:
            add_value = position.unrealized_pnl
        else:  # TRAILING
            add_value = position.unrealized_pnl * Decimal("0.3")  # Conservative
        # Ensure we don't exceed max position
        remaining = config.max_position_size - current_value
        add_value = min(add_value, remaining)
        if add_value < 10:  # Minimum $10
            return Decimal("0")
        return (add_value / price).quantize(Decimal("0.00001"), rounding=ROUND_DOWN)
    async def _close_position(
        self,
        position_id: str,
        close_price: Decimal,
        reason: str,
        live_mode: bool = False,
        user_api_key: str = None,
        user_api_secret: str = None,
    ):
        """Close a snowball position."""
        # get_binance_credentials already imported at module level
        position = self.positions.get(position_id)
        if not position:
            return
        config = self.configs.get(position.config_id)
        # Resolve API keys - user keys or system fallback
        api_key = user_api_key
        api_secret = user_api_secret
        if not api_key or not api_secret:
            creds = get_binance_credentials()
            api_key = creds["api_key"]
            api_secret = creds["api_secret"]
        # Execute real close trade if live mode and keys available
        actual_close_price = close_price
        if live_mode and api_key and api_secret:
            try:
                trading_service = BinanceTradingService(api_key, api_secret)
                result = await trading_service.place_order(
                    symbol=position.symbol,
                    side="SELL",
                    order_type="MARKET",
                    quantity=Decimal(str(position.quantity)),
                )
                if result.get("status") == "FILLED":
                    actual_close_price = Decimal(
                        str(result.get("avgPrice", close_price))
                    )
                    logger.info(
                        f"✅ LIVE Snowball Close: SELL {position.quantity} {position.symbol} @ {actual_close_price}"
                    )
                else:
                    logger.warning(f"⚠️ Snowball close order not filled: {result}")
            except Exception as e:
                logger.error(f"❌ Snowball close trade failed: {e}")
        position.status = "CLOSED"
        position.current_price = actual_close_price
        position.closed_at = time.time()
        final_pnl = (actual_close_price - position.avg_entry_price) * position.quantity
        self._add_event(
            position_id, "CLOSED", actual_close_price, position.quantity, final_pnl
        )
        logger.info(
            f"❄️ Snowball Closed ({reason}): {position.symbol} | PnL: ${final_pnl:.2f}"
        )
    def _add_event(
        self,
        position_id: str,
        event_type: str,
        price: Decimal,
        quantity: Decimal,
        pnl: Decimal = None,
    ):
        """Add event to history."""
        event = SnowballEvent(
            id=str(uuid.uuid4()),
            position_id=position_id,
            event_type=event_type,
            price=price,
            quantity=quantity,
            pnl=pnl,
            timestamp=time.time(),
        )
        if position_id not in self.events:
            self.events[position_id] = []
        self.events[position_id].append(event)
    def get_position_status(self, position_id: str) -> Dict:
        """Get status of a snowball position."""
        position = self.positions.get(position_id)
        if not position:
            return {"error": "Position not found"}
        config = self.configs.get(position.config_id)
        events = self.events.get(position_id, [])
        return {
            "position_id": position_id,
            "symbol": position.symbol,
            "status": position.status,
            "quantity": str(position.quantity),
            "avg_entry_price": str(position.avg_entry_price),
            "current_price": str(position.current_price),
            "unrealized_pnl": str(position.unrealized_pnl),
            "unrealized_pnl_pct": f"{position.unrealized_pnl_pct:.2f}%",
            "additions": position.additions,
            "max_adds": config.max_adds if config else 0,
            "total_invested": str(position.total_invested),
            "locked_profit": str(position.locked_profit),
            "highest_price": str(position.highest_price),
            "events_count": len(events),
        }
    def get_all_positions(self, user_id: Optional[int] = None) -> List[Dict]:
        """Get all snowball positions."""
        result = []
        for pos_id, position in self.positions.items():
            config = self.configs.get(position.config_id)
            if user_id is None or (config and config.user_id == user_id):
                result.append(self.get_position_status(pos_id))
        return result
    def pause_snowball(self, config_id: str) -> bool:
        """Pause a snowball configuration."""
        if config_id in self.status:
            self.status[config_id] = SnowballStatus.PAUSED
            logger.info(f"⏸️ Snowball Paused: {config_id}")
            return True
        return False
    def resume_snowball(self, config_id: str) -> bool:
        """Resume a paused snowball."""
        if config_id in self.status and self.status[config_id] == SnowballStatus.PAUSED:
            self.status[config_id] = SnowballStatus.ACTIVE
            logger.info(f"▶️ Snowball Resumed: {config_id}")
            return True
        return False
    def get_statistics(self) -> Dict:
        """Get overall snowball statistics."""
        active = sum(1 for p in self.positions.values() if p.status == "OPEN")
        closed = sum(1 for p in self.positions.values() if p.status == "CLOSED")
        total_pnl = sum(
            p.unrealized_pnl for p in self.positions.values() if p.status == "CLOSED"
        )
        total_additions = sum(p.additions for p in self.positions.values())
        return {
            "active_positions": active,
            "closed_positions": closed,
            "total_pnl": str(total_pnl),
            "total_additions": total_additions,
            "avg_additions_per_position": total_additions / max(len(self.positions), 1),
        }
# Singleton
_snowball_bot = None
def get_snowball_bot() -> PositionSnowball:
    """Automated docstring for get_snowball_bot."""
    global _snowball_bot
    if _snowball_bot is None:
        _snowball_bot = PositionSnowball()
    return _snowball_bot