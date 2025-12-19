"""
Property-Based Tests for WebSocket Event Broadcasting
Tests correctness properties using Hypothesis library.

**Feature: lifecycle-trading-system**
"""

import pytest
from datetime import datetime
from decimal import Decimal
from hypothesis import given, strategies as st, settings
import json
import uuid

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.websocket_events import (
    WebSocketEvent, EventType, create_event, DecimalEncoder,
    create_position_opened_event, create_balance_update_event,
    create_bot_status_event, create_trade_executed_event,
    create_state_snapshot_event, create_error_event
)


class TestWebSocketEventBroadcasting:
    """
    **Feature: lifecycle-trading-system, Property 7: WebSocket Event Broadcasting**
    **Validates: Requirements 1.4, 1.5, 2.1, 2.2, 2.5, 11.1, 11.2**
    
    For any state change (position, order, balance, bot status), a corresponding
    WebSocket event SHALL be broadcast with standardized format including timestamp
    and correlation ID.
    """
    
    @given(
        event_type=st.sampled_from(list(EventType)),
        data_key=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        data_value=st.one_of(
            st.integers(min_value=-1000000, max_value=1000000),
            st.floats(min_value=-1000000, max_value=1000000, allow_nan=False, allow_infinity=False),
            st.text(min_size=0, max_size=100),
            st.booleans()
        )
    )
    @settings(max_examples=100)
    def test_event_has_timestamp(self, event_type: EventType, data_key: str, data_value):
        """
        **Feature: lifecycle-trading-system, Property 7: WebSocket Event Broadcasting**
        
        Property: All events SHALL include a timestamp
        """
        data = {data_key: data_value} if data_key else {}
        event = create_event(event_type, data)
        
        event_dict = event.to_dict()
        
        assert "timestamp" in event_dict, \
            f"Event should have timestamp field"
        
        # Verify timestamp is valid ISO format
        try:
            datetime.fromisoformat(event_dict["timestamp"])
        except ValueError:
            pytest.fail(f"Timestamp should be valid ISO format: {event_dict['timestamp']}")
    
    @given(
        event_type=st.sampled_from(list(EventType)),
        data_key=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        data_value=st.integers(min_value=0, max_value=1000000)
    )
    @settings(max_examples=100)
    def test_event_has_correlation_id(self, event_type: EventType, data_key: str, data_value: int):
        """
        **Feature: lifecycle-trading-system, Property 7: WebSocket Event Broadcasting**
        
        Property: All events SHALL include a correlation ID for tracking
        """
        data = {data_key: data_value} if data_key else {}
        event = create_event(event_type, data)
        
        event_dict = event.to_dict()
        
        assert "correlationId" in event_dict, \
            f"Event should have correlationId field"
        
        # Verify correlation ID is a valid UUID format or non-empty string
        correlation_id = event_dict["correlationId"]
        assert correlation_id and len(correlation_id) > 0, \
            f"Correlation ID should be non-empty"
    
    @given(
        event_type=st.sampled_from(list(EventType)),
        data_key=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        data_value=st.integers(min_value=0, max_value=1000000)
    )
    @settings(max_examples=100)
    def test_event_has_type(self, event_type: EventType, data_key: str, data_value: int):
        """
        **Feature: lifecycle-trading-system, Property 7: WebSocket Event Broadcasting**
        
        Property: All events SHALL include a type field matching the event type
        """
        data = {data_key: data_value} if data_key else {}
        event = create_event(event_type, data)
        
        event_dict = event.to_dict()
        
        assert "type" in event_dict, \
            f"Event should have type field"
        assert event_dict["type"] == event_type.value, \
            f"Event type should match: expected {event_type.value}, got {event_dict['type']}"
    
    @given(
        event_type=st.sampled_from(list(EventType)),
        data_key=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        data_value=st.integers(min_value=0, max_value=1000000)
    )
    @settings(max_examples=100)
    def test_event_has_data(self, event_type: EventType, data_key: str, data_value: int):
        """
        **Feature: lifecycle-trading-system, Property 7: WebSocket Event Broadcasting**
        
        Property: All events SHALL include a data field with the payload
        """
        data = {data_key: data_value} if data_key else {}
        event = create_event(event_type, data)
        
        event_dict = event.to_dict()
        
        assert "data" in event_dict, \
            f"Event should have data field"
        
        if data_key:
            assert data_key in event_dict["data"], \
                f"Event data should contain the provided key"
            assert event_dict["data"][data_key] == data_value, \
                f"Event data value should match"
    
    @given(
        event_type=st.sampled_from(list(EventType)),
        correlation_id=st.uuids()
    )
    @settings(max_examples=100)
    def test_custom_correlation_id_preserved(self, event_type: EventType, correlation_id: uuid.UUID):
        """
        **Feature: lifecycle-trading-system, Property 7: WebSocket Event Broadcasting**
        
        Property: Custom correlation IDs SHALL be preserved in events
        """
        custom_id = str(correlation_id)
        event = create_event(event_type, {"test": "data"}, correlation_id=custom_id)
        
        event_dict = event.to_dict()
        
        assert event_dict["correlationId"] == custom_id, \
            f"Custom correlation ID should be preserved"
    
    @given(
        event_type=st.sampled_from(list(EventType)),
        request_id=st.text(min_size=5, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'P')))
    )
    @settings(max_examples=100)
    def test_request_id_included_when_provided(self, event_type: EventType, request_id: str):
        """
        **Feature: lifecycle-trading-system, Property 7: WebSocket Event Broadcasting**
        
        Property: Request IDs SHALL be included in events when provided
        """
        event = create_event(event_type, {"test": "data"}, request_id=request_id)
        
        event_dict = event.to_dict()
        
        assert "requestId" in event_dict, \
            f"Event should include requestId when provided"
        assert event_dict["requestId"] == request_id, \
            f"Request ID should match provided value"
    
    @given(
        event_type=st.sampled_from(list(EventType)),
        user_id=st.text(min_size=1, max_size=100, alphabet=st.characters(whitelist_categories=('L', 'N', 'P')))
    )
    @settings(max_examples=100)
    def test_user_id_included_when_provided(self, event_type: EventType, user_id: str):
        """
        **Feature: lifecycle-trading-system, Property 7: WebSocket Event Broadcasting**
        
        Property: User IDs SHALL be included in events when provided
        """
        event = create_event(event_type, {"test": "data"}, user_id=user_id)
        
        event_dict = event.to_dict()
        
        assert "userId" in event_dict, \
            f"Event should include userId when provided"
        assert event_dict["userId"] == user_id, \
            f"User ID should match provided value"


