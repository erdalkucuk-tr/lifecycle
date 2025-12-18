"""
Stripe Service Adapter
Handles low-level Stripe API interactions, Webhook processing, and Checkout Sessions.
"""
import os
import stripe
import logging
from typing import Optional, Dict, Any
from fastapi import Request

logger = logging.getLogger("stripe-service")

# Initialize Stripe
stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "sk_test_placeholder")
stripe.api_version = "2023-10-16"

# Webhook Secret (from Dashboard)
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")

class StripeService:
    @staticmethod
    async def create_checkout_session(
        user_id: int, 
        price_id: str, 
        success_url: str, 
        cancel_url: str
    ) -> str:
        """Create a Stripe Checkout Session for subscription."""
        if not stripe.api_key or "placeholder" in stripe.api_key:
            # Mock mode if no key
            return f"https://checkout.stripe.com/mock/{user_id}/{price_id}"
            
        try:
            session = stripe.checkout.Session.create(
                payment_method_types=["card"],
                line_items=[{"price": price_id, "quantity": 1}],
                mode="subscription",
                success_url=success_url,
                cancel_url=cancel_url,
                client_reference_id=str(user_id),
                metadata={"user_id": str(user_id)}
            )
            return session.url
        except Exception as e:
            logger.error(f"Stripe Checkout Error: {e}")
            raise e

    @staticmethod
    async def create_portal_session(customer_id: str, return_url: str) -> str:
        """Create a Customer Portal session for managing billing."""
        try:
            session = stripe.billing_portal.Session.create(
                customer=customer_id,
                return_url=return_url
            )
            return session.url
        except Exception as e:
            logger.error(f"Stripe Portal Error: {e}")
            raise e

    @staticmethod
    async def construct_event(payload: bytes, sig_header: str) -> stripe.Event:
        """Construct and verify Stripe Webhook event."""
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, STRIPE_WEBHOOK_SECRET
            )
            return event
        except ValueError as e:
            # Invalid payload
            raise e
        except stripe.error.SignatureVerificationError as e:
            # Invalid signature
            raise e

    @staticmethod
    async def get_customer(customer_id: str) -> stripe.Customer:
        return stripe.Customer.retrieve(customer_id)

    @staticmethod
    async def create_customer(email: str, name: str) -> stripe.Customer:
        return stripe.Customer.create(email=email, name=name)
