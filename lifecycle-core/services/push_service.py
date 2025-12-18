"""
Web Push Notification Service
Sends browser push notifications using VAPID
"""

import os
import json
import logging
from typing import Optional
import httpx

logger = logging.getLogger("push-service")

VAPID_PUBLIC_KEY = os.getenv("VAPID_PUBLIC_KEY", "")
VAPID_PRIVATE_KEY = os.getenv("VAPID_PRIVATE_KEY", "")
VAPID_EMAIL = os.getenv("VAPID_EMAIL", "mailto:admin@lifecycle.tr")


class PushNotificationService:
    """Web Push notification service using VAPID"""
    
    def __init__(self):
        self.enabled = bool(VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY)
        if not self.enabled:
            logger.warning("Push notifications disabled: VAPID keys not configured")
    
    async def send_push(self, subscription: dict, title: str, body: str, 
                        icon: str = "/icons/icon-192x192.png",
                        url: str = "/dashboard",
                        tag: str = "lifecycle") -> bool:
        """
        Send a push notification to a subscriber
        
        Args:
            subscription: Push subscription object with endpoint and keys
            title: Notification title
            body: Notification body text
            icon: Icon URL
            url: Click action URL
            tag: Notification tag for grouping
        """
        if not self.enabled:
            logger.warning("Push not sent: service disabled")
            return False
        
        try:
            # Try using pywebpush if available
            try:
                from pywebpush import webpush, WebPushException
                
                payload = json.dumps({
                    "title": title,
                    "body": body,
                    "icon": icon,
                    "data": {"url": url},
                    "tag": tag
                })
                
                webpush(
                    subscription_info=subscription,
                    data=payload,
                    vapid_private_key=VAPID_PRIVATE_KEY,
                    vapid_claims={"sub": VAPID_EMAIL}
                )
                
                logger.info(f"Push notification sent: {title}")
                return True
                
            except ImportError:
                logger.warning("pywebpush not installed, using fallback")
                # Fallback: Just log the notification
                logger.info(f"[PUSH] Would send: {title} - {body}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to send push notification: {e}")
            return False
    
    async def send_trade_notification(self, subscription: dict, symbol: str, 
                                       side: str, action: str, pnl: float = None) -> bool:
        """Send trade-related push notification"""
        
        if action == "opened":
            emoji = "🟢" if side == "BUY" else "🔴"
            title = f"{emoji} İşlem Açıldı"
            body = f"{symbol} - {side} pozisyonu açıldı"
        elif action == "closed":
            if pnl is not None and pnl >= 0:
                emoji = "✅"
                title = f"{emoji} Kârlı İşlem"
                body = f"{symbol} - +${pnl:.2f} kâr"
            else:
                emoji = "❌"
                title = f"{emoji} Zararlı İşlem"
                body = f"{symbol} - ${pnl:.2f} zarar"
        elif action == "stop_loss":
            title = "🛑 Stop Loss"
            body = f"{symbol} - Stop loss tetiklendi"
        elif action == "take_profit":
            title = "🎯 Take Profit"
            body = f"{symbol} - Hedef fiyata ulaşıldı"
        else:
            title = f"📊 {symbol}"
            body = f"{action}"
        
        return await self.send_push(subscription, title, body, tag="trade")
    
    async def send_risk_alert(self, subscription: dict, alert_type: str, 
                               message: str, severity: str = "WARNING") -> bool:
        """Send risk alert push notification"""
        
        icons = {
            "INFO": "ℹ️",
            "WARNING": "⚠️",
            "ERROR": "🚨",
            "CRITICAL": "🔴"
        }
        
        emoji = icons.get(severity, "⚠️")
        title = f"{emoji} Risk Uyarısı"
        body = f"{alert_type}: {message}"
        
        return await self.send_push(subscription, title, body, 
                                     url="/dashboard", tag="risk-alert")
    
    async def send_daily_summary(self, subscription: dict, trades: int, 
                                   pnl: float, win_rate: float) -> bool:
        """Send daily summary push notification"""
        
        emoji = "📈" if pnl >= 0 else "📉"
        title = f"{emoji} Günlük Özet"
        body = f"{trades} işlem | ${pnl:+.2f} | %{win_rate:.0f} win rate"
        
        return await self.send_push(subscription, title, body, 
                                     url="/reports", tag="daily-summary")


# Singleton
_push_service: Optional[PushNotificationService] = None

def get_push_service() -> PushNotificationService:
    """Get the singleton push service instance"""
    global _push_service
    if _push_service is None:
        _push_service = PushNotificationService()
    return _push_service


# Convenience functions
async def push_trade_opened(subscription: dict, symbol: str, side: str) -> bool:
    return await get_push_service().send_trade_notification(subscription, symbol, side, "opened")

async def push_trade_closed(subscription: dict, symbol: str, side: str, pnl: float) -> bool:
    return await get_push_service().send_trade_notification(subscription, symbol, side, "closed", pnl)

async def push_risk_alert(subscription: dict, alert_type: str, message: str, severity: str = "WARNING") -> bool:
    return await get_push_service().send_risk_alert(subscription, alert_type, message, severity)
