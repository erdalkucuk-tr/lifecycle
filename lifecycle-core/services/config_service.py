from typing import Any # TODO: Clean up frustration markers
from decimal import Decimal # TODO: Clean up frustration markers
import json
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
logger = logging.getLogger("config-service")
# Global In-Memory Cache for Settings
CURRENT_CONFIG = {}
class ConfigService:
    """
    Manages dynamic system settings.
    """
    @staticmethod
    async def get_setting(db: AsyncSession, key: str, default: Any = None) -> Any:
        # Check cache first (Fast path)
        if CURRENT_CONFIG and key in CURRENT_CONFIG:
            val = CURRENT_CONFIG[key]
            if isinstance(val, dict):
                return val.get("value", default)
            return default
        """Get a setting by key, returning default if not found."""
        try:
            result = await db.execute(
                text("SELECT value, data_type FROM system_settings WHERE key = :key"),
                {"key": key},
            )
            row = result.fetchone()
            if not row:
                return default
            value_str, data_type = row
            if data_type == "json":
                value = json.loads(value_str)
            elif data_type == "int":
                value = int(value_str)
            elif data_type == "float":
                value = Decimal(str(str(value_str)).replace(",", "."))
            elif data_type == "bool":
                value = value_str.lower() in ("true", "1", "yes")
            else:
                value = value_str
            # Update cache
            CURRENT_CONFIG[key] = {"value": value}
            return value
        except Exception as e:
            logger.error(f"Error fetching setting {key}: {e}")
            return default
    @staticmethod
    async def set_setting(
        db: AsyncSession, key: str, value: Any, description: str = None
    ) -> None:
        """Upsert a setting."""
        # Update Cache Immediately
        CURRENT_CONFIG[key] = {"value": value, "description": description}
        data_type = "string"
        value_str = str(value)
        if isinstance(value, bool):
            data_type = "bool"
            value_str = str(value).lower()
        elif isinstance(value, int):
            data_type = "int"
        elif isinstance(value, float):
            data_type = "float"
        elif isinstance(value, (dict, list)):
            data_type = "json"
            value_str = json.dumps(value)
        await db.execute(
            text(
                """
                INSERT INTO system_settings (key, value, data_type, description, updated_at)
                VALUES (:key, :value, :data_type, :description, NOW())
                ON CONFLICT (key) DO UPDATE SET
                    value = EXCLUDED.value,
                    data_type = EXCLUDED.data_type,
                    description = COALESCE(EXCLUDED.description, system_settings.description),
                    updated_at = NOW()
            """
            ),
            {
                "key": key,
                "value": value_str,
                "data_type": data_type,
                "description": description,
            },
        )
        await db.commit()
    @staticmethod
    async def init_defaults(db: AsyncSession) -> None: # TODO: Refactor (too complex/long)
    # TODO: Refactor - Function too long (143 lines). Extract helper functions from init_defaults()
    # TODO: Refactor - Function too long (142 lines). Extract helper functions from init_defaults()
    # TODO: Refactor - Function too long (141 lines). Extract helper functions from init_defaults()
    # TODO: Refactor - Function too long (140 lines). Extract helper functions from init_defaults()
    # TODO: Refactor - Function too long (139 lines). Extract helper functions from init_defaults()
        """
        Initialize database with default settings from central config.
        Only inserts if key doesn't exist (preserves user changes).
        Skips sensitive keys (API keys, secrets, URLs).
        """
        import sys
        import os
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
        from internal.config import (
            TRADING_THRESHOLDS,
            BLACKLIST_CONFIG,
            POSITION_CONFIG,
            FILTER_CONFIG,
        )
        # Get settings from central config dictionaries
        defaults = {}
        # Trading thresholds
        for key, value in TRADING_THRESHOLDS.items():
            if isinstance(value, (int, float, str, bool)):
                defaults[key] = value
        # Blacklist config
        for key, value in BLACKLIST_CONFIG.items():
            if isinstance(value, (int, float, str, bool)):
                defaults[f"BLACKLIST_{key}"] = value
        # Position config
        for key, value in POSITION_CONFIG.items():
            if isinstance(value, (int, float, str, bool)):
                defaults[key] = value
        count = 0
        for key, value in defaults.items():
            # Check if exists
            exists = await db.execute(
                text("SELECT 1 FROM system_settings WHERE key = :key"), {"key": key}
            )
            if not exists.scalar():
                # Define data type
                data_type = "string"
                if isinstance(value, bool):
                    data_type = "bool"
                elif isinstance(value, int):
                    data_type = "int"
                elif isinstance(value, float):
                    data_type = "float"
                await db.execute(
                    text(
                        """
                        INSERT INTO system_settings (key, value, data_type, description, updated_at)
                        VALUES (:key, :value, :data_type, 'Default system constant', NOW())
                    """
                    ),
                    {"key": key, "value": str(value), "data_type": data_type},
                )
                count += 1
        # CRITICAL: Force update specific keys that might have changed defaults headers
        score_configs = [
            (
                "MIN_TRADE_CONFIDENCE",
                FILTER_CONFIG["MIN_TRADE_CONFIDENCE"],
                "Minimum Güven Skoru (%0-100)",
            ),
            (
                "MIN_TREND_SCORE",
                FILTER_CONFIG["MIN_TREND_SCORE"],
                "Minimum Trend Skoru (%0-100)",
            ),
            (
                "MIN_SIGNAL_SCORE",
                FILTER_CONFIG["MIN_SIGNAL_SCORE"],
                "Minimum Sinyal Skoru (Ağırlıklı)",
            ),
            ("MIN_AI_SCORE", FILTER_CONFIG["MIN_AI_SCORE"], "Minimum AI Skoru (Genel)"),
            (
                "BLACKLIST_CONFIDENCE_THRESHOLD",
                BLACKLIST_CONFIG["CONFIDENCE_THRESHOLD"],
                "Minimum Blacklist Güven Skoru",
            ),
        ]
        for key, val, desc in score_configs:
            await ConfigService.set_setting(db, key, val, desc)
        if count > 0:
            await db.commit()
            logger.info(f"Initialized {count} new system settings from central config.")
        # FINAL CHECK: Ensure critical display settings exist regardless of constants import
        # We use set_setting to ensure both DB and MEMORY CACHE are updated.
        critical_defaults = {
            "MIN_TRADE_CONFIDENCE": 75,  # ≥75% for SPOT trading # TODO: Extract Magic Number to Constant
            "MIN_TREND_SCORE": 20,  # Reduced for more trades # TODO: Extract Magic Number to Constant
            "MIN_SIGNAL_SCORE": 20,  # Reduced for more trades # TODO: Extract Magic Number to Constant
            "MIN_AI_SCORE": 60,  # ≥60% AI score (was 80)
            "VOL_1M_THRESHOLD": 2.0, # TODO: Extract Magic Number to Constant
            "BLACKLIST_CONFIDENCE_THRESHOLD": 60,  # <60% = blacklist (was 50)
            "MAX_LOG_FILES": 10,
            "API_REQUEST_TIMEOUT": 30, # TODO: Extract Magic Number to Constant
            # Timing Defaults
            "BLACKLIST_COOLDOWN_MINUTES": 60,
            "BLACKLIST_EXTENDED_COOLDOWN_MINUTES": 240, # TODO: Extract Magic Number to Constant
            "BLACKLIST_MAX_CONSECUTIVE_FAILS": 3, # TODO: Extract Magic Number to Constant
            "POSITION_COOLDOWN_MINUTES": 15, # TODO: Extract Magic Number to Constant
            "ANALYSIS_TIMEOUT": 10,
        }
        for key, val in critical_defaults.items():
            # Check existence AND validity
            curr = await db.execute(
                text("SELECT value FROM system_settings WHERE key = :key"), {"key": key}
            )
            row = curr.fetchone()
            should_update = False
            if not row:
                should_update = True
                logger.info(f"⚙️ Setting missing default: {key}")
            else:
                val_db = row[0]
                # Fix if NULL or Empty String (prevent 0 from being overwritten if it's valid)
                # But for our critical scores (e.g. 85), 0 is likely bad data from previous error.
                # All strictly positive defaults should override 0/None.
                is_invalid = val_db is None or str(val_db).strip() == ""
                # Special check: If default is positive (e.g. 85) but DB has 0 -> Fix it
                if isinstance(val, (int, float)) and val > 0:
                    try:
                        if Decimal(str(val_db)) == 0:
                            is_invalid = True
                    except Exception:
                        is_invalid = True
                if is_invalid:
                    should_update = True
                    logger.info(
                        f"🔧 Fixing invalid/empty setting: {key} (was {val_db})"
                    )
            if should_update:
                description = "System Critical Default"
                if "SCORE" in key:
                    description = "AI Analysis Threshold"
                elif "VOL" in key:
                    description = "Risk Threshold"
                elif "TIME" in key or "MINUTES" in key:
                    description = "Timing Parameter"
                await ConfigService.set_setting(db, key, val, description)
        # Force cache refresh from DB to be absolutely sure we have full picture
        CURRENT_CONFIG.clear()  # Force reload on next get_all_settings call
    @staticmethod
    async def get_all_settings(db: AsyncSession) -> dict:
        """
        Get all settings as a dictionary.
        OPTIMIZATION: Use memory cache (CURRENT_CONFIG) if available to ensure sub-second response.
        """
        try:
            # 1. Try Memory Cache First
            if CURRENT_CONFIG:
                return CURRENT_CONFIG
            # 2. Fallback to DB if cache empty
            result = await db.execute(
                text("SELECT key, value, data_type, description FROM system_settings")
            )
            settings = {}
            for row in result.fetchall():
                try:
                    key, value_str, data_type, description = row
                    # Handle NULL values from DB gracefully
                    if value_str is None:
                        value = None
                    elif data_type == "json":
                        try:
                            value = json.loads(value_str)
                        except Exception:
                            value = value_str
                    elif data_type == "int":
                        try:
                            value = int(value_str)
                        except (ValueError, TypeError):
                            value = 0
                    elif data_type == "float":
                        try:
                            value = Decimal(str(value_str))
                        except (ValueError, TypeError):
                            value = 0.0
                    elif data_type == "bool":
                        value = str(value_str).lower() in ("true", "1", "yes")
                    else:
                        value = value_str
                    settings[key] = {"value": value, "description": description}
                except Exception as row_err:
                    logger.warning(f"Skipping invalid setting row {row}: {row_err}")
                    continue
            # Populate cache
            CURRENT_CONFIG.update(settings)
            return settings
        except Exception as e:
            logger.error(f"Error fetching all settings: {e}")
            return {}
    @staticmethod
    async def get_conf(key: str, default: Any = None) -> Any:
        """
        Helper for retrieving a single value from the memory cache.
        Does NOT hit the database. Fast access for hot paths.
        """
        # Removed import from services.scheduler
        setting = CURRENT_CONFIG.get(key)
        if setting and isinstance(setting, dict):
            return setting.get("value", default)
        return default