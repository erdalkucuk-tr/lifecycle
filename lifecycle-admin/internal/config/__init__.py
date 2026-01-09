
# =============================================================================
# SHARED CONFIGURATION MODULE - Merkezi Import Helper v6.1
# =============================================================================
"""
Tüm servisler için merkezi konfigürasyon import helper'ı.
"""
import os
import sys

# Import from submodules
from internal.config.environment_variables import *
from internal.config.central_config import *
from internal.config.parameter_service import ParameterService
from internal.config.parameters import (
    ALL_PARAMETERS,
    PARAMETER_SUMMARY,
    get_immutable_parameters,
    ParameterCategory,
)

# Aliases for backward compatibility
STOP_LOSS_CONFIG = SL_TP_CONFIG
TAKE_PROFIT_CONFIG = SL_TP_CONFIG
TRAILING_STOP_CONFIG = {}  # Placeholder

# Router-specific config helper
def get_router_config(service_name: str = None):
    """Get router configuration for a specific service"""
    config = {
        "default_prefix": "/api/v1",
        "default_tags": ["api"],
        "cors_origins": ALLOWED_ORIGINS,
        "jwt_secret": SECURITY_CONFIG["JWT_SECRET"],
        "jwt_algorithm": SECURITY_CONFIG["JWT_ALGORITHM"],
        "access_token_expire_minutes": SECURITY_CONFIG["ACCESS_TOKEN_EXPIRE_MINUTES"],
    }
    if service_name:
        config["service_name"] = service_name
        config["tags"] = [service_name]
    return config

