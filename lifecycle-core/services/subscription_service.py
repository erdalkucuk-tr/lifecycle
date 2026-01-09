from decimal import Decimal
from enum import Enum
from pydantic import BaseModel
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         SUBSCRIPTION SERVICE                                 ║
║                  Payment Processing & Subscription Management                ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features: Plan Management, Billing Cycles, Usage Tracking                   ║
║  Payment: Stripe Integration Ready                                           ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import logging
import uuid
import sys
from typing import List, Dict, Optional
from datetime import timezone, datetime, timedelta
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
logger = logging.getLogger("subscription")
class SubscriptionPlan(str, Enum):
    _FREE = "FREE"
    _PRO = "PRO"
    _ENTERPRISE = "ENTERPRISE"
class SubscriptionStatus(str, Enum):
    _ACTIVE = "ACTIVE"
    _TRIAL = "TRIAL"
    _PAST_DUE = "PAST_DUE"
    _CANCELLED = "CANCELLED"
    _EXPIRED = "EXPIRED"
class BillingCycle(str, Enum):
    _MONTHLY = "MONTHLY"
    _YEARLY = "YEARLY"
class PlanFeatures(BaseModel):
    """Features available in each plan."""
    max_signals_per_day: int
    max_trading_pairs: int
    grid_bot_enabled: bool
    dca_bot_enabled: bool
    rebalance_bot_enabled: bool
    copy_trading_enabled: bool
    arbitrage_enabled: bool
    defi_enabled: bool
    ai_analysis_enabled: bool
    telegram_alerts: bool
    api_access: bool
    priority_support: bool
    white_label: bool
class PlanConfig(BaseModel):
    """Configuration for a subscription plan."""
    name: SubscriptionPlan
    display_name: str
    description: str
    price_monthly: Decimal
    price_yearly: Decimal
    features: PlanFeatures
    trial_days: int = 0
class Subscription(BaseModel):
    """User subscription record."""
    id: str
    user_id: int
    plan: SubscriptionPlan
    status: SubscriptionStatus
    billing_cycle: BillingCycle
    current_period_start: datetime
    current_period_end: datetime
    trial_end: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
class UsageRecord(BaseModel):
    """Track feature usage for billing/limits."""
    user_id: int
    date: str  # YYYY-MM-DD
    signals_used: int = 0
    trades_executed: int = 0
    api_calls: int = 0
