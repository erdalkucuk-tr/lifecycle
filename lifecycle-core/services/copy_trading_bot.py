from typing import Dict
from typing import List
from typing import Optional
from decimal import Decimal
from pydantic import BaseModel
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         ADVANCED COPY TRADING BOT                            ║
║                  Follow Leaders with Smart Position Sizing                   ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features: Proportional Sizing, Selective Copy, Risk Limits                  ║
║  Modes: Mirror All, Selective Pairs, Inverse Copy                            ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import logging
import uuid
import time
import sys
import os
from datetime import datetime
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from enum import Enum
from internal.config import (
    COPY_TRADING_CONFIG,
    get_binance_credentials,
    REDIS_CHANNELS
)
# Copy trading defaults from central config
DEFAULT_MAX_POSITION_PCT = Decimal(str(COPY_TRADING_CONFIG["DEFAULT_MAX_POSITION_PCT"]))
DEFAULT_SIZE_MULTIPLIER = Decimal(str(COPY_TRADING_CONFIG["DEFAULT_SIZE_MULTIPLIER"]))
DEFAULT_MAX_DAILY_TRADES = COPY_TRADING_CONFIG["DEFAULT_MAX_DAILY_TRADES"]
DEFAULT_MAX_DRAWDOWN_PCT = Decimal(str(COPY_TRADING_CONFIG["DEFAULT_MAX_DRAWDOWN_PCT"]))
DEFAULT_DELAY_SECONDS = COPY_TRADING_CONFIG["DEFAULT_DELAY_SECONDS"]
logger = logging.getLogger("copy-trading")
class CopyMode(str, Enum):
    MIRROR_ALL = "MIRROR_ALL"  # Copy all trades
    SELECTIVE = "SELECTIVE"  # Only copy specific pairs
    INVERSE = "INVERSE"  # Do opposite of leader (contrarian)
class CopyStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    STOPPED = "STOPPED"
class LeaderStats(BaseModel):
    leader_id: int
    total_pnl_pct: Decimal
    win_rate: Decimal
    total_trades: int
    avg_trade_duration_hours: Decimal
    max_drawdown_pct: Decimal
    sharpe_ratio: Decimal
    followers_count: int
class CopyConfig(BaseModel):
    id: str
    follower_id: int
    leader_id: int
    allocated_amount: Decimal  # Total amount allocated for copying
    max_position_pct: Decimal = DEFAULT_MAX_POSITION_PCT  # Max 20% per position
    copy_mode: CopyMode = CopyMode.MIRROR_ALL
    allowed_pairs: List[str] = []  # For SELECTIVE mode
    blocked_pairs: List[str] = []  # Pairs to never copy
    size_multiplier: Decimal = DEFAULT_SIZE_MULTIPLIER  # 0.5 = half size, 2.0 = double
    max_daily_trades: int = DEFAULT_MAX_DAILY_TRADES
    copy_stop_loss: bool = True
    copy_take_profit: bool = True
    max_drawdown_pct: Decimal = (
        DEFAULT_MAX_DRAWDOWN_PCT  # Stop copying if drawdown exceeds
    )
    delay_seconds: int = (
        DEFAULT_DELAY_SECONDS  # Delay before copying (to avoid front-running)
    )
    # Live trading settings
    live_mode: bool = False  # Whether to execute real trades
    user_api_key: Optional[str] = None  # Encrypted API key for live trading
    user_api_secret: Optional[str] = None  # Encrypted API secret
class CopiedTrade(BaseModel):
    id: str
    config_id: str
    leader_trade_id: str
    symbol: str
    side: str
    entry_price: Decimal
    quantity: Decimal
    leader_quantity: Decimal
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None
    opened_at: float
    closed_at: Optional[float] = None
    exit_price: Optional[Decimal] = None
    pnl: Optional[Decimal] = None
    status: str = "OPEN"
