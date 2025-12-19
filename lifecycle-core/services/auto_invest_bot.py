"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         AUTO-INVEST BOT                                      ║
║                  Recurring Investment with Smart Accumulation                ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features: Scheduled Buys, Dip Buying, Yield Integration                     ║
║  Intervals: Hourly, Daily, Weekly, Monthly                                   ║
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

logger = logging.getLogger("auto-invest")

class InvestInterval(str, Enum):
    HOURLY = "HOURLY"
    EVERY_4_HOURS = "EVERY_4_HOURS"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    BI_WEEKLY = "BI_WEEKLY"
    MONTHLY = "MONTHLY"

class InvestStrategy(str, Enum):
    FIXED = "FIXED"           # Same amount every interval
    SMART_DIP = "SMART_DIP"   # Buy more on dips
    LIMIT_ORDER = "LIMIT_ORDER"  # Only buy at or below limit price

class InvestStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"

class InvestPlan(BaseModel):
    id: str
    name: str
    symbol: str
    amount_per_interval: Decimal
    interval: InvestInterval = InvestInterval.DAILY
    strategy: InvestStrategy = InvestStrategy.FIXED
    limit_price: Optional[Decimal] = None  # For LIMIT_ORDER strategy
    dip_threshold_pct: Decimal = Decimal("5.0")  # For SMART_DIP: buy extra on 5% dip
    dip_multiplier: Decimal = Decimal("2.0")     # Buy 2x on dip
    total_budget: Optional[Decimal] = None       # Stop after spending this much
    end_date: Optional[datetime] = None          # Stop at this date
    stake_after_buy: bool = False                # Auto-stake purchased coins
    stake_product: Optional[str] = None          # e.g., "FLEXIBLE", "LOCKED_30"

class InvestExecution(BaseModel):
    id: str
    plan_id: str
    symbol: str
    amount: Decimal
    price: Decimal
    quantity: Decimal
    executed_at: float
    is_dip_buy: bool = False
    staked: bool = False

