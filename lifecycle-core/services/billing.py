"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    💳 LIFECYCLE SAAS BILLING SERVICE                         ║
║                    Subscription & Payment Management                         ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features:                                                                   ║
║  - Subscription tier management (Free, Pro, Enterprise)                      ║
║  - Payment provider abstraction (Stripe, Iyzico, etc.)                      ║
║  - Usage tracking and limits                                                 ║
║  - Invoice generation                                                        ║
║  - Standalone module - works without payment provider                        ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from __future__ import annotations
import os
import logging
import hashlib
import secrets
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, List, Any
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# ============================================================================
# BILLING MODULE STATUS
# ============================================================================
_STRIPE_AVAILABLE = False
_STRIPE_ERROR: Optional[str] = None

try:
    import stripe
    _STRIPE_AVAILABLE = True
except ImportError as e:
    _STRIPE_ERROR = f"stripe library not installed: {e}"


# ============================================================================
# SUBSCRIPTION TIERS
# ============================================================================
class SubscriptionTier(str, Enum):
    """Available subscription plans."""
    FREE = "free"
    STARTER = "starter"  # $29/month
    PRO = "pro"          # $99/month
    ENTERPRISE = "enterprise"  # Custom pricing


class BillingCycle(str, Enum):
    """Billing cycle options."""
    MONTHLY = "monthly"
    YEARLY = "yearly"  # 20% discount


class PaymentStatus(str, Enum):
    """Payment status codes."""
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"
    CANCELLED = "cancelled"


class SubscriptionStatus(str, Enum):
    """Subscription status codes."""
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    TRIALING = "trialing"


# ============================================================================
# TIER CONFIGURATIONS
# ============================================================================
TIER_CONFIGS = {
    SubscriptionTier.FREE: {
        "name": "Ücretsiz",
        "name_en": "Free",
        "price_monthly_usd": Decimal("0"),
        "price_yearly_usd": Decimal("0"),
        "limits": {
            "max_symbols": 3,
            "max_trades_per_day": 10,
            "max_api_calls_per_hour": 100,
            "historical_data_days": 7,
            "ai_analysis_per_day": 5,
            "realtime_delay_seconds": 15,
            "export_enabled": False,
            "custom_indicators": False,
            "telegram_alerts": False,
            "trailing_stops": False,
        },
        "features": [
            "3 sembol takibi",
            "Günlük 10 işlem",
            "Temel göstergeler",
            "7 günlük veri",
        ]
    },
    SubscriptionTier.STARTER: {
        "name": "Başlangıç",
        "name_en": "Starter",
        "price_monthly_usd": Decimal("29"),
        "price_yearly_usd": Decimal("278"),  # ~20% discount
        "limits": {
            "max_symbols": 10,
            "max_trades_per_day": 50,
            "max_api_calls_per_hour": 1000,
            "historical_data_days": 30,
            "ai_analysis_per_day": 50,
            "realtime_delay_seconds": 1,
            "export_enabled": True,
            "custom_indicators": False,
            "telegram_alerts": True,
            "trailing_stops": True,
        },
        "features": [
            "10 sembol takibi",
            "Günlük 50 işlem", 
            "Trailing Stop",
            "Telegram bildirimleri",
            "30 günlük veri",
            "Gerçek zamanlı veri",
        ]
    },
    SubscriptionTier.PRO: {
        "name": "Profesyonel",
        "name_en": "Pro",
        "price_monthly_usd": Decimal("99"),
        "price_yearly_usd": Decimal("950"),  # ~20% discount
        "limits": {
            "max_symbols": 50,
            "max_trades_per_day": 500,
            "max_api_calls_per_hour": 10000,
            "historical_data_days": 365,
            "ai_analysis_per_day": 500,
            "realtime_delay_seconds": 0,
            "export_enabled": True,
            "custom_indicators": True,
            "telegram_alerts": True,
            "trailing_stops": True,
        },
        "features": [
            "50 sembol takibi",
            "Günlük 500 işlem",
            "Özel göstergeler",
            "1 yıllık veri",
            "Sıfır gecikme",
            "Öncelikli destek",
        ]
    },
    SubscriptionTier.ENTERPRISE: {
        "name": "Kurumsal",
        "name_en": "Enterprise",
        "price_monthly_usd": Decimal("499"),  # Starting price
        "price_yearly_usd": Decimal("4790"),
        "limits": {
            "max_symbols": -1,  # Unlimited
            "max_trades_per_day": -1,
            "max_api_calls_per_hour": -1,
            "historical_data_days": -1,
            "ai_analysis_per_day": -1,
            "realtime_delay_seconds": 0,
            "export_enabled": True,
            "custom_indicators": True,
            "telegram_alerts": True,
            "trailing_stops": True,
        },
        "features": [
            "Sınırsız sembol",
            "Sınırsız işlem",
            "Özel API entegrasyonu",
            "Dedicated sunucu",
            "7/24 destek",
            "SLA garantisi",
        ]
    }
}


