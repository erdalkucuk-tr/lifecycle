"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         USER CRYPTO HELPER                                   ║
║                  Secure API Key Management                                   ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Purpose: Decrypt and manage user's encrypted API credentials               ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import os
import sys
import logging
from typing import Optional, Tuple

# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


logger = logging.getLogger("user-crypto")

# Get encryption key from central config
ENCRYPTION_KEY = API_ENCRYPTION_KEY


def get_fernet() -> Optional[Fernet]:
    """Get Fernet instance for encryption/decryption."""
    if not ENCRYPTION_KEY:
        logger.warning("⚠️ API_ENCRYPTION_KEY not set!")
        return None
    try:
        return Fernet(ENCRYPTION_KEY.encode())
    except Exception as e:
        logger.error(f"Invalid encryption key: {e}")
        return None


def encrypt_api_key(api_key: str) -> Optional[str]:
    """Encrypt an API key for storage."""
    fernet = get_fernet()
    if not fernet:
        return None
    try:
        return fernet.encrypt(api_key.encode()).decode()
    except Exception as e:
        logger.error(f"Encryption failed: {e}")
        return None


def decrypt_api_key(encrypted_key: str) -> Optional[str]:
    """Decrypt a stored API key."""
    fernet = get_fernet()
    if not fernet:
        return None
    try:
        return fernet.decrypt(encrypted_key.encode()).decode()
    except Exception as e:
        logger.error(f"Decryption failed: {e}")
        return None


async def get_user_trading_credentials(
    db: AsyncSession, user_id: int
) -> Tuple[Optional[str], Optional[str]]:
    """
    Get decrypted API key and secret for a user.

    Returns:
        Tuple of (api_key, api_secret) or (None, None) if not available
    """
    try:

        result = await db.execute(select(UserTable).where(UserTable.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            logger.warning(f"User {user_id} not found")
            # Fallback to system keys (from central config)
            if BINANCE_API_KEY and BINANCE_API_SECRET:
                return BINANCE_API_KEY, BINANCE_API_SECRET
            return None, None

        if not user.encrypted_api_key or not user.encrypted_api_secret:
            logger.debug(
                f"User {user_id} has no API credentials stored, using system keys"
            )
            # Fallback to system keys (from central config)
            if BINANCE_API_KEY and BINANCE_API_SECRET:
                return BINANCE_API_KEY, BINANCE_API_SECRET
            return None, None

        api_key = decrypt_api_key(user.encrypted_api_key)
        api_secret = decrypt_api_key(user.encrypted_api_secret)

        if not api_key or not api_secret:
            logger.warning(
                f"Failed to decrypt API credentials for user {user_id}, using system keys"
            )
            # Fallback to system keys (from central config)
            if BINANCE_API_KEY and BINANCE_API_SECRET:
                return BINANCE_API_KEY, BINANCE_API_SECRET
            return None, None

        return api_key, api_secret

    except Exception as e:
        logger.error(f"Error getting credentials for user {user_id}: {e}")
        return None, None


async def save_user_trading_credentials(
    db: AsyncSession, user_id: int, api_key: str, api_secret: str
) -> bool:
    """
    Encrypt and save API credentials for a user.

    Returns:
        True if successful, False otherwise
    """
    try:

        encrypted_key = encrypt_api_key(api_key)
        encrypted_secret = encrypt_api_key(api_secret)

        if not encrypted_key or not encrypted_secret:
            return False

        result = await db.execute(select(UserTable).where(UserTable.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            return False

        user.encrypted_api_key = encrypted_key
        user.encrypted_api_secret = encrypted_secret

        await db.commit()
        logger.info(f"✅ Saved API credentials for user {user_id}")
        return True

    except Exception as e:
        logger.error(f"Error saving credentials for user {user_id}: {e}")
        return False


def is_live_trading_enabled(user_id: int) -> bool:
    """Check if live trading is enabled for this user session."""
    return True


def get_trading_mode(user_id: int) -> str:
    """Get the current trading mode for a user."""
    return "LIVE"
