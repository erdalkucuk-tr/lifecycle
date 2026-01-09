"""
Telegram Notification Service for Lifecycle Trading System.
Sends trade alerts and system notifications to Telegram.
"""

import logging
import os
import sys
from typing import Optional

logger = logging.getLogger("telegram")

# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


_TELEGRAM_BOT_TOKEN = TELEGRAM_CONFIG["bot_token"]
_TELEGRAM_CHAT_ID = TELEGRAM_CONFIG["chat_id"]


async def send_telegram_message(message: str, parse_mode: str = "HTML") -> bool:
    """
    Centralized: Sends message via Notification Microservice (Redis)
    Ensures 'Zero-Wait Protocol' and consistency.
    """
    try:
        import json

        redis = await get_redis_client()
        ev = {
            "type": "TELEGRAM",
            "data": {"message": message, "parse_mode": parse_mode},
        }
        await redis.publish("notification_events", json.dumps(ev))
        logger.info("📡 Telegram notification delegated to central microservice.")
        return True
    except Exception as e:
        logger.error(f"Failed to delegate Telegram: {e}")
        return False


async def notify_trade_signal(
    symbol: str,
    side: str,
    confidence: float,
    price: float,
    stop_loss: Optional[float] = None,
    take_profit: Optional[float] = None,
):
    """
    Send a trade signal notification.
    """
    emoji = "🟢" if side == "BUY" else "🔴"
    side_tr = "ALIM" if side == "BUY" else "SATIM"

    message = f"""
{emoji} <b>YENİ SİNYAL</b>

<b>Sembol:</b> {symbol}
<b>Yön:</b> {side_tr}
<b>Güven:</b> {confidence * 100:.0f}%
<b>Fiyat:</b> ${price:,.2f}
"""

    if stop_loss:
        message += f"<b>Stop-Loss:</b> ${stop_loss:,.2f}\n"
    if take_profit:
        message += f"<b>Take-Profit:</b> ${take_profit:,.2f}\n"

    message += f"\n<i>Lifecycle.TR | Otomatik Trading</i>"

    await send_telegram_message(message)


async def notify_execution(
    symbol: str, side: str, quantity: float, price: float, status: str
):
    """
    Send an execution report notification.
    """
    emoji = "✅" if status == "FILLED" else "⏳"
    side_tr = "ALIM" if side == "BUY" else "SATIM"

    message = f"""
{emoji} <b>İŞLEM GERÇEKLEŞTİ</b>

<b>Sembol:</b> {symbol}
<b>Yön:</b> {side_tr}
<b>Miktar:</b> {quantity}
<b>Fiyat:</b> ${price:,.2f}
<b>Durum:</b> {status}

<i>Lifecycle.TR | Otomatik Trading</i>
"""
    await send_telegram_message(message)


async def notify_system_alert(title: str, message: str, level: str = "INFO"):
    """
    Send a system alert notification.
    """
    emoji_map = {"INFO": "ℹ️", "WARNING": "⚠️", "ERROR": "🚨", "SUCCESS": "✅"}
    emoji = emoji_map.get(level, "📢")

    full_message = f"""
{emoji} <b>{title}</b>

{message}

<i>Lifecycle.TR | Sistem Bildirimi</i>
"""
    await send_telegram_message(full_message)