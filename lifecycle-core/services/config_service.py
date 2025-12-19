from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from typing import Optional, Any
import json
import logging

logger = logging.getLogger("config-service")

class ConfigService:
    """
    Manages dynamic system settings.
    """
    
    @staticmethod
    async def get_setting(db: AsyncSession, key: str, default: Any = None) -> Any:
        """Get a setting by key, returning default if not found."""
        try:
            result = await db.execute(
                text("SELECT value, data_type FROM system_settings WHERE key = :key"),
                {"key": key}
            )
            row = result.fetchone()
            
            if not row:
                return default
                
            value_str, data_type = row
            
            if data_type == "json":
                return json.loads(value_str)
            elif data_type == "int":
                return int(value_str)
            elif data_type == "float":
                return float(value_str)
            elif data_type == "bool":
                return value_str.lower() in ("true", "1", "yes")
            else:
                return value_str
                
        except Exception as e:
            logger.error(f"Error fetching setting {key}: {e}")
            return default

    @staticmethod
    async def set_setting(db: AsyncSession, key: str, value: Any, description: str = None) -> None:
        """Upsert a setting."""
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
            text("""
                INSERT INTO system_settings (key, value, data_type, description, updated_at)
                VALUES (:key, :value, :data_type, :description, NOW())
                ON CONFLICT (key) DO UPDATE SET
                    value = EXCLUDED.value,
                    data_type = EXCLUDED.data_type,
                    description = COALESCE(EXCLUDED.description, system_settings.description),
                    updated_at = NOW()
            """),
            {
                "key": key,
                "value": value_str,
                "data_type": data_type,
                "description": description
            }
        )
        await db.commit()

    @staticmethod
    async def get_all_settings(db: AsyncSession) -> dict:
        """Get all settings as a dictionary."""
        try:
            result = await db.execute(text("SELECT key, value, data_type, description FROM system_settings"))
            settings = {}
            
            for row in result.fetchall():
                key, value_str, data_type, description = row
                
                if data_type == "json":
                    value = json.loads(value_str)
                elif data_type == "int":
                    value = int(value_str)
                elif data_type == "float":
                    value = float(value_str)
                elif data_type == "bool":
                    value = value_str.lower() in ("true", "1", "yes")
                else:
                    value = value_str
                    
                settings[key] = {
                    "value": value,
                    "description": description
                }
                
            return settings
        except Exception as e:
            logger.error(f"Error fetching all settings: {e}")
            return {}
