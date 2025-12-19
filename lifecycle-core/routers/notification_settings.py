"""
Notification Settings API Router
Manages user notification preferences for Telegram, Email, and Push
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from typing import Optional, List
import logging
import json
import os

from routers.auth import get_current_user

logger = logging.getLogger("notification-router")
router = APIRouter(prefix="/notifications", tags=["Notifications"])

# Storage path
DATA_DIR = os.getenv("DATA_DIR", "./data")
SETTINGS_FILE = os.path.join(DATA_DIR, "notification_settings.json")


class NotificationSettings(BaseModel):
    # Telegram
    telegram_enabled: bool = False
    telegram_chat_id: Optional[str] = None
    telegram_trade_open: bool = True
    telegram_trade_close: bool = True
    telegram_stop_loss: bool = True
    telegram_take_profit: bool = True
    telegram_daily_report: bool = True
    telegram_risk_alert: bool = True
    
    # Email
    email_enabled: bool = False
    email_address: Optional[str] = None
    email_trade_open: bool = False
    email_trade_close: bool = True
    email_daily_report: bool = True
    email_weekly_report: bool = True
    email_risk_alert: bool = True
    
    # Push
    push_enabled: bool = False
    push_subscription: Optional[str] = None
    push_trade_open: bool = True
    push_trade_close: bool = True
    push_risk_alert: bool = True


class PushSubscription(BaseModel):
    endpoint: str
    keys: dict


def load_settings() -> dict:
    """Load all user settings"""
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {}


def save_settings(settings: dict):
    """Save all user settings"""
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(SETTINGS_FILE, 'w') as f:
        json.dump(settings, f, indent=2)


def get_user_settings(user_id: str) -> NotificationSettings:
    """Get settings for a specific user"""
    all_settings = load_settings()
    user_data = all_settings.get(user_id, {})
    return NotificationSettings(**user_data)


def save_user_settings(user_id: str, settings: NotificationSettings):
    """Save settings for a specific user"""
    all_settings = load_settings()
    all_settings[user_id] = settings.model_dump()
    save_settings(all_settings)


@router.get("/settings")
async def get_settings(user: dict = Depends(get_current_user)):
    """Get current notification settings"""
    user_id = user.get("sub", "default")
    settings = get_user_settings(user_id)
    return {
        "success": True,
        "data": settings.model_dump()
    }


@router.post("/settings")
async def update_settings(
    settings: NotificationSettings,
    user: dict = Depends(get_current_user)
):
    """Update notification settings"""
    user_id = user.get("sub", "default")
    save_user_settings(user_id, settings)
    logger.info(f"Updated notification settings for user {user_id}")
    return {
        "success": True,
        "message": "Settings updated successfully"
    }


@router.post("/telegram/test")
async def test_telegram(user: dict = Depends(get_current_user)):
    """Send a test Telegram notification"""
    from services.telegram_service import send_telegram_message
    
    user_id = user.get("sub", "default")
    settings = get_user_settings(user_id)
    
    if not settings.telegram_enabled or not settings.telegram_chat_id:
        raise HTTPException(400, "Telegram not configured")
    
    success = await send_telegram_message(
        "🧪 <b>Test Bildirimi</b>\n\nLifecycle.AI bildirimleri çalışıyor!",
        chat_id=settings.telegram_chat_id
    )
    
    if success:
        return {"success": True, "message": "Test notification sent"}
    raise HTTPException(500, "Failed to send test notification")


@router.post("/email/test")
async def test_email(user: dict = Depends(get_current_user)):
    """Send a test email notification"""
    from services.email_service import get_email_service
    
    user_id = user.get("sub", "default")
    settings = get_user_settings(user_id)
    
    if not settings.email_enabled or not settings.email_address:
        raise HTTPException(400, "Email not configured")
    
    service = get_email_service()
    success = await service.send_email(
        settings.email_address,
        "🧪 Test Bildirimi - Lifecycle.AI",
        """
        <html>
        <body style="font-family: Arial; background: #0B0E11; color: #EAECEF; padding: 20px;">
            <h1 style="color: #FCD535;">Test Bildirimi</h1>
            <p>Lifecycle.AI e-posta bildirimleri çalışıyor!</p>
        </body>
        </html>
        """
    )
    
    if success:
        return {"success": True, "message": "Test email sent"}
    raise HTTPException(500, "Failed to send test email")


@router.post("/push/subscribe")
async def subscribe_push(
    subscription: PushSubscription,
    user: dict = Depends(get_current_user)
):
    """Subscribe to push notifications"""
    user_id = user.get("sub", "default")
    settings = get_user_settings(user_id)
    
    settings.push_enabled = True
    settings.push_subscription = json.dumps(subscription.model_dump())
    
    save_user_settings(user_id, settings)
    logger.info(f"Push subscription added for user {user_id}")
    
    return {"success": True, "message": "Push notifications enabled"}


@router.post("/push/unsubscribe")
async def unsubscribe_push(user: dict = Depends(get_current_user)):
    """Unsubscribe from push notifications"""
    user_id = user.get("sub", "default")
    settings = get_user_settings(user_id)
    
    settings.push_enabled = False
    settings.push_subscription = None
    
    save_user_settings(user_id, settings)
    return {"success": True, "message": "Push notifications disabled"}


@router.get("/vapid-key")
async def get_vapid_key():
    """Get VAPID public key for push notifications"""
    vapid_public = os.getenv("VAPID_PUBLIC_KEY", "")
    if not vapid_public:
        raise HTTPException(500, "VAPID key not configured")
    return {"key": vapid_public}
