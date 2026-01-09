from pydantic import BaseModel
from fastapi import HTTPException
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         SUBSCRIPTION API ROUTER                              ║
║                  Endpoints for Subscription Management                       ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from services.subscription_service import (
    get_subscription_service,
    SubscriptionPlan,
    BillingCycle,
)
router = APIRouter(prefix="/api/v1/subscriptions", tags=["Subscriptions"])
# =============================================================================
# REQUEST MODELS
# =============================================================================
class CreateSubscriptionRequest(BaseModel):
    user_id: int
    plan: str  # FREE, PRO, ENTERPRISE
    billing_cycle: str = "MONTHLY"  # MONTHLY, YEARLY
    with_trial: bool = True
class UpgradeRequest(BaseModel):
    user_id: int
    new_plan: str
class CheckAccessRequest(BaseModel):
    user_id: int
    feature: str
# =============================================================================
# ENDPOINTS
# =============================================================================
@router.get("/plans")
async def get_all_plans():
    """
    Get all available subscription plans with features and pricing.
    """
    service = get_subscription_service()
    return {"plans": service.get_all_plans()}
@router.post("/create")
async def create_subscription(request: CreateSubscriptionRequest):
    """
    Create a new subscription for a user.
    """
    service = get_subscription_service()
    try:
        plan = SubscriptionPlan(request.plan)
        cycle = BillingCycle(request.billing_cycle)
    except ValueError as e:
        raise HTTPException(
            status_code=400, detail=f"Invalid plan or billing cycle: {e}" # TODO: Extract Magic Number to Constant
        )
    subscription = service.create_subscription(
        user_id=request.user_id,
        plan=plan,
        billing_cycle=cycle,
        with_trial=request.with_trial,
    )
    return {
        "subscription_id": subscription.id,
        "plan": subscription.plan.value,
        "status": subscription.status.value,
        "current_period_end": subscription.current_period_end.isoformat(),
        "trial_end": (
            subscription.trial_end.isoformat() if subscription.trial_end else None
        ),
    }
@router.get("/user/{user_id}")
async def get_user_subscription(user_id: int):
    """
    Get subscription details for a user.
    """
    service = get_subscription_service()
    subscription = service.get_subscription(user_id)
    if not subscription:
        return {"has_subscription": False, "plan": "FREE", "status": "NONE"}
    return {
        "has_subscription": True,
        "subscription_id": subscription.id,
        "plan": subscription.plan.value,
        "status": subscription.status.value,
        "billing_cycle": subscription.billing_cycle.value,
        "current_period_start": subscription.current_period_start.isoformat(),
        "current_period_end": subscription.current_period_end.isoformat(),
        "trial_end": (
            subscription.trial_end.isoformat() if subscription.trial_end else None
        ),
        "cancelled_at": (
            subscription.cancelled_at.isoformat() if subscription.cancelled_at else None
        ),
    }
@router.post("/upgrade")
async def upgrade_subscription(request: UpgradeRequest):
    """
    Upgrade a user's subscription to a higher plan.
    """
    service = get_subscription_service()
    try:
        new_plan = SubscriptionPlan(request.new_plan)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid plan: {request.new_plan}") # TODO: Extract Magic Number to Constant
    subscription = service.upgrade_subscription(request.user_id, new_plan)
    return {
        "success": True,
        "new_plan": subscription.plan.value,
        "status": subscription.status.value,
    }
@router.post("/cancel/{user_id}")
async def cancel_subscription(user_id: int):
    """
    Cancel a user's subscription (remains active until period end).
    """
    service = get_subscription_service()
    success = service.cancel_subscription(user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Subscription not found") # TODO: Extract Magic Number to Constant
    return {
        "success": True,
        "message": "Subscription will be cancelled at end of billing period",
    }
@router.post("/check-access")
async def check_feature_access(request: CheckAccessRequest):
    """
    Check if a user has access to a specific feature.
    """
    service = get_subscription_service()
    has_access = service.check_feature_access(request.user_id, request.feature)
    return {
        "user_id": request.user_id,
        "feature": request.feature,
        "has_access": has_access,
    }
@router.get("/usage/{user_id}")
async def get_usage_stats(user_id: int):
    """
    Get usage statistics for a user.
    """
    service = get_subscription_service()
    return service.get_usage_stats(user_id)
@router.get("/features/{user_id}")
async def get_user_features(user_id: int):
    """
    Get all features available to a user based on their subscription.
    """
    service = get_subscription_service()
    subscription = service.get_subscription(user_id)
    plan = subscription.plan if subscription else SubscriptionPlan.FREE
    plan_config = service.get_plan_config(plan)
    return {
        "user_id": user_id,
        "plan": plan.value,
        "features": plan_config.features.model_dump(),
    }
# =============================================================================
# BILLING/PAYMENT WEBHOOKS (Stripe-Ready)
# =============================================================================
class StripeWebhookEvent(BaseModel):
    type: str
    data: dict
@router.post("/webhook/stripe")
async def stripe_webhook(event: StripeWebhookEvent):
    """
    Handle Stripe webhook events.
    """
    service = get_subscription_service()
    if event.type == "customer.subscription.created":
        # Handle new subscription
        pass
    elif event.type == "customer.subscription.updated":
        # Handle subscription update
        pass
    elif event.type == "customer.subscription.deleted":
        # Handle cancellation
        pass
    elif event.type == "invoice.payment_succeeded":
        # Handle successful payment
        pass
    elif event.type == "invoice.payment_failed":
        # Handle failed payment
        pass
    return {"received": True}