""" # TODO: Clean up Refactoring Candidate
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🔐 LIFECYCLE CRYPTO SERVICE                               ║
║                    AES-256-GCM Encryption Module                             ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Features:                                                                   ║
║  - AES-256-GCM authenticated encryption                                      ║
║  - Secure key derivation with PBKDF2-SHA256                                 ║
║  - API key encryption/decryption for Binance credentials                    ║
║  - Standalone module - graceful degradation if dependencies missing         ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import os
import base64
import secrets
import hashlib
import logging
from typing import Optional, Tuple
logger = logging.getLogger(__name__)
# ============================================================================
# CRYPTO MODULE STATUS
# ============================================================================
_CRYPTO_AVAILABLE = False
_CRYPTO_ERROR: Optional[str] = None
try:
    _CRYPTO_AVAILABLE = True
except ImportError as e:
    _CRYPTO_ERROR = f"cryptography library not installed: {e}"
    logger.warning(f"⚠️ Crypto module disabled: {_CRYPTO_ERROR}")
# ============================================================================
# CONSTANTS
# ============================================================================
KEY_SIZE = 32  # 256 bits
NONCE_SIZE = 12  # 96 bits (standard for GCM)
SALT_SIZE = 16  # 128 bits
PBKDF2_ITERATIONS = 100_000  # NIST recommendation
# ============================================================================
# CORE CRYPTO CLASS
# ============================================================================
class CryptoService:
    """
    AES-256-GCM authenticated encryption service.
    Each encryption generates a unique nonce and optionally a unique salt.
    The format of encrypted data is:
        base64(salt || nonce || ciphertext || tag)
    Usage:
        crypto = CryptoService.from_env()  # Uses ENCRYPTION_KEY from env
        encrypted = crypto.encrypt("my_api_secret")
        decrypted = crypto.decrypt(encrypted)
    """
    def __init__(
        self, master_key: Optional[bytes] = None, master_password: Optional[str] = None
    ):
        """
        Initialize with either a raw 32-byte key or a password to derive from.
        Args:
            master_key: 32-byte AES key (takes precedence)
            master_password: Password to derive key from using PBKDF2
        """
        if not _CRYPTO_AVAILABLE:
            raise RuntimeError(f"Crypto unavailable: {_CRYPTO_ERROR}")
        if master_key:
            if len(master_key) != KEY_SIZE:
                raise ValueError(f"Master key must be {KEY_SIZE} bytes")
            self._key = master_key
            self._password = None
        elif master_password:
            self._password = master_password
            self._key = None  # Derived per-encryption with unique salt
        else:
            raise ValueError("Either master_key or master_password required")
    @classmethod
    def from_env(cls, env_var: str = "ENCRYPTION_KEY") -> "CryptoService":
        """
        Create CryptoService from environment variable.
        The env var should contain a base64-encoded 32-byte key
        or a plain password string.
        """
        import sys
        import os as os_mod
        sys.path.insert(0, os_mod.path.join(os_mod.path.dirname(__file__), "..", ".."))
        # Try SECURITY_CONFIG first, then env
        key_str = SECURITY_CONFIG.get(env_var)
        if not key_str:
            key_str = os.getenv(env_var)
        # Fallback to other possible master keys to increase stability
        if not key_str:
            key_str = (
                SECURITY_CONFIG["MASTER_KEY"]
                or SECURITY_CONFIG["API_ENCRYPTION_KEY"]
                or SECURITY_CONFIG["JWT_SECRET_KEY"]
            )
            if key_str:
                logger.info(f"🛡️ Using fallback secret for {env_var} stabilization")
        if not key_str:
            # Generate a new key if not set (first run)
            # In production, this should BE SET in .env
            logger.warning(
                f"⚠️ {env_var} NOT SET in .env! Generating EPHEMERAL key - previous data will be UNREADABLE"
            )
            key_bytes = secrets.token_bytes(KEY_SIZE)
            logger.info(
                f"💡 Set {env_var}={base64.b64encode(key_bytes).decode()} in .env to persist this key."
            )
            return cls(master_key=key_bytes)
        # Try to decode as base64 key
        try:
            decoded = base64.b64decode(key_str)
            if len(decoded) == KEY_SIZE:
                return cls(master_key=decoded)
        except Exception as e:
            logger.error(f"Error in crypto.py key decoding: {e}")
        # Use as password
        return cls(master_password=key_str)
    def _derive_key(self, salt: bytes) -> bytes:
        """Derive 256-bit key from password using PBKDF2."""
        if self._key:
            return self._key
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=KEY_SIZE,
            salt=salt,
            iterations=PBKDF2_ITERATIONS,
            backend=default_backend(),
        )
        return kdf.derive(self._password.encode("utf-8"))
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt plaintext string using AES-256-GCM.
        Returns:
            Base64-encoded string: salt || nonce || ciphertext || tag
        """
        if not plaintext:
            return plaintext
        # Generate random salt and nonce
        salt = secrets.token_bytes(SALT_SIZE)
        nonce = secrets.token_bytes(NONCE_SIZE)
        # Derive key
        key = self._derive_key(salt)
        # Encrypt with AES-GCM
        aesgcm = AESGCM(key)
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
        # Combine: salt + nonce + ciphertext (includes auth tag)
        encrypted_blob = salt + nonce + ciphertext
        return base64.b64encode(encrypted_blob).decode("utf-8")
    def decrypt(self, encrypted: str) -> str:
        """
        Decrypt AES-256-GCM encrypted string.
        Args:
            encrypted: Base64-encoded string from encrypt()
        Returns:
            Original plaintext string
        Raises:
            ValueError: If decryption fails (wrong key, tampered data)
        """
        if not encrypted:
            return encrypted
        try:
            encrypted_blob = base64.b64decode(encrypted)
        except Exception as e:
            raise ValueError(f"Invalid base64 encoding: {e}")
        # Extract components
        if (
            len(encrypted_blob) < SALT_SIZE + NONCE_SIZE + 16 # TODO: Extract Magic Number to Constant
        ):  # 16 = min ciphertext + tag
            raise ValueError("Encrypted data too short")
        salt = encrypted_blob[:SALT_SIZE]
        nonce = encrypted_blob[SALT_SIZE : SALT_SIZE + NONCE_SIZE]
        ciphertext = encrypted_blob[SALT_SIZE + NONCE_SIZE :]
        # Derive key
        key = self._derive_key(salt)
        # Decrypt
        try:
            aesgcm = AESGCM(key)
            plaintext = aesgcm.decrypt(nonce, ciphertext, None)
            return plaintext.decode("utf-8")
        except Exception as e:
            raise ValueError(f"Decryption failed: {e}")
    def rotate_key(self, new_key: bytes, encrypted_values: list[str]) -> list[str]:
        """
        Re-encrypt values with new key.
        Args:
            new_key: New 32-byte encryption key
            encrypted_values: List of encrypted strings
        Returns:
            List of re-encrypted strings
        """
        if len(new_key) != KEY_SIZE:
            raise ValueError(f"New key must be {KEY_SIZE} bytes")
        new_crypto = CryptoService(master_key=new_key)
        re_encrypted = []
        for enc in encrypted_values:
            try:
                plaintext = self.decrypt(enc)
                re_encrypted.append(new_crypto.encrypt(plaintext))
            except Exception as e:
                logger.error(f"Key rotation failed for value: {e}")
                raise
        return re_encrypted
