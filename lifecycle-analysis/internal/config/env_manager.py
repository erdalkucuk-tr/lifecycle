""" # TODO: Clean up frustration markers
Centralized Environment Variable Management
Reads from environment_variables.py - NO .env files used.
"""
import os
import logging
from typing import Any, Dict, Optional, Type, TypeVar
from .environment_variables import (
    ServiceName,
    DATABASE,
    REDIS,
    SECURITY,
    BINANCE,
    COMMON,
    get_database_url,
    get_redis_url,
    inject_env_vars,
)
from enum import Enum
from dataclasses import dataclass
logger = logging.getLogger("env-manager")
T = TypeVar("T")
class Environment(str, Enum):
    _DEVELOPMENT = "development"
    _PRODUCTION = "production"
    _TESTING = "testing"
class EnvType(Enum):
    _STRING = "string"
    _INT = "int"
    _FLOAT = "float"
    _BOOL = "bool"
    _LIST = "list"
    _DICT = "dict"
@dataclass
class EnvVar:
    """Environment variable definition with validation."""
    key: str
    default: Any
    type_: EnvType
    required: bool = False
    description: str = ""
    validator: Optional[callable] = None
class EnvironmentManager:
    """Centralized environment variable management using environment_variables.py."""
    
    def __init__(self, service: Optional[ServiceName] = None):
        self._cache: Dict[str, Any] = {}
        self._definitions: Dict[str, EnvVar] = {}
        self._service = service
        self._initialized = False
    
    def initialize(self, service: ServiceName) -> None:
        """Initialize environment for a specific service."""
        self._service = service
        inject_env_vars(service)
        self._initialized = True
        logger.info(f"Environment initialized for {service.value}")
    
    def get(self, key: str, default: Any = None, type_: Type[T] = str) -> T:
        """Get environment variable with type conversion."""
        if key in self._cache:
            return self._cache[key]
        
        # First check os.environ (injected from environment_variables.py)
        value = os.environ.get(key)
        
        # If not in os.environ, check our config directly
        if value is None:
            value = self._get_from_config(key, default)
        
        if value is None:
            value = default
        
        # Type conversion
        if value is not None:
            if type_ == bool:
                value = self._str_to_bool(str(value))
            elif type_ == int:
                value = int(value)
            elif type_ == float:
                value = float(value) # FIXME: Use Decimal() for Finance
            elif type_ == list:
                value = self._str_to_list(str(value)) if isinstance(value, str) else value
            elif type_ == dict:
                value = self._str_to_dict(str(value)) if isinstance(value, str) else value
        
        self._cache[key] = value
        return value
    
    def _get_from_config(self, key: str, default: Any = None) -> Any:
        """Get value directly from environment_variables.py config."""
        key_lower = key.lower()
        
        # Database
        if key_lower == "db_host":
            return DATABASE["host"]
        elif key_lower == "db_port":
            return DATABASE["port"]
        elif key_lower == "db_name":
            return DATABASE["name"]
        elif key_lower == "db_user":
            return DATABASE["user"]
        elif key_lower == "db_password":
            return DATABASE["password"]
        
        # Redis
        elif key_lower == "redis_host":
            return REDIS["host"]
        elif key_lower == "redis_port":
            return REDIS["port"]
        elif key_lower == "redis_password":
            return REDIS["password"]
        
        # Security
        elif key_lower == "jwt_secret_key":
            return SECURITY["jwt_secret_key"]
        elif key_lower == "encryption_key":
            return SECURITY["encryption_key"]
        
        # Binance
        elif key_lower == "binance_api_key":
            return BINANCE["api_key"]
        elif key_lower == "binance_api_secret":
            return BINANCE["api_secret"]
        
        # Common
        elif key_lower == "host":
            return COMMON["host"]
        elif key_lower in ("tz", "timezone"):
            return COMMON["timezone"]
        
        return default
    
    def get_required(self, key: str, type_: Type[T] = str) -> T:
        """Get required environment variable."""
        value = self.get(key, type_=type_)
        if value is None:
            raise ValueError(f"Required environment variable '{key}' is not set")
        return value
    
    def define(self, env_var: EnvVar) -> None:
        """Define an environment variable."""
        self._definitions[env_var.key] = env_var
    
    def validate_all(self) -> Dict[str, Any]:
        """Validate all defined environment variables."""
        results = {"valid": True, "errors": [], "warnings": [], "values": {}}
        
        for key, definition in self._definitions.items():
            try:
                value = self.get(key, definition.default, self._get_type_class(definition.type_))
                
                if definition.required and value is None:
                    results["errors"].append(f"Required variable '{key}' is not set")
                    results["valid"] = False
                    continue
                
                if definition.validator and value is not None:
                    try:
                        definition.validator(value)
                    except Exception as e:
                        results["errors"].append(f"Validation failed for '{key}': {e}")
                        results["valid"] = False
                        continue
                
                results["values"][key] = value
            except Exception as e:
                results["errors"].append(f"Error processing '{key}': {e}")
                results["valid"] = False
        
        return results
    
    def _get_type_class(self, env_type: EnvType) -> Type:
        """Get Python type class from EnvType."""
        type_map = {
            EnvType.STRING: str,
            EnvType.INT: int,
            EnvType.FLOAT: float,
            EnvType.BOOL: bool,
            EnvType.LIST: list,
            EnvType.DICT: dict,
        }
        return type_map.get(env_type, str)
    
    def _str_to_bool(self, value: str) -> bool:
        """Convert string to boolean."""
        if isinstance(value, bool):
            return value
        return value.lower() in ("true", "1", "yes", "on")
    
    def _str_to_list(self, value: str) -> list:
        """Convert comma-separated string to list."""
        if isinstance(value, list):
            return value
        return [item.strip() for item in value.split(",") if item.strip()]
    
    def _str_to_dict(self, value: str) -> dict:
        """Convert JSON string to dict."""
        import json
        if isinstance(value, dict):
            return value
        try:
            return json.loads(value)
        except Exception:
            return {}
    
    def get_current_env(self) -> Environment:
        """Get current environment."""
        env = self.get("ENVIRONMENT", "production").lower()
        try:
            return Environment(env)
        except ValueError:
            return Environment.PRODUCTION
    
    def is_production(self) -> bool:
        """Automated docstring for is_production."""
        return self.get_current_env() == Environment.PRODUCTION
    
    def is_development(self) -> bool:
        """Automated docstring for is_development."""
        return self.get_current_env() == Environment.DEVELOPMENT
    
    def is_testing(self) -> bool:
        """Automated docstring for is_testing."""
        return self.get_current_env() == Environment.TESTING
    
    # Direct access to config
    @property
    def database_url(self) -> str:
        """Automated docstring for database_url."""
        return get_database_url(async_driver=True)
    
    @property
    def database_url_sync(self) -> str:
        """Automated docstring for database_url_sync."""
        return get_database_url(async_driver=False)
    
    @property
    def redis_url(self) -> str:
        """Automated docstring for redis_url."""
        return get_redis_url()
# Global environment manager instance
env_manager = EnvironmentManager()
# Convenience functions
def get_env(key: str, default: Any = None, type_: Type[T] = str) -> T:
    """Get environment variable."""
    return env_manager.get(key, default, type_)
def get_env_required(key: str, type_: Type[T] = str) -> T:
    """Get required environment variable."""
    return env_manager.get_required(key, type_)
def validate_env() -> Dict[str, Any]:
    """Validate all environment variables."""
    return env_manager.validate_all()
def get_current_environment() -> Environment:
    """Get current environment."""
    return env_manager.get_current_env()
def init_service_env(service: ServiceName) -> None:
    """Initialize environment for a specific service."""
    env_manager.initialize(service)
# Export functions
__all__ = [
    "Environment",
    "EnvType", 
    "EnvVar",
    "EnvironmentManager",
    "env_manager",
    "get_env",
    "get_env_required",
    "validate_env",
    "get_current_environment",
    "init_service_env",
    "ServiceName",
    "DATABASE",
    "REDIS",
    "SECURITY",
    "BINANCE",
    "COMMON",
    "SERVICES",
    "get_database_url",
    "get_redis_url",
    "get_service_config",
    "get_all_env_vars",
    "inject_env_vars",
]