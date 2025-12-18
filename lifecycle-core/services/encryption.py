import os
import logging
from cryptography.fernet import Fernet

logger = logging.getLogger("encryption")

class EncryptionService:
    def __init__(self):
        # Try to get key from env
        self.key = os.getenv("ENCRYPTION_KEY")
        
        if not self.key:
            logger.warning("⚠️ ENCRYPTION_KEY not found in .env! Generating temporary key for this session (DATA WILL BE LOST).")
            # Generate a key for development purposes
            self.key = Fernet.generate_key().decode()
            logger.info(f"Temporary Key: {self.key}")
        
        try:
            self.cipher = Fernet(self.key)
        except Exception as e:
            logger.error(f"Invalid ENCRYPTION_KEY: {e}")
            raise e

    def encrypt(self, plaintext: str) -> str:
        """Encrypts a plain text string."""
        if not plaintext:
            return ""
        return self.cipher.encrypt(plaintext.encode('utf-8')).decode('utf-8')

    def decrypt(self, ciphertext: str) -> str:
        """Decrypts a cipher text string."""
        if not ciphertext:
            return ""
        try:
            return self.cipher.decrypt(ciphertext.encode('utf-8')).decode('utf-8')
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise ValueError("Decryption failed")

# Singleton Management
_service = None

def get_encryption_service():
    global _service
    if not _service:
        _service = EncryptionService()
    return _service
