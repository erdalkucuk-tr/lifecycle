
import os

# Service Identity
SERVICE_NAME = "lifecycle-auth"
VERSION = "1.0.0"

# Server Config
PORT = 8010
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

# Database (Placeholder for future migrations)
DB_HOST = os.getenv("DB_HOST", "lifecycle-db")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "lifecycle")
DB_USER = os.getenv("DB_USER", "erdal")
DB_PASS = os.getenv("DB_PASSWORD", "Hamza1976H?.") # Default pass

def get_database_url(async_driver=True):
    driver = "postgresql+asyncpg" if async_driver else "postgresql"
    return f"{driver}://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
