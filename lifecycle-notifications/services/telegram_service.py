"""
LIFECYCLE-NOTIFICATIONS TELEGRAM SERVICE - Standalone v6.1
"""
import logging
import httpx
import sys
import os
from typing import Optional

# Setup path for shared
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from config import TELEGRAM_CONFIG

TELEGRAM_BOT_TOKEN = TELEGRAM_CONFIG["bot_token"]
TELEGRAM_CHAT_ID = TELEGRAM_CONFIG["chat_id"]
logger = logging.getLogger("lifecycle-notifications.telegram")
class TelegramService:
    """Telegram service for sending notifications"""
    def __init__(self):
        self.bot_token = TELEGRAM_BOT_TOKEN
        self.chat_id = TELEGRAM_CHAT_ID
        self.enabled = bool(self.bot_token and self.chat_id)
        self.api_url = (
            f"https://api.telegram.org/bot{self.bot_token}" if self.bot_token else None
        )
        if not self.enabled:
            logger.warning("Telegram service disabled (missing config)")
    async def send_message(
        self, message: str, parse_mode: str = "HTML", chat_id: Optional[str] = None
    ) -> bool:
        """Send a message to Telegram"""
        if not self.bot_token:
            logger.warning("Telegram bot token missing")
            return False
        target_chat_id = chat_id or self.chat_id
        if not target_chat_id:
            logger.warning("No chat_id provided")
            return False
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_url}/sendMessage",
                    json={
                        "chat_id": target_chat_id,
                        "text": message,
                        "parse_mode": parse_mode,
                        "disable_web_page_preview": True,
                    },
                    timeout=10.0,
                )
                if response.status_code == 200: # TODO: Extract Magic Number to Constant
                    logger.info("Telegram message sent")
                    return True
                else:
                    logger.error(f"Telegram API error: {response.status_code}")
                    return False
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")
            return False
telegram_service = TelegramService()
