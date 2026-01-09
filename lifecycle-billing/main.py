from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import os
import sys

load_dotenv()

"""
💳 LIFECYCLE BILLING - Billing & Subscription Service
Port: 8012
Handles: Subscriptions, Payments, Invoices, Stripe Integration
"""

# Local Internal Imports
sys.path.insert(0, os.path.dirname(__file__))
from internal.config import ALLOWED_ORIGINS, SERVICE_REGISTRY
from internal.utils.logging_config import setup_logging

SERVICE_NAME = "lifecycle-billing"
PORT = SERVICE_REGISTRY["billing"]["port"] # 8012

# Setup logging
logger = setup_logging(SERVICE_NAME)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"💳 {SERVICE_NAME} Service Starting... (Port: {PORT})")
    yield
    logger.info(f"🛑 {SERVICE_NAME} Service Stopping...")

app = FastAPI(title="Lifecycle Billing Service", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
from routers import billing, subscriptions, rewards, webhook

app.include_router(billing.router, prefix="/api/v1/billing")
app.include_router(subscriptions.router, prefix="/api/v1/subscriptions")
app.include_router(rewards.router, prefix="/api/v1/rewards")
app.include_router(webhook.router, prefix="/api/v1/webhooks")

@app.get("/")
async def root():
    return {"service": SERVICE_NAME, "version": "1.0.0", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": SERVICE_NAME}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)