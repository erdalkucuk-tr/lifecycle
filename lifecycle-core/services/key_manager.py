import json
import os
import logging
from typing import Optional, Dict
from services.crypto import encrypt_api_key, decrypt_api_key, encrypt_api_secret, decrypt_api_secret

logger = logging.getLogger("lifecycle-keys")

KEYS_FILE = "d:/lifecycle/lifecycle-core/data/user_keys.json"

# Ensure data directory exists
os.makedirs(os.path.dirname(KEYS_FILE), exist_ok=True)

def _load_keys_db() -> Dict[str, Dict[str, str]]:
    if not os.path.exists(KEYS_FILE):
        return {}
    try:
        with open(KEYS_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load keys DB: {e}")
        return {}

def _save_keys_db(db: Dict[str, Dict[str, str]]):
    try:
        with open(KEYS_FILE, 'w') as f:
            json.dump(db, f, indent=2)
    except Exception as e:
        logger.error(f"Failed to save keys DB: {e}")

def save_user_keys(user_email: str, api_key: str, api_secret: str):
    """Encrypt and save user API keys."""
    db = _load_keys_db()
    
    # Encrypt
    encrypted_key = encrypt_api_key(api_key)
    encrypted_secret = encrypt_api_secret(api_secret)
    
    db[user_email] = {
        "api_key": encrypted_key,
        "api_secret": encrypted_secret
    }
    _save_keys_db(db)
    logger.info(f"API keys saved for {user_email}")

def get_user_keys(user_email: str) -> Optional[Dict[str, str]]:
    """Retrieve and decrypt user API keys."""
    db = _load_keys_db()
    
    user_data = db.get(user_email)
    if not user_data:
        return None
        
    try:
        return {
            "api_key": decrypt_api_key(user_data["api_key"]),
            "api_secret": decrypt_api_secret(user_data["api_secret"])
        }
    except Exception as e:
        logger.error(f"Failed to decrypt keys for {user_email}: {e}")
        return None

def has_user_keys(user_email: str) -> bool:
    """Check if user has API keys configured."""
    db = _load_keys_db()
    return user_email in db

def delete_user_keys(user_email: str):
    """Remove user API keys."""
    db = _load_keys_db()
    if user_email in db:
        del db[user_email]
        _save_keys_db(db)
        logger.info(f"API keys removed for {user_email}")
