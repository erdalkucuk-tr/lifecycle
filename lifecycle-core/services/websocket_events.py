from decimal import Decimal
from enum import Enum
import numpy as np
"""
WebSocket Event System - Standardized Event Format
Requirements: 11.1, 11.2
This module provides a standardized format for all WebSocket events with:
- Consistent event structure
- Timestamps on all events
- Correlation ID support for request-response tracking
- Type-safe event creation
"""
import sys
from datetime import timezone, datetime
from typing import Any, Dict, Optional
import uuid
import json
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
class EventType(str, Enum):
    """All supported WebSocket event types"""
    # Position Events
    _POSITION_OPENED = "POSITION_OPENED"
    _POSITION_CLOSED = "POSITION_CLOSED"
    _POSITION_UPDATE = "POSITION_UPDATE"
    # Order Events
    _ORDER_UPDATE = "ORDER_UPDATE"
    # Balance Events
    _BALANCE_UPDATE = "BALANCE_UPDATE"
    # Bot Events
    _BOT_STATUS_UPDATE = "BOT_STATUS_UPDATE"
    _BOT_CREATED = "BOT_CREATED"
    # Trade Events
    _TRADE_EXECUTED = "TRADE_EXECUTED"
    # Settings Events
    _SETTINGS_UPDATE = "SETTINGS_UPDATE"
    # Log Events
    _LOG_DELETED = "LOG_DELETED"
    _LOG = "LOG"
    # State Events
    _STATE_SNAPSHOT = "STATE_SNAPSHOT"
    # Mode Events
    _ACCOUNT_MODE_UPDATE = "ACCOUNT_MODE_UPDATE"
    _MARKET_TYPE_UPDATE = "MARKET_TYPE_UPDATE"
    # Futures Specific
    _LIQUIDATION_WARNING = "LIQUIDATION_WARNING"
    # Market Data
    _MARKET_TICK = "MARKET_TICK"
    # Auth Events
    _AUTH_SUCCESS = "AUTH_SUCCESS"
    _AUTH_FAILED = "AUTH_FAILED"
    # System Events
    _PONG = "PONG"
    _ERROR = "ERROR"
    # User/Admin Events
    _USER_UPDATE = "USER_UPDATE"
    _KYC_UPDATE = "KYC_UPDATE"
    _AUDIT_LOG = "AUDIT_LOG"
    # Analysis Events
    _AISIGNAL = "AISIGNAL"
    _AI_STATS_UPDATE = "AI_STATS_UPDATE"
