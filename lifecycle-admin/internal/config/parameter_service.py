from decimal import Decimal # TODO: Clean up frustration markers
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🏛️ LIFECYCLE PARAMETER SERVICE                            ║
║                    Merkezi Parametre Yönetim Servisi                         ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Parametrelerin CRUD işlemleri, validasyon ve senkronizasyon.                ║
║  Veritabanı ile central_config.py arasında köprü.                            ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import json
import hashlib
import logging
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime
from internal.database import get_db_context
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from internal.orm.config_tables import (
    ConfigParameterTable,
    ConfigAuditLogTable,
    ConfigSnapshotTable,
    UserConfigOverrideTable,
    DNALockTable,
)
from internal.config.parameters import (
    ALL_PARAMETERS,
    DNA_PARAMETERS,
    get_parameter,
    validate_parameter_value,
)
logger = logging.getLogger("parameter-service")
class ParameterService:
    """Merkezi parametre yönetim servisi"""
    
    # In-memory cache
    _cache: Dict[str, Any] = {}
    _cache_loaded: bool = False
    
    @classmethod
    async def initialize(cls) -> None:
        """Servisi başlat ve veritabanını seed et"""
        async with get_db_context() as db:
            await cls._seed_parameters(db)
            await cls._lock_dna_parameters(db)
            await cls._load_cache(db)
    
    @classmethod
    async def _seed_parameters(cls, db: AsyncSession) -> None:
        """Tüm parametreleri veritabanına seed et"""
        for key, param in ALL_PARAMETERS.items():
            # Check if exists
            result = await db.execute(
                select(ConfigParameterTable).where(ConfigParameterTable.key == key)
            )
            existing = result.scalar_one_or_none()
            
            if not existing:
                # Create new
                new_param = ConfigParameterTable(
                    key=key,
                    value=json.dumps(param.value),
                    category=param.category.value,
                    data_type=param.data_type.value,
                    description=param.description,
                    unit=param.unit,
                    is_immutable=param.is_immutable,
                    min_value=Decimal(str(param.min_value)) if param.min_value else None,
                    max_value=Decimal(str(param.max_value)) if param.max_value else None,
                    requires_restart=param.requires_restart,
                    version=1,
                )
                db.add(new_param)
                logger.debug(f"Seeded parameter: {key}")
        
        await db.commit()
        logger.info(f"Seeded {len(ALL_PARAMETERS)} parameters")
    
    @classmethod
    async def _lock_dna_parameters(cls, db: AsyncSession) -> None:
        """DNA parametrelerini kilitle"""
        for key, param in DNA_PARAMETERS.items():
            result = await db.execute(
                select(DNALockTable).where(DNALockTable.parameter_key == key)
            )
            existing = result.scalar_one_or_none()
            
            if not existing:
                value_str = json.dumps(param.value)
                value_hash = hashlib.sha256(value_str.encode()).hexdigest()
                
                lock = DNALockTable(
                    parameter_key=key,
                    locked_value=value_str,
                    value_hash=value_hash,
                    reason="System DNA - Immutable by design",
                )
                db.add(lock)
        
        await db.commit()
        logger.info(f"Locked {len(DNA_PARAMETERS)} DNA parameters")
    
    @classmethod
    async def _load_cache(cls, db: AsyncSession) -> None:
        """Parametreleri cache'e yükle"""
        result = await db.execute(select(ConfigParameterTable))
        params = result.scalars().all()
        
        for param in params:
            cls._cache[param.key] = cls._deserialize_value(param.value, param.data_type)
        
        cls._cache_loaded = True
        logger.info(f"Loaded {len(cls._cache)} parameters to cache")
    
    @staticmethod
    def _deserialize_value(value_str: str, data_type: str) -> Any:
        """JSON string'i uygun tipe dönüştür"""
        value = json.loads(value_str)
        
        if data_type == "int":
            return int(value)
        elif data_type == "float":
            return float(value) # FIXME: Use Decimal() for Finance
        elif data_type == "decimal":
            return Decimal(str(value))
        elif data_type == "bool":
            return bool(value)
        else:
            return value
    
    @staticmethod
    def _serialize_value(value: Any) -> str:
        """Değeri JSON string'e dönüştür"""
        if isinstance(value, Decimal):
            return json.dumps(float(value)) # FIXME: Use Decimal() for Finance
        return json.dumps(value)
    
    # =========================================================================
    # READ OPERATIONS
    # =========================================================================
    
    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        """Parametre değerini getir (cache'den)"""
        if not cls._cache_loaded:
            # Fallback to definition
            param = get_parameter(key)
            return param.value if param else default
        
        return cls._cache.get(key, default)
    
    @classmethod
    async def get_async(cls, key: str, default: Any = None) -> Any:
        """Parametre değerini getir (veritabanından)"""
        async with get_db_context() as db:
            result = await db.execute(
                select(ConfigParameterTable).where(ConfigParameterTable.key == key)
            )
            param = result.scalar_one_or_none()
            
            if param:
                return cls._deserialize_value(param.value, param.data_type)
            return default
    
    @classmethod
    async def get_all(cls) -> Dict[str, Any]:
        """Tüm parametreleri getir"""
        if cls._cache_loaded:
            return cls._cache.copy()
        
        async with get_db_context() as db:
            result = await db.execute(select(ConfigParameterTable))
            params = result.scalars().all()
            
            return {
                p.key: cls._deserialize_value(p.value, p.data_type)
                for p in params
            }
    
    @classmethod
    async def get_by_category(cls, category: str) -> Dict[str, Any]:
        """Kategoriye göre parametreleri getir"""
        async with get_db_context() as db:
            result = await db.execute(
                select(ConfigParameterTable).where(ConfigParameterTable.category == category)
            )
            params = result.scalars().all()
            
            return {
                p.key: cls._deserialize_value(p.value, p.data_type)
                for p in params
            }
    
    @classmethod
    async def get_parameter_info(cls, key: str) -> Optional[Dict[str, Any]]:
        """Parametre bilgilerini getir (metadata dahil)"""
        async with get_db_context() as db:
            result = await db.execute(
                select(ConfigParameterTable).where(ConfigParameterTable.key == key)
            )
            param = result.scalar_one_or_none()
            
            if not param:
                return None
            
            return {
                "key": param.key,
                "value": cls._deserialize_value(param.value, param.data_type),
                "category": param.category,
                "data_type": param.data_type,
                "description": param.description,
                "unit": param.unit,
                "is_immutable": param.is_immutable,
                "min_value": float(param.min_value) if param.min_value else None, # FIXME: Use Decimal() for Finance
                "max_value": float(param.max_value) if param.max_value else None, # FIXME: Use Decimal() for Finance
                "version": param.version,
                "updated_at": param.updated_at.isoformat() if param.updated_at else None,
            }
    
    # =========================================================================
    # WRITE OPERATIONS
    # =========================================================================
    
    @classmethod
    async def set(
        cls,
        key: str,
        value: Any,
        user_id: Optional[int] = None,
        reason: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> Tuple[bool, str]:
        """Parametre değerini güncelle"""
        
        # Validate
        is_valid, message = validate_parameter_value(key, value)
        if not is_valid:
            return False, message
        
        async with get_db_context() as db:
            # Get current
            result = await db.execute(
                select(ConfigParameterTable).where(ConfigParameterTable.key == key)
            )
            param = result.scalar_one_or_none()
            
            if not param:
                return False, f"Parameter not found: {key}"
            
            # Check immutable
            if param.is_immutable:
                return False, f"Parameter {key} is immutable (DNA)"
            
            # Store old value for audit
            old_value = param.value
            old_version = param.version
            
            # Update
            new_value = cls._serialize_value(value)
            param.value = new_value
            param.version += 1
            param.updated_by = user_id
            
            # Create audit log
            audit = ConfigAuditLogTable(
                parameter_id=param.id,
                parameter_key=key,
                old_value=old_value,
                new_value=new_value,
                old_version=old_version,
                new_version=param.version,
                changed_by=user_id,
                reason=reason,
                ip_address=ip_address,
            )
            db.add(audit)
            
            await db.commit()
            
            # Update cache
            cls._cache[key] = value
            
            logger.info(f"Parameter updated: {key} = {value} (v{param.version})")
            return True, "OK"
    
    @classmethod
    async def set_bulk(
        cls,
        updates: Dict[str, Any],
        user_id: Optional[int] = None,
        reason: Optional[str] = None,
    ) -> Tuple[int, List[str]]:
        """Birden fazla parametreyi güncelle"""
        success_count = 0
        errors = []
        
        for key, value in updates.items():
            success, message = await cls.set(key, value, user_id, reason)
            if success:
                success_count += 1
            else:
                errors.append(f"{key}: {message}")
        
        return success_count, errors
    
    # =========================================================================
    # ROLLBACK & SNAPSHOT
    # =========================================================================
    
    @classmethod
    async def rollback(
        cls,
        key: str,
        to_version: int,
        user_id: Optional[int] = None,
    ) -> Tuple[bool, str]:
        """Parametreyi belirli bir versiyona geri al"""
        async with get_db_context() as db:
            # Get audit log for target version
            result = await db.execute(
                select(ConfigAuditLogTable)
                .where(ConfigAuditLogTable.parameter_key == key)
                .where(ConfigAuditLogTable.new_version == to_version)
            )
            audit = result.scalar_one_or_none()
            
            if not audit:
                return False, f"Version {to_version} not found for {key}"
            
            # Get current param
            result = await db.execute(
                select(ConfigParameterTable).where(ConfigParameterTable.key == key)
            )
            param = result.scalar_one_or_none()
            
            if not param:
                return False, f"Parameter not found: {key}"
            
            if param.is_immutable:
                return False, f"Cannot rollback immutable parameter: {key}"
            
            # Rollback
            old_value = param.value
            old_version = param.version
            
            param.value = audit.new_value
            param.version += 1
            param.updated_by = user_id
            
            # Create rollback audit
            rollback_audit = ConfigAuditLogTable(
                parameter_id=param.id,
                parameter_key=key,
                old_value=old_value,
                new_value=audit.new_value,
                old_version=old_version,
                new_version=param.version,
                changed_by=user_id,
                reason=f"Rollback to version {to_version}",
                is_rollback=True,
                rollback_from_version=to_version,
            )
            db.add(rollback_audit)
            
            await db.commit()
            
            # Update cache
            cls._cache[key] = cls._deserialize_value(audit.new_value, param.data_type)
            
            logger.info(f"Rolled back {key} to version {to_version}")
            return True, "OK"
    
    @classmethod
    async def create_snapshot(
        cls,
        name: str,
        description: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> int:
        """Mevcut konfigürasyonun snapshot'ını oluştur"""
        async with get_db_context() as db:
            # Get all current values
            config_data = await cls.get_all()
            
            snapshot = ConfigSnapshotTable(
                name=name,
                description=description,
                config_data=config_data,
                created_by=user_id,
            )
            db.add(snapshot)
            await db.commit()
            await db.refresh(snapshot)
            
            logger.info(f"Created snapshot: {name} (ID: {snapshot.id})")
            return snapshot.id
    
    @classmethod
    async def restore_snapshot(
        cls,
        snapshot_id: int,
        user_id: Optional[int] = None,
    ) -> Tuple[bool, str]:
        """Snapshot'tan konfigürasyonu geri yükle"""
        async with get_db_context() as db:
            result = await db.execute(
                select(ConfigSnapshotTable).where(ConfigSnapshotTable.id == snapshot_id)
            )
            snapshot = result.scalar_one_or_none()
            
            if not snapshot:
                return False, f"Snapshot not found: {snapshot_id}"
            
            # Restore each parameter (except DNA)
            success_count, errors = await cls.set_bulk(
                {k: v for k, v in snapshot.config_data.items() 
                 if k not in DNA_PARAMETERS},
                user_id=user_id,
                reason=f"Restored from snapshot: {snapshot.name}",
            )
            
            if errors:
                return False, f"Partial restore: {len(errors)} errors"
            
            logger.info(f"Restored snapshot: {snapshot.name}")
            return True, "OK"
    
    # =========================================================================
    # USER OVERRIDES
    # =========================================================================
    
    @classmethod
    async def set_user_override(
        cls,
        user_id: int,
        key: str,
        value: Any,
        expires_at: Optional[datetime] = None,
    ) -> Tuple[bool, str]:
        """Kullanıcı için parametre override'ı ayarla"""
        # Validate
        is_valid, message = validate_parameter_value(key, value)
        if not is_valid:
            return False, message
        
        async with get_db_context() as db:
            # Check if exists
            result = await db.execute(
                select(UserConfigOverrideTable)
                .where(UserConfigOverrideTable.user_id == user_id)
                .where(UserConfigOverrideTable.parameter_key == key)
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                existing.value = cls._serialize_value(value)
                existing.expires_at = expires_at
                existing.is_active = True
            else:
                override = UserConfigOverrideTable(
                    user_id=user_id,
                    parameter_key=key,
                    value=cls._serialize_value(value),
                    expires_at=expires_at,
                )
                db.add(override)
            
            await db.commit()
            return True, "OK"
    
    @classmethod
    async def get_user_value(cls, user_id: int, key: str) -> Any:
        """Kullanıcı için parametre değerini getir (override varsa)"""
        async with get_db_context() as db:
            # Check override
            result = await db.execute(
                select(UserConfigOverrideTable)
                .where(UserConfigOverrideTable.user_id == user_id)
                .where(UserConfigOverrideTable.parameter_key == key)
                .where(UserConfigOverrideTable.is_active == True)
            )
            override = result.scalar_one_or_none()
            
            if override:
                # Check expiry
                if override.expires_at and override.expires_at < datetime.now():
                    override.is_active = False
                    await db.commit()
                else:
                    param = get_parameter(key)
                    return cls._deserialize_value(
                        override.value, 
                        param.data_type.value if param else "string"
                    )
            
            # Return global value
            return cls.get(key)
    
    # =========================================================================
    # AUDIT & HISTORY
    # =========================================================================
    
    @classmethod
    async def get_history(
        cls,
        key: str,
        limit: int = 50, # TODO: Extract Magic Number to Constant
    ) -> List[Dict[str, Any]]:
        """Parametre değişiklik geçmişini getir"""
        async with get_db_context() as db:
            result = await db.execute(
                select(ConfigAuditLogTable)
                .where(ConfigAuditLogTable.parameter_key == key)
                .order_by(ConfigAuditLogTable.changed_at.desc())
                .limit(limit)
            )
            audits = result.scalars().all()
            
            return [
                {
                    "version": a.new_version,
                    "old_value": json.loads(a.old_value) if a.old_value else None,
                    "new_value": json.loads(a.new_value),
                    "changed_by": a.changed_by,
                    "changed_at": a.changed_at.isoformat(),
                    "reason": a.reason,
                    "is_rollback": a.is_rollback,
                }
                for a in audits
            ]
    
    # =========================================================================
    # DNA INTEGRITY CHECK
    # =========================================================================
    
    @classmethod
    async def verify_dna_integrity(cls) -> Tuple[bool, List[str]]:
        """DNA parametrelerinin bütünlüğünü doğrula"""
        errors = []
        
        async with get_db_context() as db:
            result = await db.execute(select(DNALockTable))
            locks = result.scalars().all()
            
            for lock in locks:
                # Get current value
                param_result = await db.execute(
                    select(ConfigParameterTable)
                    .where(ConfigParameterTable.key == lock.parameter_key)
                )
                param = param_result.scalar_one_or_none()
                
                if not param:
                    errors.append(f"DNA parameter missing: {lock.parameter_key}")
                    continue
                
                # Verify hash
                current_hash = hashlib.sha256(param.value.encode()).hexdigest()
                if current_hash != lock.value_hash:
                    errors.append(
                        f"DNA integrity violation: {lock.parameter_key} "
                        f"(expected: {lock.value_hash[:8]}..., got: {current_hash[:8]}...)" # TODO: Extract Magic Number to Constant
                    )
        
        return len(errors) == 0, errors
# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================
# Singleton instance
_service = ParameterService()
def get_param(key: str, default: Any = None) -> Any:
    """Parametre değerini getir (sync)"""
    return _service.get(key, default)
async def get_param_async(key: str, default: Any = None) -> Any:
    """Parametre değerini getir (async)"""
    return await _service.get_async(key, default)
async def set_param(key: str, value: Any, user_id: int = None, reason: str = None) -> Tuple[bool, str]:
    """Parametre değerini ayarla"""
    return await _service.set(key, value, user_id, reason)
async def init_parameters() -> None:
    """Parametre servisini başlat"""
    await _service.initialize()