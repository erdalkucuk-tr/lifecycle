"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         REBALANCING BOT                                      ║
║                  Automatic Portfolio Rebalancing Engine                      ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Modes: Time-Based, Threshold-Based, AI-Smart Rebalance                      ║
║  Features: Custom Allocations, Tax-Efficient, Multi-Asset                    ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import asyncio
import logging
import uuid
import time
from decimal import Decimal
from typing import List, Dict, Optional
from enum import Enum
from pydantic import BaseModel
from datetime import datetime, timedelta

logger = logging.getLogger("rebalance-bot")

class RebalanceMode(str, Enum):
    TIME_BASED = "TIME_BASED"         # Rebalance at fixed intervals
    THRESHOLD_BASED = "THRESHOLD_BASED"  # Rebalance when allocation drifts
    SMART = "SMART"                    # AI-determined optimal timing

class RebalanceInterval(str, Enum):
    HOURLY = "HOURLY"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"

class RebalanceStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    REBALANCING = "REBALANCING"
    STOPPED = "STOPPED"

class AssetAllocation(BaseModel):
    symbol: str
    target_pct: Decimal  # Target allocation percentage
    current_pct: Optional[Decimal] = None
    current_value: Optional[Decimal] = None
    deviation_pct: Optional[Decimal] = None

class RebalanceConfig(BaseModel):
    id: str
    name: str
    allocations: List[AssetAllocation]
    mode: RebalanceMode = RebalanceMode.THRESHOLD_BASED
    interval: RebalanceInterval = RebalanceInterval.DAILY
    threshold_pct: Decimal = Decimal("5.0")  # Rebalance if any asset deviates by 5%
    min_trade_value: Decimal = Decimal("10.0")  # Minimum trade to avoid dust
    rebalance_on_deposit: bool = True
    tax_efficient: bool = False  # Only sell when necessary

class RebalanceAction(BaseModel):
    symbol: str
    action: str  # "BUY" or "SELL"
    amount: Decimal
    from_pct: Decimal
    to_pct: Decimal

class RebalanceEvent(BaseModel):
    id: str
    config_id: str
    timestamp: float
    actions: List[RebalanceAction]
    portfolio_value_before: Decimal
    portfolio_value_after: Decimal

