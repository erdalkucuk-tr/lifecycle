
# =============================================================================
# LIFECYCLE NOTIFICATIONS - SELF-CONTAINED CONFIGURATION
# =============================================================================
import os
from internal.env import (
    REDIS_HOST,
    REDIS_PORT,
    REDIS_DB,
    REDIS_PASSWORD,
    get_redis_url,
    REDIS_CHANNELS,
    SMTP_CONFIG,
    TELEGRAM_CONFIG,
    VAPID_CONFIG,
    SYSTEM_VERSION,
    ALLOWED_ORIGINS
)

# SYSTEM IDENTITY
SYSTEM_NAME = "Lifecycle Notifications"

# REDIS
REDIS_URL = get_redis_url()

# SERVICE CONFIG
SERVICE_PORT = int(os.getenv("NOTIFICATIONS_PORT", "8002"))

# EXPORTS (Matches old structure for compatibility)
NOTIFICATIONS_CONFIG = {
    "smtp": SMTP_CONFIG,
    "telegram": TELEGRAM_CONFIG,
    "vapid": VAPID_CONFIG
}