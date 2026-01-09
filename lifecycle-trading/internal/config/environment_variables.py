"""
Lifecycle Sovereign OS - Centralized Environment Variables
All environment variables are defined here. DO NOT use .env files.
This is the single source of truth for all configuration.

Version: 2.0.0
"""
from __future__ import annotations

import os
import sys
import json
import logging
import secrets
from enum import Enum
from typing import (
    Dict, 
    Any, 
    Optional, 
    Union, 
    TypeVar, 
    Type,
    List,
    Tuple,
    Callable,
    Generator
)
from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import (
    Field,
    validator,
    root_validator,
    HttpUrl,
    AnyHttpUrl,
    PostgresDsn,
    RedisDsn,
    AmqpDsn,
    EmailStr
)
from pydantic.types import SecretStr, constr

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Type aliases
StrOrPath = Union[str, os.PathLike]

class ServiceName(str, Enum):
    """Available microservices with their default ports and descriptions."""
    CORE = "lifecycle-core"
    AUTH = "lifecycle-auth"
    TRADING = "lifecycle-trading"
    BILLING = "lifecycle-billing"
    MARKET = "lifecycle-market"
    ADMIN = "lifecycle-admin"
    DEFI = "lifecycle-defi"
    SOCIAL = "lifecycle-social"
    SCHEDULER = "lifecycle-scheduler"
    NOTIFICATIONS = "lifecycle-notifications"
    GATEWAY = "lifecycle-gateway"
    EXECUTOR = "lifecycle-executor"
    WEB = "lifecycle-web"
    ANALYSIS = "lifecycle-analysis"
    TESTSPRITE = "lifecycle-testsprite"
    DB = "lifecycle-db"
    REDIS = "lifecycle-redis"
    
    @property
    def port(self) -> int:
        """Get the default port for the service."""
        return {
            ServiceName.CORE: 8000,
            ServiceName.AUTH: 8001,
            ServiceName.TRADING: 8002,
            ServiceName.BILLING: 8003,
            ServiceName.MARKET: 8004,
            ServiceName.ADMIN: 8005,
            ServiceName.DEFI: 8006,
            ServiceName.SOCIAL: 8007,
            ServiceName.SCHEDULER: 8008,
            ServiceName.NOTIFICATIONS: 8009,
            ServiceName.GATEWAY: 8010,
            ServiceName.EXECUTOR: 8011,
            ServiceName.WEB: 3000,
            ServiceName.ANALYSIS: 8012,
            ServiceName.TESTSPRITE: 8013,
            ServiceName.DB: 5432,
            ServiceName.REDIS: 6379,
        }.get(self, 8080)  # Default port if not specified
    
    @property
    def description(self) -> str:
        """Get a human-readable description of the service."""
        return {
            ServiceName.CORE: "Core API Service",
            ServiceName.AUTH: "Authentication & Authorization Service",
            ServiceName.TRADING: "Trading Engine Service",
            ServiceName.BILLING: "Billing & Subscription Service",
            ServiceName.MARKET: "Market Data Service",
            ServiceName.ADMIN: "Administration Panel Service",
            ServiceName.DEFI: "DeFi Integration Service",
            ServiceName.SOCIAL: "Social Features Service",
            ServiceName.SCHEDULER: "Task Scheduler Service",
            ServiceName.NOTIFICATIONS: "Notifications Service",
            ServiceName.GATEWAY: "API Gateway Service",
            ServiceName.EXECUTOR: "Trading Executor Service",
            ServiceName.WEB: "Web Frontend Service",
            ServiceName.ANALYSIS: "Market Analysis Service",
            ServiceName.TESTSPRITE: "Testing & Monitoring Service",
            ServiceName.DB: "PostgreSQL Database Service",
            ServiceName.REDIS: "Redis Caching Service",
        }.get(self, "Unnamed Service")
# ============================================================================
# BASE CONFIGURATION
# ============================================================================
class Environment(str, Enum):
    """Deployment environments."""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"


