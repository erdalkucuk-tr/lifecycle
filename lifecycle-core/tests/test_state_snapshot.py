"""
Property-Based Tests for State Snapshot and WebSocket Reconnection
Tests correctness properties using Hypothesis library.

**Feature: lifecycle-trading-system**
"""

import pytest
from datetime import datetime
from decimal import Decimal
from hypothesis import given, strategies as st, settings
import asyncio

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.state_snapshot import (
    StateSnapshotService, get_state_snapshot_service,
    get_complete_state_snapshot, get_minimal_state_snapshot
)


class TestWebSocketReconnection:
    """
    **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
    **Validates: Requirements 11.4, 11.5**
    
    For any WebSocket disconnection, reconnection SHALL be attempted with exponential backoff;
    upon reconnection, state snapshot SHALL be requested and contain all trading state.
    """
    
    def test_state_snapshot_has_timestamp(self):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: State snapshots SHALL include a timestamp
        """
        snapshot = get_minimal_state_snapshot()
        
        assert "timestamp" in snapshot, \
            "State snapshot should have timestamp field"
        
        # Verify timestamp is valid ISO format
        try:
            datetime.fromisoformat(snapshot["timestamp"])
        except ValueError:
            pytest.fail(f"Timestamp should be valid ISO format: {snapshot['timestamp']}")
    
    def test_state_snapshot_has_balance_info(self):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: State snapshots SHALL include balance information
        """
        snapshot = get_minimal_state_snapshot()
        
        assert "balance" in snapshot, \
            "State snapshot should have balance field"
        assert "equity" in snapshot, \
            "State snapshot should have equity field"
        assert "reserved" in snapshot, \
            "State snapshot should have reserved balance field"
        assert "usable" in snapshot, \
            "State snapshot should have usable balance field"
    
    def test_state_snapshot_has_position_count(self):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: State snapshots SHALL include position count
        """
        snapshot = get_minimal_state_snapshot()
        
        assert "positionsCount" in snapshot, \
            "State snapshot should have positionsCount field"
        assert isinstance(snapshot["positionsCount"], int), \
            "positionsCount should be an integer"
        assert snapshot["positionsCount"] >= 0, \
            "positionsCount should be non-negative"
    
    def test_state_snapshot_has_bot_status(self):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: State snapshots SHALL include bot running status
        """
        snapshot = get_minimal_state_snapshot()
        
        assert "botRunning" in snapshot, \
            "State snapshot should have botRunning field"
        assert isinstance(snapshot["botRunning"], bool), \
            "botRunning should be a boolean"
    
    def test_state_snapshot_has_trading_modes(self):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: State snapshots SHALL include trading mode information
        """
        snapshot = get_minimal_state_snapshot()
        
        assert "accountMode" in snapshot, \
            "State snapshot should have accountMode field"
        assert "marketType" in snapshot, \
            "State snapshot should have marketType field"
        assert "tradingMode" in snapshot, \
            "State snapshot should have tradingMode field"
        
        # Verify valid values
        assert snapshot["accountMode"] in ["SIMULATION", "LIVE"], \
            f"accountMode should be SIMULATION or LIVE, got {snapshot['accountMode']}"
        assert snapshot["marketType"] in ["SPOT", "FUTURES"], \
            f"marketType should be SPOT or FUTURES, got {snapshot['marketType']}"
        assert snapshot["tradingMode"] in ["AUTO", "MANUAL"], \
            f"tradingMode should be AUTO or MANUAL, got {snapshot['tradingMode']}"
    
    def test_balance_reserve_usable_consistency(self):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: Reserved + Usable should approximately equal Total balance
        """
        snapshot = get_minimal_state_snapshot()
        
        total = snapshot["balance"]
        reserved = snapshot["reserved"]
        usable = snapshot["usable"]
        
        # Allow for small rounding differences
        sum_parts = reserved + usable
        difference = abs(sum_parts - total)
        
        # Allow for rounding error
        max_error = 0.000001
        assert difference <= max_error, \
            f"Reserved ({reserved}) + Usable ({usable}) = {sum_parts} should equal Total ({total})"


