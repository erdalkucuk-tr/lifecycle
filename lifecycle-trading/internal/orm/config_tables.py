"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    🏛️ LIFECYCLE CONFIG DATABASE TABLES                       ║
║                    Merkezi Parametre Veritabanı Modelleri                    ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Tüm sistem parametreleri bu tablolarda saklanır.                            ║
║  Audit trail, versioning ve rollback desteği.                                ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import enum
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    Numeric,
    ForeignKey,
    Text,
    Index,
    UniqueConstraint,
    JSON,
    func,
)
try:
    from sqlalchemy.orm import declarative_base
except ImportError:
    from sqlalchemy.ext.declarative import declarative_base
Base = declarative_base()
# =============================================================================
# ENUMS
# =============================================================================
class ParameterCategoryEnum(str, enum.Enum):
    DNA = "dna"
    TRADING = "trading"
    RISK = "risk"
    INDICATOR = "indicator"
    EXECUTION = "execution"
    PORTFOLIO = "portfolio"
    NOTIFICATION = "notification"
    RATE_LIMIT = "rate_limit"
    BOT = "bot"
    SYSTEM = "system"
    EXIT_STRATEGY = "exit_strategy"
    ANALYSIS = "analysis"
class ParameterTypeEnum(str, enum.Enum):
    INT = "int"
    FLOAT = "float"
    DECIMAL = "decimal"
    STRING = "string"
    BOOL = "bool"
    JSON = "json"
    LIST = "list"
# =============================================================================
# CONFIG PARAMETER TABLE - Ana Parametre Tablosu
# =============================================================================
class ConfigParameterTable(Base):
    """
    Merkezi parametre tablosu.
    Tüm sistem parametreleri burada saklanır.
    """
    __tablename__ = "config_parameters"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Parametre Tanımı
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=False)  # JSON encoded
    
    # Metadata
    category = Column(String(50), nullable=False, index=True) # TODO: Extract Magic Number to Constant
    data_type = Column(String(20), nullable=False) # TODO: Extract Magic Number to Constant
    description = Column(Text, nullable=True)
    unit = Column(String(20), nullable=True)  # %, USDT, seconds, etc. # TODO: Extract Magic Number to Constant
    
    # Constraints
    is_immutable = Column(Boolean, default=False)  # DNA parametreleri
    min_value = Column(Numeric(36, 18), nullable=True) # TODO: Extract Magic Number to Constant
    max_value = Column(Numeric(36, 18), nullable=True) # TODO: Extract Magic Number to Constant
    requires_restart = Column(Boolean, default=False)
    
    # Versioning
    version = Column(Integer, default=1)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Who changed it
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    
    __table_args__ = (
        Index("idx_config_category", "category"),
        Index("idx_config_immutable", "is_immutable"),
        {"extend_existing": True},
    )
# =============================================================================
# CONFIG AUDIT LOG - Parametre Değişiklik Geçmişi
# =============================================================================
class ConfigAuditLogTable(Base):
    """
    Parametre değişiklik geçmişi.
    Her değişiklik kaydedilir, rollback için kullanılır.
    """
    __tablename__ = "config_audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Hangi parametre
    parameter_id = Column(Integer, ForeignKey("config_parameters.id"), nullable=False, index=True)
    parameter_key = Column(String(100), nullable=False, index=True)
    
    # Değişiklik
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=False)
    
    # Version tracking
    old_version = Column(Integer, nullable=True)
    new_version = Column(Integer, nullable=False)
    
    # Who & When
    changed_by = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    changed_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Context
    reason = Column(Text, nullable=True)  # Neden değiştirildi
    ip_address = Column(String(45), nullable=True) # TODO: Extract Magic Number to Constant
    user_agent = Column(String(500), nullable=True) # TODO: Extract Magic Number to Constant
    
    # Rollback tracking
    is_rollback = Column(Boolean, default=False)
    rollback_from_version = Column(Integer, nullable=True)
    
    __table_args__ = (
        Index("idx_audit_parameter", "parameter_id", "changed_at"),
        Index("idx_audit_key", "parameter_key"),
        {"extend_existing": True},
    )
# =============================================================================
# CONFIG SNAPSHOT - Konfigürasyon Snapshot'ları
# =============================================================================
class ConfigSnapshotTable(Base):
    """
    Tüm konfigürasyonun snapshot'ı.
    Belirli bir andaki tüm parametrelerin kopyası.
    """
    __tablename__ = "config_snapshots"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Snapshot metadata
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    
    # Full config as JSON
    config_data = Column(JSON, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    
    # Status
    is_active = Column(Boolean, default=False)  # Şu an aktif mi
    is_default = Column(Boolean, default=False)  # Varsayılan mı
    
    __table_args__ = (
        Index("idx_snapshot_active", "is_active"),
        {"extend_existing": True},
    )
# =============================================================================
# USER CONFIG OVERRIDE - Kullanıcı Bazlı Override
# =============================================================================
class UserConfigOverrideTable(Base):
    """
    Kullanıcı bazlı parametre override'ları.
    Belirli kullanıcılar için özel değerler.
    """
    __tablename__ = "user_config_overrides"
    
    id = Column(Integer, primary_key=True, index=True)
    
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    parameter_key = Column(String(100), nullable=False, index=True)
    
    # Override value
    value = Column(Text, nullable=False)
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Expiry (optional)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    
    __table_args__ = (
        UniqueConstraint("user_id", "parameter_key", name="uq_user_param"),
        Index("idx_user_override", "user_id", "parameter_key"),
        {"extend_existing": True},
    )
# =============================================================================
# CONFIG VALIDATION RULE - Parametre Doğrulama Kuralları
# =============================================================================
class ConfigValidationRuleTable(Base):
    """
    Özel doğrulama kuralları.
    Parametreler arası bağımlılıklar ve karmaşık kurallar.
    """
    __tablename__ = "config_validation_rules"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Rule definition
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    
    # Which parameters
    parameter_keys = Column(JSON, nullable=False)  # List of keys
    
    # Rule expression (Python expression)
    rule_expression = Column(Text, nullable=False)
    error_message = Column(Text, nullable=False)
    
    # Status
    is_active = Column(Boolean, default=True)
    severity = Column(String(20), default="error")  # error, warning, info # TODO: Extract Magic Number to Constant
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        {"extend_existing": True},
    )
# =============================================================================
# DNA LOCK TABLE - Immutable Parametrelerin Kilidi
# =============================================================================
class DNALockTable(Base):
    """
    DNA (immutable) parametrelerinin kilidi.
    Bu parametreler ASLA değiştirilemez.
    """
    __tablename__ = "dna_locks"
    
    id = Column(Integer, primary_key=True, index=True)
    
    parameter_key = Column(String(100), unique=True, nullable=False, index=True)
    locked_value = Column(Text, nullable=False)
    locked_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Hash for integrity check
    value_hash = Column(String(64), nullable=False)  # SHA-256 # TODO: Extract Magic Number to Constant
    
    # Lock reason
    reason = Column(Text, default="System DNA - Immutable by design")
    
    __table_args__ = (
        {"extend_existing": True},
    )
# =============================================================================
# EXPORTS
# =============================================================================
__all__ = [
    "ParameterCategoryEnum",
    "ParameterTypeEnum",
    "ConfigParameterTable",
    "ConfigAuditLogTable",
    "ConfigSnapshotTable",
    "UserConfigOverrideTable",
    "ConfigValidationRuleTable",
    "DNALockTable",
]