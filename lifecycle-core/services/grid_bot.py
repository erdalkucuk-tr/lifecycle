"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         GRID TRADING BOT                                     ║
║                  Spot & Futures Grid Trading Engine                          ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Modes: Arithmetic, Geometric, Trailing Grid                                 ║
║  Markets: Spot, Futures (Long/Short)                                         ║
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

logger = logging.getLogger("grid-bot")

class GridMode(str, Enum):
    ARITHMETIC = "ARITHMETIC"  # Equal price gaps
    GEOMETRIC = "GEOMETRIC"    # Equal percentage gaps

class GridDirection(str, Enum):
    LONG = "LONG"       # Buy low, sell high (bullish)
    SHORT = "SHORT"     # Sell high, buy low (bearish)
    NEUTRAL = "NEUTRAL" # Both directions

class GridStatus(str, Enum):
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    STOPPED = "STOPPED"

class GridOrder(BaseModel):
    id: str
    grid_id: str
    price: Decimal
    quantity: Decimal
    side: Literal["BUY", "SELL"]
    status: Literal["PENDING", "FILLED", "CANCELLED"] = "PENDING"
    filled_at: Optional[float] = None

class GridConfig(BaseModel):
    id: str
    symbol: str
    upper_price: Decimal
    lower_price: Decimal
    grid_count: int
    total_investment: Decimal
    mode: GridMode = GridMode.ARITHMETIC
    direction: GridDirection = GridDirection.NEUTRAL
    leverage: int = 1  # 1 = Spot, >1 = Futures
    trailing_enabled: bool = False
    trailing_trigger_pct: Decimal = Decimal("2.0")  # Move grid when price moves 2%
    stop_loss_pct: Optional[Decimal] = None
    take_profit_pct: Optional[Decimal] = None

