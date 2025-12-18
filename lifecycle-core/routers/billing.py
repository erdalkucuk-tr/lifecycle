"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    💳 LIFECYCLE BILLING ROUTER                               ║
║                    Subscription & Payment API Endpoints                      ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Standalone router - can be disabled without affecting other modules         ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from typing import List, Dict, Optional
import time
import logging

import logging
import os
from services.stripe_service import StripeService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/billing", tags=["billing"])

# ============================================================================
# MODULE AVAILABILITY CHECK
# ============================================================================
def _get_billing_service():
    """Get billing service with graceful fallback."""
    try:
        from services.billing import get_billing_service
        return get_billing_service()
    except ImportError:
        return None


# ============================================================================
# TIER & PRICING ENDPOINTS
# ============================================================================

@router.get("/tiers")
async def get_subscription_tiers():
    """
    Get all available subscription tiers with pricing.
    Public endpoint - no auth required.
    """
    service = _get_billing_service()
    if not service:
        return {
            "available": False,
            "error": "Billing service not installed",
            "tiers": []
        }
    
    tiers = service.get_all_tiers()
    
    # Format for frontend display
    formatted = []
    for tier_id, config in tiers.items():
        formatted.append({
            "id": tier_id,
            "name": config["name"],
            "name_en": config["name_en"],
            "price_monthly": float(config["price_monthly_usd"]),
            "price_yearly": float(config["price_yearly_usd"]),
            "yearly_savings": round(
                float(config["price_monthly_usd"]) * 12 - float(config["price_yearly_usd"]), 
                2
            ),
            "features": config["features"],
            "limits": config["limits"]
        })
    
    return {
        "available": True,
        "tiers": formatted,
        "currency": "USD",
        "timestamp": int(time.time())
    }


@router.get("/tiers/{tier_id}")
async def get_tier_details(tier_id: str):
    """
    Get detailed information for a specific tier.
    """
    service = _get_billing_service()
    if not service:
        raise HTTPException(503, "Billing service not available")
    
    try:
        from services.billing import SubscriptionTier
        tier = SubscriptionTier(tier_id)
        config = service.get_tier_config(tier)
        
        return {
            "tier": tier_id,
            **config,
            "timestamp": int(time.time())
        }
    except ValueError:
        raise HTTPException(404, f"Tier '{tier_id}' not found")


# ============================================================================
# SUBSCRIPTION ENDPOINTS
# ============================================================================

@router.get("/subscription")
async def get_current_subscription(user_id: int = 1):
    """
    Get current user's subscription status.
    """
    service = _get_billing_service()
    if not service:
        # Return free tier as default when billing unavailable
        return {
            "available": False,
            "subscription": {
                "tier": "free",
                "status": "active",
                "message": "Billing service not configured"
            },
            "timestamp": int(time.time())
        }
    
    subscription = await service.get_user_subscription(user_id)
    
    if not subscription:
        # User has no subscription, return free tier info
        from services.billing import SubscriptionTier
        return {
            "subscription": None,
            "effective_tier": "free",
            "limits": service.get_tier_limits(SubscriptionTier.FREE),
            "timestamp": int(time.time())
        }
    
    return {
        "subscription": subscription.model_dump(),
        "effective_tier": subscription.tier.value,
        "limits": service.get_tier_limits(subscription.tier),
        "timestamp": int(time.time())
    }


