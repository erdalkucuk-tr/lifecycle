from typing import Any
from typing import Dict
from typing import List
from dataclasses import field
"""
Configuration Validation Utilities
Validates central configuration for consistency and correctness
"""
import logging
import os
logger = logging.getLogger("config-validator")
class ConfigValidator:
    """Validates central configuration settings."""
    @staticmethod
    def validate_service_registry(service_registry: Dict[str, Any]) -> List[str]:
        """Validate service registry configuration."""
        errors = []
        required_fields = ["name", "internal_url", "external_url", "port"]
        required_services = [
            "core",
            "analysis",
            "executor",
            "notifications",
            "web",
            "testsprite",
        ]
        # Check required services
        for service in required_services:
            if service not in service_registry:
                errors.append(f"Missing required service: {service}")
                continue
            service_config = service_registry[service]
            # Check required fields
            for field in required_fields:
                if field not in service_config:
                    errors.append(f"Service {service} missing field: {field}")
            # Validate URLs
            if "internal_url" in service_config:
                url = service_config["internal_url"]
                if not url.startswith("http"):
                    errors.append(
                        f"Service {service} internal_url must start with http/https"
                    )
            if "external_url" in service_config:
                url = service_config["external_url"]
                if not url.startswith("http"):
                    errors.append(
                        f"Service {service} external_url must start with http/https"
                    )
        return errors
    @staticmethod
    def validate_trading_thresholds(trading_thresholds: Dict[str, Any]) -> List[str]:
        """Validate trading thresholds."""
        errors = []
        required_thresholds = [
            "FUTURES_MIN_CONFIDENCE",
            "SPOT_MIN_CONFIDENCE",
            "NO_TRADE_THRESHOLD",
            "MAX_OPEN_POSITIONS",
            "RESERVE_RATIO",
            "MIN_TAKE_PROFIT_PERCENT",
        ]
        for threshold in required_thresholds:
            if threshold not in trading_thresholds:
                errors.append(f"Missing trading threshold: {threshold}")
                continue
            value = trading_thresholds[threshold]
            if not isinstance(value, (int, float)):
                errors.append(f"Trading threshold {threshold} must be numeric")
            # Range checks
            if "CONFIDENCE" in threshold and not (0 <= value <= 1):
                errors.append(
                    f"Confidence threshold {threshold} must be between 0 and 1"
                )
        return errors
    @staticmethod
    def validate_binance_config(binance_config: Dict[str, Any]) -> List[str]:
        """Validate Binance API configuration."""
        errors = []
        required_fields = ["API_BASE", "FUTURES_API_BASE", "WS_BASE", "API_TIMEOUT"]
        for field in required_fields:
            if field not in binance_config:
                errors.append(f"Missing Binance config field: {field}")
        # Validate URLs
        url_fields = ["API_BASE", "FUTURES_API_BASE", "WS_BASE"]
        for field in url_fields:
            if field in binance_config:
                url = binance_config[field]
                if not url.startswith(("https://", "wss://")):
                    errors.append(f"Binance {field} must be a valid URL")
        # Validate timeout
        if "API_TIMEOUT" in binance_config:
            timeout = binance_config["API_TIMEOUT"]
            if not isinstance(timeout, (int, float)) or timeout <= 0:
                errors.append("API_TIMEOUT must be a positive number")
        return errors
    @staticmethod
    def validate_environment_variables() -> List[str]:
        """Validate required environment variables using centralized config."""
        from internal.config.environment_variables import DATABASE, REDIS, SECURITY
        errors = []
        # Check security config
        if not SECURITY.get("jwt_secret_key"):
            errors.append("Missing JWT_SECRET_KEY in environment_variables.py")
        # Check database config
        if not DATABASE.get("host"):
            errors.append("Missing DB_HOST in environment_variables.py")
        if not DATABASE.get("name"):
            errors.append("Missing DB_NAME in environment_variables.py")
        if not DATABASE.get("user"):
            errors.append("Missing DB_USER in environment_variables.py")
        # Check Redis config
        if not REDIS.get("host"):
            errors.append("Missing REDIS_HOST in environment_variables.py")
        return errors
    @staticmethod
    def validate_redis_channels(redis_channels: Dict[str, str]) -> List[str]:
        """Validate Redis channel definitions."""
        errors = []
        required_channels = [
            "EXECUTIONS",
            "GLOBAL_EVENTS",
            "SYSTEM_LOGS",
            "USER_UPDATES",
            "AI_SIGNALS",
            "ANALYSIS_SIGNALS",
        ]
        for channel in required_channels:
            if channel not in redis_channels:
                errors.append(f"Missing Redis channel: {channel}")
        # Check for duplicate channel names
        channel_values = list(redis_channels.values())
        duplicates = set([x for x in channel_values if channel_values.count(x) > 1])
        for duplicate in duplicates:
            errors.append(f"Duplicate Redis channel value: {duplicate}")
        return errors
    @classmethod
    def validate_all_configs(cls) -> List[str]:
        """Run all configuration validations."""
        errors = []
        try:
            # Import central config
            from internal.config import (
                SERVICE_REGISTRY,
                TRADING_THRESHOLDS,
                BINANCE_CONFIG,
                REDIS_CHANNELS,
            )
            # Run all validations
            errors.extend(cls.validate_service_registry(SERVICE_REGISTRY))
            errors.extend(cls.validate_trading_thresholds(TRADING_THRESHOLDS))
            errors.extend(cls.validate_binance_config(BINANCE_CONFIG))
            errors.extend(cls.validate_environment_variables())
            errors.extend(cls.validate_redis_channels(REDIS_CHANNELS))
        except Exception as e:
            errors.append(f"Configuration validation failed: {e}")
        return errors
    @classmethod
    def log_validation_results(cls) -> bool:
        """Validate all configs and log results."""
        errors = cls.validate_all_configs()
        if errors:
            logger.error("❌ Configuration validation failed:")
            for error in errors:
                logger.error(f"  - {error}")
            return False
        else:
            logger.info("✅ All configuration validations passed")
            return True
def validate_config_on_startup():
    """Validate configuration on application startup."""
    return ConfigValidator.log_validation_results()
# Export validation functions
__all__ = ["ConfigValidator", "validate_config_on_startup"]