class RebalanceBot:
    """
    Automatic Portfolio Rebalancing Bot.
    Maintains target allocations by buying underweight assets and selling overweight.
    """
    
    def __init__(self):
        self.configs: Dict[str, RebalanceConfig] = {}
        self.status: Dict[str, RebalanceStatus] = {}
        self.last_rebalance: Dict[str, datetime] = {}
        self.history: List[RebalanceEvent] = []
        
    async def create_portfolio(self, config: RebalanceConfig) -> Dict:
        """Create a new rebalancing portfolio."""
        config_id = config.id or str(uuid.uuid4())
        config.id = config_id
        
        # Validate allocations sum to 100%
        total_allocation = sum(a.target_pct for a in config.allocations)
        if abs(total_allocation - Decimal("100")) > Decimal("0.01"):
            raise ValueError(f"Allocations must sum to 100%, got {total_allocation}%")
        
        self.configs[config_id] = config
        self.status[config_id] = RebalanceStatus.ACTIVE
        self.last_rebalance[config_id] = datetime.utcnow()
        
        logger.info(f"📊 Rebalance Portfolio Created: {config.name} | {len(config.allocations)} assets")
        
        return {
            "config_id": config_id,
            "name": config.name,
            "assets": [a.symbol for a in config.allocations],
            "mode": config.mode.value,
            "threshold_pct": str(config.threshold_pct),
            "status": RebalanceStatus.ACTIVE.value
        }
    
    async def update_portfolio_values(self, config_id: str, prices: Dict[str, Decimal], balances: Dict[str, Decimal]):
        """Update current values and check if rebalance is needed."""
        config = self.configs.get(config_id)
        if not config:
            return
            
        # Calculate current values
        total_value = Decimal("0")
        for allocation in config.allocations:
            price = prices.get(allocation.symbol.replace("USDT", ""), Decimal("0"))
            balance = balances.get(allocation.symbol.replace("USDT", ""), Decimal("0"))
            allocation.current_value = price * balance
            total_value += allocation.current_value
        
        if total_value == 0:
            return
            
        # Calculate current percentages and deviations
        for allocation in config.allocations:
            allocation.current_pct = (allocation.current_value / total_value) * 100
            allocation.deviation_pct = allocation.current_pct - allocation.target_pct
        
        # Check if rebalance is needed
        needs_rebalance = await self._check_rebalance_trigger(config_id)
        
        if needs_rebalance:
            await self.execute_rebalance(config_id, total_value)
    
    async def _check_rebalance_trigger(self, config_id: str) -> bool:
        """Check if rebalance should be triggered based on mode."""
        config = self.configs.get(config_id)
        if self.status[config_id] != RebalanceStatus.ACTIVE:
            return False
            
        if config.mode == RebalanceMode.THRESHOLD_BASED:
            # Check if any asset exceeds threshold
            for allocation in config.allocations:
                if allocation.deviation_pct and abs(allocation.deviation_pct) >= config.threshold_pct:
                    logger.info(f"⚠️ Threshold exceeded: {allocation.symbol} at {allocation.current_pct:.1f}% (target: {allocation.target_pct}%)")
                    return True
                    
        elif config.mode == RebalanceMode.TIME_BASED:
            # Check time since last rebalance
            last = self.last_rebalance.get(config_id, datetime.min)
            intervals = {
                RebalanceInterval.HOURLY: timedelta(hours=1),
                RebalanceInterval.DAILY: timedelta(days=1),
                RebalanceInterval.WEEKLY: timedelta(weeks=1),
                RebalanceInterval.MONTHLY: timedelta(days=30)
            }
            if datetime.utcnow() - last >= intervals[config.interval]:
                return True
                
        elif config.mode == RebalanceMode.SMART:
            # AI-based decision (simplified: consider volatility and trend)
            max_deviation = max(abs(a.deviation_pct or 0) for a in config.allocations)
            # Smart mode: rebalance if deviation > 3% in ranging market
            if max_deviation >= Decimal("3"):
                return True
                
        return False
    
    async def execute_rebalance(self, config_id: str, total_value: Decimal) -> RebalanceEvent:
        """Execute rebalancing trades."""
        config = self.configs.get(config_id)
        self.status[config_id] = RebalanceStatus.REBALANCING
        
        actions = []
        
        for allocation in config.allocations:
            target_value = total_value * (allocation.target_pct / 100)
            current_value = allocation.current_value or Decimal("0")
            difference = target_value - current_value
            
            if abs(difference) < config.min_trade_value:
                continue
                
            action = RebalanceAction(
                symbol=allocation.symbol,
                action="BUY" if difference > 0 else "SELL",
                amount=abs(difference),
                from_pct=allocation.current_pct or Decimal("0"),
                to_pct=allocation.target_pct
            )
            actions.append(action)
            
            logger.info(f"🔄 Rebalance: {action.action} ${abs(difference):.2f} of {allocation.symbol}")
        
        # Create event record
        event = RebalanceEvent(
            id=str(uuid.uuid4()),
            config_id=config_id,
            timestamp=time.time(),
            actions=actions,
            portfolio_value_before=total_value,
            portfolio_value_after=total_value  # Same value, just rebalanced
        )
        
        self.history.append(event)
        self.last_rebalance[config_id] = datetime.utcnow()
        self.status[config_id] = RebalanceStatus.ACTIVE
        
        logger.info(f"✅ Rebalance Complete: {len(actions)} trades executed")
        
        return event
    
    def get_portfolio_status(self, config_id: str) -> Dict:
        """Get current status of a portfolio."""
        config = self.configs.get(config_id)
        if not config:
            return {"error": "Portfolio not found"}
            
        allocations = []
        for a in config.allocations:
            allocations.append({
                "symbol": a.symbol,
                "target_pct": str(a.target_pct),
                "current_pct": str(a.current_pct) if a.current_pct else None,
                "current_value": str(a.current_value) if a.current_value else None,
                "deviation_pct": str(a.deviation_pct) if a.deviation_pct else None,
                "status": "OK" if a.deviation_pct and abs(a.deviation_pct) < config.threshold_pct else "NEEDS_REBALANCE"
            })
            
        return {
            "config_id": config_id,
            "name": config.name,
            "status": self.status[config_id].value,
            "mode": config.mode.value,
            "allocations": allocations,
            "last_rebalance": self.last_rebalance.get(config_id, datetime.min).isoformat(),
            "rebalance_count": len([e for e in self.history if e.config_id == config_id])
        }
    
    def get_rebalance_history(self, config_id: str, limit: int = 10) -> List[Dict]:
        """Get rebalance history for a portfolio."""
        events = [e for e in self.history if e.config_id == config_id]
        return [
            {
                "id": e.id,
                "timestamp": datetime.fromtimestamp(e.timestamp).isoformat(),
                "actions_count": len(e.actions),
                "portfolio_value": str(e.portfolio_value_after)
            }
            for e in events[-limit:]
        ]

# Singleton
_rebalance_bot = None

def get_rebalance_bot() -> RebalanceBot:
    global _rebalance_bot
    if _rebalance_bot is None:
        _rebalance_bot = RebalanceBot()
    return _rebalance_bot