@router.post("/subscription")
async def create_subscription(
    user_id: int,
    tier: str,
    billing_cycle: str = "monthly",
    trial_days: int = 0
):
    """
    Create a new subscription for a user.
    """
    service = _get_billing_service()
    if not service:
        raise HTTPException(503, "Billing service not available")
    
    try:
        from services.billing import SubscriptionTier, BillingCycle
        
        subscription = await service.create_subscription(
            user_id=user_id,
            tier=SubscriptionTier(tier),
            billing_cycle=BillingCycle(billing_cycle),
            trial_days=trial_days
        )
        
        return {
            "success": True,
            "subscription": subscription.model_dump(),
            "message": f"Subscribed to {tier} plan",
            "timestamp": int(time.time())
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/subscription/upgrade")
async def upgrade_subscription(user_id: int, new_tier: str):
    """
    Upgrade user's subscription to a higher tier.
    """
    service = _get_billing_service()
    if not service:
        raise HTTPException(503, "Billing service not available")
    
    try:
        from services.billing import SubscriptionTier
        
        subscription = await service.upgrade_subscription(
            user_id=user_id,
            new_tier=SubscriptionTier(new_tier)
        )
        
        return {
            "success": True,
            "subscription": subscription.model_dump(),
            "message": f"Upgraded to {new_tier} plan",
            "timestamp": int(time.time())
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/subscription/cancel")
async def cancel_subscription(user_id: int, immediately: bool = False):
    """
    Cancel user's subscription.
    """
    service = _get_billing_service()
    if not service:
        raise HTTPException(503, "Billing service not available")
    
    try:
        subscription = await service.cancel_subscription(user_id, immediately)
        
        return {
            "success": True,
            "subscription": subscription.model_dump(),
            "message": "Subscription cancelled" if immediately else "Subscription will cancel at period end",
            "timestamp": int(time.time())
        }
    except ValueError as e:
        raise HTTPException(400, str(e))


# ============================================================================
# USAGE & LIMITS ENDPOINTS
# ============================================================================

@router.get("/usage")
async def get_usage_summary(user_id: int = 1):
    """
    Get user's current usage vs limits.
    """
    service = _get_billing_service()
    if not service:
        return {
            "available": False,
            "usage": {},
            "timestamp": int(time.time())
        }
    
    # Check all limit types
    trades = await service.check_limit(user_id, "trades")
    api_calls = await service.check_limit(user_id, "api_calls")
    ai_analysis = await service.check_limit(user_id, "ai_analysis")
    
    return {
        "user_id": user_id,
        "usage": {
            "trades": trades,
            "api_calls": api_calls,
            "ai_analysis": ai_analysis
        },
        "timestamp": int(time.time())
    }


@router.post("/usage/record")
async def record_usage(user_id: int, usage_type: str, count: int = 1):
    """
    Record usage for a user (internal endpoint).
    """
    service = _get_billing_service()
    if not service:
        return {"recorded": False, "reason": "Billing service not available"}
    
    if usage_type not in ["trade", "api_call", "ai_analysis"]:
        raise HTTPException(400, f"Invalid usage type: {usage_type}")
    
    record = await service.record_usage(user_id, usage_type, count)
    
    return {
        "recorded": True,
        "usage_type": usage_type,
        "count": count,
        "timestamp": int(time.time())
    }


@router.get("/limits/check")
async def check_limit(user_id: int, limit_type: str):
    """
    Check if user is within a specific limit.
    """
    service = _get_billing_service()
    if not service:
        return {
            "allowed": True,
            "reason": "Billing service not available - no limits enforced",
            "timestamp": int(time.time())
        }
    
    result = await service.check_limit(user_id, limit_type)
    return {
        **result,
        "timestamp": int(time.time())
    }


# ============================================================================
# INVOICE ENDPOINTS
# ============================================================================

@router.get("/invoices")
async def get_invoices(user_id: int = 1):
    """
    Get user's invoice history.
    """
    service = _get_billing_service()
    if not service:
        return {
            "available": False,
            "invoices": [],
            "timestamp": int(time.time())
        }
    
    invoices = await service.get_user_invoices(user_id)
    
    return {
        "invoices": [inv.model_dump() for inv in invoices],
        "count": len(invoices),
        "timestamp": int(time.time())
    }



# ============================================================================
# STRIPE INTEGRATION (WEBHOOKS & CHECKOUT)
# ============================================================================

@router.post("/create-checkout-session")
async def create_checkout_session(price_id: str, success_url: str, cancel_url: str, user_id: int = 1):
    """Create Stripe Checkout Session URL for redirect."""
    try:
        url = await StripeService.create_checkout_session(user_id, price_id, success_url, cancel_url)
        return {"url": url}
    except Exception as e:
        raise HTTPException(400, str(e))

@router.post("/portal-session")
async def create_portal_session(return_url: str, user_id: int = 1):
    """Create Customer Portal URL."""
    # Need to fetch customer_id from DB/Subscription service
    # For now, using mock or fetching from singleton if available
    service = _get_billing_service()
    if not service: raise HTTPException(503, "Billing unavailable")
    
    sub = await service.get_user_subscription(user_id)
    if not sub or not sub.stripe_customer_id:
        raise HTTPException(400, "User has no Stripe Customer ID")
        
    try:
        url = await StripeService.create_portal_session(sub.stripe_customer_id, return_url)
        return {"url": url}
    except Exception as e:
        raise HTTPException(400, str(e))

@router.post("/webhook")
async def stripe_webhook(request: Request):
    """Stripe Webhook Handler."""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    try:
        event = await StripeService.construct_event(payload, sig_header)
    except Exception as e:
        logger.warning(f"Webhook Signature Error: {e}")
        raise HTTPException(400, "Invalid payload or signature")
    
    # Process event
    logger.info(f"Stripe Event: {event['type']}")
    
    # Handle subscription events
    if event['type'] in ["customer.subscription.created", "customer.subscription.updated", "customer.subscription.deleted"]:
        # Update local subscription state (Logic to be implemented in BillingService)
        pass
        
    return {"status": "success"}

# ============================================================================
# PAYMENT METHOD ENDPOINTS
# ============================================================================

@router.get("/payment-methods")
async def get_payment_methods(user_id: int = 1):
    """
    Get user's saved payment methods.
    """
    service = _get_billing_service()
    if not service:
        return {
            "available": False,
            "methods": [],
            "timestamp": int(time.time())
        }
    
    methods = await service.get_user_payment_methods(user_id)
    
    # Mask sensitive data
    safe_methods = []
    for m in methods:
        safe_methods.append({
            "id": m.id,
            "type": m.type,
            "brand": m.brand,
            "last_four": m.last_four,
            "exp_month": m.exp_month,
            "exp_year": m.exp_year,
            "is_default": m.is_default
        })
    
    return {
        "methods": safe_methods,
        "count": len(safe_methods),
        "timestamp": int(time.time())
    }


# ============================================================================
# STATUS ENDPOINT
# ============================================================================

@router.get("/status")
async def get_billing_status():
    """
    Get billing service health status.
    """
    try:
        from services.billing import get_billing_status, is_stripe_available
        return {
            "service": "billing",
            **get_billing_status(),
            "timestamp": int(time.time())
        }
    except ImportError:
        return {
            "service": "billing",
            "available": False,
            "error": "Billing service not installed",
            "timestamp": int(time.time())
        }