# ============================================================================
# MODELS
# ============================================================================
class Subscription(BaseModel):
    """User subscription record."""
    id: str
    user_id: int
    tier: SubscriptionTier
    status: SubscriptionStatus
    billing_cycle: BillingCycle = BillingCycle.MONTHLY
    current_period_start: datetime
    current_period_end: datetime
    cancel_at_period_end: bool = False
    trial_end: Optional[datetime] = None
    stripe_subscription_id: Optional[str] = None
    stripe_customer_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Invoice(BaseModel):
    """Invoice record."""
    id: str
    user_id: int
    subscription_id: str
    amount_usd: Decimal
    currency: str = "USD"
    status: PaymentStatus = PaymentStatus.PENDING
    stripe_invoice_id: Optional[str] = None
    period_start: datetime
    period_end: datetime
    paid_at: Optional[datetime] = None
    pdf_url: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UsageRecord(BaseModel):
    """Usage tracking for limits."""
    user_id: int
    date: datetime
    trades_count: int = 0
    api_calls_count: int = 0
    ai_analysis_count: int = 0


class PaymentMethod(BaseModel):
    """Stored payment method."""
    id: str
    user_id: int
    type: str  # card, bank_transfer, etc.
    last_four: Optional[str] = None
    brand: Optional[str] = None  # visa, mastercard, etc.
    exp_month: Optional[int] = None
    exp_year: Optional[int] = None
    is_default: bool = False
    stripe_payment_method_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# BILLING SERVICE