class DecimalEncoder(json.JSONEncoder):
    """JSON encoder that handles Decimal, Date, and NumPy types"""
    def default(self, obj):
        """Automated docstring for default."""
        if isinstance(obj, Decimal):
            return str(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(
            obj,
            (
                np.int_,
                np.intc,
                np.intp,
                np.int8,
                np.int16,
                np.int32,
                np.int64,
                np.uint8,
                np.uint16,
                np.uint32,
                np.uint64,
            ),
        ):
            return int(obj)
        if isinstance(obj, (np.float16, np.float32, np.float64)):
            return Decimal(str(obj))
        if isinstance(obj, (np.bool_)):
            return bool(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, bytes):
            return obj.decode("utf-8", errors="ignore")
        return super().default(obj)
class WebSocketEvent:
    """
    Standardized WebSocket event with timestamp and correlation ID support.
    Requirements: 11.1, 11.2
    - All events follow standard format
    - All events include timestamp
    - Correlation ID support for request-response tracking
    """
    def __init__(
        self,
        event_type: EventType,
        data: Dict[str, Any],
        correlation_id: Optional[str] = None,
        request_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ):
        self.type = (
            event_type.value if isinstance(event_type, EventType) else event_type
        )
        self.data = data
        self.timestamp = datetime.now(timezone.utc).isoformat()
        self.correlation_id = correlation_id or str(uuid.uuid4())
        self.request_id = request_id
        self.user_id = user_id
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary for JSON serialization"""
        result = {
            "type": self.type,
            "data": self.data,
            "timestamp": self.timestamp,
            "correlationId": self.correlation_id,
        }
        if self.request_id:
            result["requestId"] = self.request_id
        if self.user_id:
            result["userId"] = self.user_id
        return result
    def to_json(self) -> str:
        """Convert event to JSON string"""
        return json.dumps(self.to_dict(), cls=DecimalEncoder)
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WebSocketEvent":
        """Create event from dictionary"""
        return cls(
            event_type=data.get("type", "UNKNOWN"),
            data=data.get("data", {}),
            correlation_id=data.get("correlationId"),
            request_id=data.get("requestId"),
            user_id=data.get("userId"),
        )
def create_event(
    event_type: EventType,
    data: Dict[str, Any],
    correlation_id: Optional[str] = None,
    request_id: Optional[str] = None,
    user_id: Optional[str] = None,
) -> WebSocketEvent:
    """
    Factory function to create standardized WebSocket events.
    Args:
        event_type: The type of event (from EventType enum)
        data: Event payload data
        correlation_id: Optional correlation ID for tracking related events
        request_id: Optional request ID for command-response pattern
        user_id: Optional user ID for user-specific events
    Returns:
        WebSocketEvent instance
    """
    return WebSocketEvent(
        event_type=event_type,
        data=data,
        correlation_id=correlation_id,
        request_id=request_id,
        user_id=user_id,
    )
def create_position_opened_event(
    position_data: Dict[str, Any],
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> WebSocketEvent:
    """Create POSITION_OPENED event - Requirements: 2.1, 11.1"""
    return create_event(
        EventType.POSITION_OPENED,
        position_data,
        correlation_id=correlation_id,
        user_id=user_id,
    )
def create_position_closed_event(
    position_data: Dict[str, Any],
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> WebSocketEvent:
    """Create POSITION_CLOSED event - Requirements: 2.2, 11.1"""
    return create_event(
        EventType.POSITION_CLOSED,
        position_data,
        correlation_id=correlation_id,
        user_id=user_id,
    )
def create_balance_update_event( # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_balance_update_event()
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_balance_update_event()
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_balance_update_event()
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_balance_update_event()
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_balance_update_event()
    balance: float,
    equity: float,
    reserved: Optional[float] = None,
    usable: Optional[float] = None,
    positions_count: Optional[int] = None,
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> WebSocketEvent:
    """Create BALANCE_UPDATE event - Requirements: 2.5, 7.5, 11.1"""
    data = {"balance": balance, "equity": equity}
    if reserved is not None:
        data["reserved"] = reserved
    if usable is not None:
        data["usable"] = usable
    if positions_count is not None:
        data["positions_count"] = positions_count
    return create_event(
        EventType.BALANCE_UPDATE, data, correlation_id=correlation_id, user_id=user_id
    )
def create_bot_status_event( # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_bot_status_event()
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_bot_status_event()
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_bot_status_event()
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_bot_status_event()
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_bot_status_event()
    is_running: bool,
    market_type: Optional[str] = None,
    trading_mode: Optional[str] = None,
    startup_time_ms: Optional[float] = None,
    shutdown_time_ms: Optional[float] = None,
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> WebSocketEvent:
    """Create BOT_STATUS_UPDATE event - Requirements: 1.4, 1.5, 8.3, 11.1"""
    data = {"is_running": is_running}
    if market_type:
        data["market_type"] = market_type
    if trading_mode:
        data["trading_mode"] = trading_mode
    if startup_time_ms is not None:
        data["startup_time_ms"] = startup_time_ms
    if shutdown_time_ms is not None:
        data["shutdown_time_ms"] = shutdown_time_ms
    return create_event(
        EventType.BOT_STATUS_UPDATE,
        data,
        correlation_id=correlation_id,
        user_id=user_id,
    )
def create_trade_executed_event(
    trade_data: Dict[str, Any],
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> WebSocketEvent:
    """Create TRADE_EXECUTED event - Requirements: 1.4, 11.1"""
    return create_event(
        EventType.TRADE_EXECUTED,
        trade_data,
        correlation_id=correlation_id,
        user_id=user_id,
    )
def create_state_snapshot_event(
    snapshot_data: Dict[str, Any],
    request_id: Optional[str] = None,
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> WebSocketEvent:
    """Create STATE_SNAPSHOT event - Requirements: 11.5"""
    return create_event(
        EventType.STATE_SNAPSHOT,
        snapshot_data,
        correlation_id=correlation_id,
        request_id=request_id,
        user_id=user_id,
    )
def create_error_event(
    error_code: str,
    error_message: str,
    details: Optional[Dict[str, Any]] = None,
    request_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> WebSocketEvent:
    """Create ERROR event"""
    data = {"code": error_code, "message": error_message}
    if details:
        data["details"] = details
    return create_event(
        EventType.ERROR, data, correlation_id=correlation_id, request_id=request_id
    )
def create_log_deleted_event(
    category: str,
    count: int,
    date_range: Optional[Dict[str, str]] = None,
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> WebSocketEvent:
    """Create LOG_DELETED event - Requirements: 9.6"""
    data = {"category": category, "count": count}
    if date_range:
        data["date_range"] = date_range
    return create_event(
        EventType.LOG_DELETED, data, correlation_id=correlation_id, user_id=user_id
    )
def create_settings_update_event(
    key: str,
    value: Any,
    category: Optional[str] = None,
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> WebSocketEvent:
    """Create SETTINGS_UPDATE event - Requirements: 10.4"""
    data = {"key": key, "value": value}
    if category:
        data["category"] = category
    return create_event(
        EventType.SETTINGS_UPDATE, data, correlation_id=correlation_id, user_id=user_id
    )
def create_liquidation_warning_event( # TODO: Refactor (too complex/long)
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_liquidation_warning_event()
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_liquidation_warning_event()
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_liquidation_warning_event()
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_liquidation_warning_event()
# TODO: Refactor - Function too long (many lines). Extract helper functions from create_liquidation_warning_event()
    position_key: str,
    symbol: str,
    current_price: float,
    liquidation_price: float,
    distance_pct: float,
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> WebSocketEvent:
    """Create LIQUIDATION_WARNING event - Requirements: 3.6"""
    return create_event(
        EventType.LIQUIDATION_WARNING,
        {
            "position_key": position_key,
            "symbol": symbol,
            "current_price": current_price,
            "liquidation_price": liquidation_price,
            "distance_pct": distance_pct,
        },
        correlation_id=correlation_id,
        user_id=user_id,
    )
def create_aisignal_event(
    signal_data: Dict[str, Any],
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> WebSocketEvent:
    """Create AISIGNAL event for dashboard criteria panel"""
    return create_event(
        EventType.AISIGNAL, signal_data, correlation_id=correlation_id, user_id=user_id
    )