class TestEventSerialization:
    """
    Tests for event JSON serialization.
    """
    
    @given(
        event_type=st.sampled_from(list(EventType)),
        data_key=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        data_value=st.one_of(
            st.integers(min_value=-1000000, max_value=1000000),
            st.floats(min_value=-1000000, max_value=1000000, allow_nan=False, allow_infinity=False),
            st.text(min_size=0, max_size=100),
            st.booleans()
        )
    )
    @settings(max_examples=100)
    def test_event_serializes_to_valid_json(self, event_type: EventType, data_key: str, data_value):
        """
        Property: Events SHALL serialize to valid JSON
        """
        data = {data_key: data_value} if data_key else {}
        event = create_event(event_type, data)
        
        json_str = event.to_json()
        
        # Should be valid JSON
        try:
            parsed = json.loads(json_str)
        except json.JSONDecodeError:
            pytest.fail(f"Event should serialize to valid JSON")
        
        # Should have required fields
        assert "type" in parsed
        assert "data" in parsed
        assert "timestamp" in parsed
        assert "correlationId" in parsed
    
    @given(
        balance=st.decimals(min_value=Decimal("0"), max_value=Decimal("1000000"), places=6)
    )
    @settings(max_examples=100)
    def test_decimal_values_serialize_correctly(self, balance: Decimal):
        """
        Property: Decimal values SHALL serialize correctly without precision loss
        """
        data = {"balance": balance}
        event = create_event(EventType.BALANCE_UPDATE, data)
        
        json_str = event.to_json()
        parsed = json.loads(json_str)
        
        # Decimal should be serialized as string to preserve precision
        serialized_balance = parsed["data"]["balance"]
        
        # Should be able to reconstruct the Decimal
        reconstructed = Decimal(str(serialized_balance))
        
        # Allow for minor precision differences due to string conversion
        assert abs(reconstructed - balance) < Decimal("0.0000001"), \
            f"Decimal should survive serialization: {balance} -> {reconstructed}"