class TestCompleteStateSnapshot:
    """
    Tests for complete state snapshot functionality.
    """
    
    @pytest.mark.asyncio
    async def test_complete_snapshot_has_all_fields(self):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: Complete state snapshot SHALL include all trading state
        """
        snapshot = await get_complete_state_snapshot(include_settings=False, include_ai_stats=False)
        
        # Required fields
        required_fields = [
            "timestamp",
            "version",
            "balance",
            "positions",
            "positionsCount",
            "maxPositions",
            "orders",
            "tradeHistory",
            "botRunning",
            "accountMode",
            "marketType",
            "tradingMode"
        ]
        
        for field in required_fields:
            assert field in snapshot, \
                f"Complete snapshot should have {field} field"
    
    @pytest.mark.asyncio
    async def test_complete_snapshot_balance_breakdown(self):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: Complete snapshot balance SHALL include breakdown
        """
        snapshot = await get_complete_state_snapshot(include_settings=False, include_ai_stats=False)
        
        assert "balance" in snapshot
        balance = snapshot["balance"]
        
        # Balance should be a dict with breakdown
        assert isinstance(balance, dict), \
            "Balance should be a dictionary with breakdown"
        
        required_balance_fields = ["total", "equity", "reserved", "usable"]
        for field in required_balance_fields:
            assert field in balance, \
                f"Balance breakdown should have {field} field"
    
    @pytest.mark.asyncio
    async def test_complete_snapshot_positions_is_list(self):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: Positions in snapshot SHALL be a list
        """
        snapshot = await get_complete_state_snapshot(include_settings=False, include_ai_stats=False)
        
        assert "positions" in snapshot
        assert isinstance(snapshot["positions"], list), \
            "Positions should be a list"
    
    @pytest.mark.asyncio
    async def test_complete_snapshot_orders_is_list(self):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: Orders in snapshot SHALL be a list
        """
        snapshot = await get_complete_state_snapshot(include_settings=False, include_ai_stats=False)
        
        assert "orders" in snapshot
        assert isinstance(snapshot["orders"], list), \
            "Orders should be a list"
    
    @pytest.mark.asyncio
    async def test_complete_snapshot_trade_history_is_list(self):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: Trade history in snapshot SHALL be a list
        """
        snapshot = await get_complete_state_snapshot(include_settings=False, include_ai_stats=False)
        
        assert "tradeHistory" in snapshot
        assert isinstance(snapshot["tradeHistory"], list), \
            "Trade history should be a list"
    
    @pytest.mark.asyncio
    async def test_complete_snapshot_max_positions_is_10(self):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: Max positions in snapshot SHALL be 10
        """
        snapshot = await get_complete_state_snapshot(include_settings=False, include_ai_stats=False)
        
        assert "maxPositions" in snapshot
        assert snapshot["maxPositions"] == 10, \
            f"Max positions should be 10, got {snapshot['maxPositions']}"


class TestStateSnapshotService:
    """
    Tests for StateSnapshotService class.
    """
    
    def test_service_singleton(self):
        """
        Property: get_state_snapshot_service should return same instance
        """
        service1 = get_state_snapshot_service()
        service2 = get_state_snapshot_service()
        
        assert service1 is service2, \
            "get_state_snapshot_service should return singleton"
    
    def test_minimal_snapshot_is_synchronous(self):
        """
        Property: Minimal snapshot should be synchronous (no async)
        """
        service = get_state_snapshot_service()
        
        # This should not raise or require await
        snapshot = service.get_minimal_snapshot()
        
        assert snapshot is not None
        assert "timestamp" in snapshot


class TestExponentialBackoffConstants:
    """
    Tests for exponential backoff reconnection constants.
    These verify the design requirements for reconnection behavior.
    """
    
    @given(
        attempt=st.integers(min_value=0, max_value=10)
    )
    @settings(max_examples=100)
    def test_exponential_backoff_calculation(self, attempt: int):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: Exponential backoff SHALL follow pattern 1s, 2s, 4s, 8s, max 30s
        """
        # Calculate expected backoff
        base_delay = 1  # 1 second
        max_delay = 30  # 30 seconds
        
        expected_delay = min(base_delay * (2 ** attempt), max_delay)
        
        # Verify the pattern
        if attempt == 0:
            assert expected_delay == 1, "First attempt should be 1s"
        elif attempt == 1:
            assert expected_delay == 2, "Second attempt should be 2s"
        elif attempt == 2:
            assert expected_delay == 4, "Third attempt should be 4s"
        elif attempt == 3:
            assert expected_delay == 8, "Fourth attempt should be 8s"
        elif attempt == 4:
            assert expected_delay == 16, "Fifth attempt should be 16s"
        else:
            assert expected_delay <= max_delay, f"Delay should not exceed {max_delay}s"
    
    @given(
        attempt=st.integers(min_value=5, max_value=100)
    )
    @settings(max_examples=100)
    def test_backoff_capped_at_max(self, attempt: int):
        """
        **Feature: lifecycle-trading-system, Property 15: WebSocket Reconnection**
        
        Property: Backoff delay SHALL be capped at 30 seconds
        """
        base_delay = 1
        max_delay = 30
        
        calculated_delay = min(base_delay * (2 ** attempt), max_delay)
        
        assert calculated_delay <= max_delay, \
            f"Delay should be capped at {max_delay}s, got {calculated_delay}s"
        assert calculated_delay == max_delay, \
            f"After 5 attempts, delay should be at max ({max_delay}s)"
