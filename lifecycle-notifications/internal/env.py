
import os
from pathlib import Path

# Service Identity
SERVICE_NAME = "lifecycle-notifications"

# Redis Config (Default values)
REDIS_HOST = os.getenv("REDIS_HOST", "lifecycle-redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")

def get_redis_url():
    if REDIS_PASSWORD:
        return f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}"
    return f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}"

# Redis Channels
REDIS_CHANNELS = {
    "NOTIFICATION_EVENTS": "notification_events",
    "EXECUTIONS": "EXECUTIONS",
    "GLOBAL_EVENTS": "GLOBAL_EVENTS",
    "SYSTEM_LOGS": "SYSTEM_LOGS"
}

# SMTP Config
SMTP_CONFIG = {
    "enabled": os.getenv("SMTP_ENABLED", "false").lower() == "true",
    "host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
    "port": int(os.getenv("SMTP_PORT", "587")),
    "user": os.getenv("SMTP_USER", ""),
    "password": os.getenv("SMTP_PASSWORD", ""),
    "from_email": os.getenv("SMTP_FROM_EMAIL", ""),
    "from_name": os.getenv("SMTP_FROM_NAME", "Lifecycle AI")
}

# Telegram Config
TELEGRAM_CONFIG = {
    "bot_token": os.getenv("TELEGRAM_BOT_TOKEN", ""),
    "chat_id": os.getenv("TELEGRAM_CHAT_ID", "")
}

# VAPID Config
VAPID_CONFIG = {
    "public_key": os.getenv("VAPID_PUBLIC_KEY", ""),
    "private_key": os.getenv("VAPID_PRIVATE_KEY", ""),
    "email": os.getenv("VAPID_EMAIL", "")
}

# System Config
SYSTEM_VERSION = "6.1.0"
ALLOWED_ORIGINS = ["*"]
