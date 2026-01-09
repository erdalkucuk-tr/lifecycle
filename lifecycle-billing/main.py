from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
"""

from dotenv import load_dotenv
load_dotenv()

LIFECYCLE BILLING - Billing & Subscription Service
Port: 8012
Handles: Subscriptions, Payments, Invoices, Stripe Integration
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.config import ALLOWED_ORIGINS
from shared.utils.logging_config import setup_logging
logger = setup_logging("lifecycle-billing")
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("💳 Lifecycle Billing Service Starting...")
    yield
    logger.info("🛑 Lifecycle Billing Service Stopping...")
app = FastAPI(title="Lifecycle Billing Service", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/")
async def root():
    return {"service": "lifecycle-billing", "version": "1.0.0", "status": "running"}
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "billing"}
# TODO: Import routers from lifecycle-core
# from routers import subscriptions, payments, invoices, stripe_webhook
# app.include_router(subscriptions.router, prefix="/api/v1/subscriptions")
# app.include_router(payments.router, prefix="/api/v1/payments")
# app.include_router(invoices.router, prefix="/api/v1/invoices")
# app.include_router(stripe_webhook.router, prefix="/api/v1/webhooks/stripe")
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8012)  # nosec B104