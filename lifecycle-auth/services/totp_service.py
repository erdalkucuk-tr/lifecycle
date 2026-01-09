""" # TODO: Clean up frustration markers
Two-Factor Authentication Service
Implements TOTP (Time-based One-Time Password) for enhanced security.
"""
import pyotp
import qrcode
import io
import base64
import secrets
import json
import logging
import sys
import os
from typing import Optional, Tuple, List
from cryptography.fernet import Fernet

# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from internal.config import SECURITY_CONFIG

TOTP_ENCRYPTION_KEY = SECURITY_CONFIG.get("TOTP_ENCRYPTION_KEY")
logger = logging.getLogger("lifecycle-2fa")

class TwoFactorAuthService:
    """Service for managing 2FA with TOTP"""
    def __init__(self, issuer_name: str = "Lifecycle Scalping AI"):
        self.issuer_name = issuer_name

    def generate_secret(self) -> str:
        """
        Generate a new TOTP secret
        Returns:
            str: Base32-encoded secret
        """
        return pyotp.random_base32()

    def generate_backup_codes(self, count: int = 10) -> List[str]:
        """
        Generate backup codes for account recovery
        Args:
            count: Number of backup codes to generate
        Returns:
            List[str]: List of backup codes
        """
        return [
            f"{secrets.token_hex(4)}-{secrets.token_hex(4)}".upper()
            for _ in range(count)
        ]

    def get_provisioning_uri(self, secret: str, account_name: str) -> str:
        """
        Get provisioning URI for QR code generation
        Args:
            secret: TOTP secret
            account_name: User's email or username
        Returns:
            str: Provisioning URI
        """
        totp = pyotp.TOTP(secret)
        return totp.provisioning_uri(name=account_name, issuer_name=self.issuer_name)

    def generate_qr_code(self, secret: str, account_name: str) -> str:
        """
        Generate QR code as base64-encoded PNG
        Args:
            secret: TOTP secret
            account_name: User's email or username
        Returns:
            str: Base64-encoded PNG image
        """
        uri = self.get_provisioning_uri(secret, account_name)
        # Generate QR code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(uri)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        buffer.seek(0)
        img_base64 = base64.b64encode(buffer.getvalue()).decode()
        return f"data:image/png;base64,{img_base64}"

    def verify_token(self, secret: str, token: str, window: int = 1) -> bool:
        """
        Verify a TOTP token
        Args:
            secret: TOTP secret
            token: 6-digit token from authenticator app
            window: Time window for validation (default: 1 = ±30 seconds)
        Returns:
            bool: True if token is valid
        """
        try:
            totp = pyotp.TOTP(secret)
            return totp.verify(token, valid_window=window)
        except Exception as e:
            logger.error(f"Token verification error: {str(e)}")
            return False

    def verify_backup_code(
        self, backup_codes_json: str, code: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Verify and consume a backup code
        Args:
            backup_codes_json: JSON string of remaining backup codes
            code: Backup code to verify
        Returns:
            Tuple[bool, Optional[str]]: (is_valid, updated_backup_codes_json)
        """
        try:
            backup_codes = json.loads(backup_codes_json)
            code_upper = code.upper().strip()
            if code_upper in backup_codes:
                # Remove used code
                backup_codes.remove(code_upper)
                return True, json.dumps(backup_codes)
            return False, None
        except Exception as e:
            logger.error(f"Backup code verification error: {str(e)}")
            return False, None

    def get_current_token(self, secret: str) -> str:
        """
        Get current TOTP token (for testing/debugging only)
        Args:
            secret: TOTP secret
        Returns:
            str: Current 6-digit token
        """
        totp = pyotp.TOTP(secret)
        return totp.now()

    def encrypt_secret(self, secret: str, encryption_key: str = None) -> str:
        """
        Encrypt TOTP secret for storage using Fernet.
        """
        key = encryption_key or TOTP_ENCRYPTION_KEY
        if not key:
            key = Fernet.generate_key().decode()
            logger.warning("TOTP_ENCRYPTION_KEY not set. Using transient key.")
        try:
            f = Fernet(key.encode())
            return f.encrypt(secret.encode()).decode()
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            return base64.b64encode(secret.encode()).decode()

    def decrypt_secret(self, encrypted_secret: str, encryption_key: str = None) -> str:
        """
        Decrypt TOTP secret
        """
        key = encryption_key or TOTP_ENCRYPTION_KEY
        if not key:
            return base64.b64decode(encrypted_secret.encode()).decode()
        try:
            f = Fernet(key.encode())
            return f.decrypt(encrypted_secret.encode()).decode()
        except Exception as e:
            try:
                return base64.b64decode(encrypted_secret.encode()).decode()
            except Exception as fallback_err:
                logger.error(f"Decryption failed: {e}, fallback: {fallback_err}")
                return ""

# Singleton instance
totp_service = TwoFactorAuthService()