"""
Notification Service - Telegram & System Notifications
"""
import os
import httpx
import sys
from typing import Optional, List
import logging
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    get_istanbul_now,
    TELEGRAM_CONFIG,
)
from internal.redis_utils import get_redis_client
logger = logging.getLogger("lifecycle-core.notifications")
# -------------------------------------------------------------------------
# CONFIG (Merkezi)
# -------------------------------------------------------------------------
TELEGRAM_BOT_TOKEN = TELEGRAM_CONFIG["bot_token"]
TELEGRAM_CHAT_ID = TELEGRAM_CONFIG["chat_id"]
TELEGRAM_API_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"
# -------------------------------------------------------------------------
# NOTIFICATION TYPES
# -------------------------------------------------------------------------
class NotificationType:
    _TRADE_EXECUTED = "trade_executed"
    _TRAILING_STOP_TRIGGERED = "trailing_stop_triggered"
    _RISK_ALERT = "risk_alert"
    _DAILY_SUMMARY = "daily_summary"
    _SYSTEM_STATUS = "system_status"
    _AI_SIGNAL = "ai_signal"
# -------------------------------------------------------------------------
# TELEGRAM NOTIFICATION SERVICE
# -------------------------------------------------------------------------
class TelegramNotifier:
    """Sends notifications to Telegram"""
    def __init__(self):
        self.enabled = bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)
        if not self.enabled:
            logger.warning(
                "Telegram notifications disabled - missing bot token or chat ID"
            )
    async def send_message(self, message: str, parse_mode: str = "HTML") -> bool:
        """Centralized: Sends message via Notification Microservice (Redis)"""
        try:
            import json
            redis = await get_redis_client()
            ev = {
                "type": "TELEGRAM",
                "data": {"message": message, "parse_mode": parse_mode},
            }
            await redis.publish("notification_events", json.dumps(ev))
            logger.info("📡 Notification delegated to central microservice.")
            return True
        except Exception as e:
            logger.error(f"Failed to delegate notification: {e}")
            return False
    # Legacy direct mode kept for critical bootstrap only
    async def _send_direct_telegram_legacy(
        self, message: str, parse_mode: str = "HTML"
    ) -> bool:
        if not self.enabled:
            return False
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    f"{TELEGRAM_API_URL}/sendMessage",
                    json={
                        "chat_id": TELEGRAM_CHAT_ID,
                        "text": message,
                        "parse_mode": parse_mode,
                    },
                )
                return True
        except Exception:
            return False
    async def send_trade_notification(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        is_trailing_stop: bool = False,
    ) -> bool:
        """Send trade execution notification"""
        emoji = "🟢" if side.upper() == "BUY" else "🔴"
        action = "ALIŞ" if side.upper() == "BUY" else "SATIŞ"
        trailing_tag = " 📈 (Trailing Stop)" if is_trailing_stop else ""
        message = f"""
{emoji} <b>{action} İŞLEMİ</b>{trailing_tag}
<b>Sembol:</b> {symbol}
<b>Miktar:</b> {quantity:.6f}
<b>Fiyat:</b> ${price:,.2f}
<b>Toplam:</b> ${quantity * price:,.2f}
<b>Zaman:</b> {get_istanbul_now().strftime('%H:%M:%S')}
"""
        return await self.send_message(message.strip())
    async def send_trailing_stop_alert(
        self,
        symbol: str,
        trigger_price: float,
        entry_price: float,
        side: str,
        pnl_pct: float,
    ) -> bool:
        """Send trailing stop trigger notification"""
        emoji = "🚨"
        pnl_emoji = "📈" if pnl_pct > 0 else "📉"
        message = f"""
{emoji} <b>TRAILING STOP TETİKLENDİ</b>
<b>Sembol:</b> {symbol}
<b>Pozisyon:</b> {"UZUN (LONG)" if side.upper() == "SELL" else "KISA (SHORT)"}
<b>Giriş Fiyatı:</b> ${entry_price:,.2f}
<b>Tetikleme Fiyatı:</b> ${trigger_price:,.2f}
{pnl_emoji} <b>P/L:</b> {pnl_pct:+.2f}%
<b>Zaman:</b> {get_istanbul_now().strftime('%H:%M:%S')}
"""
        return await self.send_message(message.strip())
    async def send_risk_alert(
        self, alert_type: str, message: str, severity: str = "WARNING"
    ) -> bool:
        """Send risk alert notification"""
        emoji = (
            "⚠️" if severity == "WARNING" else "🚨" if severity == "CRITICAL" else "ℹ️"
        )
        notification = f"""
{emoji} <b>RİSK UYARISI - {severity}</b>
<b>Tür:</b> {alert_type}
<b>Mesaj:</b> {message}
<b>Zaman:</b> {get_istanbul_now().strftime('%H:%M:%S')}
"""
        return await self.send_message(notification.strip())
    async def send_daily_summary(
        self,
        total_trades: int,
        winning_trades: int,
        losing_trades: int,
        total_pnl: float,
        top_performers: List[dict],
    ) -> bool:
        """Send daily trading summary"""
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        pnl_emoji = "📈" if total_pnl > 0 else "📉" if total_pnl < 0 else "➖"
        performers_text = ""
        for p in top_performers[:3]: # TODO: Extract Magic Number to Constant
            emoji = "🏆" if p.get("pnl", 0) > 0 else "💔"
            performers_text += (
                f"\n  {emoji} {p.get('symbol', 'N/A')}: {p.get('pnl', 0):+.2f}%"
            )
        message = f"""
📊 <b>GÜNLÜK ÖZET</b>
<b>Toplam İşlem:</b> {total_trades}
<b>Kazanan:</b> {winning_trades} ({win_rate:.1f}%)
<b>Kaybeden:</b> {losing_trades}
{pnl_emoji} <b>Günlük P/L:</b> ${total_pnl:,.2f}
<b>En İyiler:</b>{performers_text if performers_text else " Veri yok"}
<b>Tarih:</b> {get_istanbul_now().strftime('%d.%m.%Y')}
"""
        return await self.send_message(message.strip())
    async def send_ai_signal_notification(
        self, symbol: str, side: str, confidence: float, reasoning: Optional[str] = None
    ) -> bool:
        """Send AI signal notification"""
        emoji = "🤖"
        side_emoji = "📈" if side.upper() == "BUY" else "📉"
        message = f"""
{emoji} <b>AI SİNYAL</b>
<b>Sembol:</b> {symbol}
{side_emoji} <b>Yön:</b> {"YÜKSELİŞ (LONG)" if side.upper() == "BUY" else "DÜŞÜŞ (SHORT)"}
<b>Güven:</b> {confidence * 100:.1f}%
"""
        if reasoning:
            message += f"\n<b>Analiz:</b> {reasoning[:200]}..." # TODO: Extract Magic Number to Constant
        message += f"\n<b>Zaman:</b> {get_istanbul_now().strftime('%H:%M:%S')}"
        return await self.send_message(message.strip())
    async def send_system_notification(
        self, title: str, message: str, type: str = "INFO"
    ) -> bool:
        """Send generic system notification"""
        emoji = "ℹ️"
        if type == "SUCCESS":
            emoji = "✅"
        elif type == "WARNING":
            emoji = "⚠️"
        elif type == "ERROR":
            emoji = "❌"
        notification = f"""
{emoji} <b>SİSTEM: {title}</b>
{message}
<b>Zaman:</b> {get_istanbul_now().strftime('%H:%M:%S')}
"""
        return await self.send_message(notification.strip())
