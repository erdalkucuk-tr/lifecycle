"""
Telegram Bot Service
Sends notifications and alerts to users via Telegram.
"""
import requests
import logging
from typing import Optional
from datetime import datetime
from constants import TELEGRAM_BOT_TOKEN

logger = logging.getLogger("lifecycle-telegram")

class TelegramService:
    """Service for sending Telegram notifications"""
    
    def __init__(self):
        self.bot_token = TELEGRAM_BOT_TOKEN
        self.api_url = f"https://api.telegram.org/bot{self.bot_token}" if self.bot_token else None
        
        if not self.bot_token:
            logger.warning("Telegram bot token not configured")
    
    def send_message(self, chat_id: str, message: str, parse_mode: str = "HTML") -> bool:
        """
        Send message to Telegram user
        
        Args:
            chat_id: Telegram chat ID
            message: Message text (supports HTML)
            parse_mode: Message formatting (HTML or Markdown)
        
        Returns:
            bool: True if sent successfully
        """
        if not self.api_url:
            logger.error("Telegram bot not configured")
            return False
        
        try:
            url = f"{self.api_url}/sendMessage"
            data = {
                "chat_id": chat_id,
                "text": message,
                "parse_mode": parse_mode
            }
            
            response = requests.post(url, json=data, timeout=10)
            
            if response.status_code == 200:
                logger.info(f"Telegram message sent to {chat_id}")
                return True
            else:
                logger.error(f"Telegram API error: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {str(e)}")
            return False
    
    def send_welcome_message(self, chat_id: str, user_name: str) -> bool:
        """Send welcome message to new user"""
        message = f"""
🎉 <b>Hoş Geldiniz, {user_name}!</b>

Lifecycle Scalping AI'ya başarıyla kayıt oldunuz.

Hesabınız onaylandığında size bildirim göndereceğiz.

📊 <b>Özellikler:</b>
• AI destekli otomatik trading
• Spot ve Vadeli İşlemler
• Gerçek zamanlı analiz
• Risk yönetimi

Sorularınız için: support@lifecycle.tr
        """
        return self.send_message(chat_id, message)
    
    def send_approval_notification(self, chat_id: str, user_name: str) -> bool:
        """Send account approval notification"""
        message = f"""
✅ <b>Hesabınız Onaylandı!</b>

Merhaba {user_name},

Lifecycle Scalping AI platformuna erişiminiz aktif edildi.

🚀 Şimdi yapabilecekleriniz:
• Dashboard'a giriş yapın
• Botları başlatın
• İşlem yapmaya başlayın

Platformu kullanmaya başlamak için:
👉 https://lifecycle.tr/login

İyi işlemler dileriz! 💰
        """
        return self.send_message(chat_id, message)
    
    def send_rejection_notification(self, chat_id: str, user_name: str, reason: Optional[str] = None) -> bool:
        """Send account rejection notification"""
        reason_text = f"\n\n<b>Ret Nedeni:</b> {reason}" if reason else ""
        
        message = f"""
❌ <b>Başvuru Durumu</b>

Merhaba {user_name},

Maalesef başvurunuz şu anda onaylanamamıştır.{reason_text}

Gelecekte tekrar başvuruda bulunabilirsiniz.

Sorularınız için: support@lifecycle.tr
        """
        return self.send_message(chat_id, message)
    
    def send_trade_alert(
        self,
        chat_id: str,
        symbol: str,
        action: str,
        price: float,
        quantity: float,
        pnl: Optional[float] = None
    ) -> bool:
        """Send trading alert"""
        pnl_text = f"\n💰 <b>P&L:</b> ${pnl:+.2f}" if pnl is not None else ""
        
        emoji = "🟢" if action.upper() == "BUY" else "🔴"
        
        message = f"""
{emoji} <b>İşlem Bildirimi</b>

<b>Sembol:</b> {symbol}
<b>İşlem:</b> {action.upper()}
<b>Fiyat:</b> ${price:.5f}
<b>Miktar:</b> {quantity:.4f}{pnl_text}

<b>Zaman:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        return self.send_message(chat_id, message)
    
    def send_position_closed_alert(
        self,
        chat_id: str,
        symbol: str,
        entry_price: float,
        exit_price: float,
        pnl: float,
        pnl_pct: float
    ) -> bool:
        """Send position closed alert"""
        emoji = "💚" if pnl > 0 else "❤️"
        
        message = f"""
{emoji} <b>Pozisyon Kapatıldı</b>

<b>Sembol:</b> {symbol}
<b>Giriş:</b> ${entry_price:.5f}
<b>Çıkış:</b> ${exit_price:.5f}

💰 <b>Kar/Zarar:</b> ${pnl:+.2f} ({pnl_pct:+.2f}%)

<b>Zaman:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        return self.send_message(chat_id, message)
    
    def send_risk_warning(self, chat_id: str, message_text: str) -> bool:
        """Send risk warning"""
        message = f"""
⚠️ <b>Risk Uyarısı</b>

{message_text}

<b>Zaman:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        return self.send_message(chat_id, message)
    
    def send_admin_notification(self, chat_id: str, title: str, details: str) -> bool:
        """Send admin notification"""
        message = f"""
🔔 <b>{title}</b>

{details}

<b>Zaman:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        return self.send_message(chat_id, message)


# Singleton instance
telegram_service = TelegramService()