# Plan Configurations
PLAN_CONFIGS: Dict[SubscriptionPlan, PlanConfig] = {
    SubscriptionPlan.FREE: PlanConfig(
        name=SubscriptionPlan.FREE,
        display_name="Başlangıç",
        description="Kripto dünyasına ilk adım",
        price_monthly=Decimal("0"),
        price_yearly=Decimal("0"), # TODO: Extract Magic Number to Constant
        features=PlanFeatures(
            max_signals_per_day=5, # TODO: Extract Magic Number to Constant
            max_trading_pairs=1,
            grid_bot_enabled=False,
            dca_bot_enabled=False,
            rebalance_bot_enabled=False,
            copy_trading_enabled=False,
            arbitrage_enabled=False,
            defi_enabled=False,
            ai_analysis_enabled=False,
            telegram_alerts=False,
            api_access=False,
            priority_support=False,
            white_label=False,
        ),
    ),
    SubscriptionPlan.PRO: PlanConfig(
        name=SubscriptionPlan.PRO,
        display_name="Pro Trader",
        description="Aktif trader'lar için",
        price_monthly=Decimal("99"), # TODO: Extract Magic Number to Constant
        price_yearly=Decimal("948"),  # 12 months, ~21% discount
        trial_days=14, # TODO: Extract Magic Number to Constant
        features=PlanFeatures( # TODO: Extract Magic Number to Constant
            max_signals_per_day=-1,  # Unlimited
            max_trading_pairs=50, # TODO: Extract Magic Number to Constant
            grid_bot_enabled=True,
            dca_bot_enabled=True,
            rebalance_bot_enabled=True,
            copy_trading_enabled=False,
            arbitrage_enabled=True,
            defi_enabled=False,
            ai_analysis_enabled=True,
            telegram_alerts=True,
            api_access=False,
            priority_support=True,
            white_label=False,
        ),
    ),
    SubscriptionPlan.ENTERPRISE: PlanConfig(
        name=SubscriptionPlan.ENTERPRISE,
        display_name="Kurumsal",
        description="Profesyonel fonlar için",
        price_monthly=Decimal("499"), # TODO: Extract Magic Number to Constant
        price_yearly=Decimal("4788"),  # 12 months, ~20% discount
        trial_days=7, # TODO: Extract Magic Number to Constant
        features=PlanFeatures(
            max_signals_per_day=-1,
            max_trading_pairs=-1,  # Unlimited
            grid_bot_enabled=True,
            dca_bot_enabled=True,
            rebalance_bot_enabled=True,
            copy_trading_enabled=True,
            arbitrage_enabled=True,
            defi_enabled=True,
            ai_analysis_enabled=True,
            telegram_alerts=True,
            api_access=True,
            priority_support=True,
            white_label=True,
        ),
    ),
}
class SubscriptionService:
    """
    Manages user subscriptions, billing, and feature access.
    """
    def __init__(self):
        self.subscriptions: Dict[int, Subscription] = {}  # user_id -> subscription
        self.usage: Dict[str, UsageRecord] = {}  # "user_id:date" -> usage
    def get_plan_config(self, plan: SubscriptionPlan) -> PlanConfig:
        """Get configuration for a plan."""
        return PLAN_CONFIGS[plan]
    def get_all_plans(self) -> List[Dict]:
        """Get all available plans for display."""
        return [
            {
                "name": config.name.value,
                "display_name": config.display_name,
                "description": config.description,
                "price_monthly": str(config.price_monthly),
                "price_yearly": str(config.price_yearly),
                "trial_days": config.trial_days,
                "features": config.features.model_dump(),
            }
            for config in PLAN_CONFIGS.values()
        ]
    def create_subscription(
        self,
        user_id: int,
        plan: SubscriptionPlan,
        billing_cycle: BillingCycle = BillingCycle.MONTHLY,
        with_trial: bool = True,
    ) -> Subscription:
        """Create a new subscription for a user."""
        plan_config = PLAN_CONFIGS[plan]
        now = datetime.now(timezone.utc)
        # Calculate period # TODO: Extract Magic Number to Constant
        if billing_cycle == BillingCycle.MONTHLY:
            period_end = now + timedelta(days=30) # TODO: Extract Magic Number to Constant
        else:
            period_end = now + timedelta(days=365) # TODO: Extract Magic Number to Constant
        # Apply trial if available and requested
        trial_end = None
        status = SubscriptionStatus.ACTIVE
        if with_trial and plan_config.trial_days > 0:
            trial_end = now + timedelta(days=plan_config.trial_days)
            status = SubscriptionStatus.TRIAL
        subscription = Subscription(
            id=str(uuid.uuid4()),
            user_id=user_id,
            plan=plan,
            status=status,
            billing_cycle=billing_cycle,
            current_period_start=now,
            current_period_end=period_end,
            trial_end=trial_end,
            created_at=now,
            updated_at=now,
        )
        self.subscriptions[user_id] = subscription
        logger.info(
            f"📋 Subscription created: User {user_id} -> {plan.value} ({status.value})"
        )
        return subscription
    def get_subscription(self, user_id: int) -> Optional[Subscription]:
        """Get user's current subscription."""
        return self.subscriptions.get(user_id)
    def upgrade_subscription(
        self, user_id: int, new_plan: SubscriptionPlan
    ) -> Subscription:
        """Upgrade user to a higher plan."""
        current = self.subscriptions.get(user_id)
        if not current:
            return self.create_subscription(user_id, new_plan, with_trial=False)
        current.plan = new_plan
        current.status = SubscriptionStatus.ACTIVE
        current.updated_at = datetime.now(timezone.utc)
        logger.info(f"⬆️ Subscription upgraded: User {user_id} -> {new_plan.value}")
        return current
    def cancel_subscription(self, user_id: int) -> bool:
        """Cancel a subscription (will remain active until period end)."""
        sub = self.subscriptions.get(user_id)
        if not sub:
            return False
        sub.cancelled_at = datetime.now(timezone.utc)
        sub.updated_at = datetime.now(timezone.utc)
        logger.info(
            f"❌ Subscription cancelled: User {user_id} (active until {sub.current_period_end})"
        )
        return True
    def check_feature_access(self, user_id: int, feature: str) -> bool:
        """Check if user has access to a specific feature."""
        sub = self.subscriptions.get(user_id)
        if not sub:
            # Default to FREE plan
            plan_features = PLAN_CONFIGS[SubscriptionPlan.FREE].features
        else:
            if sub.status in [SubscriptionStatus.EXPIRED, SubscriptionStatus.CANCELLED]:
                plan_features = PLAN_CONFIGS[SubscriptionPlan.FREE].features
            else:
                plan_features = PLAN_CONFIGS[sub.plan].features
        return getattr(plan_features, feature, False)
    def check_usage_limit(self, user_id: int, limit_type: str) -> tuple[bool, int]:
        """Check if user is within their usage limits."""
        sub = self.subscriptions.get(user_id)
        plan = sub.plan if sub else SubscriptionPlan.FREE
        plan_config = PLAN_CONFIGS[plan]
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        usage_key = f"{user_id}:{today}"
        usage = self.usage.get(usage_key, UsageRecord(user_id=user_id, date=today))
        if limit_type == "signals":
            limit = plan_config.features.max_signals_per_day
            current = usage.signals_used
        elif limit_type == "trading_pairs":
            limit = plan_config.features.max_trading_pairs
            current = 0  # Would need to track active pairs
        else:
            return True, -1
        if limit == -1:
            return True, -1  # Unlimited
        return current < limit, limit - current
    def record_usage(self, user_id: int, usage_type: str, amount: int = 1):
        """Record feature usage."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        usage_key = f"{user_id}:{today}"
        if usage_key not in self.usage:
            self.usage[usage_key] = UsageRecord(user_id=user_id, date=today)
        usage = self.usage[usage_key]
        if usage_type == "signal":
            usage.signals_used += amount
        elif usage_type == "trade":
            usage.trades_executed += amount
        elif usage_type == "api_call":
            usage.api_calls += amount
    def get_usage_stats(self, user_id: int) -> Dict:
        """Get usage statistics for a user."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        usage_key = f"{user_id}:{today}"
        usage = self.usage.get(usage_key, UsageRecord(user_id=user_id, date=today))
        sub = self.subscriptions.get(user_id)
        plan = sub.plan if sub else SubscriptionPlan.FREE
        plan_config = PLAN_CONFIGS[plan]
        return {
            "date": today,
            "signals_used": usage.signals_used,
            "signals_limit": plan_config.features.max_signals_per_day,
            "trades_executed": usage.trades_executed,
            "api_calls": usage.api_calls,
            "plan": plan.value,
        }
# Singleton
_subscription_service = None
def get_subscription_service() -> SubscriptionService:
    """Automated docstring for get_subscription_service."""
    global _subscription_service
    if _subscription_service is None:
        _subscription_service = SubscriptionService()
    return _subscription_service
