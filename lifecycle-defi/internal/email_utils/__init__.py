# ============================================================================= # TODO: Clean up frustration markers
# SHARED EMAIL MODULE - Merkezi Email Servisi v5.2
# =============================================================================
"""
Merkezi email gönderme servisi.
Tüm mikroservisler bu modülü kullanır.
"""
import smtplib
import logging
import sys
import os
from typing import Optional
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
from ..config.central_config import (
    SMTP_CONFIG,
    ADMIN_CONFIG,
    GOOGLE_AI_KEY,
    AI_CONFIG,
    get_service_url,
)
SMTP_ENABLED = SMTP_CONFIG["enabled"]
SMTP_HOST = SMTP_CONFIG["host"]
SMTP_PORT = SMTP_CONFIG["port"]
SMTP_USERNAME = SMTP_CONFIG["username"]
SMTP_PASSWORD = SMTP_CONFIG["password"]
SMTP_FROM_EMAIL = SMTP_CONFIG["from_email"]
SMTP_FROM_NAME = SMTP_CONFIG["from_name"]
FRONTEND_URL = get_service_url("web", internal=False) or "https://lifecycle.tr"
_CENTRAL_CONFIG_LOADED = True
# Google AI
try:
    if GOOGLE_AI_KEY:
        ai_client = genai.Client(api_key=GOOGLE_AI_KEY)
        ai_enabled = True
    else:
        ai_enabled = False
        ai_client = None
except ImportError:
    ai_enabled = False
    ai_client = None