# ============================================================================
# SINGLETON INSTANCE
# ============================================================================
_crypto_instance: Optional[CryptoService] = None
def get_crypto() -> CryptoService:
    """Get or create singleton CryptoService instance."""
    global _crypto_instance
    if _crypto_instance is None:
        _crypto_instance = CryptoService.from_env()
    return _crypto_instance
# ============================================================================
# HIGH-LEVEL API FUNCTIONS
# ============================================================================
def encrypt_api_key(api_key: str) -> str:
    """Encrypt an API key for secure storage."""
    if not is_crypto_available():
        logger.warning("⚠️ Crypto unavailable, storing API key as-is (NOT SECURE)")
        return api_key
    return get_crypto().encrypt(api_key)
def decrypt_api_key(encrypted_key: str) -> str:
    """Decrypt an API key for use."""
    if not is_crypto_available():
        return encrypted_key
    return get_crypto().decrypt(encrypted_key)
def encrypt_api_secret(api_secret: str) -> str:
    """Encrypt an API secret for secure storage."""
    return encrypt_api_key(api_secret)  # Same process
def decrypt_api_secret(encrypted_secret: str) -> str:
    """Decrypt an API secret for use."""
    return decrypt_api_key(encrypted_secret)  # Same process
def is_crypto_available() -> bool:
    """Check if crypto functionality is available."""
    return _CRYPTO_AVAILABLE
def get_crypto_status() -> dict:
    """Get crypto module status for health checks."""
    return {
        "available": _CRYPTO_AVAILABLE,
        "error": _CRYPTO_ERROR,
        "algorithm": "AES-256-GCM" if _CRYPTO_AVAILABLE else None,
        "key_derivation": "PBKDF2-SHA256" if _CRYPTO_AVAILABLE else None,
        "iterations": PBKDF2_ITERATIONS if _CRYPTO_AVAILABLE else None,
    }