class GridBot:
    """
    Professional Grid Trading Bot with Spot & Futures support.
    """
    
    def __init__(self):
        self.active_grids: Dict[str, GridConfig] = {}
        self.grid_orders: Dict[str, List[GridOrder]] = {}
        self.grid_status: Dict[str, GridStatus] = {}
        self.pnl: Dict[str, Decimal] = {}
        
    def calculate_grid_prices(self, config: GridConfig) -> List[Decimal]:
        """Calculate grid price levels based on mode."""
        prices = []
        
        if config.mode == GridMode.ARITHMETIC:
            # Equal price gaps
            step = (config.upper_price - config.lower_price) / config.grid_count
            for i in range(config.grid_count + 1):
                prices.append(config.lower_price + (step * i))
                
        elif config.mode == GridMode.GEOMETRIC:
            # Equal percentage gaps
            ratio = (config.upper_price / config.lower_price) ** (Decimal(1) / config.grid_count)
            current = config.lower_price
            for i in range(config.grid_count + 1):
                prices.append(current)
                current *= ratio
                
        return sorted(prices)
    
    def calculate_order_quantity(self, config: GridConfig) -> Decimal:
        """Calculate quantity per grid level."""
        # Simple: divide total investment by grid count
        avg_price = (config.upper_price + config.lower_price) / 2
        quantity_per_grid = config.total_investment / config.grid_count / avg_price
        return quantity_per_grid.quantize(Decimal("0.00001"))
    
    async def create_grid(self, config: GridConfig) -> Dict:
        """Create a new grid bot instance."""
        grid_id = config.id or str(uuid.uuid4())
        config.id = grid_id
        
        # Calculate grid levels
        prices = self.calculate_grid_prices(config)
        quantity = self.calculate_order_quantity(config)
        
        # Create orders at each level
        orders = []
        for i, price in enumerate(prices):
            # Alternate BUY/SELL based on direction
            if config.direction == GridDirection.NEUTRAL:
                side = "BUY" if i < len(prices) // 2 else "SELL"
            elif config.direction == GridDirection.LONG:
                side = "BUY"
            else:
                side = "SELL"
                
            order = GridOrder(
                id=str(uuid.uuid4()),
                grid_id=grid_id,
                price=price,
                quantity=quantity,
                side=side
            )
            orders.append(order)
        
        self.active_grids[grid_id] = config
        self.grid_orders[grid_id] = orders
        self.grid_status[grid_id] = GridStatus.RUNNING
        self.pnl[grid_id] = Decimal("0")
        
        logger.info(f"📊 Grid Created: {config.symbol} | {config.grid_count} levels | ${config.total_investment}")
        
        return {
            "grid_id": grid_id,
            "symbol": config.symbol,
            "grid_count": config.grid_count,
            "price_range": f"{config.lower_price} - {config.upper_price}",
            "quantity_per_grid": str(quantity),
            "orders": len(orders),
            "status": GridStatus.RUNNING.value
        }
    
    async def process_price_update(self, symbol: str, current_price: Decimal):
        """Process price update and execute matching orders."""
        for grid_id, config in self.active_grids.items():
            if config.symbol != symbol:
                continue
            if self.grid_status[grid_id] != GridStatus.RUNNING:
                continue
                
            orders = self.grid_orders.get(grid_id, [])
            
            for order in orders:
                if order.status != "PENDING":
                    continue
                    
                # Check if order should be filled
                should_fill = False
                if order.side == "BUY" and current_price <= order.price:
                    should_fill = True
                elif order.side == "SELL" and current_price >= order.price:
                    should_fill = True
                    
                if should_fill:
                    order.status = "FILLED"
                    order.filled_at = time.time()
                    
                    # Calculate PnL for completed cycles
                    if order.side == "SELL":
                        profit = (current_price - order.price) * order.quantity
                        self.pnl[grid_id] += profit
                        
                    logger.info(f"📈 Grid Order Filled: {order.side} {order.quantity} @ {order.price}")
                    
                    # Create opposite order for continuous trading
                    new_side = "SELL" if order.side == "BUY" else "BUY"
                    new_order = GridOrder(
                        id=str(uuid.uuid4()),
                        grid_id=grid_id,
                        price=order.price,
                        quantity=order.quantity,
                        side=new_side
                    )
                    orders.append(new_order)
            
            # Trailing Grid Logic
            if config.trailing_enabled:
                await self._check_trailing_adjustment(grid_id, current_price)
    
    async def _check_trailing_adjustment(self, grid_id: str, current_price: Decimal):
        """Adjust grid range if price moves significantly."""
        config = self.active_grids[grid_id]
        mid_price = (config.upper_price + config.lower_price) / 2
        
        price_change_pct = abs((current_price - mid_price) / mid_price * 100)
        
        if price_change_pct >= config.trailing_trigger_pct:
            # Shift grid to center on current price
            range_size = config.upper_price - config.lower_price
            new_lower = current_price - (range_size / 2)
            new_upper = current_price + (range_size / 2)
            
            config.lower_price = new_lower
            config.upper_price = new_upper
            
            # Recalculate orders
            await self._regenerate_orders(grid_id)
            
            logger.info(f"🔄 Trailing Grid Adjusted: {config.symbol} new range {new_lower}-{new_upper}")
    
    async def _regenerate_orders(self, grid_id: str):
        """Regenerate grid orders after adjustment."""
        config = self.active_grids[grid_id]
        prices = self.calculate_grid_prices(config)
        quantity = self.calculate_order_quantity(config)
        
        # Cancel pending orders and create new ones
        new_orders = []
        for i, price in enumerate(prices):
            side = "BUY" if i < len(prices) // 2 else "SELL"
            order = GridOrder(
                id=str(uuid.uuid4()),
                grid_id=grid_id,
                price=price,
                quantity=quantity,
                side=side
            )
            new_orders.append(order)
            
        self.grid_orders[grid_id] = new_orders
    
    def get_grid_status(self, grid_id: str) -> Dict:
        """Get status of a specific grid."""
        if grid_id not in self.active_grids:
            return {"error": "Grid not found"}
            
        config = self.active_grids[grid_id]
        orders = self.grid_orders.get(grid_id, [])
        
        filled_orders = [o for o in orders if o.status == "FILLED"]
        pending_orders = [o for o in orders if o.status == "PENDING"]
        
        return {
            "grid_id": grid_id,
            "symbol": config.symbol,
            "status": self.grid_status[grid_id].value,
            "total_orders": len(orders),
            "filled_orders": len(filled_orders),
            "pending_orders": len(pending_orders),
            "realized_pnl": str(self.pnl.get(grid_id, Decimal("0"))),
            "price_range": f"{config.lower_price} - {config.upper_price}",
            "leverage": config.leverage
        }
    
    def stop_grid(self, grid_id: str) -> bool:
        """Stop a running grid."""
        if grid_id in self.grid_status:
            self.grid_status[grid_id] = GridStatus.STOPPED
            logger.info(f"🛑 Grid Stopped: {grid_id}")
            return True
        return False
    
    def get_all_grids(self) -> List[Dict]:
        """Get all active grids."""
        return [self.get_grid_status(gid) for gid in self.active_grids.keys()]

# Singleton
_grid_bot = None

def get_grid_bot() -> GridBot:
    global _grid_bot
    if _grid_bot is None:
        _grid_bot = GridBot()
    return _grid_bot
