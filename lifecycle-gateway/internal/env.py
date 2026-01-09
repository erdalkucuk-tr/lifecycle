
import os

# Service Identity
SERVICE_NAME = "lifecycle-gateway"
VERSION = "1.0.0"

# Server Config
PORT = 8000
HOST = "0.0.0.0"

# Security
ALLOWED_ORIGINS = [
    "https://lifecycle.tr",
    "https://www.lifecycle.tr",
    "https://api.lifecycle.tr",
    "https://auth.lifecycle.tr",
    "http://localhost:3000",
    "http://127.0.0.1:3000"
]

# Service Registry (Gateway routes the requests here)
SERVICE_REGISTRY = {
    "auth": {
        "url": os.getenv("AUTH_URL", "http://lifecycle-auth:8010"),
        "prefix": "/api/v1/auth"
    },
    "core": {
        "url": os.getenv("CORE_URL", "http://lifecycle-core:8001"),
        "prefix": "/api/v1/core"
    },
    "notifications": {
        "url": os.getenv("NOTIFICATIONS_URL", "http://lifecycle-notifications:8002"),
        "prefix": "/api/v1/notifications"
    }
}