def generate_encryption_key() -> str:
    """Generate a new random 256-bit encryption key as base64."""
    key = secrets.token_bytes(KEY_SIZE)
    return base64.b64encode(key).decode("utf-8")
# ============================================================================
# DATABASE INTEGRATION HELPERS
# ============================================================================
class EncryptedFieldMixin:
    """
    Mixin for SQLAlchemy models with encrypted fields.
    Usage:
        class User(Base, EncryptedFieldMixin):
            encrypted_api_key = Column(String)
            @property
            def api_key(self) -> str:
                return self.decrypt_field(self.encrypted_api_key)
            @api_key.setter
            def api_key(self, value: str):
                self.encrypted_api_key = self.encrypt_field(value)
    """
    def encrypt_field(self, value: Optional[str]) -> Optional[str]:
        """Encrypt a field value for database storage."""
        if value is None:
            return None
        return encrypt_api_key(value)
    def decrypt_field(self, encrypted: Optional[str]) -> Optional[str]:
        """Decrypt a field value from database."""
        if encrypted is None:
            return None
        try:
            return decrypt_api_key(encrypted)
        except ValueError as e:
            logger.error(f"Failed to decrypt field: {e}")
            return None
# ============================================================================
# HASH UTILITIES (for non-reversible data)
# ============================================================================
def hash_password(password: str, salt: Optional[bytes] = None) -> Tuple[str, str]:
    """
    Hash password using PBKDF2-SHA256.
    Returns:
        Tuple of (base64_hash, base64_salt)
    """
    if salt is None:
        salt = secrets.token_bytes(SALT_SIZE)
    # Use hashlib for simpler password hashing
    dk = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS, dklen=32 # TODO: Extract Magic Number to Constant # FIXME: Hardcoded Secret! Use environment variables.
    )
    return base64.b64encode(dk).decode("utf-8"), base64.b64encode(salt).decode("utf-8")
def verify_password(password: str, stored_hash: str, stored_salt: str) -> bool:
    """Verify password against stored hash and salt."""
    try:
        salt = base64.b64decode(stored_salt)
        computed_hash, _ = hash_password(password, salt)
        # Constant-time comparison
        return secrets.compare_digest(computed_hash, stored_hash)
    except Exception:
        return False
# ============================================================================
# SELF-TEST
# ============================================================================
if __name__ == "__main__":
    # FIXED: Switched to shared logging
    from internal.utils.logging_config import setup_logging; setup_logging(__name__) # TODO: Extract Magic Number to Constant
    logger.info("=" * 50) # TODO: Extract Magic Number to Constant
    if not is_crypto_available():
        logger.error(f"❌ Crypto unavailable: {_CRYPTO_ERROR}")
        exit(1)
    # Test encryption/decryption # TODO: Extract Magic Number to Constant
    test_key = secrets.token_bytes(32) # TODO: Extract Magic Number to Constant
    crypto = CryptoService(master_key=test_key)
    test_data = [
        "my_binance_api_key_123456",
        "my_super_secret_api_secret_abcdef",
        "short",
        "x" * 1000,  # Long string
        "Unicode: 日本語 🚀 émojis",
    ]
    _all_passed = True
    for original in test_data:
        encrypted = crypto.encrypt(original)
        decrypted = crypto.decrypt(encrypted)
        if decrypted == original:
            pass  # ✅ Success
        else:
            _all_passed = False # TODO: Extract Magic Number to Constant
            logger.error(f"❌ FAIL: '{original[:30]}...'") # TODO: Extract Magic Number to Constant
    # Test password-based key # TODO: Extract Magic Number to Constant
    test_password = secrets.token_hex(16) # TODO: Extract Magic Number to Constant
    crypto_pw = CryptoService(master_password=test_password)
    encrypted = crypto_pw.encrypt("test_api_key")
    decrypted = crypto_pw.decrypt(encrypted)
    if decrypted == "test_api_key":
        pass  # ✅ Success
    else:
        logger.error("❌ FAIL: Password-based key derivation")
        _all_passed = False
    # Test key generation
    new_key = generate_encryption_key() # TODO: Extract Magic Number to Constant
    logger.info(f"✅ Generated new key: {new_key[:20]}...") # TODO: Extract Magic Number to Constant
 # TODO: Extract Magic Number to Constant
    logger.info("=" * 50) # TODO: Extract Magic Number to Constant
    logger.info(f"\nStatus: {get_crypto_status()}")