class AutoInvestBot:
    """
    Automated Recurring Investment Bot with smart accumulation features.
    """
    
    def __init__(self):
        self.plans: Dict[str, InvestPlan] = {}
        self.status: Dict[str, InvestStatus] = {}
        self.executions: Dict[str, List[InvestExecution]] = {}
        self.next_execution: Dict[str, datetime] = {}
        self.total_invested: Dict[str, Decimal] = {}
        self.total_quantity: Dict[str, Decimal] = {}
        self.reference_prices: Dict[str, Decimal] = {}  # For dip detection
        
    async def create_plan(self, plan: InvestPlan) -> Dict:
        """Create a new auto-invest plan."""
        plan_id = plan.id or str(uuid.uuid4())
        plan.id = plan_id
        
        self.plans[plan_id] = plan
        self.status[plan_id] = InvestStatus.ACTIVE
        self.executions[plan_id] = []
        self.total_invested[plan_id] = Decimal("0")
        self.total_quantity[plan_id] = Decimal("0")
        self._schedule_next_execution(plan_id)
        
        logger.info(f"💰 Auto-Invest Plan Created: {plan.name} | {plan.symbol} | ${plan.amount_per_interval}/{plan.interval.value}")
        
        return {
            "plan_id": plan_id,
            "name": plan.name,
            "symbol": plan.symbol,
            "amount": str(plan.amount_per_interval),
            "interval": plan.interval.value,
            "strategy": plan.strategy.value,
            "next_execution": self.next_execution[plan_id].isoformat()
        }
    
    def _schedule_next_execution(self, plan_id: str):
        """Schedule the next execution time."""
        plan = self.plans[plan_id]
        intervals = {
            InvestInterval.HOURLY: timedelta(hours=1),
            InvestInterval.EVERY_4_HOURS: timedelta(hours=4),
            InvestInterval.DAILY: timedelta(days=1),
            InvestInterval.WEEKLY: timedelta(weeks=1),
            InvestInterval.BI_WEEKLY: timedelta(weeks=2),
            InvestInterval.MONTHLY: timedelta(days=30)
        }
        self.next_execution[plan_id] = datetime.utcnow() + intervals[plan.interval]
    
    async def check_and_execute(self, current_prices: Dict[str, Decimal]):
        """Check all plans and execute if due."""
        now = datetime.utcnow()
        
        for plan_id, plan in self.plans.items():
            if self.status[plan_id] != InvestStatus.ACTIVE:
                continue
                
            # Check if budget exhausted
            if plan.total_budget and self.total_invested[plan_id] >= plan.total_budget:
                self.status[plan_id] = InvestStatus.COMPLETED
                logger.info(f"✅ Plan Completed (Budget): {plan.name}")
                continue
                
            # Check if end date passed
            if plan.end_date and now >= plan.end_date:
                self.status[plan_id] = InvestStatus.COMPLETED
                logger.info(f"✅ Plan Completed (End Date): {plan.name}")
                continue
                
            # Check if execution is due
            if now >= self.next_execution.get(plan_id, datetime.min):
                base_symbol = plan.symbol.replace("USDT", "")
                current_price = current_prices.get(base_symbol, Decimal("0"))
                
                if current_price > 0:
                    await self._execute_buy(plan_id, current_price)
    
    async def _execute_buy(self, plan_id: str, current_price: Decimal):
        """Execute a scheduled buy."""
        plan = self.plans[plan_id]
        amount = plan.amount_per_interval
        is_dip_buy = False
        
        # Strategy-specific logic
        if plan.strategy == InvestStrategy.LIMIT_ORDER:
            if plan.limit_price and current_price > plan.limit_price:
                logger.debug(f"Skipping buy: price {current_price} above limit {plan.limit_price}")
                self._schedule_next_execution(plan_id)
                return
                
        elif plan.strategy == InvestStrategy.SMART_DIP:
            ref_price = self.reference_prices.get(plan_id, current_price)
            price_change_pct = ((current_price - ref_price) / ref_price) * 100
            
            if price_change_pct <= -plan.dip_threshold_pct:
                # It's a dip! Buy more
                amount *= plan.dip_multiplier
                is_dip_buy = True
                logger.info(f"🔻 DIP DETECTED: {plan.symbol} down {abs(price_change_pct):.1f}% - buying {plan.dip_multiplier}x")
        
        # Execute buy
        quantity = amount / current_price
        
        execution = InvestExecution(
            id=str(uuid.uuid4()),
            plan_id=plan_id,
            symbol=plan.symbol,
            amount=amount,
            price=current_price,
            quantity=quantity,
            executed_at=time.time(),
            is_dip_buy=is_dip_buy,
            staked=plan.stake_after_buy
        )
        
        self.executions[plan_id].append(execution)
        self.total_invested[plan_id] += amount
        self.total_quantity[plan_id] += quantity
        self.reference_prices[plan_id] = current_price
        
        # Schedule next execution
        self._schedule_next_execution(plan_id)
        
        logger.info(f"💵 Auto-Invest Executed: {plan.symbol} | ${amount} @ {current_price} = {quantity:.6f}")
        
        if plan.stake_after_buy:
            logger.info(f"📈 Auto-staking {quantity:.6f} {plan.symbol} to {plan.stake_product or 'FLEXIBLE'}")
    
    def get_plan_status(self, plan_id: str) -> Dict:
        """Get status of an investment plan."""
        plan = self.plans.get(plan_id)
        if not plan:
            return {"error": "Plan not found"}
            
        executions = self.executions.get(plan_id, [])
        avg_price = Decimal("0")
        if self.total_quantity[plan_id] > 0:
            avg_price = self.total_invested[plan_id] / self.total_quantity[plan_id]
            
        return {
            "plan_id": plan_id,
            "name": plan.name,
            "symbol": plan.symbol,
            "status": self.status[plan_id].value,
            "total_invested": str(self.total_invested[plan_id]),
            "total_quantity": str(self.total_quantity[plan_id]),
            "average_price": str(avg_price),
            "execution_count": len(executions),
            "dip_buys": len([e for e in executions if e.is_dip_buy]),
            "next_execution": self.next_execution.get(plan_id, datetime.min).isoformat(),
            "budget_remaining": str(plan.total_budget - self.total_invested[plan_id]) if plan.total_budget else "Unlimited"
        }
    
    def get_all_plans(self) -> List[Dict]:
        """Get all investment plans."""
        return [self.get_plan_status(pid) for pid in self.plans.keys()]
    
    def pause_plan(self, plan_id: str) -> bool:
        """Pause an investment plan."""
        if plan_id in self.status:
            self.status[plan_id] = InvestStatus.PAUSED
            logger.info(f"⏸️ Plan Paused: {self.plans[plan_id].name}")
            return True
        return False
    
    def resume_plan(self, plan_id: str) -> bool:
        """Resume a paused plan."""
        if plan_id in self.status and self.status[plan_id] == InvestStatus.PAUSED:
            self.status[plan_id] = InvestStatus.ACTIVE
            self._schedule_next_execution(plan_id)
            logger.info(f"▶️ Plan Resumed: {self.plans[plan_id].name}")
            return True
        return False
    
    def get_statistics(self) -> Dict:
        """Get overall auto-invest statistics."""
        total_plans = len(self.plans)
        active_plans = sum(1 for s in self.status.values() if s == InvestStatus.ACTIVE)
        total_invested = sum(self.total_invested.values())
        total_executions = sum(len(e) for e in self.executions.values())
        
        return {
            "total_plans": total_plans,
            "active_plans": active_plans,
            "completed_plans": sum(1 for s in self.status.values() if s == InvestStatus.COMPLETED),
            "total_invested_all_plans": str(total_invested),
            "total_executions": total_executions
        }

# Singleton
_auto_invest_bot = None

def get_auto_invest_bot() -> AutoInvestBot:
    global _auto_invest_bot
    if _auto_invest_bot is None:
        _auto_invest_bot = AutoInvestBot()
    return _auto_invest_bot
