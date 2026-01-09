"""
Persistence Models for Mission-Critical Systems
SQLAlchemy models for Audit, Compliance, Remediation, and Chaos Engineering
"""
from datetime import datetime, timezone
import uuid
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    JSON,
    Text,
    ForeignKey,
    Enum as SAEnum,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()
try:
    from internal.database import Base
except ImportError:
    pass  # Use local Base
# ==============================================================================
# AUDIT & SECURITY MODELS
# ==============================================================================
class AuditLogEntry(Base):
    """Immutable audit log for all system actions."""
    __tablename__ = "audit_logs"
    __table_args__ = {"extend_existing": True}
    
    _entry_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    _timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    _user_id = Column(String, index=True, nullable=True)
    _action = Column(String, nullable=False, index=True)
    _resource = Column(String, nullable=False)
    _resource_type = Column(String, nullable=False)
    _ip_address = Column(String, nullable=True)
    _user_agent = Column(String, nullable=True)
    _success = Column(Boolean, default=True)
    _details = Column(JSON, default={})
    _checksum = Column(String, nullable=False)  # SHA-256 for integrity
class SecurityIncidentRecord(Base):
    """Security incident tracking."""
    __tablename__ = "security_incidents"
    _incident_id = Column(String, primary_key=True)
    _title = Column(String, nullable=False)
    _description = Column(Text)
    _severity = Column(String, nullable=False)  # critical, high, medium, low
    _status = Column(String, default="detected")  # detected, investigating, resolved
    _affected_systems = Column(JSON)
    _discovered_by = Column(String)
    _created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    _updated_at = Column(DateTime, onupdate=lambda: datetime.now(timezone.utc))
    _resolved_at = Column(DateTime, nullable=True)
    _resolution_notes = Column(Text)
# ==============================================================================
# COMPLIANCE MODELS
# ==============================================================================
class ComplianceReportRecord(Base):
    """Generated compliance reports (SOC2, GDPR, etc)."""
    __tablename__ = "compliance_reports"
    _report_id = Column(String, primary_key=True)
    _report_type = Column(String, nullable=False)  # SOC2, GDPR, ISO27001
    _generated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    _status = Column(String, default="generated")
    _compliance_score = Column(Float)
    _evidence_data = Column(JSON)  # Summary of evidence
    _pdf_path = Column(String, nullable=True)
    _signed_by = Column(String, nullable=True)  # Digital signature
# ==============================================================================
# CHAOS & REMEDIATION MODELS
# ==============================================================================
class ChaosExperimentRecord(Base):
    """History of chaos engineering experiments."""
    __tablename__ = "chaos_experiments"
    _experiment_id = Column(String, primary_key=True)
    _experiment_type = Column(String, nullable=False)
    _start_time = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    _end_time = Column(DateTime, nullable=True)
    _status = Column(String)  # running, completed, failed, stopped
    _hypothesis = Column(Text)
    _target_service = Column(String)
    _result_metrics = Column(JSON)
    _observations = Column(Text)
class RemediationEvent(Base):
    """Auto-remediation execution history."""
    __tablename__ = "remediation_events"
    _event_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    _timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    _alert_name = Column(String, nullable=False)
    _action_taken = Column(String, nullable=False)
    _success = Column(Boolean)
    _details = Column(JSON)
    _duration_ms = Column(Integer)
# ==============================================================================
# ADAPTIVE INTELLIGENCE MODELS
# ==============================================================================
class AIEPrediction(Base):
    """Predictive analysis records from AIE."""
    __tablename__ = "aie_predictions"
    _prediction_id = Column(String, primary_key=True)
    _timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    _target_component = Column(String)
    _predicted_issue = Column(String)
    _probability = Column(Float)
    _time_horizon = Column(String)  # e.g., "2 hours"
    _action_taken = Column(String, nullable=True)
