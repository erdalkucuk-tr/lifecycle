import os

# Service Identity
SERVICE_NAME = "lifecycle-gateway"
VERSION = "1.0.0"

# Server Config
PORT = 8080
HOST = "0.0.0.0"

# Security
ALLOWED_ORIGINS = [
    "https://lifecycle.tr",
    "https://www.lifecycle.tr",
    "https://api.lifecycle.tr",
    "https://auth.lifecycle.tr",
    "https://gateway.lifecycle.tr",
    "http://localhost:3000",
    "http://127.0.0.1:3000"
]

# Service Registry (Gateway routes the requests here)
# Defined ports based on the 13-microservice architecture
SERVICE_REGISTRY = {
    "core": {
        "url": os.getenv("CORE_URL", "http://lifecycle-core:8000"),
        "prefix": "/api/v1/core",
        "rewrite_path": False
    },
    "auth": {
        "url": os.getenv("AUTH_URL", "http://lifecycle-auth:8010"),
        "prefix": "/api/v1/auth",
        "rewrite_path": False
    },
    "trading": {
        "url": os.getenv("TRADING_URL", "http://lifecycle-trading:8011"),
        "prefix": "/api/v1/trading",
        "rewrite_path": False
    },
    "billing": {
        "url": os.getenv("BILLING_URL", "http://lifecycle-billing:8014"),
        "prefix": "/api/v1/billing",
        "rewrite_path": False
    },
    "market": {
        "url": os.getenv("MARKET_URL", "http://lifecycle-market:8013"),
        "prefix": "/api/v1/market",
        "rewrite_path": False
    },
    "admin": {
        "url": os.getenv("ADMIN_URL", "http://lifecycle-admin:8012"),
        "prefix": "/api/v1/admin",
        "rewrite_path": False
    },
    "defi": {
        "url": os.getenv("DEFI_URL", "http://lifecycle-defi:8015"),
        "prefix": "/api/v1/defi",
        "rewrite_path": False
    },
    "social": {
        "url": os.getenv("SOCIAL_URL", "http://lifecycle-social:8016"),
        "prefix": "/api/v1/social",
        "rewrite_path": False
    },
    "scheduler": {
        "url": os.getenv("SCHEDULER_URL", "http://lifecycle-scheduler:8017"),
        "prefix": "/api/v1/scheduler",
        "rewrite_path": False
    },
    "analysis": {
        "url": os.getenv("ANALYSIS_URL", "http://lifecycle-analysis:8005"),
        "prefix": "/api/v1/analysis",
        "rewrite_path": False
    },
    "notifications": {
        "url": os.getenv("NOTIFICATIONS_URL", "http://lifecycle-notifications:8002"),
        "prefix": "/api/v1/notifications",
        "rewrite_path": False
    },
    "testsprite": {
        "url": os.getenv("TESTSPRITE_URL", "http://lifecycle-testsprite:8003"),
        "prefix": "/api/v1/testsprite",
        "rewrite_path": False
    },
    "executor": {
        "url": os.getenv("EXECUTOR_URL", "http://lifecycle-executor:8006"),
        "prefix": "/api/v1/order", # Executor exposes /api/v1/order
        "rewrite_path": False
    },
}