class AppSettings(BaseSettings):
    """Base application settings with common configurations."""
    
    # Application
    APP_NAME: str = "Lifecycle Sovereign OS"
    APP_VERSION: str = "2.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Environment
    ENVIRONMENT: Environment = Environment.DEVELOPMENT
    DEBUG: bool = False
    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    
    # API
    API_PREFIX: str = "/api"
    PROJECT_NAME: str = "Lifecycle"
    SERVER_NAME: str = "lifecycle-api"
    SERVER_HOST: str = "0.0.0.0"
    BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = [
        "http://localhost:3000",  # Default frontend URL
        "http://localhost:8000",  # Default backend URL
    ]
    
    # Security
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    JWT_ALGORITHM: str = "HS256"
    
    # Database
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "lifecycle"
    POSTGRES_PORT: int = 5432
    DATABASE_URI: Optional[PostgresDsn] = None
    
    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0
    
    # CORS
    CORS_ORIGINS: List[str] = ["*"]
    CORS_METHODS: List[str] = ["*"]
    CORS_HEADERS: List[str] = ["*"]
    
    # Rate Limiting
    RATE_LIMIT: str = "100/minute"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # External Services
    SENTRY_DSN: Optional[HttpUrl] = None
    
    class Config:
        case_sensitive = True
        env_file = ".env"  # For backward compatibility, but we'll use environment variables
        env_file_encoding = "utf-8"
    
    @validator("BACKEND_CORS_ORIGINS", pre=True)
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> Union[List[str], str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)
    
    @validator("DATABASE_URI", pre=True)
    def assemble_db_connection(cls, v: Optional[str], values: Dict[str, Any]) -> Any:
        if isinstance(v, str):
            return v
        user = values.get("POSTGRES_USER")
        password = values.get("POSTGRES_PASSWORD")
        host = values.get("POSTGRES_SERVER")
        port = values.get("POSTGRES_PORT") or 5432
        db = values.get("POSTGRES_DB") or ""
        return f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{db}"
    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == Environment.PRODUCTION
    
    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == Environment.DEVELOPMENT
    
    @property
    def is_testing(self) -> bool:
        return self.ENVIRONMENT == Environment.TESTING


# Initialize settings
settings = AppSettings()

# Configure logging
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format=settings.LOG_FORMAT,
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

# Alias for backward compatibility
env = settings

# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================
DATABASE = {
    "host": "lifecycle-db",  # Default for Docker
    "port": 5432,
    "name": "lifecycle",
    "user": "admin",
    "password": "Hamza1976H?.",  # Default password, should be overridden in production
}

# Override with environment variables if they exist
for key in DATABASE:
    env_var = f"DB_{key.upper()}"
    if env_var in os.environ:
        DATABASE[key] = os.environ[env_var]

# Convert port to int if it's a string
if isinstance(DATABASE["port"], str):
    try:
        DATABASE["port"] = int(DATABASE["port"])
    except ValueError:
        logger.warning(f"Invalid DB_PORT: {DATABASE['port']}, using default 5432")
        DATABASE["port"] = 5432
# ============================================================================
# REDIS CONFIGURATION
# ============================================================================
REDIS = {
    "host": "lifecycle-redis",
    "port": 6379,
    "password": "ZwutS7WgHfvCdjlDnuco75jz4a2wUROE7pY39pFAEBXk0mLYxJ6XfHokjI9QvQ3z",
    "username": "default",
    "db": 0,
}

# Override with environment variables if they exist
for key in ["host", "port", "password", "username", "db"]:
    env_var = f"REDIS_{key.upper()}"
    if env_var in os.environ:
        REDIS[key] = os.environ[env_var]