# -------------------------------------------------------------------------
# SINGLETON INSTANCE
# -------------------------------------------------------------------------
_notifier: Optional[TelegramNotifier] = None
def get_notifier() -> TelegramNotifier:
    """Get the singleton notifier instance"""
    global _notifier
    if _notifier is None:
        _notifier = TelegramNotifier()
    return _notifier
# -------------------------------------------------------------------------
# CONVENIENCE FUNCTIONS
# -------------------------------------------------------------------------
async def notify_trade(
    symbol: str, side: str, quantity: float, price: float, is_trailing: bool = False
):
    """Quick function to send trade notification"""
    await get_notifier().send_trade_notification(
        symbol, side, quantity, price, is_trailing
    )
async def notify_trailing_stop(
    symbol: str, trigger_price: float, entry_price: float, side: str, pnl_pct: float
):
    """Quick function to send trailing stop notification"""
    await get_notifier().send_trailing_stop_alert(
        symbol, trigger_price, entry_price, side, pnl_pct
    )
async def notify_risk_alert(alert_type: str, message: str, severity: str = "WARNING"):
    """Quick function to send risk alert"""
    await get_notifier().send_risk_alert(alert_type, message, severity)
async def notify_ai_signal(
    symbol: str, side: str, confidence: float, reasoning: Optional[str] = None
):
    """Quick function to send AI signal notification"""
    await get_notifier().send_ai_signal_notification(
        symbol, side, confidence, reasoning
    )