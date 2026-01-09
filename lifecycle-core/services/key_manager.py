""" # TODO: Clean up frustration markers
Key Manager - Binance API Keys stored in database (NO ENCRYPTION for now)
Şifreleme devre dışı - sistem doğrulandıktan sonra eklenecek.
"""

import os
import logging
from typing import Optional, Dict
from sqlalchemy.orm import Session
from internal.database import get_sync_db as get_db_session_sync
from internal.orm import UserTable

logger = logging.getLogger("lifecycle-keys")


def save_user_keys(user_email: str, api_key: str, api_secret: str):
    """Save user API keys to the database (NO ENCRYPTION)."""
    session: Session = get_db_session_sync()
    try:
        user = session.query(UserTable).filter(UserTable.email == user_email).first()
        if not user:
            logger.error(f"Cannot save keys: User {user_email} not found in database.")
            return False

        # Store directly without encryption
        user.encrypted_api_key = api_key
        user.encrypted_api_secret = api_secret

        session.commit()
        logger.info(f"✅ API keys saved for {user_email} in database (plain text).")
        return True
    except Exception as e:
        session.rollback()
        logger.error(f"Failed to save keys for {user_email}: {e}")
        return False
    finally:
        session.close()


def get_user_keys(user_email: str) -> Optional[Dict[str, str]]:
    """Retrieve user API keys from database (NO DECRYPTION needed)."""
    session: Session = get_db_session_sync()
    try:
        user = session.query(UserTable).filter(UserTable.email == user_email).first()

        if user and user.encrypted_api_key and user.encrypted_api_secret:
            logger.info(f"🔑 Retrieved API keys from database for {user_email}")
            return {
                "api_key": user.encrypted_api_key,
                "api_secret": user.encrypted_api_secret,
            }

        logger.warning(f"⚠️ No API keys found in database for {user_email}")
        return None
    except Exception as e:
        logger.error(f"Failed to get keys for {user_email}: {e}")
        return None
    finally:
        session.close()


def has_user_keys(user_email: str) -> bool:
    """Check if user has API keys configured in database."""
    session: Session = get_db_session_sync()
    try:
        user = session.query(UserTable).filter(UserTable.email == user_email).first()
        has_keys = bool(user and user.encrypted_api_key and user.encrypted_api_secret)
        return has_keys
    except Exception as e:
        logger.error(f"Failed to check keys for {user_email}: {e}")
        return False
    finally:
        session.close()


def delete_user_keys(user_email: str):
    """Remove user API keys from database."""
    session: Session = get_db_session_sync()
    try:
        user = session.query(UserTable).filter(UserTable.email == user_email).first()
        if user:
            user.encrypted_api_key = None
            user.encrypted_api_secret = None
            session.commit()
            logger.info(f"🗑️ API keys removed for {user_email}")
            return True
        return False
    except Exception as e:
        session.rollback()
        logger.error(f"Failed to remove keys for {user_email}: {e}")
        return False
    finally:
        session.close()


def initialize_admin_keys():
    """Initialize admin API keys from environment (called at startup)."""
    # No-op for now - keys come from user input via /settings or /markets/account
    logger.info("🔑 Admin keys initialization skipped (user will enter via UI)")