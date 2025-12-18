"""
Telegram Notification Service for Lifecycle Trading System.
Sends trade alerts and system notifications to Telegram.
"""
import asyncio
import logging
import httpx
import os
from typing import Optional

logger = logging.getLogger("telegram")

# Configuration
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

async def send_telegram_message(message: str, parse_mode: str = "HTML") -> bool:
    """
    Send a message to Telegram.
    
    Args:
        message: The message text (supports HTML formatting)
        parse_mode: "HTML" or "Markdown"
    
    Returns:
        True if sent successfully, False otherwise
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logger.warning("Telegram not configured. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID.")
        return False
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": parse_mode
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=10)
            if response.status_code == 200:
                logger.info("Telegram message sent successfully")
                return True
            else:
                logger.error(f"Telegram API error: {response.text}")
                return False
    except Exception as e:
        logger.error(f"Failed to send Telegram message: {e}")
        return False

async def notify_trade_signal(
    symbol: str,
    side: str,
    confidence: float,
    price: float,
    stop_loss: Optional[float] = None,
    take_profit: Optional[float] = None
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
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    status: str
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
    emoji_map = {
        "INFO": "ℹ️",
        "WARNING": "⚠️",
        "ERROR": "🚨",
        "SUCCESS": "✅"
    }
    emoji = emoji_map.get(level, "📢")
    
    full_message = f"""
{emoji} <b>{title}</b>

{message}

<i>Lifecycle.TR | Sistem Bildirimi</i>
"""
    await send_telegram_message(full_message)
