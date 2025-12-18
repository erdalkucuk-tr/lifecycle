"""
Email Service - SMTP Email Notifications
Handles sending emails for user approval, rejection, and other notifications.
"""
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
from constants import (
    SMTP_HOST,
    SMTP_PORT,
    SMTP_USERNAME,
    SMTP_PASSWORD,
    SMTP_FROM_EMAIL,
    SMTP_FROM_NAME,
    FRONTEND_URL
)

logger = logging.getLogger("lifecycle-email")

class EmailService:
    """Email service for sending notifications"""
    
    def __init__(self):
        self.smtp_host = SMTP_HOST
        self.smtp_port = SMTP_PORT
        self.smtp_username = SMTP_USERNAME
        self.smtp_password = SMTP_PASSWORD
        self.from_email = SMTP_FROM_EMAIL
        self.from_name = SMTP_FROM_NAME
        self.frontend_url = FRONTEND_URL
    
    def _send_email(self, to_email: str, subject: str, html_body: str, text_body: Optional[str] = None) -> bool:
        """
        Send an email via SMTP
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            html_body: HTML content of the email
            text_body: Plain text fallback (optional)
        
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = f"{self.from_name} <{self.from_email}>"
            msg['To'] = to_email
            
            # Add text and HTML parts
            if text_body:
                part1 = MIMEText(text_body, 'plain')
                msg.attach(part1)
            
            part2 = MIMEText(html_body, 'html')
            msg.attach(part2)
            
            # Send email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)
            
            logger.info(f"Email sent successfully to {to_email}: {subject}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            return False
    
    def send_approval_email(self, user_email: str, user_name: str) -> bool:
        """
        Send approval notification email
        
        Args:
            user_email: User's email address
            user_name: User's name
        
        Returns:
            bool: True if sent successfully
        """
        subject = "✅ Hesabınız Onaylandı - Lifecycle Scalping AI"
        
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #FCD535 0%, #F5A623 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .header h1 {{ color: #000; margin: 0; font-size: 24px; }}
                .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
                .button {{ display: inline-block; padding: 15px 30px; background: #FCD535; color: #000; text-decoration: none; border-radius: 5px; font-weight: bold; margin: 20px 0; }}
                .footer {{ text-align: center; margin-top: 20px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🎉 Hoş Geldiniz!</h1>
                </div>
                <div class="content">
                    <p>Merhaba {user_name or 'Değerli Kullanıcı'},</p>
                    
                    <p><strong>Harika haber!</strong> Lifecycle Scalping AI platformuna erişim başvurunuz onaylandı.</p>
                    
                    <p>Artık platformumuza giriş yaparak:</p>
                    <ul>
                        <li>✅ AI destekli otonom trading botlarını kullanabilir</li>
                        <li>✅ Spot ve Vadeli İşlem piyasalarında işlem yapabilir</li>
                        <li>✅ Simülasyon modunda risksiz test edebilir</li>
                        <li>✅ Profesyonel analiz araçlarına erişebilirsiniz</li>
                    </ul>
                    
                    <center>
                        <a href="{self.frontend_url}/login" class="button">Platformu Kullanmaya Başla</a>
                    </center>
                    
                    <p>Herhangi bir sorunuz olursa, lütfen bizimle iletişime geçmekten çekinmeyin.</p>
                    
                    <p>İyi işlemler dileriz!<br>
                    <strong>Lifecycle Scalping AI Ekibi</strong></p>
                </div>
                <div class="footer">
                    <p>Bu e-posta otomatik olarak gönderilmiştir. Lütfen yanıtlamayın.</p>
                    <p>&copy; 2024 Lifecycle Scalping AI. Tüm hakları saklıdır.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        text_body = f"""
        Hoş Geldiniz {user_name or 'Değerli Kullanıcı'}!
        
        Lifecycle Scalping AI platformuna erişim başvurunuz onaylandı.
        
        Platformu kullanmaya başlamak için: {self.frontend_url}/login
        
        İyi işlemler dileriz!
        Lifecycle Scalping AI Ekibi
        """
        
        return self._send_email(user_email, subject, html_body, text_body)
    
    def send_rejection_email(self, user_email: str, user_name: str, reason: Optional[str] = None) -> bool:
        """
        Send rejection notification email
        
        Args:
            user_email: User's email address
            user_name: User's name
            reason: Rejection reason (optional)
        
        Returns:
            bool: True if sent successfully
        """
        subject = "Başvurunuz Hakkında - Lifecycle Scalping AI"
        
        reason_text = f"<p><strong>Ret Nedeni:</strong> {reason}</p>" if reason else ""
        
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #6B7280 0%, #4B5563 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .header h1 {{ color: #fff; margin: 0; font-size: 24px; }}
                .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
                .footer {{ text-align: center; margin-top: 20px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Başvurunuz Hakkında</h1>
                </div>
                <div class="content">
                    <p>Merhaba {user_name or 'Değerli Kullanıcı'},</p>
                    
                    <p>Lifecycle Scalping AI platformuna gösterdiğiniz ilgi için teşekkür ederiz.</p>
                    
                    <p>Maalesef, başvurunuz şu anda onaylanamamıştır.</p>
                    
                    {reason_text}
                    
                    <p>Gelecekte tekrar başvuruda bulunabilirsiniz. Platformumuz sürekli gelişmekte ve kriterlerimiz değişebilmektedir.</p>
                    
                    <p>Anlayışınız için teşekkür ederiz.<br>
                    <strong>Lifecycle Scalping AI Ekibi</strong></p>
                </div>
                <div class="footer">
                    <p>Bu e-posta otomatik olarak gönderilmiştir. Lütfen yanıtlamayın.</p>
                    <p>&copy; 2024 Lifecycle Scalping AI. Tüm hakları saklıdır.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        text_body = f"""
        Merhaba {user_name or 'Değerli Kullanıcı'},
        
        Lifecycle Scalping AI platformuna gösterdiğiniz ilgi için teşekkür ederiz.
        
        Maalesef, başvurunuz şu anda onaylanamamıştır.
        
        {f'Ret Nedeni: {reason}' if reason else ''}
        
        Gelecekte tekrar başvuruda bulunabilirsiniz.
        
        Lifecycle Scalping AI Ekibi
        """
        
        return self._send_email(user_email, subject, html_body, text_body)
    
    def send_welcome_email(self, user_email: str, user_name: str) -> bool:
        """
        Send welcome email to new registrants (before approval)
        
        Args:
            user_email: User's email address
            user_name: User's name
        
        Returns:
            bool: True if sent successfully
        """
        subject = "Başvurunuz Alındı - Lifecycle Scalping AI"
        
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #FCD535 0%, #F5A623 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0; }}
                .header h1 {{ color: #000; margin: 0; font-size: 24px; }}
                .content {{ background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }}
                .footer {{ text-align: center; margin-top: 20px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Başvurunuz Alındı</h1>
                </div>
                <div class="content">
                    <p>Merhaba {user_name or 'Değerli Kullanıcı'},</p>
                    
                    <p>Lifecycle Scalping AI platformuna başvurunuz için teşekkür ederiz!</p>
                    
                    <p>Başvurunuz sistem yöneticilerimiz tarafından incelenmektedir. Onay süreci ortalama <strong>24 saat</strong> içerisinde tamamlanmaktadır.</p>
                    
                    <p>Başvurunuz onaylandığında size e-posta ile bildirim göndereceğiz.</p>
                    
                    <p>Saygılarımızla,<br>
                    <strong>Lifecycle Scalping AI Ekibi</strong></p>
                </div>
                <div class="footer">
                    <p>Bu e-posta otomatik olarak gönderilmiştir. Lütfen yanıtlamayın.</p>
                    <p>&copy; 2024 Lifecycle Scalping AI. Tüm hakları saklıdır.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        text_body = f"""
        Merhaba {user_name or 'Değerli Kullanıcı'},
        
        Lifecycle Scalping AI platformuna başvurunuz için teşekkür ederiz!
        
        Başvurunuz sistem yöneticilerimiz tarafından incelenmektedir. 
        Onay süreci ortalama 24 saat içerisinde tamamlanmaktadır.
        
        Başvurunuz onaylandığında size e-posta ile bildirim göndereceğiz.
        
        Saygılarımızla,
        Lifecycle Scalping AI Ekibi
        """
        
        return self._send_email(user_email, subject, html_body, text_body)


# Singleton instance
email_service = EmailService()