class TestSpecificEventTypes:
    """
    Tests for specific event type factory functions.
    """
    
    @given(
        symbol=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        side=st.sampled_from(["BUY", "SELL"]),
        quantity=st.floats(min_value=0.001, max_value=1000, allow_nan=False, allow_infinity=False),
        entry_price=st.floats(min_value=0.001, max_value=100000, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_position_opened_event_format(self, symbol: str, side: str, quantity: float, entry_price: float):
        """
        **Feature: lifecycle-trading-system, Property 7: WebSocket Event Broadcasting**
        
        Property: POSITION_OPENED events SHALL have correct format
        Validates: Requirements 2.1
        """
        position_data = {
            "symbol": symbol,
            "side": side,
            "quantity": quantity,
            "entry_price": entry_price
        }
        
        event = create_position_opened_event(position_data)
        event_dict = event.to_dict()
        
        assert event_dict["type"] == "POSITION_OPENED"
        assert "timestamp" in event_dict
        assert "correlationId" in event_dict
        assert event_dict["data"]["symbol"] == symbol
        assert event_dict["data"]["side"] == side
    
    @given(
        balance=st.floats(min_value=0, max_value=1000000, allow_nan=False, allow_infinity=False),
        equity=st.floats(min_value=0, max_value=1000000, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_balance_update_event_format(self, balance: float, equity: float):
        """
        **Feature: lifecycle-trading-system, Property 7: WebSocket Event Broadcasting**
        
        Property: BALANCE_UPDATE events SHALL have correct format
        Validates: Requirements 2.5
        """
        event = create_balance_update_event(balance, equity)
        event_dict = event.to_dict()
        
        assert event_dict["type"] == "BALANCE_UPDATE"
        assert "timestamp" in event_dict
        assert "correlationId" in event_dict
        assert event_dict["data"]["balance"] == balance
        assert event_dict["data"]["equity"] == equity
    
    @given(
        is_running=st.booleans(),
        market_type=st.sampled_from(["SPOT", "FUTURES", None])
    )
    @settings(max_examples=100)
    def test_bot_status_event_format(self, is_running: bool, market_type):
        """
        **Feature: lifecycle-trading-system, Property 7: WebSocket Event Broadcasting**
        
        Property: BOT_STATUS_UPDATE events SHALL have correct format
        Validates: Requirements 1.4, 1.5
        """
        event = create_bot_status_event(is_running, market_type=market_type)
        event_dict = event.to_dict()
        
        assert event_dict["type"] == "BOT_STATUS_UPDATE"
        assert "timestamp" in event_dict
        assert "correlationId" in event_dict
        assert event_dict["data"]["is_running"] == is_running
        
        if market_type:
            assert event_dict["data"]["market_type"] == market_type


class TestEventRoundTrip:
    """
    Tests for event serialization round-trip.
    """
    
    @given(
        event_type=st.sampled_from(list(EventType)),
        data_key=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        data_value=st.integers(min_value=0, max_value=1000000)
    )
    @settings(max_examples=100)
    def test_event_round_trip(self, event_type: EventType, data_key: str, data_value: int):
        """
        Property: Events SHALL survive serialization round-trip
        """
        data = {data_key: data_value} if data_key else {}
        original_event = create_event(event_type, data)
        
        # Serialize to dict
        event_dict = original_event.to_dict()
        
        # Reconstruct from dict
        reconstructed = WebSocketEvent.from_dict(event_dict)
        
        # Verify key fields match
        assert reconstructed.type == original_event.type
        assert reconstructed.correlation_id == original_event.correlation_id
        
        if data_key:
            assert reconstructed.data.get(data_key) == data_value
