"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         DCA (Dollar Cost Averaging) BOT                      ║
║                  Spot & Futures DCA with Martingale Support                  ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Strategies: Standard DCA, Martingale, Anti-Martingale                       ║
║  Features: Auto Take-Profit, Trailing TP, Safety Orders                      ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import logging
import uuid
import time
from decimal import Decimal
from typing import List, Dict, Optional, Literal
from enum import Enum
from pydantic import BaseModel
from datetime import datetime, timedelta

logger = logging.getLogger("dca-bot")

class DCAStrategy(str, Enum):
    STANDARD = "STANDARD"           # Fixed amount each interval
    MARTINGALE = "MARTINGALE"       # Double on loss
    ANTI_MARTINGALE = "ANTI_MARTINGALE"  # Double on win
    SMART_DCA = "SMART_DCA"         # More on dips, less on pumps

class DCAInterval(str, Enum):
    HOURLY = "HOURLY"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    ON_DROP = "ON_DROP"  # Buy only when price drops X%

class DCAStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    STOPPED = "STOPPED"

class DCAOrder(BaseModel):
    id: str
    dca_id: str
    amount: Decimal
    price: Decimal
    quantity: Decimal
    order_type: Literal["BASE", "SAFETY"]  # Base order vs safety order (on dip)
    executed_at: float

class DCAConfig(BaseModel):
    id: str
    symbol: str
    base_order_size: Decimal          # Initial order size
    safety_order_size: Decimal        # Size for averaging down
    safety_order_count: int = 5       # Max safety orders
    safety_order_step_pct: Decimal = Decimal("2.0")  # Drop % to trigger safety order
    safety_order_volume_scale: Decimal = Decimal("1.5")  # Multiply safety order size
    safety_order_step_scale: Decimal = Decimal("1.2")    # Increase step between orders
    take_profit_pct: Decimal = Decimal("3.0")
    trailing_tp_enabled: bool = False
    trailing_tp_deviation: Decimal = Decimal("0.5")  # Trail by 0.5%
    stop_loss_pct: Optional[Decimal] = None
    strategy: DCAStrategy = DCAStrategy.STANDARD
    interval: DCAInterval = DCAInterval.DAILY
    max_active_deals: int = 1
    leverage: int = 1  # 1 = Spot

class DCADeal(BaseModel):
    id: str
    config_id: str
    symbol: str
    status: DCAStatus = DCAStatus.ACTIVE
    entry_price: Decimal
    average_price: Decimal
    total_quantity: Decimal
    total_cost: Decimal
    current_price: Optional[Decimal] = None
    unrealized_pnl: Decimal = Decimal("0")
    realized_pnl: Decimal = Decimal("0")
    safety_orders_used: int = 0
    orders: List[DCAOrder] = []
    take_profit_price: Optional[Decimal] = None
    stop_loss_price: Optional[Decimal] = None
    started_at: float
    closed_at: Optional[float] = None

