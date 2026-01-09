"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    CENTRAL CONFIG API ROUTER                                 ║
║                    Merkezi Konfigürasyon API Endpoint'leri                   ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException
import logging

from internal.config import (
    SYSTEM_VERSION,
    SYSTEM_NAME,
    SERVICE_REGISTRY,
    TRADING_THRESHOLDS,
    BINANCE_CONFIG,
    REDIS_CHANNELS,
    UI_THEME,
    SECURITY_CONFIG,
)

logger = logging.getLogger("central_config_router")

router = APIRouter(prefix="/api/v1/central-config", tags=["Central Config"])


@router.get("/validate")
async def validate_central_config(
    integration_service=Depends(get_central_integration_service),
) -> Dict[str, Any]:
    """
    Merkezi konfigürasyon entegrasyonunu doğrula

    Returns:
        - central_config_loaded: bool
        - system_version: str
        - trading_config: dict
        - services: dict
        - binance_config: dict
        - redis_channels: dict
    """
    try:
        result = await integration_service.validate_central_config()
        return result
    except Exception as e:
        logger.error(f"Central config validation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/services/health")
async def get_services_health(
    integration_service=Depends(get_central_integration_service),
) -> Dict[str, Any]:
    """
    Tüm servislerin merkezi config kullanım durumunu kontrol et

    Returns:
        - services: dict (her servis için internal/external URL'ler)
        - overall_status: str
    """
    try:
        result = await integration_service.get_service_health()
        return result
    except Exception as e:
        logger.error(f"Services health check error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sync/check")
async def check_config_sync(
    integration_service=Depends(get_central_integration_service),
) -> Dict[str, Any]:
    """
    Merkezi config ile servisler arası senkronizasyonu kontrol et

    Returns:
        - sync_checks: dict (trading_thresholds, redis_channels, binance_config)
        - status: str (synced/out_of_sync/error)
    """
    try:
        result = await integration_service.check_config_sync()
        return result
    except Exception as e:
        logger.error(f"Config sync check error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/export")
async def export_config(current_user=Depends(get_current_admin_user)) -> Dict[str, Any]:
    """
    Tüm merkezi konfigürasyonu export et (Admin only)

    Returns:
        - Tüm merkezi konfigürasyon
    """
    try:
        CENTRAL_CONFIG_LOADED = True

        config_export = {
            "system": {
                "version": SYSTEM_VERSION,
                "name": SYSTEM_NAME,
            },
            "services": SERVICE_REGISTRY,
            "trading": TRADING_THRESHOLDS,
            "binance": {
                "api_base": BINANCE_CONFIG["API_BASE"],
                "ws_base": BINANCE_CONFIG["WS_BASE"],
                "futures_api_base": BINANCE_CONFIG["FUTURES_API_BASE"],
                "timeout": BINANCE_CONFIG["API_TIMEOUT"],
            },
            "redis_channels": REDIS_CHANNELS,
            "ui_theme": UI_THEME,
            "security": {
                "jwt_algorithm": SECURITY_CONFIG["JWT_ALGORITHM"],
                "token_expire_minutes": SECURITY_CONFIG["ACCESS_TOKEN_EXPIRE_MINUTES"],
            },
        }

        return config_export

    except Exception as e:
        logger.error(f"Config export error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def get_central_config_status() -> Dict[str, Any]:
    """
    Merkezi konfigürasyon sisteminin genel durumu

    Returns:
        - central_config_loaded: bool
        - system_version: str
        - services_count: int
        - last_validation: str
    """
    try:
        # All central_config imports already done above
        CENTRAL_CONFIG_LOADED = True

        status = {
            "central_config_loaded": CENTRAL_CONFIG_LOADED,
            "system_version": SYSTEM_VERSION,
            "services_count": len(SERVICE_REGISTRY),
            "services": list(SERVICE_REGISTRY.keys()),
            "status": "active" if CENTRAL_CONFIG_LOADED else "fallback",
        }

        return status

    except Exception as e:
        logger.error(f"Central config status error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