# ============================================================================
# SECURITY CONFIGURATION
# ============================================================================
SECURITY = {
    "jwt_secret_key": os.getenv("JWT_SECRET_KEY", "lifecycle-sovereign-jwt-secret-2024"),
    "encryption_key": os.getenv("ENCRYPTION_KEY", "lifecycle-sovereign-encryption-key-2024"),
    "zero_trust_enabled": os.getenv("ZERO_TRUST_ENABLED", "false").lower() == "true",
    "password_salt_rounds": int(os.getenv("PASSWORD_SALT_ROUNDS", "10")),
}
# ============================================================================
# BINANCE API CONFIGURATION
# ============================================================================
BINANCE = {
    "api_key": os.getenv("BINANCE_API_KEY", ""),
    "api_secret": os.getenv("BINANCE_API_SECRET", ""),
    "network_mode": os.getenv("BINANCE_NETWORK_MODE", "mainnet"),
    "keepalive_enabled": os.getenv("BINANCE_KEEPALIVE_ENABLED", "true").lower() == "true",
    "keepalive_interval": int(os.getenv("BINANCE_KEEPALIVE_INTERVAL", "300")),
    "max_reconnect": int(os.getenv("BINANCE_MAX_RECONNECT", "5")),
    "reconnect_delay": int(os.getenv("BINANCE_RECONNECT_DELAY", "10")),
    "auto_reconnect": os.getenv("BINANCE_AUTO_RECONNECT", "true").lower() == "true",
    "futures_enabled": os.getenv("BINANCE_FUTURES_ENABLED", "false").lower() == "true",
}
# ============================================================================
# COMMON CONFIGURATION
# ============================================================================
COMMON = {
    "environment": os.getenv("ENVIRONMENT", "production"),
    "debug": os.getenv("DEBUG", "false").lower() == "true",
    "host": os.getenv("HOST", "0.0.0.0"),  # nosec B104
    "timezone": os.getenv("TIMEZONE", "Europe/Istanbul"),
    "log_level": os.getenv("LOG_LEVEL", "INFO").upper(),
}
# ============================================================================
# PUBLIC API URLs (External - HTTPS)
# ============================================================================
PUBLIC_URLS = {
    "api": "https://api.lifecycle.tr",
    "ws": "wss://api.lifecycle.tr/ws",
    "web": "https://lifecycle.tr",
    "auth": "https://auth.lifecycle.tr",
    "trading": "https://trading.lifecycle.tr",
    "billing": "https://billing.lifecycle.tr",
    "market": "https://market.lifecycle.tr",
    "admin": "https://admin.lifecycle.tr",
    "defi": "https://defi.lifecycle.tr",
    "social": "https://social.lifecycle.tr",
    "scheduler": "https://scheduler.lifecycle.tr",
    "notifications": "https://notifications.lifecycle.tr",
    "gateway": "https://gateway.lifecycle.tr",
    "executor": "https://executor.lifecycle.tr",
}
# ============================================================================
# INTERNAL SERVICE URLs (Docker Network - HTTP)
# ============================================================================
INTERNAL_URLS = {
    "core": "http://lifecycle-core:8000",
    "analysis": "http://lifecycle-analysis:8001",
    "notifications": "http://lifecycle-notifications:8002",
    "testsprite": "http://lifecycle-testsprite:8003",
    "auth": "http://lifecycle-auth:8010",
    "trading": "http://lifecycle-trading:8011",
    "billing": "http://lifecycle-billing:8012",
    "market": "http://lifecycle-market:8013",
    "admin": "http://lifecycle-admin:8014",
    "defi": "http://lifecycle-defi:8015",
    "social": "http://lifecycle-social:8016",
    "scheduler": "http://lifecycle-scheduler:8017",
    "gateway": "http://lifecycle-gateway:8080",
    "executor": "http://lifecycle-executor:8080",
}
# ============================================================================
# SERVICE-SPECIFIC CONFIGURATIONS
# ============================================================================
SERVICES: Dict[ServiceName, Dict[str, Any]] = {
    ServiceName.CORE: {
        "port": 8000,
        "fqdn": "api.lifecycle.tr",
        "url": "https://api.lifecycle.tr",
        "has_binance": True,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.AUTH: {
        "port": 8010,
        "fqdn": "auth.lifecycle.tr",
        "url": "https://auth.lifecycle.tr",
        "has_binance": False,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.TRADING: {
        "port": 8011,
        "fqdn": "trading.lifecycle.tr",
        "url": "https://trading.lifecycle.tr",
        "has_binance": True,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.BILLING: {
        "port": 8012,
        "fqdn": "billing.lifecycle.tr",
        "url": "https://billing.lifecycle.tr",
        "has_binance": False,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.MARKET: {
        "port": 8013,
        "fqdn": "market.lifecycle.tr",
        "url": "https://market.lifecycle.tr",
        "has_binance": True,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.ADMIN: {
        "port": 8014,
        "fqdn": "admin.lifecycle.tr",
        "url": "https://admin.lifecycle.tr",
        "has_binance": False,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.DEFI: {
        "port": 8015,
        "fqdn": "defi.lifecycle.tr",
        "url": "https://defi.lifecycle.tr",
        "has_binance": False,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.SOCIAL: {
        "port": 8016,
        "fqdn": "social.lifecycle.tr",
        "url": "https://social.lifecycle.tr",
        "has_binance": False,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.SCHEDULER: {
        "port": 8017,
        "fqdn": "scheduler.lifecycle.tr",
        "url": "https://scheduler.lifecycle.tr",
        "has_binance": False,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.NOTIFICATIONS: {
        "port": 8002,
        "fqdn": "notifications.lifecycle.tr",
        "url": "https://notifications.lifecycle.tr",
        "has_binance": False,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.GATEWAY: {
        "port": 8080,
        "fqdn": "gateway.lifecycle.tr",
        "url": "https://gateway.lifecycle.tr",
        "has_binance": False,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.EXECUTOR: {
        "port": 8080,
        "fqdn": "executor.lifecycle.tr",
        "url": "https://executor.lifecycle.tr",
        "has_binance": True,
        "has_db": True,
        "has_redis": True,
        "grpc_port": 50051,
    },
    ServiceName.ANALYSIS: {
        "port": 8001,
        "fqdn": "analysis.lifecycle.tr",
        "url": "https://analysis.lifecycle.tr",
        "has_binance": True,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.TESTSPRITE: {
        "port": 8003,
        "fqdn": "testsprite.lifecycle.tr",
        "url": "https://testsprite.lifecycle.tr",
        "has_binance": False,
        "has_db": True,
        "has_redis": True,
    },
    ServiceName.WEB: {
        "port": 3000,
        "fqdn": "lifecycle.tr",
        "url": "https://lifecycle.tr",
        "has_binance": False,
        "has_db": False,
        "has_redis": False,
        "node_env": "production",
        "next_telemetry_disabled": True,
        # Frontend-specific API URLs
        "next_public_api_url": "https://api.lifecycle.tr",
        "next_public_ws_url": "wss://api.lifecycle.tr/ws",
        "next_public_auth_url": "https://auth.lifecycle.tr",
        "next_public_trading_url": "https://trading.lifecycle.tr",
        "next_public_market_url": "https://market.lifecycle.tr",
        "next_public_executor_url": "https://executor.lifecycle.tr",
        "next_public_environment": "production",
    },
}
# ============================================================================
# HELPER FUNCTIONS
# ============================================================================
@lru_cache()
def get_database_url(async_driver: bool = True) -> str:
    """
    Get database connection URL.
    
    Args:
        async_driver: Whether to use async driver (default: True)
        
    Returns:
        str: Database connection URL
    """
    driver = "postgresql+asyncpg" if async_driver else "postgresql"
    return (
        f"{driver}://{DATABASE['user']}:{DATABASE['password']}@"
        f"{DATABASE['host']}:{DATABASE['port']}/{DATABASE['name']}"
    )
def get_redis_url() -> str:
    """Get Redis connection URL."""
    auth = f":{REDIS['password']}@" if REDIS.get("password") else ""
    return f"redis://{auth}{REDIS['host']}:{REDIS['port']}/{REDIS['db']}"
def get_service_config(service_name: Union[str, ServiceName]) -> Dict[str, Any]:
    """Get configuration for a specific service."""
    service = ServiceName(service_name) if isinstance(service_name, str) else service_name
    service_config = SERVICES.get(service, {})
    
    base_config = {
        "environment": env.environment,
        "debug": env.debug,
        "service_name": service.value,
    }
    
    # Add service-specific configurations
    base_config.update(service_config)
    
    # Add database config if needed
    if service_config.get("has_database", False):
        base_config.update({
            "database_url": get_database_url(),
            "database_host": DATABASE["host"],
            "database_port": DATABASE["port"],
            "database_name": DATABASE["name"],
        })
    
    # Add Redis config if needed
    if service_config.get("has_redis", False):
        base_config.update({
            "redis_url": get_redis_url(),
            "redis_host": REDIS["host"],
            "redis_port": REDIS["port"],
        })
    
    return base_config
def get_all_env_vars(service_name: Union[str, ServiceName]) -> Dict[str, str]:
    """
    Get all environment variables for a service as a string dictionary.
    
    Args:
        service_name: Name or enum of the service
        
    Returns:
        Dict[str, str]: Environment variables for the service
    """
    service = ServiceName(service_name) if isinstance(service_name, str) else service_name
    service_config = get_service_config(service)
    
    # Start with common environment variables
    env_vars = {
        "ENVIRONMENT": env.environment,
        "DEBUG": str(env.debug).lower(),
        "LOG_LEVEL": COMMON["log_level"],
        "TZ": COMMON["timezone"],
        "SERVICE_NAME": service.value,
    }
    
    # Add service-specific port if defined
    if "port" in service_config:
        env_vars["PORT"] = str(service_config["port"])
    
    # Add database variables if needed
    if service_config.get("has_database", False):
        env_vars.update({
            "DATABASE_URL": service_config["database_url"],
            "DB_HOST": service_config["database_host"],
            "DB_PORT": str(service_config["database_port"]),
            "DB_NAME": service_config["database_name"],
            "DB_USER": DATABASE["user"],
            "DB_PASSWORD": DATABASE["password"],
        })
    
    # Add Redis variables if needed
    if service_config.get("has_redis", False):
        env_vars.update({
            "REDIS_URL": service_config["redis_url"],
            "REDIS_HOST": service_config["redis_host"],
            "REDIS_PORT": str(service_config["redis_port"]),
            "REDIS_PASSWORD": REDIS["password"],
        })
    
    # Add security variables
    env_vars.update({
        "JWT_SECRET_KEY": SECURITY["jwt_secret_key"],
        "ENCRYPTION_KEY": SECURITY["encryption_key"],
        "PASSWORD_SALT_ROUNDS": str(SECURITY["password_salt_rounds"]),
    })
    
    # Add service-specific variables
    for key, value in service_config.items():
        if key not in env_vars and isinstance(value, (str, int, float, bool)):
            env_vars[key.upper()] = str(value).lower() if isinstance(value, bool) else str(value)
    
    return env_vars
def inject_env_vars(service_name: Union[str, ServiceName]) -> None:
    """
    Inject environment variables into os.environ for a service.
    
    Args:
        service_name: Name or enum of the service
    """
    env_vars = get_all_env_vars(service_name)
    for key, value in env_vars.items():
        os.environ[key] = value
# ============================================================================
# NOTIFICATIONS CONFIGURATION
# ============================================================================
NOTIFICATIONS = {
    # SMTP
    "smtp_enabled": os.getenv("SMTP_ENABLED", "true").lower() == "true",
    "smtp_host": os.getenv("SMTP_HOST", "mail.lifecycle.tr"),
    "smtp_port": int(os.getenv("SMTP_PORT", "587")),
    "smtp_user": os.getenv("SMTP_USER", ""),
    "smtp_password": os.getenv("SMTP_PASSWORD", ""),
    "smtp_from_email": os.getenv("SMTP_FROM_EMAIL", "noreply@lifecycle.tr"),
    "smtp_from_name": os.getenv("SMTP_FROM_NAME", "Lifecycle Support"),
    # Telegram
    "telegram_bot_token": os.getenv("TELEGRAM_BOT_TOKEN", ""),
    "telegram_chat_id": os.getenv("TELEGRAM_CHAT_ID", ""),
    # VAPID (Push Notifications)
    "vapid_enabled": os.getenv("VAPID_ENABLED", "false").lower() == "true",
    "vapid_public_key": os.getenv("VAPID_PUBLIC_KEY", ""),
    "vapid_private_key": os.getenv("VAPID_PRIVATE_KEY", ""),
    "vapid_email": os.getenv("VAPID_EMAIL", "mailto:admin@lifecycle.tr"),
}
# ============================================================================
# ADMIN CONFIGURATION
# ============================================================================
ADMIN = {
    "default_email": os.getenv("ADMIN_DEFAULT_EMAIL", "admin@lifecycle.tr"),
    "default_password": os.getenv("ADMIN_DEFAULT_PASSWORD", ""),
    "superadmin_email": os.getenv("ADMIN_SUPERADMIN_EMAIL", "superadmin@lifecycle.tr"),
    "superadmin_password": os.getenv("ADMIN_SUPERADMIN_PASSWORD", ""),
}
# ============================================================================
# CHAOS ENGINEERING CONFIGURATION
# ============================================================================
CHAOS = {
    "probability": 0.01,  # 1% default
    "safe_mode": True,
    "max_concurrent": 1,
}
# ============================================================================
# STORAGE CONFIGURATION
# ============================================================================
STORAGE = {
    "data_dir": "./data",
    "archive_dir": "/app/archive",
    "kyc_upload_dir": "./kyc_documents",
    "logs_dir": "./logs",
    "temp_dir": "/tmp",
    "log_level": "INFO",
    "log_format": "text",
}
# Alias for export
# ============================================================================
# COOLIFY CONFIGURATION
# ============================================================================
COOLIFY = {
    "token": os.getenv("COOLIFY_TOKEN", ""),
    "url": os.getenv("COOLIFY_URL", "http://localhost:8000/api/v1/deploy"),
    "uuids": {
        "core": os.getenv("COOLIFY_UUID_CORE", "lifecycle-core"),
        "web": os.getenv("COOLIFY_UUID_WEB", "lifecycle-web"),
        "analysis": os.getenv("COOLIFY_UUID_ANALYSIS", "lifecycle-analysis"),
        "scheduler": os.getenv("COOLIFY_UUID_SCHEDULER", "lifecycle-scheduler"),
        "executor": os.getenv("COOLIFY_UUID_EXECUTOR", "lifecycle-executor"),
        "notifications": os.getenv("COOLIFY_UUID_NOTIFICATIONS", "lifecycle-notifications"),
        "auth": os.getenv("COOLIFY_UUID_AUTH", "lifecycle-auth"),
        "trading": os.getenv("COOLIFY_UUID_TRADING", "lifecycle-trading"),
        "billing": os.getenv("COOLIFY_UUID_BILLING", "lifecycle-billing"),
        "market": os.getenv("COOLIFY_UUID_MARKET", "lifecycle-market"),
        "admin": os.getenv("COOLIFY_UUID_ADMIN", "lifecycle-admin"),
        "gateway": os.getenv("COOLIFY_UUID_GATEWAY", "lifecycle-gateway"),
        "defi": os.getenv("COOLIFY_UUID_DEFI", "lifecycle-defi"),
        "social": os.getenv("COOLIFY_UUID_SOCIAL", "lifecycle-social"),
        "testsprite": os.getenv("COOLIFY_UUID_TESTSPRITE", "lifecycle-testsprite"),
    },
}
# ============================================================================
# EXPORTS
# ============================================================================
# ============================================================================
# EXPORTS
# ============================================================================
__all__ = [
    # Core
    "env",
    "ServiceName",
    
    # Config sections
    "DATABASE",
    "REDIS",
    "SECURITY",
    "BINANCE",
    "COMMON",
    "NOTIFICATIONS",
    "ADMIN",
    "COOLIFY",
    
    # Helper functions
    "get_database_url",
    "get_redis_url",
    "get_service_config",
    "get_all_env_vars",
    "inject_env_vars",
    
    # URL collections
    "PUBLIC_URLS",
    "INTERNAL_URLS",
    "SERVICES",
    "NOTIFICATIONS",
    "ADMIN",
    "CHAOS",
    "STORAGE",
    "COOLIFY",
    "get_database_url",
    "get_redis_url",
    "get_service_config",
    "get_all_env_vars",
    "inject_env_vars",
]