class DCABot:
    """
    Professional DCA Bot with multiple strategies and safety orders.
    """
    
    def __init__(self):
        self.configs: Dict[str, DCAConfig] = {}
        self.active_deals: Dict[str, DCADeal] = {}
        self.deal_history: List[DCADeal] = []
        
    async def create_dca(self, config: DCAConfig) -> Dict:
        """Create a new DCA bot configuration."""
        config_id = config.id or str(uuid.uuid4())
        config.id = config_id
        
        self.configs[config_id] = config
        
        logger.info(f"📈 DCA Created: {config.symbol} | Strategy: {config.strategy.value}")
        
        return {
            "config_id": config_id,
            "symbol": config.symbol,
            "strategy": config.strategy.value,
            "base_order": str(config.base_order_size),
            "safety_orders": config.safety_order_count,
            "take_profit_pct": str(config.take_profit_pct),
            "interval": config.interval.value
        }
    
    async def start_deal(self, config_id: str, current_price: Decimal) -> DCADeal:
        """Start a new DCA deal (buy initial position)."""
        config = self.configs.get(config_id)
        if not config:
            raise ValueError(f"Config {config_id} not found")
            
        deal_id = str(uuid.uuid4())
        quantity = config.base_order_size / current_price
        
        # Calculate TP/SL prices
        tp_price = current_price * (1 + config.take_profit_pct / 100)
        sl_price = None
        if config.stop_loss_pct:
            sl_price = current_price * (1 - config.stop_loss_pct / 100)
        
        # Create base order
        base_order = DCAOrder(
            id=str(uuid.uuid4()),
            dca_id=deal_id,
            amount=config.base_order_size,
            price=current_price,
            quantity=quantity,
            order_type="BASE",
            executed_at=time.time()
        )
        
        deal = DCADeal(
            id=deal_id,
            config_id=config_id,
            symbol=config.symbol,
            entry_price=current_price,
            average_price=current_price,
            total_quantity=quantity,
            total_cost=config.base_order_size,
            take_profit_price=tp_price,
            stop_loss_price=sl_price,
            orders=[base_order],
            started_at=time.time()
        )
        
        self.active_deals[deal_id] = deal
        
        logger.info(f"🚀 DCA Deal Started: {config.symbol} @ {current_price} | TP: {tp_price}")
        
        return deal
    
    async def process_price_update(self, symbol: str, current_price: Decimal):
        """Process price update for all active deals."""
        for deal_id, deal in list(self.active_deals.items()):
            if deal.symbol != symbol or deal.status != DCAStatus.ACTIVE:
                continue
                
            deal.current_price = current_price
            config = self.configs.get(deal.config_id)
            if not config:
                continue
            
            # Calculate unrealized PnL
            deal.unrealized_pnl = (current_price - deal.average_price) * deal.total_quantity
            
            # Check Take Profit
            if deal.take_profit_price and current_price >= deal.take_profit_price:
                await self._close_deal(deal_id, current_price, "TAKE_PROFIT")
                continue
                
            # Check Stop Loss
            if deal.stop_loss_price and current_price <= deal.stop_loss_price:
                await self._close_deal(deal_id, current_price, "STOP_LOSS")
                continue
            
            # Check for Safety Order trigger
            await self._check_safety_order(deal_id, current_price)
            
            # Trailing Take Profit
            if config.trailing_tp_enabled and current_price > deal.entry_price:
                await self._update_trailing_tp(deal_id, current_price)
    
    async def _check_safety_order(self, deal_id: str, current_price: Decimal):
        """Check if safety order should be triggered."""
        deal = self.active_deals.get(deal_id)
        config = self.configs.get(deal.config_id)
        
        if deal.safety_orders_used >= config.safety_order_count:
            return
        
        # Calculate required drop for next safety order
        step_scale = config.safety_order_step_scale ** deal.safety_orders_used
        required_drop_pct = config.safety_order_step_pct * step_scale
        trigger_price = deal.entry_price * (1 - required_drop_pct / 100)
        
        if current_price <= trigger_price:
            # Execute safety order
            volume_scale = config.safety_order_volume_scale ** deal.safety_orders_used
            order_size = config.safety_order_size * volume_scale
            quantity = order_size / current_price
            
            # Apply strategy multiplier
            if config.strategy == DCAStrategy.MARTINGALE:
                order_size *= 2  # Double on loss
                quantity = order_size / current_price
            
            safety_order = DCAOrder(
                id=str(uuid.uuid4()),
                dca_id=deal_id,
                amount=order_size,
                price=current_price,
                quantity=quantity,
                order_type="SAFETY",
                executed_at=time.time()
            )
            
            deal.orders.append(safety_order)
            deal.total_quantity += quantity
            deal.total_cost += order_size
            deal.average_price = deal.total_cost / deal.total_quantity
            deal.safety_orders_used += 1
            
            # Recalculate TP based on new average
            deal.take_profit_price = deal.average_price * (1 + config.take_profit_pct / 100)
            
            logger.info(f"🔻 Safety Order #{deal.safety_orders_used}: {deal.symbol} @ {current_price} | New Avg: {deal.average_price}")
    
    async def _update_trailing_tp(self, deal_id: str, current_price: Decimal):
        """Update trailing take profit."""
        deal = self.active_deals.get(deal_id)
        config = self.configs.get(deal.config_id)
        
        # New TP should trail below current price by deviation %
        new_tp = current_price * (1 - config.trailing_tp_deviation / 100)
        
        if new_tp > deal.take_profit_price:
            deal.take_profit_price = new_tp
            logger.debug(f"Trailing TP Updated: {deal.symbol} -> {new_tp}")
    
    async def _close_deal(self, deal_id: str, close_price: Decimal, reason: str):
        """Close a deal and calculate final PnL."""
        deal = self.active_deals.get(deal_id)
        if not deal:
            return
            
        deal.realized_pnl = (close_price - deal.average_price) * deal.total_quantity
        deal.status = DCAStatus.COMPLETED
        deal.closed_at = time.time()
        
        # Move to history
        self.deal_history.append(deal)
        del self.active_deals[deal_id]
        
        pnl_pct = (deal.realized_pnl / deal.total_cost * 100)
        logger.info(f"✅ Deal Closed ({reason}): {deal.symbol} | PnL: ${deal.realized_pnl:.2f} ({pnl_pct:.2f}%)")
    
    def get_deal_status(self, deal_id: str) -> Dict:
        """Get status of a specific deal."""
        deal = self.active_deals.get(deal_id)
        if not deal:
            return {"error": "Deal not found"}
            
        return {
            "deal_id": deal.id,
            "symbol": deal.symbol,
            "status": deal.status.value,
            "entry_price": str(deal.entry_price),
            "average_price": str(deal.average_price),
            "current_price": str(deal.current_price) if deal.current_price else None,
            "total_quantity": str(deal.total_quantity),
            "total_cost": str(deal.total_cost),
            "unrealized_pnl": str(deal.unrealized_pnl),
            "safety_orders_used": deal.safety_orders_used,
            "take_profit_price": str(deal.take_profit_price),
            "order_count": len(deal.orders)
        }
    
    def get_all_deals(self) -> List[Dict]:
        """Get all active deals."""
        return [self.get_deal_status(did) for did in self.active_deals.keys()]
    
    def get_statistics(self) -> Dict:
        """Get overall DCA statistics."""
        total_profit = sum(d.realized_pnl for d in self.deal_history)
        winning_deals = [d for d in self.deal_history if d.realized_pnl > 0]
        
        return {
            "active_deals": len(self.active_deals),
            "completed_deals": len(self.deal_history),
            "total_profit": str(total_profit),
            "win_rate": len(winning_deals) / len(self.deal_history) * 100 if self.deal_history else 0,
            "average_profit_per_deal": str(total_profit / len(self.deal_history)) if self.deal_history else "0"
        }

# Singleton
_dca_bot = None

def get_dca_bot() -> DCABot:
    global _dca_bot
    if _dca_bot is None:
        _dca_bot = DCABot()
    return _dca_bot