logger = logging.getLogger("shared-email")
class SharedEmailService:
    """Merkezi email service"""
    def __init__(self):
        self.enabled = SMTP_ENABLED
        self.smtp_host = SMTP_HOST
        self.smtp_port = SMTP_PORT
        self.smtp_username = SMTP_USERNAME
        self.smtp_password = SMTP_PASSWORD
        self.from_email = SMTP_FROM_EMAIL
        self.from_name = SMTP_FROM_NAME
        self.frontend_url = FRONTEND_URL
    def _send_email(
        self,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: Optional[str] = None,
    ) -> bool:
        """Direct SMTP email sending"""
        if not self.enabled:
            logger.warning(f"Email skipped (SMTP disabled): {subject}")
            return False
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{self.from_name} <{self.from_email}>"
            msg["To"] = to_email
            if text_body:
                msg.attach(MIMEText(text_body, "plain"))
            msg.attach(MIMEText(html_body, "html"))
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)
            logger.info(f"Email sent: {subject}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False

    def send_email(self, to: str, subject: str, body: str) -> bool:
        """Public generic email sender"""
        return self._send_email(to_email=to, subject=subject, html_body=body)

    async def _generate_smart_content(self, prompt: str, fallback_text: str) -> str:
        """Use Google AI to generate dynamic email content"""
        if not ai_enabled or not ai_client:
            return fallback_text
        try:
            import asyncio
            response = await asyncio.to_thread(
                ai_client.models.generate_content,
                model=AI_CONFIG["model"],
                contents=prompt,
            )
            return response.text.strip()
        except Exception as e:
            logger.warning(f"AI Generation failed: {e}")
            return fallback_text
    async def send_welcome_email(self, user_email: str, user_name: str) -> bool:
        prompt = f"Write a welcoming email for a new registrant ({user_name}) for 'Lifecycle Sovereign AI'. In Turkish."
        fallback = f"Merhaba {user_name}, başvurunuz alındı."
        smart_text = await self._generate_smart_content(prompt, fallback)
        subject = "🛸 Başvurunuz Alındı - Lifecycle Sovereign AI"
        html_body = self._create_template(
            "REGISTRATION RECEIVED", "Başvurunuz İşleniyor", smart_text
        )
        return self._send_email(user_email, subject, html_body)
    async def send_admin_welcome_email(self, admin_email: str, admin_name: str) -> bool:
        prompt = f"Write a visionary welcome email for the first administrator ({admin_name}) of 'Lifecycle Sovereign AI'. In Turkish."
        fallback = f"Hoş geldiniz {admin_name}. Sisteme giriş yaptınız."
        smart_text = await self._generate_smart_content(prompt, fallback)
        subject = "🛸 Hükümranlık Başlıyor: Lifecycle Admin Hoş Geldiniz"
        html_body = self._create_template(
            "SOVEREIGN PROTOCOL", "Admin Girişi", smart_text
        )
        return self._send_email(admin_email, subject, html_body)
    async def send_approval_email(self, user_email: str, user_name: str) -> bool:
        prompt = f"Write a celebratory, high-end approval email for {user_name} who has just been granted access to 'Lifecycle Sovereign AI'. Tone: Exclusive, Professional. In Turkish."
        fallback = f"Tebrikler {user_name}, Lifecycle Sovereign AI platformuna erişim başvurunuz onaylandı."
        smart_text = await self._generate_smart_content(prompt, fallback)
        subject = "✅ Hesabınız Onaylandı: Hükümranlık Alanına Hoş Geldiniz"
        html_body = self._create_template(
            "ACCESS GRANTED",
            "Hükümranlık Başlıyor",
            smart_text,
            "Sisteme Giriş Yap",
            f"{self.frontend_url}/login",
        )
        return self._send_email(user_email, subject, html_body)
    async def send_rejection_email(
        self, user_email: str, user_name: str, reason: Optional[str] = None
    ) -> bool:
        prompt = f"Write a professional rejection email for {user_name}'s application to 'Lifecycle Sovereign AI'. Reason: '{reason}'. In Turkish."
        fallback = f"Merhaba {user_name}, başvurunuz onaylanamadı."
        smart_text = await self._generate_smart_content(prompt, fallback)
        subject = "Başvurunuz Hakkında: Lifecycle Sovereign AI"
        html_body = self._create_template(
            "APPLICATION STATUS", "Başvuru Sonucu", smart_text
        )
        return self._send_email(user_email, subject, html_body)
    async def send_critical_alert(
        self, error_message: str, context: str, admin_email: str = None
    ) -> bool:
        if not admin_email:
            admin_email = ADMIN_CONFIG["default_email"]
        subject = "🚨 KRİTİK ALARM: Sovereign Mind Müdahale Gerekiyor!"
        html_body = f"<h1>CRITICAL ALERT</h1><p><strong>Context:</strong> {context}</p><p><strong>Error:</strong> {error_message}</p>"
        return self._send_email(admin_email, subject, html_body)
    async def send_portfolio_summary_email(
        self, user_email: str, user_name: str, assets: dict
    ) -> bool:
        asset_list = ", ".join([f"{k}: {v}" for k, v in assets.items()])
        prompt = f"Prepare a brief, motivating portfolio summary for {user_name}. Assets: {asset_list}. In Turkish."
        fallback = (
            f"Merhaba {user_name}, portföyünüz aktif. Varlıklarınız: {asset_list}."
        )
        smart_summary = await self._generate_smart_content(prompt, fallback)
        subject = "📊 Filo Raporu: Güncel Portföy Durumunuz"
        html_body = self._create_template(
            "PORTFOLIO UPDATE", "Portföy Özeti", smart_summary
        )
        return self._send_email(user_email, subject, html_body)
    async def send_profit_notification(
        self, user_email: str, symbol: str, pnl: float, pnl_pct: float, side: str
    ) -> bool:
        subject = f"💰 KAZANÇ RAPORU: {symbol} Pozisyonu Kârla Kapatıldı!"
        content = f"<p>Sembol: {symbol}</p><p>İşlem: {side}</p><p>Net Kâr: +${pnl:.2f}</p><p>Yüzde: %{pnl_pct:.2f}</p>"
        html_body = self._create_template("PROFIT ALERT", "Kâr Gerçekleşti", content)
        return self._send_email(user_email, subject, html_body)
    async def send_trade_executed_email(
        self,
        user_email: str,
        symbol: str,
        side: str,
        quantity: str,
        price: str = None,
        status: str = "FILLED",
        order_id: str = "",
        take_profit_price: str = None,
        take_profit_percent: str = None,
        is_take_profit: bool = False,
    ) -> bool:
        side_emoji = (
            "🎯" if is_take_profit else ("🟢" if side.upper() == "BUY" else "🔴")
        )
        side_text = (
            "TAKE PROFIT (SATIŞ)"
            if is_take_profit
            else ("ALIŞ" if side.upper() == "BUY" else "SATIŞ")
        )
        price_text = f"{price} USDT" if price else "Piyasa Fiyatı"
        tp_info = ""
        if take_profit_price and take_profit_percent:
            tp_info = (
                f"<p>🎯 TP Hedef: {take_profit_price} USDT (%{take_profit_percent})</p>"
            )
        subject = f"{side_emoji} {side_text} Tamamlandı: {symbol}"
        content = f"<p>Sembol: {symbol}</p><p>Miktar: {quantity}</p><p>Fiyat: {price_text}</p><p>Durum: {status}</p>{tp_info}<p>Order ID: {order_id}</p>"
        html_body = self._create_template(
            "TRADE EXECUTED", f"{symbol} {side_text}", content
        )
        return self._send_email(user_email, subject, html_body)
    async def send_trade_failed_email(
        self, user_email: str, symbol: str, side: str, error: str
    ) -> bool:
        side_text = "ALIŞ" if side.upper() == "BUY" else "SATIŞ"
        subject = f"⚠️ {side_text} Başarısız: {symbol}"
        content = (
            f"<p>Sembol: {symbol}</p><p>İşlem: {side_text}</p><p>Hata: {error}</p>"
        )
        html_body = self._create_template("TRADE FAILED", f"{symbol} Hata", content)
        return self._send_email(user_email, subject, html_body)
    async def send_take_profit_filled_email(
        self,
        user_email: str,
        symbol: str,
        quantity: str,
        entry_price: str,
        exit_price: str,
        profit_percent: str,
        profit_usdt: str,
    ) -> bool:
        subject = (
            f"💰 %{profit_percent} Kâr Gerçekleşti: {symbol} (+{profit_usdt} USDT)"
        )
        content = f"<p>Sembol: {symbol}</p><p>Miktar: {quantity}</p><p>Giriş: {entry_price}</p><p>Çıkış: {exit_price}</p><p>Kâr: +{profit_usdt} USDT (%{profit_percent})</p>"
        html_body = self._create_template("PROFIT REALIZED", f"{symbol} Kâr", content)
        return self._send_email(user_email, subject, html_body)
    def _create_template(
        self,
        badge: str,
        title: str,
        content: str,
        btn_text: str = None,
        btn_link: str = None,
    ) -> str:
        btn_html = (
            f'<div style="text-align:center;padding:20px;"><a href="{btn_link}" style="padding:14px 28px;background:#0f172a;color:#fff;text-decoration:none;border-radius:8px;">{btn_text}</a></div>'
            if btn_text and btn_link
            else ""
        )
        return f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>body{{font-family:'Inter',sans-serif;background:#f8fafc;color:#1e293b;padding:20px}}.container{{max-width:600px;margin:0 auto;background:#fff;border-radius:16px;border:1px solid #e2e8f0;overflow:hidden}}.header{{background:#0f172a;padding:40px;text-align:center;color:#fff}}.badge{{display:inline-block;padding:4px 12px;background:#FCD535;color:#000;border-radius:9999px;font-size:12px;font-weight:bold;margin-bottom:16px}}.content{{padding:40px;line-height:1.8;color:#334155}}.footer{{background:#f1f5f9;padding:20px;text-align:center;font-size:11px;color:#64748b}}</style></head><body><div class="container"><div class="header"><div class="badge">{badge}</div><h1 style="margin:0;font-size:24px;">{title}</h1></div><div class="content">{content}</div>{btn_html}<div class="footer">Lifecycle Sovereign AI | Automated Notification Service</div></div></body></html>"""
email_service = SharedEmailService()
__all__ = [
    "email_service",
    "SharedEmailService",
    "SMTP_ENABLED",
    "CENTRAL_CONFIG_LOADED",
]