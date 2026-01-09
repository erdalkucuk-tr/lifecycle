"""
LIFECYCLE-CORE TELEGRAM SERVICE - Merkezi Entegrasyon v5.2
Redis üzerinden notification servisine delege eder.
"""

import logging
import sys
import os
from typing import Optional

# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


TELEGRAM_BOT_TOKEN = TELEGRAM_CONFIG["bot_token"]
FRONTEND_URL = SERVICE_REGISTRY["web"]["external_url"]
_CENTRAL_CONFIG_LOADED = True

logger = logging.getLogger("lifecycle-telegram")


class TelegramService:
    """Telegram service - delegates to notification microservice"""

    def __init__(self):
        self.bot_token = TELEGRAM_BOT_TOKEN
        self.enabled = bool(self.bot_token)

        if not self.enabled:
            logger.warning("Telegram bot token not configured")

    async def send_message(
        self, chat_id: str, message: str, parse_mode: str = "HTML"
    ) -> bool:
        """Delegate to notification microservice via Redis"""
        try:
            import json

            redis = await get_redis_client()
            await redis.publish(
                "notification_events",
                json.dumps(
                    {
                        "type": "TELEGRAM",
                        "data": {
                            "message": message,
                            "parse_mode": parse_mode,
                            "chat_id": chat_id,
                        },
                    }
                ),
            )
            logger.info(f"Telegram delegated (chat: {chat_id})")
            return True
        except Exception as e:
            logger.error(f"Failed to delegate Telegram: {e}")
            return False

    async def send_welcome_message(self, chat_id: str, user_name: str) -> bool:
        message = f"🎉 <b>Hoş Geldiniz, {user_name}!</b>\n\nLifecycle Scalping AI'ya başarıyla kayıt oldunuz."
        return await self.send_message(chat_id, message)

    async def send_approval_notification(self, chat_id: str, user_name: str) -> bool:
        message = f"✅ <b>Hesabınız Onaylandı!</b>\n\nMerhaba {user_name}, platformunuz aktif.\n👉 {FRONTEND_URL}/login"
        return await self.send_message(chat_id, message)

    async def send_rejection_notification(
        self, chat_id: str, user_name: str, reason: Optional[str] = None
    ) -> bool:
        reason_text = f"\n<b>Neden:</b> {reason}" if reason else ""
        message = f"❌ <b>Başvuru Durumu</b>\n\nMerhaba {user_name}, başvurunuz onaylanamamıştır.{reason_text}"
        return await self.send_message(chat_id, message)

    async def send_trade_alert(
        self,
        chat_id: str,
        symbol: str,
        action: str,
        price: float,
        quantity: float,
        pnl: Optional[float] = None,
    ) -> bool:
        emoji = "🟢" if action.upper() == "BUY" else "🔴"
        pnl_text = f"\n💰 P&L: ${pnl:+.2f}" if pnl else ""
        message = f"{emoji} <b>İşlem</b>\n\n{symbol} {action.upper()}\nFiyat: ${price:.5f}\nMiktar: {quantity:.4f}{pnl_text}"
        return await self.send_message(chat_id, message)

    async def send_position_closed_alert(
        self,
        chat_id: str,
        symbol: str,
        entry_price: float,
        exit_price: float,
        pnl: float,
        pnl_pct: float,
    ) -> bool:
        emoji = "💚" if pnl > 0 else "❤️"
        message = f"{emoji} <b>Pozisyon Kapatıldı</b>\n\n{symbol}\nGiriş: ${entry_price:.5f}\nÇıkış: ${exit_price:.5f}\n💰 {pnl:+.2f} ({pnl_pct:+.2f}%)"
        return await self.send_message(chat_id, message)

    async def send_risk_warning(self, chat_id: str, message_text: str) -> bool:
        return await self.send_message(
            chat_id, f"⚠️ <b>Risk Uyarısı</b>\n\n{message_text}"
        )

    async def send_admin_notification(
        self, chat_id: str, title: str, details: str
    ) -> bool:
        return await self.send_message(chat_id, f"🔔 <b>{title}</b>\n\n{details}")


_telegram_service = TelegramService()