# ============================================================================
class BillingService:
    """
    Subscription and billing management service.
    
    Works independently - can function without Stripe for testing.
    Falls back to in-memory storage if database unavailable.
    """
    
    def __init__(self):
        self._subscriptions: Dict[int, Subscription] = {}  # user_id -> Subscription
        self._invoices: Dict[str, Invoice] = {}  # invoice_id -> Invoice
        self._usage: Dict[str, UsageRecord] = {}  # "user_id:date" -> UsageRecord
        self._payment_methods: Dict[int, List[PaymentMethod]] = {}  # user_id -> methods
        self._db = None
        
        # Initialize Stripe if available
        if _STRIPE_AVAILABLE:
            stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
    
    async def init_db(self, db_session):
        """Initialize with database session."""
        self._db = db_session
    
    # ========================================================================
    # TIER MANAGEMENT
    # ========================================================================
    
    def get_tier_config(self, tier: SubscriptionTier) -> Dict[str, Any]:
        """Get configuration for a subscription tier."""
        return TIER_CONFIGS.get(tier, TIER_CONFIGS[SubscriptionTier.FREE])
    
    def get_all_tiers(self) -> Dict[str, Dict[str, Any]]:
        """Get all tier configurations for pricing display."""
        return {tier.value: config for tier, config in TIER_CONFIGS.items()}
    
    def get_tier_limits(self, tier: SubscriptionTier) -> Dict[str, Any]:
        """Get limits for a tier."""
        return self.get_tier_config(tier).get("limits", {})
    
    # ========================================================================
    # SUBSCRIPTION MANAGEMENT
    # ========================================================================
    
    async def get_user_subscription(self, user_id: int) -> Optional[Subscription]:
        """Get user's current subscription."""
        if user_id in self._subscriptions:
            return self._subscriptions[user_id]
        
        # TODO: Query from database
        return None
    
    async def create_subscription(
        self,
        user_id: int,
        tier: SubscriptionTier,
        billing_cycle: BillingCycle = BillingCycle.MONTHLY,
        trial_days: int = 0
    ) -> Subscription:
        """Create a new subscription for a user."""
        now = datetime.utcnow()
        
        # Calculate period
        if billing_cycle == BillingCycle.MONTHLY:
            period_end = now + timedelta(days=30)
        else:
            period_end = now + timedelta(days=365)
        
        # Set up trial if applicable
        trial_end = None
        status = SubscriptionStatus.ACTIVE
        if trial_days > 0:
            trial_end = now + timedelta(days=trial_days)
            status = SubscriptionStatus.TRIALING
        
        subscription = Subscription(
            id=secrets.token_urlsafe(16),
            user_id=user_id,
            tier=tier,
            status=status,
            billing_cycle=billing_cycle,
            current_period_start=now,
            current_period_end=period_end,
            trial_end=trial_end
        )
        
        # Create in Stripe if available
        if _STRIPE_AVAILABLE and stripe.api_key:
            try:
                # This would create actual Stripe subscription
                # For now, just log
                logger.info(f"Would create Stripe subscription for user {user_id}")
            except Exception as e:
                logger.error(f"Stripe subscription creation failed: {e}")
        
        # Store in memory
        self._subscriptions[user_id] = subscription
        
        logger.info(f"Created {tier.value} subscription for user {user_id}")
        return subscription
    
    async def upgrade_subscription(
        self,
        user_id: int,
        new_tier: SubscriptionTier
    ) -> Subscription:
        """Upgrade user's subscription to a higher tier."""
        current = await self.get_user_subscription(user_id)
        
        if not current:
            return await self.create_subscription(user_id, new_tier)
        
        # Calculate prorated credit
        # In production, this would involve Stripe proration
        
        current.tier = new_tier
        current.updated_at = datetime.utcnow()
        
        self._subscriptions[user_id] = current
        
        logger.info(f"Upgraded user {user_id} to {new_tier.value}")
        return current
    
    async def cancel_subscription(
        self,
        user_id: int,
        immediately: bool = False
    ) -> Subscription:
        """Cancel user's subscription."""
        current = await self.get_user_subscription(user_id)
        
        if not current:
            raise ValueError("No active subscription found")
        
        if immediately:
            current.status = SubscriptionStatus.CANCELLED
            current.current_period_end = datetime.utcnow()
        else:
            current.cancel_at_period_end = True
        
        current.updated_at = datetime.utcnow()
        self._subscriptions[user_id] = current
        
        logger.info(f"Cancelled subscription for user {user_id}")
        return current
    
    # ========================================================================
    # USAGE TRACKING
    # ========================================================================
    
    async def record_usage(
        self,
        user_id: int,
        usage_type: str,
        count: int = 1
    ) -> UsageRecord:
        """Record usage for limit tracking."""
        today = datetime.utcnow().date()
        key = f"{user_id}:{today}"
        
        if key not in self._usage:
            self._usage[key] = UsageRecord(
                user_id=user_id,
                date=datetime.combine(today, datetime.min.time())
            )
        
        record = self._usage[key]
        
        if usage_type == "trade":
            record.trades_count += count
        elif usage_type == "api_call":
            record.api_calls_count += count
        elif usage_type == "ai_analysis":
            record.ai_analysis_count += count
        
        return record
    
    async def check_limit(
        self,
        user_id: int,
        limit_type: str
    ) -> Dict[str, Any]:
        """Check if user is within their tier limits."""
        subscription = await self.get_user_subscription(user_id)
        tier = subscription.tier if subscription else SubscriptionTier.FREE
        
        limits = self.get_tier_limits(tier)
        today = datetime.utcnow().date()
        key = f"{user_id}:{today}"
        
        usage = self._usage.get(key, UsageRecord(
            user_id=user_id,
            date=datetime.combine(today, datetime.min.time())
        ))
        
        # Map limit types
        limit_map = {
            "trades": ("max_trades_per_day", usage.trades_count),
            "api_calls": ("max_api_calls_per_hour", usage.api_calls_count),
            "ai_analysis": ("ai_analysis_per_day", usage.ai_analysis_count),
        }
        
        if limit_type not in limit_map:
            return {"allowed": True, "reason": "Unknown limit type"}
        
        limit_key, current_usage = limit_map[limit_type]
        max_allowed = limits.get(limit_key, 0)
        
        # -1 means unlimited
        if max_allowed == -1:
            return {
                "allowed": True,
                "current": current_usage,
                "limit": "unlimited",
                "remaining": "unlimited"
            }
        
        allowed = current_usage < max_allowed
        
        return {
            "allowed": allowed,
            "current": current_usage,
            "limit": max_allowed,
            "remaining": max(0, max_allowed - current_usage),
            "tier": tier.value,
            "upgrade_hint": None if allowed else f"Upgrade to {self._get_next_tier(tier).value} for higher limits"
        }
    
    def _get_next_tier(self, current: SubscriptionTier) -> SubscriptionTier:
        """Get the next tier up from current."""
        tier_order = [
            SubscriptionTier.FREE,
            SubscriptionTier.STARTER,
            SubscriptionTier.PRO,
            SubscriptionTier.ENTERPRISE
        ]
        try:
            idx = tier_order.index(current)
            return tier_order[min(idx + 1, len(tier_order) - 1)]
        except ValueError:
            return SubscriptionTier.STARTER
    
    # ========================================================================
    # INVOICE MANAGEMENT
    # ========================================================================
    
    async def create_invoice(
        self,
        user_id: int,
        subscription_id: str,
        amount_usd: Decimal,
        period_start: datetime,
        period_end: datetime
    ) -> Invoice:
        """Create a new invoice."""
        invoice = Invoice(
            id=secrets.token_urlsafe(16),
            user_id=user_id,
            subscription_id=subscription_id,
            amount_usd=amount_usd,
            period_start=period_start,
            period_end=period_end
        )
        
        self._invoices[invoice.id] = invoice
        return invoice
    
    async def get_user_invoices(self, user_id: int) -> List[Invoice]:
        """Get all invoices for a user."""
        return [inv for inv in self._invoices.values() if inv.user_id == user_id]
    
    async def mark_invoice_paid(self, invoice_id: str) -> Invoice:
        """Mark an invoice as paid."""
        if invoice_id not in self._invoices:
            raise ValueError("Invoice not found")
        
        invoice = self._invoices[invoice_id]
        invoice.status = PaymentStatus.COMPLETED
        invoice.paid_at = datetime.utcnow()
        
        return invoice
    
    # ========================================================================
    # PAYMENT METHODS
    # ========================================================================
    
    async def add_payment_method(
        self,
        user_id: int,
        stripe_payment_method_id: str
    ) -> PaymentMethod:
        """Add a payment method for a user."""
        method = PaymentMethod(
            id=secrets.token_urlsafe(16),
            user_id=user_id,
            type="card",
            stripe_payment_method_id=stripe_payment_method_id
        )
        
        # Fetch details from Stripe if available
        if _STRIPE_AVAILABLE and stripe.api_key:
            try:
                pm = stripe.PaymentMethod.retrieve(stripe_payment_method_id)
                if pm.type == "card":
                    method.last_four = pm.card.last4
                    method.brand = pm.card.brand
                    method.exp_month = pm.card.exp_month
                    method.exp_year = pm.card.exp_year
            except Exception as e:
                logger.error(f"Failed to fetch payment method details: {e}")
        
        if user_id not in self._payment_methods:
            self._payment_methods[user_id] = []
        
        # Set as default if first method
        if not self._payment_methods[user_id]:
            method.is_default = True
        
        self._payment_methods[user_id].append(method)
        return method
    
    async def get_user_payment_methods(self, user_id: int) -> List[PaymentMethod]:
        """Get all payment methods for a user."""
        return self._payment_methods.get(user_id, [])


# ============================================================================
# SINGLETON INSTANCE
# ============================================================================
_billing_service: Optional[BillingService] = None


def get_billing_service() -> BillingService:
    """Get or create singleton BillingService instance."""
    global _billing_service
    if _billing_service is None:
        _billing_service = BillingService()
    return _billing_service


# ============================================================================
# STATUS CHECK
# ============================================================================
def get_billing_status() -> Dict[str, Any]:
    """Get billing service status for health checks."""
    return {
        "available": True,
        "stripe_available": _STRIPE_AVAILABLE,
        "stripe_configured": bool(os.getenv("STRIPE_SECRET_KEY")),
        "stripe_error": _STRIPE_ERROR,
        "tiers_count": len(TIER_CONFIGS)
    }


def is_stripe_available() -> bool:
    """Check if Stripe functionality is available."""
    return _STRIPE_AVAILABLE and bool(os.getenv("STRIPE_SECRET_KEY"))
