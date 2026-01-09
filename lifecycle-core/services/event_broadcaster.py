"""
Event Broadcaster Service - Standardized WebSocket Event Broadcasting
Requirements: 11.1, 11.2
This module provides centralized event broadcasting with:
- Standardized event format with timestamps
- Correlation ID support
- Redis pub/sub for distributed broadcasting
- Event validation
"""
import asyncio
import json
import logging
import os
import sys
import re
from typing import Any, Dict, Optional
from services.websocket_events import (
    WebSocketEvent,
    EventType,
    create_event,
    DecimalEncoder,
)
from internal.config import get_redis_url, REDIS_CHANNELS, get_istanbul_now
from internal.redis_utils import get_redis_client
# =============================================================================
# CENTRAL CONFIGURATION INTEGRATION
# =============================================================================
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
_REDIS_URL = get_redis_url()
REDIS_CHANNEL_GLOBAL_EVENTS = REDIS_CHANNELS["GLOBAL_EVENTS"]
_REDIS_CHANNEL_USER_UPDATES = REDIS_CHANNELS["USER_UPDATES"]
_CENTRAL_CONFIG_LOADED = True
logger = logging.getLogger("lifecycle-events")
async def _get_redis_pool():
    return await get_redis_client()
class EventBroadcaster:
    """
    Centralized event broadcaster for WebSocket events.
    Requirements: 11.1, 11.2
    - All events follow standard format
    - All events include timestamp
    - Correlation ID support
    - Broadcasting within 100ms target
    """
    def __init__(self):
        self._redis_url = None
        self._channel = None
        self._initialized = False
    def _ensure_initialized(self):
        """Lazy initialization of settings"""
        if not self._initialized:
            # Default all broadcasts to the single consolidated channel
            self._channel = REDIS_CHANNEL_GLOBAL_EVENTS
            self._initialized = True
    async def broadcast_event(
        self, event: WebSocketEvent, channel: Optional[str] = None
    ) -> bool:
        """
        Broadcast a WebSocket event via Redis pub/sub.
        Args:
            event: The WebSocketEvent to broadcast
            channel: Optional override for Redis channel
        Returns:
            True if broadcast successful, False otherwise
        """
        self._ensure_initialized()
        try:
            redis = await _get_redis_pool()
            target_channel = channel or self._channel
            message = event.to_json()
            await redis.publish(target_channel, message)
            logger.debug(
                f"Broadcast event: {event.type} (correlation: {event.correlation_id})"
            )
            return True
        except Exception as e:
            logger.error(f"Failed to broadcast event {event.type}: {e}")
            return False
    async def broadcast(
        self,
        event_type: EventType,
        data: Dict[str, Any],
        user_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        request_id: Optional[str] = None,
        channel: Optional[str] = None,
    ) -> bool:
        """
        Create and broadcast an event.
        Args:
            event_type: Type of event from EventType enum
            data: Event payload data
            user_id: Optional user ID for user-specific events
            correlation_id: Optional correlation ID for tracking
            request_id: Optional request ID for command-response
            channel: Optional Redis channel override
        Returns:
            True if broadcast successful, False otherwise
        """
        event = create_event(
            event_type=event_type,
            data=data,
            correlation_id=correlation_id,
            request_id=request_id,
            user_id=user_id,
        )
        return await self.broadcast_event(event, channel)
    def broadcast_sync(
        self,
        event_type: EventType,
        data: Dict[str, Any],
        user_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> None:
        """
        Synchronous broadcast wrapper for use in non-async contexts.
        Creates a background task to perform the actual broadcast.
        Args:
            event_type: Type of event from EventType enum
            data: Event payload data
            user_id: Optional user ID
            correlation_id: Optional correlation ID
        """
        async def _do_broadcast():
            await self.broadcast(
                event_type=event_type,
                data=data,
                user_id=user_id,
                correlation_id=correlation_id,
            )
        try:
            loop = asyncio.get_running_loop()
            asyncio.create_task(_do_broadcast())
        except RuntimeError:
            # No running loop - try to create one
            try:
                asyncio.run(_do_broadcast())
            except Exception as inner_e:
                logger.debug(f"Sync broadcast fallback failed: {inner_e}")
# Global broadcaster instance
_broadcaster: Optional[EventBroadcaster] = None
def get_event_broadcaster() -> EventBroadcaster:
    """Get the global event broadcaster instance"""
    global _broadcaster
    if _broadcaster is None:
        _broadcaster = EventBroadcaster()
    return _broadcaster
async def broadcast(
    event_type: EventType,
    data: Dict[str, Any],
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
    request_id: Optional[str] = None,
    channel: Optional[str] = None,
) -> bool:
    """
    Convenience function for broadcasting events.
    Alias for get_event_broadcaster().broadcast()
    """
    broadcaster = get_event_broadcaster()
    return await broadcaster.broadcast(
        event_type=event_type,
        data=data,
        user_id=user_id,
        correlation_id=correlation_id,
        request_id=request_id,
        channel=channel,
    )
def broadcast_update(
    update_type: str, data: dict, correlation_id: Optional[str] = None
):
    """
    Legacy-compatible broadcast function.
    This function maintains backward compatibility with existing code while
    using the new standardized event format internally.
    Requirements: 11.1, 11.2
    - Adds timestamp to all events
    - Supports correlation ID
    """
    try:
        # from constants import REDIS_URL, REDIS_CHANNEL_USER_UPDATES
        import uuid
        async def _broadcast():
            try:
                redis = await _get_redis_pool()
                # Import Istanbul timezone helper
                # from constants import get_istanbul_now (Used from module scope)
                # Create standardized message format with Istanbul time
                message = {
                    "type": update_type,
                    "data": data,
                    "timestamp": get_istanbul_now().isoformat(),
                    "correlationId": correlation_id or str(uuid.uuid4()),
                }
                # Handle user_id in data
                if "user_id" in data:
                    message["userId"] = data["user_id"]
                # from constants import REDIS_CHANNEL_GLOBAL_EVENTS
                await redis.publish(
                    REDIS_CHANNEL_GLOBAL_EVENTS, json.dumps(message, cls=DecimalEncoder)
                )
            except Exception as e:
                logger.error(f"Broadcast error: {e}")
        try:
            loop = asyncio.get_running_loop()
            asyncio.create_task(_broadcast())
        except RuntimeError as re:
            logger.debug(f"No event loop for broadcast_update: {re}")  # nosec B608
    except Exception as e:
        logger.error(f"Broadcast setup error: {e}")
# Convenience functions for common event types
async def broadcast_position_opened(
    position_data: Dict[str, Any],
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> bool:
    """Broadcast POSITION_OPENED event - Requirements: 2.1, 11.1"""
    broadcaster = get_event_broadcaster()
    return await broadcaster.broadcast(
        EventType.POSITION_OPENED,
        position_data,
        user_id=user_id,
        correlation_id=correlation_id,
    )
async def broadcast_position_closed(
    position_data: Dict[str, Any],
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> bool:
    """Broadcast POSITION_CLOSED event - Requirements: 2.2, 11.1"""
    broadcaster = get_event_broadcaster()
    return await broadcaster.broadcast(
        EventType.POSITION_CLOSED,
        position_data,
        user_id=user_id,
        correlation_id=correlation_id,
    )
async def broadcast_balance_update(
    balance: float,
    equity: float,
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
    **kwargs,
) -> bool:
    """Broadcast BALANCE_UPDATE event - Requirements: 2.5, 7.5, 11.1"""
    broadcaster = get_event_broadcaster()
    data = {"balance": balance, "equity": equity, **kwargs}
    return await broadcaster.broadcast(
        EventType.BALANCE_UPDATE, data, user_id=user_id, correlation_id=correlation_id
    )
async def broadcast_bot_status(
    is_running: bool,
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
    **kwargs,
) -> bool:
    """Broadcast BOT_STATUS_UPDATE event - Requirements: 1.4, 1.5, 8.3, 11.1"""
    broadcaster = get_event_broadcaster()
    data = {"is_running": is_running, **kwargs}
    return await broadcaster.broadcast(
        EventType.BOT_STATUS_UPDATE,
        data,
        user_id=user_id,
        correlation_id=correlation_id,
    )
async def broadcast_trade_executed(
    trade_data: Dict[str, Any],
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> bool:
    """Broadcast TRADE_EXECUTED event - Requirements: 1.4, 11.1"""
    broadcaster = get_event_broadcaster()
    return await broadcaster.broadcast(
        EventType.TRADE_EXECUTED,
        trade_data,
        user_id=user_id,
        correlation_id=correlation_id,
    )
async def broadcast_state_snapshot(
    snapshot_data: Dict[str, Any],
    user_id: Optional[str] = None,
    request_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> bool:
    """Broadcast STATE_SNAPSHOT event - Requirements: 11.5"""
    broadcaster = get_event_broadcaster()
    return await broadcaster.broadcast(
        EventType.STATE_SNAPSHOT,
        snapshot_data,
        user_id=user_id,
        request_id=request_id,
        correlation_id=correlation_id,
    )
async def broadcast_aisignal(
    signal_data: Dict[str, Any],
    user_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> bool:
    """Broadcast AISIGNAL event - Requirements: 11.1"""
    broadcaster = get_event_broadcaster()
    return await broadcaster.broadcast(
        EventType.AISIGNAL, signal_data, user_id=user_id, correlation_id=correlation_id
    )