class CopyTradingBot:
    """
    Advanced Copy Trading system with risk management and position sizing.
    """
    def __init__(self):
        self.configs: Dict[str, CopyConfig] = {}
        self.status: Dict[str, CopyStatus] = {}
        self.copied_trades: Dict[str, List[CopiedTrade]] = {}
        self.daily_trade_count: Dict[str, int] = {}
        self.current_drawdown: Dict[str, Decimal] = {}
        self.leader_stats: Dict[int, LeaderStats] = {}
    async def start_copying(self, config: CopyConfig) -> Dict:
        """Start following a leader."""
        config_id = config.id or str(uuid.uuid4())
        config.id = config_id
        self.configs[config_id] = config
        self.status[config_id] = CopyStatus.ACTIVE
        self.copied_trades[config_id] = []
        self.daily_trade_count[config_id] = 0
        self.current_drawdown[config_id] = Decimal("0")
        logger.info(
            f"👥 Copy Trading Started: Following leader {config.leader_id} with ${config.allocated_amount}"
        )
        return {
            "config_id": config_id,
            "leader_id": config.leader_id,
            "allocated_amount": str(config.allocated_amount),
            "copy_mode": config.copy_mode.value,
            "size_multiplier": str(config.size_multiplier),
            "status": CopyStatus.ACTIVE.value,
        }
    async def process_leader_trade(self, leader_id: int, trade: Dict):
        """Process a trade from a leader and copy if applicable."""
        for config_id, config in self.configs.items():
            if config.leader_id != leader_id:
                continue
            if self.status[config_id] != CopyStatus.ACTIVE:
                continue
            # Check daily limit
            if self.daily_trade_count.get(config_id, 0) >= config.max_daily_trades:
                logger.warning(f"Daily trade limit reached for copy config {config_id}")
                continue
            # Check drawdown limit
            if (
                self.current_drawdown.get(config_id, Decimal("0"))
                >= config.max_drawdown_pct
            ):
                logger.warning(
                    f"Drawdown limit reached, pausing copy config {config_id}"
                )
                self.status[config_id] = CopyStatus.PAUSED
                continue
            symbol = trade.get("symbol")
            # Check copy mode filters
            if config.copy_mode == CopyMode.SELECTIVE:
                if symbol not in config.allowed_pairs:
                    continue
            if symbol in config.blocked_pairs:
                continue
            # Apply delay if configured
            if config.delay_seconds > 0:
                await asyncio.sleep(config.delay_seconds)
            # Calculate position size
            size = await self._calculate_position_size(config, trade)
            if size <= 0:
                continue
            # Determine side (normal or inverse)
            side = trade.get("side", "BUY")
            if config.copy_mode == CopyMode.INVERSE:
                side = "SELL" if side == "BUY" else "BUY"
            # Create copied trade
            copied = CopiedTrade(
                id=str(uuid.uuid4()),
                config_id=config_id,
                leader_trade_id=trade.get("id", "unknown"),
                symbol=symbol,
                side=side,
                entry_price=Decimal(str(trade.get("price", 0))),
                quantity=size,
                leader_quantity=Decimal(str(trade.get("quantity", 0))),
                stop_loss=(
                    Decimal(str(trade["stop_loss"]))
                    if config.copy_stop_loss and trade.get("stop_loss")
                    else None
                ),
                take_profit=(
                    Decimal(str(trade["take_profit"]))
                    if config.copy_take_profit and trade.get("take_profit")
                    else None
                ),
                opened_at=time.time(),
            )
            # Resolve API keys - user keys or system fallback
            api_key = config.user_api_key
            api_secret = config.user_api_secret
            if not api_key or not api_secret:
                creds = get_binance_credentials()
                api_key = creds["api_key"]
                api_secret = creds["api_secret"]
            # Execute real trade if live mode and keys available
            if config.live_mode and api_key and api_secret:
                try:
                    trading_service = BinanceTradingService(api_key, api_secret)
                    result = await trading_service.place_order( # TODO: Add stop_loss parameter
                        symbol=symbol,
                        side=side,
                        order_type="MARKET",
                        quantity=Decimal(str(size)),
                    )
                    if result.get("status") == "FILLED":
                        actual_price = Decimal(
                            str(result.get("avgPrice", trade.get("price", 0)))
                        )
                        actual_qty = Decimal(str(result.get("executedQty", size)))
                        copied.entry_price = actual_price
                        copied.quantity = actual_qty
                        logger.info(
                            f"✅ LIVE Copy Trade: {side} {actual_qty} {symbol} @ {actual_price}"
                        )
                    else:
                        logger.warning(f"⚠️ Copy trade order not filled: {result}")
                        return
                except Exception as e:
                    logger.error(f"❌ Copy trade failed: {e}")
                    return
            self.copied_trades[config_id].append(copied)
            self.daily_trade_count[config_id] = (
                self.daily_trade_count.get(config_id, 0) + 1
            )
            logger.info(
                f"📋 Copied Trade: {side} {size} {symbol} @ {copied.entry_price} (Leader: {leader_id})"
            )
    async def _calculate_position_size(
        self, config: CopyConfig, trade: Dict
    ) -> Decimal:
        """Calculate position size based on config and current allocation."""
        leader_position_value = Decimal(str(trade.get("quantity", 0))) * Decimal(
            str(trade.get("price", 0))
        )
        # Proportional sizing based on allocated amount
        # If leader has 10x our budget, we trade 1/10 of their size # TODO: Extract Magic Number to Constant
        leader_portfolio = Decimal(
            str(trade.get("leader_portfolio_value", 100000)) # TODO: Extract Magic Number to Constant
        )  # Assumed
        proportion = config.allocated_amount / leader_portfolio
        # Apply multiplier
        size_value = leader_position_value * proportion * config.size_multiplier
        # Apply max position limit
        max_position_value = config.allocated_amount * (config.max_position_pct / 100)
        size_value = min(size_value, max_position_value)
        # Convert to quantity
        price = Decimal(str(trade.get("price", 1)))
        quantity = size_value / price
        return quantity.quantize(Decimal("0.00001"))
    async def process_leader_close(
        self, leader_id: int, trade_id: str, exit_price: Decimal
    ):
        """Process when a leader closes a trade."""
        for config_id, trades in self.copied_trades.items():
            for trade in trades:
                if trade.leader_trade_id == trade_id and trade.status == "OPEN":
                    trade.status = "CLOSED"
                    trade.exit_price = exit_price
                    trade.closed_at = time.time()
                    # Calculate PnL
                    if trade.side == "BUY":
                        trade.pnl = (exit_price - trade.entry_price) * trade.quantity
                    else:
                        trade.pnl = (trade.entry_price - exit_price) * trade.quantity
                    # Update drawdown
                    if trade.pnl < 0:
                        config = self.configs[config_id]
                        loss_pct = abs(trade.pnl) / config.allocated_amount * 100
                        self.current_drawdown[config_id] += loss_pct
                    logger.info(
                        f"📋 Copied Trade Closed: {trade.symbol} | PnL: ${trade.pnl:.2f}"
                    )
    def get_copy_status(self, config_id: str) -> Dict:
        """Get status of a copy configuration."""
        config = self.configs.get(config_id)
        if not config:
            return {"error": "Config not found"}
        trades = self.copied_trades.get(config_id, [])
        open_trades = [t for t in trades if t.status == "OPEN"]
        closed_trades = [t for t in trades if t.status == "CLOSED"]
        total_pnl = sum(t.pnl or Decimal("0") for t in closed_trades)
        return {
            "config_id": config_id,
            "leader_id": config.leader_id,
            "status": self.status[config_id].value,
            "allocated_amount": str(config.allocated_amount),
            "open_trades": len(open_trades),
            "closed_trades": len(closed_trades),
            "total_pnl": str(total_pnl),
            "current_drawdown_pct": str(
                self.current_drawdown.get(config_id, Decimal("0"))
            ),
            "daily_trades_used": self.daily_trade_count.get(config_id, 0),
            "copy_mode": config.copy_mode.value,
        }
    def update_leader_stats(self, leader_id: int, stats: LeaderStats):
        """Update cached leader statistics."""
        self.leader_stats[leader_id] = stats
    def get_top_leaders(self, limit: int = 10) -> List[Dict]:
        """Get top performing leaders."""
        sorted_leaders = sorted(
            self.leader_stats.values(), key=lambda x: x.total_pnl_pct, reverse=True
        )
        return [
            {
                "leader_id": l.leader_id,
                "total_pnl_pct": str(l.total_pnl_pct),
                "win_rate": str(l.win_rate),
                "total_trades": l.total_trades,
                "followers_count": l.followers_count,
                "sharpe_ratio": str(l.sharpe_ratio),
            }
            for l in sorted_leaders[:limit]
        ]
    async def sync_leader_trades(self, config_id: str):
        """Fetch and process leader's recent trades."""
        config = self.configs.get(config_id)
        if not config:
            return
        if self.status.get(config_id) != CopyStatus.ACTIVE:
            return
        try:
            # Fetch leader's recent trades from database
            async with get_db_context() as db:
                # Get leader's recent trades (last 5 minutes) # TODO: Extract Magic Number to Constant
                from datetime import datetime, timedelta
                cutoff = datetime.utcnow() - timedelta(minutes=5) # TODO: Extract Magic Number to Constant
                stmt = (
                    select(TradeHistoryTable) # TODO: Add stop_loss parameter
                    .where(
                        TradeHistoryTable.user_id == config.leader_id,
                        TradeHistoryTable.created_at >= cutoff,
                    )
                    .order_by(desc(TradeHistoryTable.created_at))
                    .limit(10)
                )
                result = await db.execute(stmt)
                leader_trades = result.scalars().all()
                # Get already copied trade IDs
                copied_ids = {
                    t.leader_trade_id for t in self.copied_trades.get(config_id, [])
                }
                for trade in leader_trades:
                    trade_id = str(trade.id)
                    # Skip already copied
                    if trade_id in copied_ids:
                        continue
                    # Process as new trade
                    trade_dict = {
                        "id": trade_id,
                        "symbol": trade.symbol,
                        "side": trade.side,
                        "price": (
                            Decimal(str(trade.entry_price)) if trade.entry_price else 0
                        ),
                        "quantity": (
                            Decimal(str(trade.quantity)) if trade.quantity else 0
                        ),
                        "stop_loss": (
                            Decimal(str(trade.stop_loss)) if trade.stop_loss else None
                        ),
                        "take_profit": (
                            Decimal(str(trade.take_profit))
                            if trade.take_profit
                            else None # TODO: Extract Magic Number to Constant
                        ),
                        "leader_portfolio_value": 100000,  # Placeholder # TODO: Extract Magic Number to Constant
                    }
                    await self.process_leader_trade(config.leader_id, trade_dict)
        except Exception as e:
            logger.error(f"Failed to sync leader trades for config {config_id}: {e}")
    def stop_copying(self, config_id: str) -> bool:
        """Stop a copy configuration."""
        if config_id in self.status:
            self.status[config_id] = CopyStatus.STOPPED
            logger.info(f"🛑 Copy Trading Stopped: {config_id}")
            return True
        return False
# Singleton
_copy_bot = None
def get_copy_trading_bot() -> CopyTradingBot:
    """Automated docstring for get_copy_trading_bot."""
    global _copy_bot
    if _copy_bot is None:
        _copy_bot = CopyTradingBot()
    return _copy_bot