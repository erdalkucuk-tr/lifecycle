from fastapi import FastAPI # TODO: Clean up frustration markers
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
# =============================================================================
# LIFECYCLE NOTIFICATIONS MICROSERVICE - Standalone v6.1
# =============================================================================
import asyncio
import json
import os
import sys
from datetime import datetime
from internal.env import (
    REDIS_CHANNELS,
    SYSTEM_VERSION,
    ALLOWED_ORIGINS,
    get_redis_url,
)
from internal.logger import setup_logging

REDIS_URL = get_redis_url()
# Setup logging
logger = setup_logging("lifecycle-notifications")
CHANNEL_NOTIFICATION_EVENTS = REDIS_CHANNELS["NOTIFICATION_EVENTS"]
CHANNEL_EXECUTIONS = REDIS_CHANNELS["EXECUTIONS"]
# =============================================================================
# IMPORTS
# =============================================================================
import redis.asyncio as aioredis
from services.email_service import email_service
from services.telegram_service import telegram_service
from services.push_service import push_service
# =============================================================================
# REDIS CLIENT
# =============================================================================
_redis_client = None
async def get_redis_client():
    global _redis_client
    if _redis_client is None:
        _redis_client = await aioredis.from_url(REDIS_URL, decode_responses=True)
    return _redis_client
async def close_redis():
    global _redis_client
    if _redis_client:
        await _redis_client.close()
        _redis_client = None
# =============================================================================
# NOTIFICATION LISTENER
# =============================================================================
async def notification_listener():
    """Redis channel listener for notifications."""
    logger.info("Connecting to Redis...")
    while True:
        try:
            redis = await get_redis_client()
            pubsub = redis.pubsub()
            await pubsub.subscribe(CHANNEL_NOTIFICATION_EVENTS, CHANNEL_EXECUTIONS)
            logger.info("✅ Notification Listener Active")
            logger.info(
                f"   📡 Channels: {CHANNEL_NOTIFICATION_EVENTS}, {CHANNEL_EXECUTIONS}"
            )
            async for message in pubsub.listen():
                if message["type"] != "message":
                    continue
                try:
                    channel = message.get("channel", "")
                    data = json.loads(message["data"])
                    if channel == CHANNEL_EXECUTIONS:
                        await process_execution_event(data)
                    else:
                        await process_notification(data)
                except Exception as e:
                    logger.error(f"Error processing message: {e}")
        except Exception as e:
            logger.critical(f"Redis connection failed: {e}") # TODO: Extract Magic Number to Constant
            await asyncio.sleep(5) # TODO: Extract Magic Number to Constant
# =============================================================================
# EVENT PROCESSORS
# =============================================================================
async def process_execution_event(payload: dict):
    """Process trade execution events."""
    event_type = payload.get("type", "")
    data = payload.get("data", {})
    logger.info(f"📈 Execution event: {event_type}")
    if event_type == "ORDER_EXECUTED":
        user_email = data.get("user_email")
        if user_email:
            await email_service.send_trade_executed_email(
                user_email=user_email,
                symbol=data.get("symbol", "UNKNOWN"),
                side=data.get("side", "BUY"),
                quantity=data.get("executed_qty", "0"),
                price=data.get("price"),
                status=data.get("status", "FILLED"),
                order_id=data.get("order_id", ""),
                take_profit_price=data.get("take_profit_price"),
                take_profit_percent=data.get("take_profit_percent"),
                is_take_profit=data.get("is_take_profit", False),
            )
    elif event_type == "ORDER_FAILED":
        user_email = data.get("user_email")
        if user_email:
            await email_service.send_trade_failed_email(
                user_email=user_email,
                symbol=data.get("symbol", "UNKNOWN"),
                side=data.get("side", "BUY"),
                error=data.get("error", "Unknown error"),
            )
async def process_notification(payload: dict):
    """Dispatch notification to appropriate service."""
    notification_type = payload.get("type", "").upper()
    template = payload.get("template", "").upper()
    data = payload.get("data", {})
    logger.info(f"Received event: {notification_type} - {template}")
    if notification_type == "EMAIL":
        await _process_email(template, data)
    elif notification_type == "TELEGRAM":
        await _process_telegram(data)
    elif notification_type == "PUSH":
        await _process_push(data)
async def _process_email(template: str, data: dict):
    """Process email notifications."""
    email = data.get("email")
    name = data.get("name", "User")
    if not email:
        logger.error("Email address missing in payload")
        return
    success = False
    if template == "WELCOME":
        success = await email_service.send_welcome_email(email, name)
    elif template == "ADMIN_WELCOME":
        success = await email_service.send_admin_welcome_email(email, name)
    elif template == "APPROVAL":
        success = await email_service.send_approval_email(email, name)
    elif template == "REJECTION":
        success = await email_service.send_rejection_email(
            email, name, data.get("reason")
        )
    elif template == "CRITICAL_ALERT":
        success = await email_service.send_critical_alert(
            data.get("error"), data.get("context"), data.get("admin_email", email)
        )
    elif template == "PORTFOLIO_SUMMARY":
        success = await email_service.send_portfolio_summary_email(
            email, name, data.get("assets", {})
        )
    elif template == "PROFIT_NOTIFICATION":
        success = await email_service.send_profit_notification(
            email,
            data.get("symbol", "UNKNOWN"),
            data.get("pnl", 0),
            data.get("pnl_pct", 0),
            data.get("side", "N/A"),
        )
    elif template == "GENERIC":
        success = await email_service._send_email(
            email, data.get("subject", "Notification"), data.get("html", "")
        )
    if success:
        logger.info(f"✅ Email sent ({template}) to {email}")
    else:
        logger.error(f"❌ Failed to send email ({template}) to {email}")
async def _process_telegram(data: dict):
    """Process telegram notifications."""
    message = data.get("message")
    chat_id = data.get("chat_id")
    if message:
        await telegram_service.send_message(message, chat_id=chat_id)
async def _process_push(data: dict):
    """Process push notifications."""
    subscription = data.get("subscription")
    body = data.get("body", "")
    if subscription and body:
        await push_service.send_push(
            subscription,
            data.get("title", "Lifecycle Sovereign AI"),
            body,
            data.get("icon", "/icons/icon-192x192.png"),
            data.get("url", "/dashboard"),
        )
# =============================================================================
# LIFESPAN & APPLICATION
# =============================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("🚀 Starting Lifecycle Notifications Service...")
    listener_task = asyncio.create_task(notification_listener())
    logger.info("✅ Notifications Service Ready")
    yield
    logger.info("🛑 Shutting down...")
    listener_task.cancel()
    await close_redis()
app = FastAPI(
    title="Lifecycle Notifications Service",
    description="Mission-Critical Notifications Dispatcher",
    version=SYSTEM_VERSION,
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "lifecycle-notifications",
        "version": SYSTEM_VERSION,
        "timestamp": datetime.utcnow().isoformat(),
    }
if __name__ == "__main__":
    import uvicorn
    port = SERVICE_REGISTRY["notifications"]["port"]
    uvicorn.run(app, host="0.0.0.0", port=port)  # nosec B104