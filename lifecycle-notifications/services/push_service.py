"""
LIFECYCLE-NOTIFICATIONS PUSH SERVICE - Standalone v6.1
Web Push notifications via VAPID
"""

import logging
import os
import sys

# Setup path for shared
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from config import NOTIFICATIONS_CONFIG
VAPID_CONFIG = NOTIFICATIONS_CONFIG["vapid"]

try:
    from pywebpush import webpush
except ImportError:
    webpush = None


logger = logging.getLogger("push-service")


class PushService:
    """Web Push notification service"""

    def __init__(self):
        self.public_key = VAPID_CONFIG.get("public_key", "")
        self.private_key = VAPID_CONFIG.get("private_key", "")
        self.email = VAPID_CONFIG.get("email", "")
        self.enabled = bool(self.public_key and self.private_key)

        if not self.enabled:
            logger.warning("Push service disabled (missing VAPID keys)")

    async def send_push(
        self,
        subscription: dict,
        title: str,
        body: str,
        icon: str = "/icons/icon-192x192.png",
        url: str = "/dashboard",
    ) -> bool:
        """Send a web push notification"""
        if not self.enabled:
            logger.warning("Push notifications disabled")
            return False

        try:

            payload = {
                "title": title,
                "body": body,
                "icon": icon,
                "url": url,
                "badge": "/icons/badge-72x72.png",
            }

            webpush(
                subscription_info=subscription,
                data=str(payload),
                vapid_private_key=self.private_key,
                vapid_claims={"sub": self.email},
            )

            logger.info(f"Push notification sent: {title}")
            return True

        except ImportError:
            logger.warning("pywebpush not installed")
            return False
        except Exception as e:
            logger.error(f"Failed to send push notification: {e}")
            return False


push_service = PushService()
