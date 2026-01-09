"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         AUTO-INVEST BOT                                      ║
║                  Recurring Investment with Smart Accumulation                ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features: Scheduled Buys, Dip Buying, Yield Integration                     ║
║  Intervals: Hourly, Daily, Weekly, Monthly                                   ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import uuid
import time
import sys
import os
from typing import List, Dict, Optional
from datetime import timezone, datetime, timedelta
from internal.config import (
    AUTO_INVEST_CONFIG,
    get_binance_credentials,
)
from enum import Enum
from decimal import Decimal
from pydantic import BaseModel
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
# Auto invest defaults from central config
DEFAULT_DIP_THRESHOLD_PCT = Decimal(
    str(AUTO_INVEST_CONFIG["DEFAULT_DIP_THRESHOLD_PCT"])
)
DEFAULT_DIP_MULTIPLIER = Decimal(str(AUTO_INVEST_CONFIG["DEFAULT_DIP_MULTIPLIER"]))
logger = logging.getLogger("auto-invest")
class InvestInterval(str, Enum):
    HOURLY = "HOURLY"
    EVERY_4_HOURS = "EVERY_4_HOURS"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    BI_WEEKLY = "BI_WEEKLY"
    MONTHLY = "MONTHLY"
class InvestStrategy(str, Enum):
    FIXED = "FIXED"  # Same amount every interval
    SMART_DIP = "SMART_DIP"  # Buy more on dips
    LIMIT_ORDER = "LIMIT_ORDER"  # Only buy at or below limit price
class InvestStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
class InvestPlan(BaseModel):
    id: str
    user_id: Optional[int] = None  # Added for Multi-Tenancy
    name: str
    symbol: str
    amount_per_interval: Decimal
    interval: InvestInterval = InvestInterval.DAILY
    strategy: InvestStrategy = InvestStrategy.FIXED
    limit_price: Optional[Decimal] = None  # For LIMIT_ORDER strategy
    dip_threshold_pct: Decimal = (
        DEFAULT_DIP_THRESHOLD_PCT  # For SMART_DIP: buy extra on 5% dip
    )
    dip_multiplier: Decimal = DEFAULT_DIP_MULTIPLIER  # Buy 2x on dip
    total_budget: Optional[Decimal] = None  # Stop after spending this much
    end_date: Optional[datetime] = None  # Stop at this date
    stake_after_buy: bool = False  # Auto-stake purchased coins
    stake_product: Optional[str] = None  # e.g., "FLEXIBLE", "LOCKED_30"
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
    async def create_plan(self, plan: InvestPlan, db: Optional[object] = None) -> Dict:
        """Create a new auto-invest plan."""
        plan_id = plan.id or str(uuid.uuid4())
        plan.id = plan_id
        self.plans[plan_id] = plan
        self.status[plan_id] = InvestStatus.ACTIVE
        self.executions[plan_id] = []
        self.total_invested[plan_id] = Decimal("0")
        self.total_quantity[plan_id] = Decimal("0")
        self._schedule_next_execution(plan_id)
        # NEW: DB Persistence
        if db:
            try:
                new_plan = AutoInvestPlanTable(
                    id=plan.id,
                    user_id=plan.user_id if plan.user_id else 1,
                    name=plan.name,
                    symbol=plan.symbol,
                    amount_per_interval=plan.amount_per_interval,
                    interval=plan.interval.value,
                    strategy=plan.strategy.value,
                    status="ACTIVE",
                    next_execution_at=self.next_execution[plan_id],
                )
                db.add(new_plan)
                await db.commit()
                logger.info(f"💾 Plan {plan.name} saved to DB.")
            except Exception as e:
                logger.error(f"❌ DB Save Failed for Auto-Invest Plan: {e}")
        # SECURITY: Sanitize log output to prevent log injection (CWE-117)
        safe_name = str(plan.name).replace("\n", "").replace("\r", "")[:50] # TODO: Extract Magic Number to Constant
        safe_symbol = str(plan.symbol).replace("\n", "").replace("\r", "")[:20] # TODO: Extract Magic Number to Constant
        logger.info(
            f"💰 Auto-Invest Plan Created: {safe_name} | {safe_symbol} | ${plan.amount_per_interval}/{plan.interval.value}"
        )
        return {
            "plan_id": plan_id,
            "name": plan.name,
            "symbol": plan.symbol,
            "amount": str(plan.amount_per_interval),
            "interval": plan.interval.value,
            "strategy": plan.strategy.value,
            "next_execution": self.next_execution[plan_id].isoformat(),
        }
    def _schedule_next_execution(self, plan_id: str):
        """Schedule the next execution time."""
        plan = self.plans[plan_id]
        intervals = {
            InvestInterval.HOURLY: timedelta(hours=1),
            InvestInterval.EVERY_4_HOURS: timedelta(hours=4), # TODO: Extract Magic Number to Constant
            InvestInterval.DAILY: timedelta(days=1),
            InvestInterval.WEEKLY: timedelta(weeks=1),
            InvestInterval.BI_WEEKLY: timedelta(weeks=2), # TODO: Extract Magic Number to Constant
            InvestInterval.MONTHLY: timedelta(days=30), # TODO: Extract Magic Number to Constant
        }
        self.next_execution[plan_id] = (
            datetime.now(timezone.utc) + intervals[plan.interval]
        )
    async def check_and_execute(self, current_prices: Dict[str, Decimal]):
        """Check all plans and execute if due."""
        now = datetime.now(timezone.utc)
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
    async def _execute_buy(
        self,
        plan_id: str,
        current_price: Decimal,
        live_mode: bool = False,
        user_api_key: str = None,
        user_api_secret: str = None,
    ):
        """Execute a scheduled buy."""
        plan = self.plans[plan_id]
        amount = plan.amount_per_interval
        is_dip_buy = False
        # Strategy-specific logic
        if plan.strategy == InvestStrategy.LIMIT_ORDER:
            if plan.limit_price and current_price > plan.limit_price:
                logger.debug(
                    f"Skipping buy: price {current_price} above limit {plan.limit_price}"
                )
                self._schedule_next_execution(plan_id)
                return
        elif plan.strategy == InvestStrategy.SMART_DIP:
            ref_price = self.reference_prices.get(plan_id, current_price)
            price_change_pct = ((current_price - ref_price) / ref_price) * 100
            if price_change_pct <= -plan.dip_threshold_pct:
                # It's a dip! Buy more
                amount *= plan.dip_multiplier
                is_dip_buy = True
                logger.info(
                    f"🔻 DIP DETECTED: {plan.symbol} down {abs(price_change_pct):.1f}% - buying {plan.dip_multiplier}x"
                )
        # Calculate quantity
        quantity = amount / current_price
        actual_quantity = quantity
        actual_price = current_price
        # Resolve API keys - user keys or system fallback
        api_key = user_api_key
        api_secret = user_api_secret
        if not api_key or not api_secret:
            # Merkezi konfigürasyon entegrasyonu - fallback to system keys
            creds = get_binance_credentials()
            api_key = creds["api_key"]
            api_secret = creds["api_secret"]
        # Execute real trade if live mode and keys available
        if live_mode and api_key and api_secret:
            try:
                trading_service = BinanceTradingService(api_key, api_secret)
                result = await trading_service.place_order(
                    symbol=plan.symbol,
                    side="BUY",
                    order_type="MARKET",
                    quantity=Decimal(str(quantity)),
                )
                if result.get("status") == "FILLED":
                    actual_price = Decimal(str(result.get("avgPrice", current_price)))
                    actual_quantity = Decimal(str(result.get("executedQty", quantity)))
                    logger.info(
                        f"✅ LIVE Auto-Invest: BUY {actual_quantity} {plan.symbol} @ {actual_price}"
                    )
                else:
                    logger.warning(f"⚠️ Auto-Invest order not filled: {result}")
                    self._schedule_next_execution(plan_id)
                    return
            except Exception as e:
                logger.error(f"❌ Auto-Invest trade failed: {e}")
                self._schedule_next_execution(plan_id)
                return
        execution = InvestExecution(
            id=str(uuid.uuid4()),
            plan_id=plan_id,
            symbol=plan.symbol,
            amount=amount,
            price=actual_price,
            quantity=actual_quantity,
            executed_at=time.time(),
            is_dip_buy=is_dip_buy,
            staked=plan.stake_after_buy,
        )
        self.executions[plan_id].append(execution)
        self.total_invested[plan_id] += amount
        self.total_quantity[plan_id] += actual_quantity
        self.reference_prices[plan_id] = actual_price
        # Schedule next execution
        self._schedule_next_execution(plan_id)
        logger.info(
            f"💵 Auto-Invest Executed: {plan.symbol} | ${amount} @ {actual_price} = {actual_quantity:.6f}"
        )
        if plan.stake_after_buy:
            logger.info(
                f"📈 Auto-staking {actual_quantity:.6f} {plan.symbol} to {plan.stake_product or 'FLEXIBLE'}"
            )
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
            "next_execution": self.next_execution.get(
                plan_id, datetime.min
            ).isoformat(),
            "budget_remaining": (
                str(plan.total_budget - self.total_invested[plan_id])
                if plan.total_budget
                else "Unlimited"
            ),
        }
    def get_all_plans(self, user_id: Optional[int] = None) -> List[Dict]:
        """Get all investment plans."""
        return [
            self.get_plan_status(pid)
            for pid, plan in self.plans.items()
            if user_id is None or plan.user_id == user_id
        ]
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
            "completed_plans": sum(
                1 for s in self.status.values() if s == InvestStatus.COMPLETED
            ),
            "total_invested_all_plans": str(total_invested),
            "total_executions": total_executions,
        }
# Singleton
_auto_invest_bot = None
def get_auto_invest_bot() -> AutoInvestBot:
    """Automated docstring for get_auto_invest_bot."""
    global _auto_invest_bot
    if _auto_invest_bot is None:
        _auto_invest_bot = AutoInvestBot()
    return _auto_invest_bot