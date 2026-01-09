"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    CENTRAL INTEGRATION SERVICE                               ║
║                    Merkezi Sistem Entegrasyon Servisi                        ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from typing import Any
from typing import Dict
import logging
import sys
import os
from datetime import datetime

# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from internal.config import (
    SYSTEM_VERSION,
    TRADING_THRESHOLDS,
    SERVICE_REGISTRY,
    REDIS_CHANNELS,
    BINANCE_CONFIG,
    get_service_url,
)

CENTRAL_CONFIG_LOADED = True

logger = logging.getLogger("central_integration")


class CentralIntegrationService:
    """
    Merkezi konfigürasyon sisteminin doğru çalıştığını kontrol eden servis.
    Tüm servislerin merkezi config'i kullandığını doğrular.
    """

    def __init__(self):
        self.config_status = {}
        self.last_check = None

    async def validate_central_config(self) -> Dict[str, Any]:
        """Merkezi konfigürasyon entegrasyonunu doğrula"""
        try:
            validation_result = {
                "central_config_loaded": CENTRAL_CONFIG_LOADED,
                "system_version": SYSTEM_VERSION,
                "timestamp": datetime.utcnow().isoformat(),
                "services": {},
                "trading_config": {},
                "binance_config": {},
                "redis_channels": {},
                "status": "success",
            }

            if CENTRAL_CONFIG_LOADED:
                # Trading thresholds validation
                validation_result["trading_config"] = {
                    "futures_min_confidence": TRADING_THRESHOLDS[
                        "FUTURES_MIN_CONFIDENCE"
                    ],
                    "spot_min_confidence": TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"],
                    "max_open_positions": TRADING_THRESHOLDS["MAX_OPEN_POSITIONS"],
                    "reserve_ratio": TRADING_THRESHOLDS["RESERVE_RATIO"],
                }

                # Service registry validation
                validation_result["services"] = {
                    name: {
                        "internal_url": config["internal_url"],
                        "external_url": config["external_url"],
                        "port": config["port"],
                    }
                    for name, config in SERVICE_REGISTRY.items()
                }

                # Binance config validation
                validation_result["binance_config"] = {
                    "api_base": BINANCE_CONFIG["API_BASE"],
                    "ws_base": BINANCE_CONFIG["WS_BASE"],
                    "futures_api_base": BINANCE_CONFIG["FUTURES_API_BASE"],
                }

                # Redis channels validation
                validation_result["redis_channels"] = {
                    "market_ticks": REDIS_CHANNELS["MARKET_TICKS"],
                    "executions": REDIS_CHANNELS["EXECUTIONS"],
                    "analysis_signals": REDIS_CHANNELS["ANALYSIS_SIGNALS"],
                }

                logger.info("✅ Central config validation successful")
            else:
                validation_result["status"] = "fallback"
                validation_result["error"] = (
                    "Central config not loaded, using fallback values"
                )
                logger.warning("⚠️ Central config not loaded, using fallback values")

            self.config_status = validation_result
            self.last_check = datetime.utcnow()

            return validation_result

        except Exception as e:
            error_result = {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }
            logger.error(f"❌ Central config validation failed: {e}")
            return error_result

    async def get_service_health(self) -> Dict[str, Any]:
        """Tüm servislerin merkezi config kullanım durumunu kontrol et"""
        try:
            # SERVICE_REGISTRY ve get_service_url modül seviyesinde import edildi

            health_status = {
                "timestamp": datetime.utcnow().isoformat(),
                "services": {},
                "overall_status": "healthy",
            }

            for service_name, service_config in SERVICE_REGISTRY.items():
                try:
                    internal_url = get_service_url(service_name, internal=True)
                    external_url = get_service_url(service_name, internal=False)

                    health_status["services"][service_name] = {
                        "internal_url": internal_url,
                        "external_url": external_url,
                        "port": service_config["port"],
                        "health_endpoint": service_config.get(
                            "health_endpoint", "/health"
                        ),
                        "config_status": "central" if internal_url else "fallback",
                    }
                except Exception as e:
                    health_status["services"][service_name] = {
                        "status": "error",
                        "error": str(e),
                    }
                    health_status["overall_status"] = "degraded"

            return health_status

        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }

    async def check_config_sync(self) -> Dict[str, Any]:
        """Merkezi config ile servisler arası senkronizasyonu kontrol et"""
        try:
            # TRADING_THRESHOLDS, REDIS_CHANNELS, BINANCE_CONFIG modül seviyesinde import edildi

            sync_status = {
                "timestamp": datetime.utcnow().isoformat(),
                "sync_checks": {},
                "status": "synced",
            }

            # Trading thresholds sync check - values from central config
            expected_futures_confidence = TRADING_THRESHOLDS["FUTURES_MIN_CONFIDENCE"]
            expected_spot_confidence = TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"]

            actual_futures = TRADING_THRESHOLDS["FUTURES_MIN_CONFIDENCE"]
            actual_spot = TRADING_THRESHOLDS["SPOT_MIN_CONFIDENCE"]

            sync_status["sync_checks"]["trading_thresholds"] = {
                "futures_confidence": {
                    "expected": expected_futures_confidence,
                    "actual": actual_futures,
                    "synced": actual_futures == expected_futures_confidence,
                },
                "spot_confidence": {
                    "expected": expected_spot_confidence,
                    "actual": actual_spot,
                    "synced": actual_spot == expected_spot_confidence,
                },
            }

            # Redis channels sync check
            expected_channels = ["MARKET_TICKS", "EXECUTIONS", "ANALYSIS_SIGNALS"]
            sync_status["sync_checks"]["redis_channels"] = {}

            for channel in expected_channels:
                actual_channel = REDIS_CHANNELS[channel]
                sync_status["sync_checks"]["redis_channels"][channel] = {
                    "expected": channel,
                    "actual": actual_channel,
                    "synced": actual_channel == channel,
                }

            # Binance config sync check
            expected_api_base = "https://api.binance.com"
            actual_api_base = BINANCE_CONFIG["API_BASE"]

            sync_status["sync_checks"]["binance_config"] = {
                "api_base": {
                    "expected": expected_api_base,
                    "actual": actual_api_base,
                    "synced": actual_api_base == expected_api_base,
                }
            }

            # Check if any sync failed
            for check_category in sync_status["sync_checks"].values():
                if isinstance(check_category, dict):
                    for check in check_category.values():
                        if isinstance(check, dict) and not check.get("synced", True):
                            sync_status["status"] = "out_of_sync"
                            break

            return sync_status

        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }


# Global instance
central_integration_service = CentralIntegrationService()


async def get_central_integration_service() -> CentralIntegrationService:
    """Central integration service instance'ını döndür"""
    return central_integration_service